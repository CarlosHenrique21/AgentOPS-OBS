# observability/command_wrappers.py
"""
Instrumentation for MetaGPT command execution system.
Wraps RoleZero command execution and individual tool classes.
"""
from __future__ import annotations
import functools
import inspect
from typing import TYPE_CHECKING

from .agentops_utils import operation
from .trackers import CURRENT_AGENT, build_operation_name

if TYPE_CHECKING:
    from metagpt.roles.di.role_zero import RoleZero


def patch_role_zero_commands():
    """
    Patch RoleZero to track command execution.
    This is the main entry point for all tool/command executions in MetaGPT.
    """
    try:
        from metagpt.roles.di.role_zero import RoleZero
    except ImportError:
        return

    # Prevent double-patching
    if getattr(RoleZero, "__command_observability_patched__", False):
        return

    # Patch _run_commands - main command execution loop
    orig_run_commands = RoleZero._run_commands
    if not getattr(orig_run_commands, "__wrapped__", None):
        @functools.wraps(orig_run_commands)
        async def wrapped_run_commands(self, commands):
            agent_name = getattr(self, "name", self.__class__.__name__)

            # Track overall command batch execution
            operation_name = build_operation_name("commands", "batch")

            @operation(
                name=operation_name,
                tags=["commands", "batch"],
                attributes={
                    "agent": agent_name,
                    "command_count": len(commands) if commands else 0,
                }
            )
            async def _execute_batch():
                # Execute each command individually with tracking
                if not commands:
                    return await orig_run_commands(self, commands)

                results = []
                for cmd in commands:
                    try:
                        cmd_name = cmd.get("command_name", "unknown")
                        cmd_args = cmd.get("args", {})

                        # Track individual command
                        individual_op_name = build_operation_name("tool", cmd_name)

                        @operation(
                            name=individual_op_name,
                            tags=["tool", "command", cmd_name.split(".")[0].lower()],
                            attributes={
                                "agent": agent_name,
                                "command_name": cmd_name,
                                "args_keys": list(cmd_args.keys()) if cmd_args else [],
                            }
                        )
                        async def _execute_single_command():
                            # Execute via original method (simplified version)
                            # Just track, don't re-implement logic
                            return None

                        await _execute_single_command()
                    except Exception:
                        pass  # Don't break on tracking errors

                # Now call original to actually execute
                return await orig_run_commands(self, commands)

            return await _execute_batch()

        RoleZero._run_commands = wrapped_run_commands

    # Patch _run_special_command for special commands
    orig_run_special = RoleZero._run_special_command
    if not getattr(orig_run_special, "__wrapped__", None):
        @functools.wraps(orig_run_special)
        async def wrapped_run_special(self, command):
            agent_name = getattr(self, "name", self.__class__.__name__)
            cmd_name = command.get("command_name", "unknown")

            operation_name = build_operation_name("tool", cmd_name, "special")

            @operation(
                name=operation_name,
                tags=["tool", "special_command"],
                attributes={
                    "agent": agent_name,
                    "command_name": cmd_name,
                }
            )
            async def _execute():
                return await orig_run_special(self, command)

            return await _execute()

        RoleZero._run_special_command = wrapped_run_special

    RoleZero.__command_observability_patched__ = True


