# observability/role_wrappers.py
"""
Instrumentation for MetaGPT Roles (Agents).
Wraps key Role methods to track agent execution with AgentOps.
"""
from __future__ import annotations
import functools
import inspect
from typing import TYPE_CHECKING

from .agentops_utils import operation
from .trackers import AgentContext, build_operation_name

if TYPE_CHECKING:
    from metagpt.roles.role import Role


def patch_role_class():
    """
    Patch the Role class to add observability to key methods.
    Instruments: run, _observe, _think, _act, react
    """
    try:
        from metagpt.roles.role import Role
    except ImportError:
        return

    # Prevent double-patching
    if getattr(Role, "__observability_patched__", False):
        return

    # Get original methods
    orig_run = Role.run
    orig_observe = Role._observe
    orig_think = Role._think
    orig_act = Role._act
    orig_react = Role.react

    # Patch run() - main entry point
    if not getattr(orig_run, "__wrapped__", None):
        @functools.wraps(orig_run)
        async def wrapped_run(self, with_message=None, *args, **kwargs):
            agent_name = getattr(self, "name", self.__class__.__name__)
            agent_role = self.__class__.__name__

            operation_name = build_operation_name("agent", agent_role, "run")

            @operation(
                name=operation_name,
                tags=["agent", "role", agent_role.lower()],
                attributes={
                    "agent_name": agent_name,
                    "agent_role": agent_role,
                    "has_message": with_message is not None,
                }
            )
            async def _execute():
                with AgentContext(agent_name=agent_name, agent_role=agent_role):
                    return await orig_run(self, with_message, *args, **kwargs)

            return await _execute()

        Role.run = wrapped_run

    # Patch _observe() - message observation
    if not getattr(orig_observe, "__wrapped__", None):
        @functools.wraps(orig_observe)
        async def wrapped_observe(self, *args, **kwargs):
            agent_name = getattr(self, "name", self.__class__.__name__)
            agent_role = self.__class__.__name__

            operation_name = build_operation_name("agent", agent_role, "observe")

            @operation(
                name=operation_name,
                tags=["agent", "observe", agent_role.lower()],
                attributes={
                    "agent_name": agent_name,
                    "agent_role": agent_role,
                }
            )
            async def _execute():
                result = await orig_observe(self, *args, **kwargs)
                return result

            return await _execute()

        Role._observe = wrapped_observe

    # Patch _think() - decision making
    if not getattr(orig_think, "__wrapped__", None):
        @functools.wraps(orig_think)
        async def wrapped_think(self, *args, **kwargs):
            agent_name = getattr(self, "name", self.__class__.__name__)
            agent_role = self.__class__.__name__

            operation_name = build_operation_name("agent", agent_role, "think")

            @operation(
                name=operation_name,
                tags=["agent", "think", agent_role.lower()],
                attributes={
                    "agent_name": agent_name,
                    "agent_role": agent_role,
                }
            )
            async def _execute():
                result = await orig_think(self, *args, **kwargs)
                return result

            return await _execute()

        Role._think = wrapped_think

    # Patch _act() - action execution
    if not getattr(orig_act, "__wrapped__", None):
        @functools.wraps(orig_act)
        async def wrapped_act(self, *args, **kwargs):
            agent_name = getattr(self, "name", self.__class__.__name__)
            agent_role = self.__class__.__name__

            # Get current action name if available
            action_name = "unknown"
            if hasattr(self, "rc") and hasattr(self.rc, "todo"):
                todo = self.rc.todo
                if todo:
                    action_name = getattr(todo, "name", todo.__class__.__name__)

            operation_name = build_operation_name("agent", agent_role, "act")

            @operation(
                name=operation_name,
                tags=["agent", "act", agent_role.lower()],
                attributes={
                    "agent_name": agent_name,
                    "agent_role": agent_role,
                    "action": action_name,
                }
            )
            async def _execute():
                result = await orig_act(self, *args, **kwargs)
                return result

            return await _execute()

        Role._act = wrapped_act

    # Patch react() - reaction strategy
    if not getattr(orig_react, "__wrapped__", None):
        @functools.wraps(orig_react)
        async def wrapped_react(self, *args, **kwargs):
            agent_name = getattr(self, "name", self.__class__.__name__)
            agent_role = self.__class__.__name__

            # Get react mode if available
            react_mode = "unknown"
            if hasattr(self, "rc") and hasattr(self.rc, "react_mode"):
                react_mode = str(self.rc.react_mode)

            operation_name = build_operation_name("agent", agent_role, "react")

            @operation(
                name=operation_name,
                tags=["agent", "react", agent_role.lower()],
                attributes={
                    "agent_name": agent_name,
                    "agent_role": agent_role,
                    "react_mode": react_mode,
                }
            )
            async def _execute():
                result = await orig_react(self, *args, **kwargs)
                return result

            return await _execute()

        Role.react = wrapped_react

    # Mark as patched
    Role.__observability_patched__ = True


def patch_all_role_subclasses():
    """
    Optionally patch specific role subclasses for additional tracking.
    This can be used to add role-specific metadata.
    """
    try:
        from metagpt.roles.role import Role

        # First ensure base Role is patched
        patch_role_class()

        # Role subclasses will inherit the patched methods
        # If you need role-specific instrumentation, you can add it here

    except ImportError:
        pass