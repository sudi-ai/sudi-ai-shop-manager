"""Aliyun Bailian implementation (the only active V2.3 provider)."""

import base64
import json
import mimetypes

from .base import AIProvider, ProviderNotConfigured
from ..config import DATA, aliyun_config
from ..http_client import request_json
from ..logging_config import logger


def data_image(path):
    mime = mimetypes.guess_type(path.name)[0] or "image/jpeg"
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode('ascii')}"


def garment_assets(product):
    accepted = {"商品图片", "主商品图", "商品正面图", "商品背面图", "商品细节图", "衣服主体", "细节图", "平铺图", "挂拍图", "白底图", "套装整体图", "套装上衣", "套装下装", "套装内搭"}
    priority = {"套装整体图": 0, "套装上衣": 1, "套装下装": 2, "套装内搭": 3, "主商品图": 4, "商品正面图": 5, "商品背面图": 6, "平铺图": 7, "挂拍图": 8, "白底图": 9, "商品细节图": 10, "细节图": 11}
    assets = [asset for asset in product.get("assets", []) if not asset.get("kind") or asset.get("kind") in accepted]
    return sorted(assets, key=lambda asset: priority.get(asset.get("kind"), 20))


class AliyunProvider(AIProvider):
    name = "aliyun"

    def __init__(self, config_loader=aliyun_config):
        self.config_loader = config_loader

    def test_connection(self):
        config = self.config_loader()
        return {"ok": bool(config["api_key"]), "configured": bool(config["api_key"]), "provider": self.name, "model": config["model"]}

    def _config(self):
        config = self.config_loader()
        if not config["api_key"]:
            raise ProviderNotConfigured("尚未配置 DASHSCOPE_API_KEY，请先配置阿里云百炼")
        return config

    def analyze_product(self, product):
        config = self._config()
        images = []
        for asset in product.get("assets", [])[:5]:
            path = DATA / asset["file"]
            if not path.is_file():
                raise ValueError(f"商品原图不存在：{asset.get('name', '未知图片')}")
            if path.stat().st_size > 7 * 1024 * 1024:
                raise ValueError(f"识别图片不能超过 7MB：{asset['name']}")
            images.append({"type": "image_url", "image_url": {"url": data_image(path)}})
        if not images:
            raise ValueError("请至少上传一张服装图片")
        prompt = "你是淘宝女装商品分析师。综合所有输入图，只输出JSON对象，不要Markdown。字段必须为name,category,color,fabric,style,fit,craft,details,locks,quality_advice；details和locks为字符串数组。不要猜测看不清的内容，locks只填写图片中能确认且生成时必须保持不变的服装特征。"
        payload = {"model": "qwen3.5-flash", "messages": [{"role": "user", "content": images + [{"type": "text", "text": prompt}]}], "temperature": 0.1}
        url = config["base_url"].replace("/api/v1", "/compatible-mode/v1") + "/chat/completions"
        logger.info("ai analyze provider=aliyun product_id=%s images=%s", product.get("id"), len(images))
        result = request_json(url, payload, config["api_key"])
        content = result.get("choices", [{}])[0].get("message", {}).get("content", "")
        if isinstance(content, list):
            content = "".join(item.get("text", "") for item in content if isinstance(item, dict))
        content = content.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        try:
            analysis = json.loads(content)
        except json.JSONDecodeError as exc:
            raise ValueError("AI商品识别结果格式异常，请重新分析") from exc
        product["name"] = str(analysis.get("name") or product.get("name") or "待确认商品")
        product["color"] = str(analysis.get("color") or "")
        product["fabric"] = str(analysis.get("fabric") or "")
        product["analysis"] = analysis
        return analysis

    def generate_image(self, product, prompt, count=1, model_profile=None, ratio="3:4", quality="hd", mode="standard"):
        config = self._config()
        product_images = garment_assets(product)
        if not product_images:
            raise ValueError("没有识别到商品服装图片，请至少上传一张平铺图、挂拍图或白底图")
        for asset in product_images[:3]:
            source = DATA / asset["file"]
            if not source.is_file():
                raise ValueError(f"商品原图不存在：{asset.get('name', '未知图片')}")
            if source.stat().st_size > 10 * 1024 * 1024:
                raise ValueError("阿里云图生图要求单张输入图片不超过10MB")
        image_content = []
        if model_profile:
            model_path = DATA / model_profile["file"]
            if not model_path.is_file():
                raise ValueError("模特参考图不存在")
            image_content.append({"image": data_image(model_path)})
        image_content += [{"image": data_image(DATA / asset["file"])} for asset in product_images[:2 if model_profile else 3]]
        urls = []
        size = {"1:1": "1024*1024", "16:9": "1280*720", "3:4": "1024*1280"}.get(ratio, "1024*1280")
        remaining = max(1, min(int(count), 8))
        logger.info("ai generate provider=aliyun product_id=%s count=%s ratio=%s quality=%s", product.get("id"), remaining, ratio, quality)
        while remaining:
            batch = min(remaining, 4)
            payload = {"model": config["model"], "input": {"messages": [{"role": "user", "content": [*image_content, {"text": prompt + f" 输出质量：{quality}。"}]}]}, "parameters": {"prompt_extend": True, "n": batch, "size": size, "watermark": False}}
            result = request_json(config["base_url"] + "/services/aigc/multimodal-generation/generation", payload, config["api_key"])
            for choice in result.get("output", {}).get("choices", []):
                for content in choice.get("message", {}).get("content", []):
                    if content.get("image"):
                        urls.append(content["image"])
            remaining -= batch
        if not urls:
            raise ValueError(result.get("message") or "阿里云未返回图片")
        return urls, config["model"]

    def estimate_cost(self, count=1, quality="hd", mode="standard"):
        unit=float(__import__('os').getenv('DASHSCOPE_PRICE_PER_IMAGE','0'))
        return {"provider": self.name, "model": self.config_loader()["model"], "images": max(1, int(count)), "credits": max(1, int(count)), "currency_cost": unit*max(1,int(count)), "quality": quality,"mode":mode}


def aliyun_generate(product, prompt, count=1, model_profile=None, ratio="3:4", quality="hd"):
    """Compatibility function for callers migrating from server.py."""
    return AliyunProvider().generate_image(product, prompt, count, model_profile, ratio, quality)
