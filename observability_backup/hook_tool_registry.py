# observability/hook_tool_registry.py
from __future__ import annotations
import inspect
from typing import Callable, Any
from urllib.parse import urlparse
from .agentops_utils import operation
from .ctx import ToolContext

def _normalize_tool_name(name: str) -> str:
    if name.startswith(("http://", "https://")):
        try:
            u = urlparse(name)
            return f"http:{u.netloc}{u.path}"
        except Exception:
            return name
    return name

def _wrap_tool_fn(fn: Callable[..., Any], tool_name: str) -> Callable[..., Any]:
    if getattr(fn, "__wrapped__", None):
        return fn
    span_name = f"tool:{tool_name}"
    decorated = operation(name=span_name, tags=["tool"])(fn)

    if inspect.iscoroutinefunction(fn):
        async def _with_ctx(*args, **kwargs):
            with ToolContext(tool_name):
                return await decorated(*args, **kwargs)
        _with_ctx.__name__ = fn.__name__
        _with_ctx.__doc__  = fn.__doc__
        return _with_ctx
    else:
        def _with_ctx(*args, **kwargs):
            with ToolContext(tool_name):
                return decorated(*args, **kwargs)
        _with_ctx.__name__ = fn.__name__
        _with_ctx.__doc__  = fn.__doc__
        return _with_ctx

def patch_tool_registry():
    """
    Hook compatível com:
      - register_tool(name, func, ...)
      - @register_tool(name="...", ...)
      - @register_tool  (sem args)
    Envolve a função no ato do registro.
    """
    try:
        import metagpt.tools.tool_registry as reg
    except Exception:
        return

    orig_register = getattr(reg, "register_tool", None)
    if not callable(orig_register) or getattr(orig_register, "__wrapped__", None):
        return

    def register_tool(*args, **kwargs):
        # Caso A: chamada como função -> (name, func, ...)
        if len(args) >= 2 and isinstance(args[0], str) and callable(args[1]):
            name: str = args[0]
            func: Callable = args[1]
            rest = args[2:]
            tname = _normalize_tool_name(name)
            wrapped = _wrap_tool_fn(func, tname)
            return orig_register(tname, wrapped, *rest, **kwargs)

        # Caso B: decorator sem argumentos -> @register_tool
        if len(args) == 1 and callable(args[0]) and not kwargs:
            func: Callable = args[0]
            tname = _normalize_tool_name(getattr(func, "__name__", "tool"))
            wrapped = _wrap_tool_fn(func, tname)
            try:
                return orig_register(tname, wrapped)
            except TypeError:
                return orig_register(wrapped)

        # Caso C: decorator com argumentos -> @register_tool(...):
        def _decorator(func: Callable):
            name_kw = kwargs.get("name")
            tname = _normalize_tool_name(name_kw or getattr(func, "__name__", "tool"))
            wrapped = _wrap_tool_fn(func, tname)
            try:
                return orig_register(name=tname, func=wrapped, **{k: v for k, v in kwargs.items() if k != "name"})
            except TypeError:
                try:
                    return orig_register(tname, wrapped, **kwargs)
                except TypeError:
                    return orig_register(wrapped, **kwargs)
        return _decorator

    reg.register_tool = register_tool

def patch_tool_executor():
    """
    Se o MetaGPT já tiver tools registradas ANTES do nosso patch, pegamos no "ponto de chamada".
    Procura por funções comuns de execução e envolve com span 'tool:<name>'.
    """
    try:
        import metagpt.tools.tool_registry as reg
    except Exception:
        return

    # Preferência: call_tool(name, *args, **kwargs) -> encapsulamos em ToolContext
    for attr in ("call_tool", "execute", "invoke", "run_tool"):
        func = getattr(reg, attr, None)
        if callable(func) and not getattr(func, "__wrapped__", None):
            def make_wrapped(f):
                def wrapped(name: str, *args, **kwargs):
                    tname = _normalize_tool_name(name)
                    span_name = f"tool:{tname}"
                    # usamos operation no "ponto de chamada"
                    @operation(name=span_name, tags=["tool"])
                    def _run():
                        with ToolContext(tname):
                            return f(name, *args, **kwargs)
                    return _run()
                wrapped.__name__ = f.__name__
                wrapped.__doc__  = f.__doc__
                return wrapped
            setattr(reg, attr, make_wrapped(func))
            break  # basta um
