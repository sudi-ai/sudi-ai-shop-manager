"""Product/model business operations independent of HTTP routing."""

import uuid
from pathlib import Path

from ..logging_config import logger


class ProductService:
    def __init__(self, repository, storage, provider_registry, clock):
        self.repository = repository
        self.storage = storage
        self.providers = provider_registry
        self.clock = clock

    def create(self, data, user_id):
        name = str(data.get("name", "")).strip()
        if not name:
            raise ValueError("请填写商品名称")
        product_type = "set" if str(data.get("product_type", "single")).strip() == "set" else "single"
        product = {"id": uuid.uuid4().hex[:10], "name": name, "sku": str(data.get("sku", "")).strip(), "color": str(data.get("color", "")).strip(), "fabric": str(data.get("fabric", "")).strip(), "product_type": product_type, "created_at": self.clock(), "assets": []}
        logger.info("operation create_product product_id=%s", product["id"])
        return self.repository.add(product, user_id)

    def upload_asset(self, product_id, filename, kind, raw, user_id):
        product = self.repository.get(product_id, user_id)
        if not product:
            raise ValueError("商品不存在")
        assets=product.get("assets",[]);safe_filename=Path(filename).name
        duplicate=next((asset for asset in assets if asset.get("name")==safe_filename and asset.get("kind")==kind),None)
        if duplicate:
            return {**duplicate,"duplicate":True}
        if kind=="详情页成品":
            if sum(1 for asset in assets if asset.get("kind")=="详情页成品")>=10:
                raise ValueError("每个商品最多保存10个详情页成品，请先删除旧版本后再保存")
        elif kind=="详情页素材":
            if sum(1 for asset in assets if asset.get("kind")=="详情页素材")>=20:
                raise ValueError("每个商品最多保存20张详情页素材")
        elif sum(1 for asset in assets if asset.get("kind") not in {"详情页素材","详情页成品"})>=12:
            raise ValueError("每个商品最多保存12张商品与场景参考图片；详情页素材另计20张")
        key, safe_name = self.storage.save_product_asset(product_id, filename, raw)
        asset = {"id": uuid.uuid4().hex[:8], "name": safe_name, "kind": kind, "file": key, "url": "/files/" + key, "created_at": self.clock()}
        product.setdefault("assets", []).append(asset)
        self.repository.update(product, user_id)
        logger.info("operation upload_product_asset product_id=%s asset_id=%s", product_id, asset["id"])
        return asset

    def analyze(self, product_id, user_id, provider_name=None):
        product = self.repository.get(product_id, user_id)
        if not product:
            raise ValueError("商品不存在")
        analysis = self.providers.get(provider_name).analyze_product(product)
        self.repository.update(product, user_id)
        return {"product": product, "analysis": analysis}

    def save_detail_plan(self, product_id, plan, user_id):
        product = self.repository.get(product_id, user_id)
        if not product:
            raise ValueError("商品不存在")
        if not isinstance(plan, dict) or not isinstance(plan.get("modules", []), list):
            raise ValueError("详情页方案格式无效")
        if len(plan.get("modules", [])) > 20:
            raise ValueError("详情页模块不能超过20个")
        product["detail_page_plan"] = plan
        self.repository.update(product, user_id)
        return {"ok": True, "product_id": product_id, "detail_page_plan": plan}

    def upload_model(self, name, filename, raw, user_id, height="", weight="", body_type=""):
        name = name.strip()
        if not name:
            raise ValueError("请填写模特名称")
        model_id = uuid.uuid4().hex[:10]
        key = self.storage.save_model_asset(model_id, filename, raw)
        profile = {"id": model_id, "name": name, "height": height.strip(), "weight": weight.strip(), "body_type": body_type.strip(), "file": key, "url": "/files/" + key, "created_at": self.clock()}
        logger.info("operation upload_model model_id=%s", model_id)
        return self.repository.add_model(profile, user_id)
