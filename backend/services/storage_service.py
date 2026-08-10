"""Local file storage used by the JSON-backed V2.3 application."""

import uuid
import base64
from pathlib import Path

from ..config import DATA
from ..http_client import download_image


class StorageService:
    image_extensions = {".jpg", ".jpeg", ".png", ".webp", ".svg"}

    def __init__(self, data_dir=DATA):
        self.data_dir = data_dir

    def save_product_asset(self, product_id, filename, raw):
        if not raw or len(raw) > 20 * 1024 * 1024:
            raise ValueError("单张图片须小于20MB")
        safe_name = Path(filename).name
        extension = Path(safe_name).suffix.lower() or ".jpg"
        if extension not in self.image_extensions:
            raise ValueError("商品图片仅支持JPG、PNG、WebP或SVG")
        key = f"uploads/{product_id}_{uuid.uuid4().hex[:8]}{extension}"
        (self.data_dir / key).write_bytes(raw)
        return key, safe_name

    def save_model_asset(self, model_id, filename, raw):
        if not raw or len(raw) > 10 * 1024 * 1024:
            raise ValueError("模特照片须小于10MB")
        safe_name = Path(filename).name
        extension = Path(safe_name).suffix.lower()
        if extension not in {".jpg", ".jpeg", ".png", ".webp"}:
            raise ValueError("模特照片仅支持JPG、PNG或WebP")
        key = f"uploads/model_{model_id}{extension}"
        (self.data_dir / key).write_bytes(raw)
        return key

    def save_remote_output(self, task_id, index, url):
        key = f"outputs/{task_id}_{index}.png"
        if url.startswith("data:"):
            (self.data_dir / key).write_bytes(base64.b64decode(url.split(",",1)[1]))
        else:
            download_image(url, self.data_dir / key)
        return key

    def resolve(self, relative):
        target = (self.data_dir / relative).resolve()
        if self.data_dir.resolve() not in target.parents or not target.is_file():
            return None
        return target

    def delete(self, relative):
        target = self.resolve(relative)
        if target:
            target.unlink()
            return True
        return False
