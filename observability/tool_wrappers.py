# observability/tool_wrappers.py
"""
Comprehensive tool instrumentation for MetaGPT.
Tracks tool registration, execution, and related I/O operations (HTTP, shell).
"""
from __future__ import annotations
import functools
import inspect
from typing import Callable, Any
from urllib.parse import urlparse

from .agentops_utils import operation
from .trackers import ToolContext, CURRENT_AGENT, CURRENT_ACTION, CURRENT_TOOL, build_operation_name


# ============================================================================
# TOOL REGISTRY INSTRUMENTATION
# ============================================================================

def _normalize_tool_name(name: str) -> str:
    """Normalize tool names, especially for URL-based tools."""
    if name.startswith(("http://", "https://")):
        try:
            u = urlparse(name)
            return f"http_tool:{u.netloc}{u.path}"
        except Exception:
            return name
    return name


def _wrap_tool_function(fn: Callable[..., Any], tool_name: str) -> Callable[..., Any]:
    """
    Wrap a tool function with AgentOps operation tracking.
    Supports both sync and async functions.
    """
    # Prevent double-wrapping
    if getattr(fn, "__wrapped__", None):
        return fn

    normalized_name = _normalize_tool_name(tool_name)
    operation_name = build_operation_name("tool", normalized_name)

    agent_name = CURRENT_AGENT.get() or "unknown"
    action_name = CURRENT_ACTION.get() or "unknown"

    # Create the decorated version
    decorated = operation(
        name=operation_name,
        tags=["tool", "tool_execution"],
        attributes={
            "tool_name": normalized_name,
            "agent": agent_name,
            "action": action_name,
        }
    )(fn)

    # Wrap with context
    if inspect.iscoroutinefunction(fn):
        @functools.wraps(fn)
        async def async_wrapper(*args, **kwargs):
            with ToolContext(tool_name=normalized_name):
                return await decorated(*args, **kwargs)
        return async_wrapper
    else:
        @functools.wraps(fn)
        def sync_wrapper(*args, **kwargs):
            with ToolContext(tool_name=normalized_name):
                return decorated(*args, **kwargs)
        return sync_wrapper


def patch_tool_registry():
    """
    Patch the ToolRegistry to automatically instrument tools when they're registered.
    Handles multiple registration patterns:
    - register_tool(name, func, ...)
    - @register_tool(name="...", ...)
    - @register_tool  (no args)
    """
    try:
        from metagpt.tools.tool_registry import TOOL_REGISTRY
        import metagpt.tools.tool_registry as reg_module
    except ImportError:
        return

    # Prevent double-patching
    if getattr(reg_module, "__observability_patched__", False):
        return

    orig_register = getattr(reg_module, "register_tool", None)
    if not callable(orig_register):
        return

    def register_tool(*args, **kwargs):
        """
        Wrapped register_tool that instruments the function before registration.
        """
        # Case A: Direct call with name and function -> register_tool("name", func, ...)
        if len(args) >= 2 and isinstance(args[0], str) and callable(args[1]):
            name: str = args[0]
            func: Callable = args[1]
            rest = args[2:]

            wrapped_func = _wrap_tool_function(func, name)
            return orig_register(name, wrapped_func, *rest, **kwargs)

        # Case B: Decorator without arguments -> @register_tool
        if len(args) == 1 and callable(args[0]) and not kwargs:
            func: Callable = args[0]
            tool_name = getattr(func, "__name__", "tool")

            wrapped_func = _wrap_tool_function(func, tool_name)
            return orig_register(wrapped_func)

        # Case C: Decorator with arguments -> @register_tool(name="...", ...)
        def decorator(func: Callable):
            name_kw = kwargs.get("name", getattr(func, "__name__", "tool"))
            wrapped_func = _wrap_tool_function(func, name_kw)

            # Try different call patterns
            try:
                return orig_register(name=name_kw, func=wrapped_func, **{k: v for k, v in kwargs.items() if k != "name"})
            except TypeError:
                try:
                    return orig_register(name_kw, wrapped_func, **kwargs)
                except TypeError:
                    return orig_register(wrapped_func, **kwargs)

        return decorator

    # Replace the register_tool function
    reg_module.register_tool = register_tool
    reg_module.__observability_patched__ = True


# ============================================================================
# HTTP INSTRUMENTATION (httpx)
# ============================================================================

