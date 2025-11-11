# observability/trackers.py
"""
Context trackers for maintaining observability state across the execution.
Tracks current agent, session, and execution context.
"""
from __future__ import annotations
from contextvars import ContextVar
from typing import Optional, Any
from dataclasses import dataclass, field

# Context variables for tracking current execution context
CURRENT_AGENT: ContextVar[Optional[str]] = ContextVar("CURRENT_AGENT", default=None)
CURRENT_ACTION: ContextVar[Optional[str]] = ContextVar("CURRENT_ACTION", default=None)
CURRENT_TOOL: ContextVar[Optional[str]] = ContextVar("CURRENT_TOOL", default=None)


@dataclass
class AgentContext:
    """Context manager for tracking agent execution."""
    agent_name: str
    agent_role: str
    metadata: dict = field(default_factory=dict)
    _token: Any = None

    def __enter__(self):
        self._token = CURRENT_AGENT.set(self.agent_name)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._token:
            CURRENT_AGENT.reset(self._token)


@dataclass
class ActionContext:
    """Context manager for tracking action execution."""
    action_name: str
    metadata: dict = field(default_factory=dict)
    _token: Any = None

    def __enter__(self):
        self._token = CURRENT_ACTION.set(self.action_name)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._token:
            CURRENT_ACTION.reset(self._token)


@dataclass
class ToolContext:
    """Context manager for tracking tool execution."""
    tool_name: str
    metadata: dict = field(default_factory=dict)
    _token: Any = None

    def __enter__(self):
        self._token = CURRENT_TOOL.set(self.tool_name)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._token:
            CURRENT_TOOL.reset(self._token)


def get_current_context() -> dict:
    """Get current execution context as a dictionary."""
    return {
        "agent": CURRENT_AGENT.get(),
        "action": CURRENT_ACTION.get(),
        "tool": CURRENT_TOOL.get(),
    }


def build_operation_name(operation_type: str, *parts: str) -> str:
    """
    Build a hierarchical operation name.

    Examples:
        build_operation_name("agent", "ProductManager", "run")
        -> "agent:ProductManager.run"

        build_operation_name("action", "WriteCode", "run")
        -> "action:WriteCode.run"
    """
    return f"{operation_type}:{'.'.join(parts)}"