# observability/agentops_utils.py
from __future__ import annotations
from functools import wraps
from typing import Any, Callable

try:
    from agentops.sdk.decorators import operation as _ao_operation  # type: ignore
    HAS_AO_OPERATION = True
except Exception:
    _ao_operation = None
    HAS_AO_OPERATION = False

def operation(name: str, tags: list[str] | None = None, attributes: dict[str, Any] | None = None):
    tags = tags or []
    attributes = attributes or {}
    if HAS_AO_OPERATION and _ao_operation:
        try:
            return _ao_operation(name=name, tags=tags, attributes=attributes)  # type: ignore
        except TypeError:
            return _ao_operation(name=name, tags=tags)  # type: ignore
    def _noop(func: Callable[..., Any]):
        @wraps(func)
        def _w(*args, **kwargs):
            return func(*args, **kwargs)
        return _w
    return _noop



def build_tool_name(module_name: str, func_name: str) -> str:
    base = module_name.replace("metagpt.tools.", "").replace("metagpt.", "")
    return f"tool:{base}.{func_name}"
