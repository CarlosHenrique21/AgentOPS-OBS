# observability/manual_wrappers.py
from typing import Optional
from .agentops_utils import operation
from metagpt.tools import metagpt_text_to_image as _tti
from metagpt.tools import moderation as _mod
from metagpt.tools import metagpt_oas3_api_svc as _oas
from metagpt.tools import azure_tts as _az
from metagpt.tools import iflytek_tts as _ifly

@operation(name="tool:text_to_image", tags=["tool","vision"], attributes={"tool_module":"metagpt.tools.metagpt_text_to_image","tool_name":"text_to_image"})
def text_to_image(prompt: str, size: str = "1024x1024", **kwargs):
    return _tti.text_to_image(prompt=prompt, size=size, **kwargs)

@operation(name="tool:moderation", tags=["tool","safety"], attributes={"tool_module":"metagpt.tools.moderation","tool_name":"moderate_text"})
def moderate_text(text: str, **kwargs):
    return _mod.moderate_text(text, **kwargs)

@operation(name="tool:openapi_call", tags=["tool","http"], attributes={"tool_module":"metagpt.tools.metagpt_oas3_api_svc","tool_name":"call_api"})
def call_api(spec_path: str, operation_id: str, params: Optional[dict] = None, body: Optional[dict] = None):
    return _oas.call_api(spec_path, operation_id, params=params, body=body)

@operation(name="tool:azure_tts", tags=["tool","tts"], attributes={"tool_module":"metagpt.tools.azure_tts","tool_name":"azure_tts"})
def azure_tts(text: str, voice: str = "en-US-JennyNeural", **kwargs):
    return _az.azure_tts(text=text, voice=voice, **kwargs)

@operation(name="tool:iflytek_tts", tags=["tool","tts"], attributes={"tool_module":"metagpt.tools.iflytek_tts","tool_name":"iflytek_tts"})
def iflytek_tts(text: str, **kwargs):
    return _ifly.iflytek_tts(text=text, **kwargs)
