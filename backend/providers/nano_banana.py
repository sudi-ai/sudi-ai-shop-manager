"""Google Gemini native image generation (Nano Banana) provider."""
import json,urllib.error,urllib.request
from .base import AIProvider,ProviderNotConfigured
from .aliyun import AliyunProvider,data_image,garment_assets
from ..config import DATA,nano_banana_config

class NanoBananaProvider(AIProvider):
    name="nano_banana"
    def __init__(self,config_loader=nano_banana_config):self.config_loader=config_loader
    def _config(self):
        c=self.config_loader()
        if not c["api_key"]:raise ProviderNotConfigured("尚未配置 NANO_BANANA_API_KEY")
        return c
    def test_connection(self):
        c=self.config_loader();return {"ok":bool(c["api_key"]),"configured":bool(c["api_key"]),"provider":self.name,"models":c["models"]}
    def analyze_product(self,product):return AliyunProvider().analyze_product(product)
    def generate_image(self,product,prompt,count=1,model_profile=None,ratio="3:4",quality="hd",mode="standard"):
        c=self._config();model=c["models"].get(mode,c["models"]["standard"]);parts=[{"text":prompt}]
        assets=[]
        if model_profile:assets.append({"file":model_profile["file"]})
        assets+=garment_assets(product)[:4]
        for asset in assets:
            uri=data_image(DATA/asset["file"]);header,data=uri.split(",",1);parts.append({"inline_data":{"mime_type":header.split(":",1)[1].split(";",1)[0],"data":data}})
        urls=[]
        for _ in range(max(1,min(int(count),8))):
            payload={"contents":[{"parts":parts}],"generationConfig":{"responseModalities":["TEXT","IMAGE"]}}
            req=urllib.request.Request(f"{c['base_url']}/models/{model}:generateContent",data=json.dumps(payload).encode(),headers={"x-goog-api-key":c["api_key"],"Content-Type":"application/json"},method="POST")
            try:
                with urllib.request.urlopen(req,timeout=300) as response:result=json.loads(response.read())
            except urllib.error.HTTPError as exc:raise ValueError(f"Nano Banana 调用失败（HTTP {exc.code}）：{exc.read().decode(errors='replace')}") from exc
            for candidate in result.get("candidates",[]):
                for part in candidate.get("content",{}).get("parts",[]):
                    inline=part.get("inlineData") or part.get("inline_data")
                    if inline and inline.get("data"):urls.append(f"data:{inline.get('mimeType') or inline.get('mime_type') or 'image/png'};base64,{inline['data']}")
        if not urls:raise ValueError("Nano Banana 未返回图片")
        return urls,model
    def estimate_cost(self,count=1,quality="hd",mode="standard"):
        c=self.config_loader();n=max(1,int(count));return {"provider":self.name,"model":c["models"].get(mode,c["models"]["standard"]),"images":n,"credits":n,"currency_cost":c["prices"].get(mode,c["prices"]["standard"])*n,"quality":quality,"mode":mode}
