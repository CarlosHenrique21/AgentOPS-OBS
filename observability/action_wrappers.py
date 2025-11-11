# observability/action_wrappers.py
"""
Instrumentation for MetaGPT Actions.
Wraps key Action methods to track action execution with AgentOps.
"""
from __future__ import annotations
import functools
import inspect
from typing import TYPE_CHECKING

from .agentops_utils import operation
from .trackers import ActionContext, CURRENT_AGENT, build_operation_name

if TYPE_CHECKING:
    from metagpt.actions.action import Action


def patch_action_class():
    """
    Patch the Action base class to add observability.
    Instruments: run, _aask, _run_action_node
    """
    try:
        from metagpt.actions.action import Action
    except ImportError:
        return

    # Prevent double-patching
    if getattr(Action, "__observability_patched__", False):
        return

    # Get original methods
    orig_run = Action.run
    orig_aask = Action._aask

    # Patch run() - main action execution
    if not getattr(orig_run, "__wrapped__", None):
        # Check if run is async
        if inspect.iscoroutinefunction(orig_run):
            @functools.wraps(orig_run)
            async def wrapped_run(self, *args, **kwargs):
                action_name = getattr(self, "name", self.__class__.__name__)
                action_class = self.__class__.__name__
                agent_name = CURRENT_AGENT.get() or "unknown"

                operation_name = build_operation_name("action", action_class, "run")

                @operation(
                    name=operation_name,
                    tags=["action", action_class.lower()],
                    attributes={
                        "action_name": action_name,
                        "action_class": action_class,
                        "agent": agent_name,
                    }
                )
                async def _execute():
                    with ActionContext(action_name=action_name):
                        return await orig_run(self, *args, **kwargs)

                return await _execute()

            Action.run = wrapped_run
        else:
            @functools.wraps(orig_run)
            def wrapped_run_sync(self, *args, **kwargs):
                action_name = getattr(self, "name", self.__class__.__name__)
                action_class = self.__class__.__name__
                agent_name = CURRENT_AGENT.get() or "unknown"

                operation_name = build_operation_name("action", action_class, "run")

                @operation(
                    name=operation_name,
                    tags=["action", action_class.lower()],
                    attributes={
                        "action_name": action_name,
                        "action_class": action_class,
                        "agent": agent_name,
                    }
                )
                def _execute():
                    with ActionContext(action_name=action_name):
                        return orig_run(self, *args, **kwargs)

                return _execute()

            Action.run = wrapped_run_sync

    # Patch _aask() - LLM interaction within actions
    if not getattr(orig_aask, "__wrapped__", None):
        if inspect.iscoroutinefunction(orig_aask):
            @functools.wraps(orig_aask)
            async def wrapped_aask(self, prompt, system_msgs=None, *args, **kwargs):
                action_name = getattr(self, "name", self.__class__.__name__)
                action_class = self.__class__.__name__
                agent_name = CURRENT_AGENT.get() or "unknown"

                operation_name = build_operation_name("action", action_class, "aask")

                # Calculate approximate prompt length
                prompt_length = len(str(prompt)) if prompt else 0

                @operation(
                    name=operation_name,
                    tags=["action", "llm", "aask"],
                    attributes={
                        "action_name": action_name,
                        "action_class": action_class,
                        "agent": agent_name,
                        "prompt_length": prompt_length,
                        "has_system_msgs": system_msgs is not None,
                    }
                )
                async def _execute():
                    return await orig_aask(self, prompt, system_msgs, *args, **kwargs)

                return await _execute()

            Action._aask = wrapped_aask

    # Patch _run_action_node() if it exists
    if hasattr(Action, "_run_action_node"):
        orig_run_node = Action._run_action_node
        if not getattr(orig_run_node, "__wrapped__", None):
            if inspect.iscoroutinefunction(orig_run_node):
                @functools.wraps(orig_run_node)
                async def wrapped_run_node(self, *args, **kwargs):
                    action_name = getattr(self, "name", self.__class__.__name__)
                    action_class = self.__class__.__name__
                    agent_name = CURRENT_AGENT.get() or "unknown"

                    operation_name = build_operation_name("action", action_class, "run_action_node")

                    @operation(
                        name=operation_name,
                        tags=["action", "action_node"],
                        attributes={
                            "action_name": action_name,
                            "action_class": action_class,
                            "agent": agent_name,
                        }
                    )
                    async def _execute():
                        return await orig_run_node(self, *args, **kwargs)

                    return await _execute()

                Action._run_action_node = wrapped_run_node

    # Mark as patched
    Action.__observability_patched__ = True


def patch_specific_actions():
    """
    Patch specific action classes for additional tracking.
    Useful for high-value actions like WriteCode, WriteDesign, etc.
    """
    try:
        from metagpt.actions.action import Action

        # Ensure base is patched first
        patch_action_class()

        # Specific actions can be patched here if needed
        # For example, adding extra attributes for WriteCode action

        # Try to patch WriteCode if it exists
        try:
            from metagpt.actions.write_code import WriteCode

            if not getattr(WriteCode, "__specific_observability_patched__", False):
                # WriteCode inherits the patched run() from Action
                # We can add WriteCode-specific metadata here if needed
                WriteCode.__specific_observability_patched__ = True
        except ImportError:
            pass

        # Try to patch WriteDesign if it exists
        try:
            from metagpt.actions.design_api import WriteDesign

            if not getattr(WriteDesign, "__specific_observability_patched__", False):
                WriteDesign.__specific_observability_patched__ = True
        except ImportError:
            pass

    except ImportError:
        pass