def patch_httpx():
    """
    Patch httpx Client and AsyncClient to track HTTP requests.
    Useful for tools that make external API calls.
    """
    try:
        import httpx
    except ImportError:
        return

    # Prevent double-patching
    if getattr(httpx, "__observability_patched__", False):
        return

    # Patch sync Client.request
    if hasattr(httpx, "Client"):
        orig_request = httpx.Client.request
        if not getattr(orig_request, "__wrapped__", None):
            @functools.wraps(orig_request)
            def wrapped_request(self, method: str, url: str, *args, **kwargs):
                current_tool = CURRENT_TOOL.get()
                agent_name = CURRENT_AGENT.get() or "unknown"

                # Build operation name
                if current_tool:
                    operation_name = f"tool:{current_tool}::http:{method.upper()} {url}"
                else:
                    operation_name = f"http:{method.upper()} {url}"

                @operation(
                    name=operation_name,
                    tags=["http", "tool_io"],
                    attributes={
                        "method": method.upper(),
                        "url": str(url),
                        "tool": current_tool,
                        "agent": agent_name,
                    }
                )
                def _execute():
                    return orig_request(self, method, url, *args, **kwargs)

                return _execute()

            httpx.Client.request = wrapped_request

    # Patch async AsyncClient.request
    if hasattr(httpx, "AsyncClient"):
        orig_async_request = httpx.AsyncClient.request
        if not getattr(orig_async_request, "__wrapped__", None):
            @functools.wraps(orig_async_request)
            async def wrapped_async_request(self, method: str, url: str, *args, **kwargs):
                current_tool = CURRENT_TOOL.get()
                agent_name = CURRENT_AGENT.get() or "unknown"

                if current_tool:
                    operation_name = f"tool:{current_tool}::http:{method.upper()} {url}"
                else:
                    operation_name = f"http:{method.upper()} {url}"

                @operation(
                    name=operation_name,
                    tags=["http", "tool_io"],
                    attributes={
                        "method": method.upper(),
                        "url": str(url),
                        "tool": current_tool,
                        "agent": agent_name,
                    }
                )
                async def _execute():
                    return await orig_async_request(self, method, url, *args, **kwargs)

                return await _execute()

            httpx.AsyncClient.request = wrapped_async_request

    httpx.__observability_patched__ = True


# ============================================================================
# SHELL/SUBPROCESS INSTRUMENTATION
# ============================================================================

def patch_shell():
    """
    Patch MetaGPT's shell execution to track subprocess calls.
    Useful for tools that execute system commands.
    """
    try:
        from metagpt.utils import aread
    except ImportError:
        try:
            from metagpt.libs import shell as shell_module
        except ImportError:
            return
    else:
        # If aread exists, try to find shell module
        try:
            from metagpt.libs import shell as shell_module
        except ImportError:
            return

    # Prevent double-patching
    if getattr(shell_module, "__observability_patched__", False):
        return

    # Look for shell execution functions
    for func_name in ["shell_execute", "execute", "run_command", "aexecute"]:
        orig_func = getattr(shell_module, func_name, None)
        if not orig_func or not callable(orig_func):
            continue

        if getattr(orig_func, "__wrapped__", None):
            continue

        # Check if async
        if inspect.iscoroutinefunction(orig_func):
            @functools.wraps(orig_func)
            async def make_async_wrapper(orig=orig_func, name=func_name):
                async def wrapper(cmd: str, *args, **kwargs):
                    current_tool = CURRENT_TOOL.get()
                    agent_name = CURRENT_AGENT.get() or "unknown"

                    if current_tool:
                        operation_name = f"tool:{current_tool}::shell:{cmd}"
                    else:
                        operation_name = f"shell:{cmd}"

                    @operation(
                        name=operation_name,
                        tags=["shell", "tool_io", "subprocess"],
                        attributes={
                            "command": cmd,
                            "tool": current_tool,
                            "agent": agent_name,
                        }
                    )
                    async def _execute():
                        return await orig(cmd, *args, **kwargs)

                    return await _execute()
                return wrapper

            setattr(shell_module, func_name, make_async_wrapper())
        else:
            @functools.wraps(orig_func)
            def make_sync_wrapper(orig=orig_func, name=func_name):
                def wrapper(cmd: str, *args, **kwargs):
                    current_tool = CURRENT_TOOL.get()
                    agent_name = CURRENT_AGENT.get() or "unknown"

                    if current_tool:
                        operation_name = f"tool:{current_tool}::shell:{cmd}"
                    else:
                        operation_name = f"shell:{cmd}"

                    @operation(
                        name=operation_name,
                        tags=["shell", "tool_io", "subprocess"],
                        attributes={
                            "command": cmd,
                            "tool": current_tool,
                            "agent": agent_name,
                        }
                    )
                    def _execute():
                        return orig(cmd, *args, **kwargs)

                    return _execute()
                return wrapper

            setattr(shell_module, func_name, make_sync_wrapper())

    shell_module.__observability_patched__ = True


# ============================================================================
# MAIN TOOL PATCHING FUNCTION
# ============================================================================

def patch_all_tools():
    """
    Apply all tool-related patches.
    Call this function to enable comprehensive tool observability.
    """
    patch_tool_registry()
    patch_httpx()
    patch_shell()