def patch_editor_class():
    """Patch Editor class to track file operations."""
    try:
        from metagpt.tools.libs.editor import Editor
    except ImportError:
        return

    if getattr(Editor, "__observability_patched__", False):
        return

    # Key methods to instrument
    methods_to_patch = [
        "create_file", "open_file", "write", "read",
        "insert_content_at_line", "edit_file_by_replace",
        "append_file", "search_file", "search_dir"
    ]

    for method_name in methods_to_patch:
        if not hasattr(Editor, method_name):
            continue

        orig_method = getattr(Editor, method_name)
        if getattr(orig_method, "__wrapped__", None):
            continue

        def make_wrapper(orig, name):
            if inspect.iscoroutinefunction(orig):
                @functools.wraps(orig)
                async def async_wrapper(self, *args, **kwargs):
                    agent_name = CURRENT_AGENT.get() or "unknown"
                    operation_name = build_operation_name("tool", "Editor", name)

                    @operation(
                        name=operation_name,
                        tags=["tool", "editor", "file_operation"],
                        attributes={
                            "agent": agent_name,
                            "operation": name,
                        }
                    )
                    async def _execute():
                        return await orig(self, *args, **kwargs)

                    return await _execute()
                return async_wrapper
            else:
                @functools.wraps(orig)
                def sync_wrapper(self, *args, **kwargs):
                    agent_name = CURRENT_AGENT.get() or "unknown"
                    operation_name = build_operation_name("tool", "Editor", name)

                    @operation(
                        name=operation_name,
                        tags=["tool", "editor", "file_operation"],
                        attributes={
                            "agent": agent_name,
                            "operation": name,
                        }
                    )
                    def _execute():
                        return orig(self, *args, **kwargs)

                    return _execute()
                return sync_wrapper

        setattr(Editor, method_name, make_wrapper(orig_method, method_name))

    Editor.__observability_patched__ = True


def patch_terminal_class():
    """Patch Terminal class to track shell commands."""
    try:
        from metagpt.tools.libs.terminal import Terminal
    except ImportError:
        return

    if getattr(Terminal, "__observability_patched__", False):
        return

    # Patch run_command
    orig_run_command = Terminal.run_command
    if not getattr(orig_run_command, "__wrapped__", None):
        @functools.wraps(orig_run_command)
        async def wrapped_run_command(self, cmd, daemon=False):
            agent_name = CURRENT_AGENT.get() or "unknown"
            operation_name = build_operation_name("tool", "Terminal", "run_command")

            # Limit command length for attributes
            cmd_preview = cmd[:100] if len(cmd) > 100 else cmd

            @operation(
                name=operation_name,
                tags=["tool", "terminal", "shell"],
                attributes={
                    "agent": agent_name,
                    "command": cmd_preview,
                    "daemon": daemon,
                }
            )
            async def _execute():
                return await orig_run_command(self, cmd, daemon)

            return await _execute()

        Terminal.run_command = wrapped_run_command

    Terminal.__observability_patched__ = True


def patch_plan_class():
    """Patch Plan class to track task management."""
    try:
        from metagpt.schema import Plan
    except ImportError:
        return

    if getattr(Plan, "__observability_patched__", False):
        return

    # Patch append_task
    orig_append_task = Plan.append_task
    if not getattr(orig_append_task, "__wrapped__", None):
        @functools.wraps(orig_append_task)
        def wrapped_append_task(self, *args, **kwargs):
            agent_name = CURRENT_AGENT.get() or "unknown"
            operation_name = build_operation_name("tool", "Plan", "append_task")

            # Extract task info if available
            task_id = kwargs.get("task_id", "unknown")
            assignee = kwargs.get("assignee", "unknown")

            @operation(
                name=operation_name,
                tags=["tool", "plan", "task_management"],
                attributes={
                    "agent": agent_name,
                    "task_id": task_id,
                    "assignee": assignee,
                }
            )
            def _execute():
                return orig_append_task(self, *args, **kwargs)

            return _execute()

        Plan.append_task = wrapped_append_task

    # Patch finish_current_task
    orig_finish = Plan.finish_current_task
    if not getattr(orig_finish, "__wrapped__", None):
        @functools.wraps(orig_finish)
        def wrapped_finish(self):
            agent_name = CURRENT_AGENT.get() or "unknown"
            operation_name = build_operation_name("tool", "Plan", "finish_current_task")

            # Get current task info
            current_task_id = "unknown"
            if hasattr(self, "current_task") and self.current_task:
                current_task_id = getattr(self.current_task, "task_id", "unknown")

            @operation(
                name=operation_name,
                tags=["tool", "plan", "task_management"],
                attributes={
                    "agent": agent_name,
                    "task_id": current_task_id,
                }
            )
            def _execute():
                return orig_finish(self)

            return _execute()

        Plan.finish_current_task = wrapped_finish

    Plan.__observability_patched__ = True


def patch_all_commands():
    """Apply all command-related patches."""
    patch_role_zero_commands()
    patch_editor_class()
    patch_terminal_class()
    patch_plan_class()
