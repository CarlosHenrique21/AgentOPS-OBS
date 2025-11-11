# observability/__init__.py
"""
MetaGPT Observability Module with AgentOps Integration

This module provides comprehensive observability for MetaGPT framework,
tracking agents, actions, LLM calls, tools, and I/O operations.

Quick Start:
    from observability import init_observability, end_session

    # Initialize observability
    init_observability(tags=["my-experiment"])

    # Run your MetaGPT code
    from metagpt.software_company import generate_repo
    result = generate_repo("Create a 2048 game")

    # End session
    end_session("Success")

Advanced Usage:
    from observability import observe_session

    @observe_session(name="My Task", tags=["production"])
    def my_task():
        # Your MetaGPT code here
        pass
"""

# Main initialization functions
from .init_observability import (
    init_observability,
    quick_init,
    end_session,
    is_initialized,
    reset_initialization,
    observe_session,
)

# Context trackers (for advanced usage)
from .trackers import (
    AgentContext,
    ActionContext,
    ToolContext,
    get_current_context,
    CURRENT_AGENT,
    CURRENT_ACTION,
    CURRENT_TOOL,
)

# Utilities
from .agentops_utils import operation, build_tool_name

__all__ = [
    # Main API
    "init_observability",
    "quick_init",
    "end_session",
    "is_initialized",
    "reset_initialization",
    "observe_session",
    # Context managers
    "AgentContext",
    "ActionContext",
    "ToolContext",
    "get_current_context",
    # Context variables
    "CURRENT_AGENT",
    "CURRENT_ACTION",
    "CURRENT_TOOL",
    # Utilities
    "operation",
    "build_tool_name",
]

__version__ = "1.0.0"
