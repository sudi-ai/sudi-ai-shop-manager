"""Volcengine Ark Seedream image generation provider."""

import json
import base64
import mimetypes
import time
import urllib.error
import urllib.request

from .base import AIProvider, ProviderNotConfigured
from .aliyun import data_image, garment_assets
from ..config import DATA, seedream_config


def scene_assets(product):
    accepted = {"场景图", "场景参考图", "背景图", "风格参考"}
    return [asset for asset in product.get("assets", []) if asset.get("kind") in accepted]


class SeedreamProvider(AIProvider):
    name = "seedream"

    def __init__(self, config_loader=seedream_config):
        self.config_loader = config_loader

    def _config(self):
        config = self.config_loader()
        if not config["api_key"]:
            raise ProviderNotConfigured("尚未配置 ARK_API_KEY")
        if not config["model"]:
            raise ProviderNotConfigured("尚未配置 SEEDREAM_MODEL")
        return config

    def test_connection(self):
        config = self.config_loader()
        status = {
            "provider": self.name,
            "model": config["model"],
            "configured": bool(config["api_key"]),
            "connected": False,
            "ok": False,
        }
        if not config["api_key"]:
            return {**status, "error": "尚未配置 ARK_API_KEY"}
        request = urllib.request.Request(
            config["base_url"] + "/models",
            headers={"Authorization": f"Bearer {config['api_key']}", "Accept": "application/json"},
            method="GET",
        )
        try:
            started = time.perf_counter()
            with urllib.request.urlopen(request, timeout=20) as response:
                result = json.loads(response.read().decode("utf-8"))
            model_ids = {item.get("id") for item in result.get("data", []) if isinstance(item, dict)}
            candidates = self._model_candidates(config, "standard")
            failures = []
            for candidate in candidates:
                if model_ids and candidate not in model_ids:
                    failures.append(f"{candidate}: 模型不可见")
                    continue
                # Deliberately omit prompt: validates activation without
                # creating an image or consuming generation quota.
                probe = urllib.request.Request(config["base_url"] + "/images/generations", data=json.dumps({"model": candidate}).encode("utf-8"), headers={"Authorization": f"Bearer {config['api_key']}", "Content-Type": "application/json"}, method="POST")
                try:
                    urllib.request.urlopen(probe, timeout=20).close()
                    return {**status, "model": candidate, "active_model": candidate, "ok": True, "connected": True, "credential_valid": True, "duration": round(time.perf_counter() - started, 3), "model_available": True}
                except urllib.error.HTTPError as probe_error:
                    probe_code, probe_message = self._decode_http_error(probe_error)
                    if probe_error.code == 400 and probe_code not in {"ModelNotOpen", "SetLimitExceeded"}:
                        return {**status, "model": candidate, "active_model": candidate, "ok": True, "connected": True, "credential_valid": True, "duration": round(time.perf_counter() - started, 3), "model_available": True, "fallback_active": candidate != config["model"]}
                    failures.append(f"{candidate}: {probe_code or probe_message}")
            return {**status, "credential_valid": True, "model_available": True, "error": "当前 Seedream 模型均不可用", "failures": failures}
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            try:
                decoded = json.loads(detail)
                detail = decoded.get("error", {}).get("message") or decoded.get("message") or detail
            except json.JSONDecodeError:
                pass
            return {**status, "error": f"HTTP {exc.code}: {detail}"}
        except urllib.error.URLError as exc:
            return {**status, "error": f"无法连接火山方舟：{exc.reason}"}
        except Exception as exc:
            return {**status, "error": str(exc)}

    def analyze_product(self, product):
        paths=[DATA / asset["file"] for asset in garment_assets(product)[:6]]
        analysis,_,_=self.analyze_references(paths,"商品档案分析")
        product["name"]=str(analysis.get("product_name") or product.get("name") or "待确认商品")
        product["color"]=str(analysis.get("color") or "")
        product["fabric"]=str(analysis.get("fabric") or "")
        product["analysis"]={**analysis,"name":product["name"],"locks":analysis.get("locks",["颜色","面料","版型","长度","细节","口袋","图案"])}
        return product["analysis"]

    def analyze_references(self, paths, analysis_type="主图视觉分析", template=None, model_override=None):
        config=self._config();is_detail_plan=str(analysis_type).startswith("AI详情页策划")
        model=model_override or (config.get("detail_analysis_model") if is_detail_plan else config.get("analysis_model"))
        if not model:raise ProviderNotConfigured("尚未配置 ARK_ANALYSIS_MODEL，未发起调用，也未扣积分")
        content=[]
        for path in paths[:10]:
            mime=mimetypes.guess_type(str(path))[0] or "image/jpeg"
            encoded=base64.b64encode(path.read_bytes()).decode("ascii")
            content.append({"type":"image_url","image_url":{"url":f"data:{mime};base64,{encoded}","detail":"low"}})
        if is_detail_plan:
            template_text=json.dumps(template or {},ensure_ascii=False)
            prompt=("你是淘宝女装详情页策划。输入是一张联系表，每格标有参考图序号。只能依据图片可见事实提炼卖点，不得虚构材质、功能、尺寸或承诺。"
                    f"必须遵循这个已保存的竞品视觉模板：{template_text}。"
                    "严格输出JSON且不要Markdown，结构为：summary(商品与视觉总结),product_name,color,fabric,fit,selling_points(3至8条数组),"
                    "modules(数组，每项必须包含order,type,title,copy,image_indices数组,needs_generation布尔值,generation_prompt),compliance_notes数组。"
                    "modules必须严格按电商详情页顺序输出：首屏双模特视觉、商品信息、洗护说明、尺码推荐、设计解析、细节解说、面料解析、模特展示、搭配推荐。"
                    "每张参考图必须由你自动判断用途并分配到最合适的一个模块，image_indices只能引用联系表中真实存在的序号，且同一序号不要重复分配。"
                    "面料、工艺、成分、尺寸和洗护内容只能提取图片或已知商品资料中明确可见的信息；看不清或没有数据时写‘需商家补充准确数据’，绝对不能编造。"
                    "商品信息、洗护说明、尺码推荐属于文字数据模块，needs_generation必须为false；缺少真实数据时只标记待补资料，禁止用生图模型伪造。"
                    "只有首屏双模特视觉、细节解说、面料解析、模特展示、搭配推荐可在确实缺少对应照片时设置needs_generation=true。面料解析优先要求面料纹理微距，细节解说优先要求腰头、口袋、缝线、纽扣或剪裁局部近景。"
                    "每个模块给出简短标题、可核实卖点文案和所用图片编号，适合直接制作淘宝详情页。")
        else:
            prompt=("你是电商服装摄影策划。综合分析所有参考图，只提取可复用的拍摄规律，禁止复制品牌、Logo、人物身份或商品设计。"
                    f"分析类型：{analysis_type}。严格输出JSON，不要Markdown，字段：summary,scene,composition,lighting,color_tone,texture,action,expression,"
                    "selling_points(数组),recommended_scene,recommended_texture,creative_prompt。recommended_scene从白底摄影棚、城市街拍、咖啡厅、商场、高级室内、自然户外、小红书风格、居家随拍中选择；"
                    "recommended_texture从手机自然实拍、电商白底棚拍、淘宝搜索主图、小红书生活感、城市街拍、韩系自然窗光、轻奢品牌大片、高级室内商业摄影、咖啡厅生活方式、面料细节近拍、镜面自拍、买家秀真实感中选择。")
        content.append({"type":"text","text":prompt})
        payload={
            "model":model,
            "messages":[{"role":"user","content":content}],
            "temperature":0.1,
            "max_tokens":2000 if is_detail_plan else 900,
            "response_format":{"type":"json_object"},
        }
        request=urllib.request.Request(config["base_url"]+"/chat/completions",data=json.dumps(payload,ensure_ascii=False).encode("utf-8"),headers={"Authorization":f"Bearer {config['api_key']}","Content-Type":"application/json"},method="POST")
        started=time.perf_counter()
        try:
            with urllib.request.urlopen(request,timeout=120) as response:result=json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            _,message=self._decode_http_error(exc);raise ValueError(f"火山视觉分析调用失败（HTTP {exc.code}）：{message}") from exc
        text=result["choices"][0]["message"]["content"]
        if isinstance(text,list):text="".join(item.get("text","") for item in text if isinstance(item,dict))
        text=str(text).strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        try:parsed=json.loads(text)
        except json.JSONDecodeError as exc:
            start,end=text.find("{"),text.rfind("}")
            if start<0 or end<=start:
                raise ValueError("火山视觉模型返回内容不完整，本次已停止且积分会自动退回，请重新提交一次") from exc
            try:
                parsed=json.loads(text[start:end+1])
            except json.JSONDecodeError as nested:
                raise ValueError("火山视觉模型返回的详情页方案格式不完整，本次积分会自动退回，请重新提交一次") from nested
        if not isinstance(parsed,dict):
            raise ValueError("火山视觉模型未返回有效的详情页方案，本次积分会自动退回")
        return parsed,model,time.perf_counter()-started

    def test_analysis_access(self, analysis_type=""):
        """Validate model activation with an intentionally incomplete, non-billable request."""
        config=self.config_loader()
        preferred=config.get("detail_analysis_model") if str(analysis_type).startswith("AI详情页策划") else config.get("analysis_model")
        candidates=list(dict.fromkeys(model for model in (preferred,config.get("analysis_model")) if model))
        if not config.get("api_key") or not candidates:return {"available":False,"reason":"尚未配置火山视觉分析模型"}
        failures=[]
        for model in candidates:
            request=urllib.request.Request(config["base_url"]+"/chat/completions",data=json.dumps({"model":model}).encode("utf-8"),headers={"Authorization":f"Bearer {config['api_key']}","Content-Type":"application/json"},method="POST")
            try:
                urllib.request.urlopen(request,timeout=20).close()
                return {"available":True,"model":model,"fallback_active":model!=preferred}
            except urllib.error.HTTPError as exc:
                code,message=self._decode_http_error(exc)
                if exc.code==400:return {"available":True,"model":model,"fallback_active":model!=preferred}
                if exc.code in {403,404}:
                    failures.append(f"{model}: {code or '无权限'}")
                    continue
                return {"available":False,"model":model,"reason":f"视觉模型连接检测失败：HTTP {exc.code} {message}"}
            except Exception as exc:
                return {"available":False,"model":model,"reason":f"视觉模型连接检测失败：{exc}"}
        return {"available":False,"model":preferred or "","reason":"火山账号尚未开通可用视觉模型（"+"；".join(failures)+"），未调用、未扣积分"}

    def _model_candidates(self, config, mode):
        selected = config.get("models", {}).get(mode) or config["model"]
        candidates = [selected, *config.get("fallbacks", []), config["model"]]
        return list(dict.fromkeys(model for model in candidates if model))

    @staticmethod
    def _decode_http_error(exc):
        detail = exc.read().decode("utf-8", errors="replace")
        try:
            error = json.loads(detail).get("error", {})
            return error.get("code", ""), error.get("message", detail)
        except json.JSONDecodeError:
            return "", detail

    def generate_image(self, product, prompt, count=1, model_profile=None, ratio="3:4", quality="hd", mode="standard"):
        config = self._config()
        if mode == "commercial" and float(config.get("prices", {}).get("commercial", 0) or 0) <= 0:
            mode = "standard"
        images = []
        if model_profile:
            images.append(data_image(DATA / model_profile["file"]))
        images += [data_image(DATA / asset["file"]) for asset in garment_assets(product)[:4]]
        images += [data_image(DATA / asset["file"]) for asset in scene_assets(product)[-1:]]
        sizes = {"1:1": "2048x2048", "16:9": "2560x1440", "3:4": "1728x2304"}
        urls = []
        candidates = self._model_candidates(config, mode)
        active_model = candidates[0]
        retryable_codes = {"SetLimitExceeded", "ModelNotOpen", "QuotaExceeded", "RateLimitExceeded", "ModelUnavailable"}
        for _ in range(max(1, min(int(count), 20))):
            ordered = [active_model, *(model for model in candidates if model != active_model)]
            failures = []
            result = None
            for candidate in ordered:
                payload = {"model": candidate, "prompt": prompt, "image": images, "size": sizes.get(ratio, "1728x2304"), "response_format": "url", "watermark": False}
                request = urllib.request.Request(config["base_url"] + "/images/generations", data=json.dumps(payload, ensure_ascii=False).encode("utf-8"), headers={"Authorization": f"Bearer {config['api_key']}", "Content-Type": "application/json"}, method="POST")
                try:
                    with urllib.request.urlopen(request, timeout=300) as response:
                        result = json.loads(response.read().decode("utf-8"))
                    active_model = candidate
                    break
                except urllib.error.HTTPError as exc:
                    code, message = self._decode_http_error(exc)
                    failures.append(f"{candidate}: {code or 'HTTP '+str(exc.code)}")
                    if exc.code in {401, 403}:
                        raise ValueError("Seedream API Key 无效或没有模型调用权限。") from exc
                    if code not in retryable_codes:
                        raise ValueError(f"Seedream 调用失败（HTTP {exc.code}）：{message}") from exc
            if result is None:
                raise ValueError("Seedream 可用模型均不可调用，已自动尝试：" + "；".join(failures))
            for item in result.get("data", []):
                if item.get("url"):
                    urls.append(item["url"])
                elif item.get("b64_json"):
                    urls.append("data:image/png;base64," + item["b64_json"])
        if not urls:
            raise ValueError("Seedream 未返回图片")
        return urls, active_model

    def estimate_cost(self, count=1, quality="hd", mode="standard"):
        config = self.config_loader()
        images = max(1, int(count))
        if mode == "commercial" and float(config.get("prices", {}).get("commercial", 0) or 0) <= 0:
            mode = "standard"
        price = float(config["prices"].get(mode, 0) or 0)
        point_value = float(config.get("point_value") or 0)
        if price <= 0 or point_value <= 0:
            raise ValueError(f"{mode} 模式尚未配置真实成本，已阻止调用以避免亏损")
        credits = max(1, __import__("math").ceil(price * float(config.get("cost_safety_multiplier", 1.5)) / point_value)) * images
        return {
            "provider": self.name,
            "model": config.get("models", {}).get(mode) or config["model"],
            "images": images,
            "credits": credits,
            "currency_cost": price * images,
            "quality": quality,
            "mode": mode,
        }
