# observability/subprocess_wrap.py
from __future__ import annotations
from .agentops_utils import operation
from .ctx import CURRENT_TOOL

def patch_shell():
    try:
        from metagpt.libs import shell as sh
    except Exception:
        return
    orig = getattr(sh, "shell_execute", None)
    if not orig or getattr(orig, "__wrapped__", None):
        return

    def wrapped(cmd: str, *args, **kwargs):
        tool = CURRENT_TOOL.get()
        span_name = f"tool:{tool}::shell:{cmd}" if tool else f"shell:{cmd}"
        @operation(name=span_name, tags=["shell"])
        def _run():
            return orig(cmd, *args, **kwargs)
        return _run()

    sh.shell_execute = wrapped
