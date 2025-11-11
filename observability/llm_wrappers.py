# observability/llm_wrappers.py
"""
Instrumentation for MetaGPT LLM calls.
Adds additional tracking on top of AgentOps' automatic LLM instrumentation.
Tracks cost, tokens, and context information.
"""
from __future__ import annotations
import functools
import inspect
from typing import TYPE_CHECKING

from .agentops_utils import operation
from .trackers import CURRENT_AGENT, CURRENT_ACTION, build_operation_name

if TYPE_CHECKING:
    from metagpt.provider.base_llm import BaseLLM


def patch_llm_class():
    """
    Patch BaseLLM class to add additional observability.
    Note: AgentOps already instruments OpenAI calls automatically,
    but we add context and cost tracking here.
    """
    try:
        from metagpt.provider.base_llm import BaseLLM
    except ImportError:
        return

    # Prevent double-patching
    if getattr(BaseLLM, "__observability_patched__", False):
        return

    # Get original methods
    orig_aask = BaseLLM.aask
    orig_acompletion_text = BaseLLM.acompletion_text
    orig_update_costs = BaseLLM._update_costs

    # Patch aask() - high-level LLM interaction
    if not getattr(orig_aask, "__wrapped__", None):
        if inspect.iscoroutinefunction(orig_aask):
            @functools.wraps(orig_aask)
            async def wrapped_aask(self, msg, system_msgs=None, *args, **kwargs):
                model = getattr(self, "model", "unknown")
                agent_name = CURRENT_AGENT.get() or "unknown"
                action_name = CURRENT_ACTION.get() or "unknown"

                operation_name = build_operation_name("llm", "aask")

                # Calculate message lengths
                msg_length = len(str(msg)) if msg else 0
                system_msgs_count = len(system_msgs) if system_msgs else 0

                @operation(
                    name=operation_name,
                    tags=["llm", "aask", model],
                    attributes={
                        "model": model,
                        "agent": agent_name,
                        "action": action_name,
                        "message_length": msg_length,
                        "system_messages_count": system_msgs_count,
                    }
                )
                async def _execute():
                    return await orig_aask(self, msg, system_msgs, *args, **kwargs)

                return await _execute()

            BaseLLM.aask = wrapped_aask

    # Patch acompletion_text() - actual completion call
    if not getattr(orig_acompletion_text, "__wrapped__", None):
        if inspect.iscoroutinefunction(orig_acompletion_text):
            @functools.wraps(orig_acompletion_text)
            async def wrapped_acompletion_text(self, messages, stream=False, timeout=3, *args, **kwargs):
                model = getattr(self, "model", "unknown")
                agent_name = CURRENT_AGENT.get() or "unknown"
                action_name = CURRENT_ACTION.get() or "unknown"

                operation_name = build_operation_name("llm", "completion")

                messages_count = len(messages) if messages else 0

                @operation(
                    name=operation_name,
                    tags=["llm", "completion", model],
                    attributes={
                        "model": model,
                        "agent": agent_name,
                        "action": action_name,
                        "messages_count": messages_count,
                        "stream": stream,
                        "timeout": timeout,
                    }
                )
                async def _execute():
                    result = await orig_acompletion_text(self, messages, stream, timeout, *args, **kwargs)
                    return result

                return await _execute()

            BaseLLM.acompletion_text = wrapped_acompletion_text

    # Patch _update_costs() - cost tracking
    if not getattr(orig_update_costs, "__wrapped__", None):
        @functools.wraps(orig_update_costs)
        def wrapped_update_costs(self, usage, model=None, local_calc_usage=True):
            # Call original to update internal cost manager
            result = orig_update_costs(self, usage, model, local_calc_usage)

            # Extract token counts for logging
            try:
                prompt_tokens = getattr(usage, "prompt_tokens", 0)
                completion_tokens = getattr(usage, "completion_tokens", 0)
                total_tokens = getattr(usage, "total_tokens", 0)

                # Get current costs if available
                costs = None
                if hasattr(self, "cost_manager") and self.cost_manager:
                    try:
                        costs = self.cost_manager.total_cost
                    except Exception:
                        pass

                agent_name = CURRENT_AGENT.get() or "unknown"
                action_name = CURRENT_ACTION.get() or "unknown"
                model_name = model or getattr(self, "model", "unknown")

                # Log the cost update
                operation_name = build_operation_name("llm", "cost_update")

                @operation(
                    name=operation_name,
                    tags=["llm", "cost", model_name],
                    attributes={
                        "model": model_name,
                        "agent": agent_name,
                        "action": action_name,
                        "prompt_tokens": prompt_tokens,
                        "completion_tokens": completion_tokens,
                        "total_tokens": total_tokens,
                        "total_cost": costs,
                    }
                )
                def _log_cost():
                    return None

                _log_cost()

            except Exception:
                # Don't fail if cost tracking has issues
                pass

            return result

        BaseLLM._update_costs = wrapped_update_costs

    # Mark as patched
    BaseLLM.__observability_patched__ = True


def patch_openai_provider():
    """
    Patch OpenAI-specific provider for additional tracking.
    AgentOps already instruments OpenAI calls, so this is supplementary.
    """
    try:
        from metagpt.provider.openai_api import OpenAILLM

        # Ensure base LLM is patched
        patch_llm_class()

        # OpenAI-specific patches can go here if needed
        if not getattr(OpenAILLM, "__specific_observability_patched__", False):
            # OpenAILLM inherits patched methods from BaseLLM
            OpenAILLM.__specific_observability_patched__ = True

    except ImportError:
        pass


def get_llm_costs_summary():
    """
    Get a summary of LLM costs from all LLM instances.
    This can be called at the end of execution to report total costs.
    """
    try:
        from metagpt.provider.base_llm import BaseLLM

        # If there's a global cost manager or registry, access it here
        # For now, return a placeholder
        return {
            "note": "Cost tracking is handled by AgentOps and MetaGPT's CostManager",
            "access": "Use agentops dashboard or MetaGPT's cost_manager.get_costs()",
        }

    except ImportError:
        return {}
