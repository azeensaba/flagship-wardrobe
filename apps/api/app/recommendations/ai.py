import base64,json,time
import httpx
from app.core.config import get_settings
from .ai_schemas import ReinventionOutput
PROMPT_VERSION="reinvent-v1"
class VisionClient:
    def __init__(self)->None:self.settings=get_settings()
    def reinvent(self,image:bytes,content_type:str,target_style:str)->tuple[ReinventionOutput,int]:
        if not self.settings.ai_api_key:raise RuntimeError("AI_API_KEY is not configured")
        data_url=f"data:{content_type};base64,{base64.b64encode(image).decode()}";system="You are a clothing redesign assistant. Preserve garment utility, avoid unsafe techniques, and return only structured JSON matching the supplied schema.";user=f"Analyze this garment and propose three ways to reinvent it toward {target_style}: no sewing, beginner DIY, and major alteration. Favor reuse over replacement."
        payload={"model":self.settings.ai_model,"messages":[{"role":"system","content":system},{"role":"user","content":[{"type":"text","text":user},{"type":"image_url","image_url":{"url":data_url}}]}],"response_format":{"type":"json_schema","json_schema":{"name":"wardrobe_reinvention","strict":True,"schema":ReinventionOutput.model_json_schema()}}}
        started=time.perf_counter()
        with httpx.Client(timeout=60) as client:response=client.post(self.settings.ai_api_url,headers={"Authorization":f"Bearer {self.settings.ai_api_key}"},json=payload);response.raise_for_status()
        latency=int((time.perf_counter()-started)*1000);content=response.json()["choices"][0]["message"]["content"];return ReinventionOutput.model_validate(json.loads(content)),latency
