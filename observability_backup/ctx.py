# observability/ctx.py
from contextvars import ContextVar
from typing import Optional

CURRENT_TOOL: ContextVar[Optional[str]] = ContextVar("CURRENT_TOOL", default=None)

class ToolContext:
    def __init__(self, tool_name: str):
        self._token = None
        self._name = tool_name
    def __enter__(self):
        self._token = CURRENT_TOOL.set(self._name)
    def __exit__(self, exc_type, exc, tb):
        if self._token:
            CURRENT_TOOL.reset(self._token)
