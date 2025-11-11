# observability/http_wrap.py
from __future__ import annotations
import functools
from typing import Any
from .agentops_utils import operation
from .ctx import CURRENT_TOOL

def _name_for_http(method: str, url: str) -> str:
    # Se temos tool corrente, prefixa; se não, nome genérico
    tool = CURRENT_TOOL.get()
    base = f"http:{method.upper()} {url}"
    return f"tool:{tool}::{base}" if tool else f"http:{base}"

def patch_httpx():
    try:
        import httpx
    except Exception:
        return

    # Sync Client.request
    if hasattr(httpx, "Client"):
        orig = httpx.Client.request
        if not getattr(orig, "__wrapped__", None):
            @functools.wraps(orig)
            def wrapped(self, method: str, url: str, *args, **kwargs):
                span_name = _name_for_http(method, url)
                @operation(name=span_name, tags=["http"])
                def _run():
                    return orig(self, method, url, *args, **kwargs)
                return _run()
            httpx.Client.request = wrapped

    # AsyncClient.request
    if hasattr(httpx, "AsyncClient"):
        orig_a = httpx.AsyncClient.request
        if not getattr(orig_a, "__wrapped__", None):
            @functools.wraps(orig_a)
            async def wrapped_a(self, method: str, url: str, *args, **kwargs):
                span_name = _name_for_http(method, url)
                @operation(name=span_name, tags=["http"])
                async def _run():
                    return await orig_a(self, method, url, *args, **kwargs)
                return await _run()
            httpx.AsyncClient.request = wrapped_a
