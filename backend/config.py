"""Application paths, server settings, and provider configuration."""

import json
import os
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ROOT / "public"
DATA = ROOT / "data"
UPLOADS = DATA / "uploads"
OUTPUTS = DATA / "outputs"
STATE_FILE = DATA / "state.json"
LOCAL_CONFIG_FILE = ROOT / ".aliyun-config.json"
ENV_FILE = ROOT / ".env"
LOGS = ROOT / "logs"


def _load_dotenv(path=ENV_FILE):
    """Load a small .env file without adding a runtime dependency."""
    if not path.is_file():
        return
    for raw_line in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            os.environ.setdefault(key, value)


_load_dotenv()

HOST = os.getenv("SUDI_HOST", "127.0.0.1")
PORT = int(os.getenv("SUDI_PORT", "8891"))
ENVIRONMENT = os.getenv("SUDI_ENV", "development").strip().lower()
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///data/sudi.db").strip()
LOG_LEVEL = os.getenv("SUDI_LOG_LEVEL", "INFO").strip().upper()
REQUIRE_AUTH = os.getenv("SUDI_REQUIRE_AUTH", "true" if ENVIRONMENT == "production" else "false").strip().lower() in {"1", "true", "yes", "on"}
SESSION_HOURS = max(1, int(os.getenv("SUDI_SESSION_HOURS", "12")))
LOGIN_MAX_ATTEMPTS = max(1, int(os.getenv("SUDI_LOGIN_MAX_ATTEMPTS", "5")))
LOGIN_WINDOW_MINUTES = max(1, int(os.getenv("SUDI_LOGIN_WINDOW_MINUTES", "15")))
REGISTER_POINTS = max(0, int(os.getenv("SUDI_REGISTER_POINTS", "20")))
ADMIN_PASSWORD = os.getenv("SUDI_ADMIN_PASSWORD", "")
GENERATION_WORKERS = max(1, min(int(os.getenv("SUDI_GENERATION_WORKERS", "2")), 8))
PROTECTION_VERSION = "garment-lock-v2.1"
REQUIRED_GARMENT_LOCKS = ["颜色", "面料纹理", "版型结构", "长短尺寸", "纽扣样式", "口袋结构", "图案设计"]


def aliyun_config():
    """Return Aliyun settings, preferring environment variables."""
    local = {}
    if LOCAL_CONFIG_FILE.is_file():
        try:
            local = json.loads(LOCAL_CONFIG_FILE.read_text(encoding="utf-8-sig"))
        except (OSError, json.JSONDecodeError):
            local = {}

    workspace_id = os.getenv("DASHSCOPE_WORKSPACE_ID", local.get("workspace_id", "")).strip()
    base_url = os.getenv("DASHSCOPE_BASE_URL", local.get("base_url", "")).strip().rstrip("/")
    if not base_url:
        if ".maas.aliyuncs.com" in workspace_id:
            host = workspace_id.removeprefix("https://").removeprefix("http://").split("/", 1)[0]
            base_url = f"https://{host}/api/v1"
        else:
            base_url = (
                f"https://{workspace_id}.cn-beijing.maas.aliyuncs.com/api/v1"
                if workspace_id
                else "https://dashscope.aliyuncs.com/api/v1"
            )
    return {
        "api_key": os.getenv("DASHSCOPE_API_KEY", local.get("api_key", "")).strip(),
        "base_url": base_url,
        "model": os.getenv("DASHSCOPE_IMAGE_MODEL", local.get("model", "qwen-image-3.0-pro")).strip(),
    }


def provider_status():
    aliyun = aliyun_config()
    tencent_secret_id = os.getenv("TENCENTCLOUD_SECRET_ID", "").strip()
    tencent_secret_key = os.getenv("TENCENTCLOUD_SECRET_KEY", "").strip()
    tencent_cos_bucket = os.getenv("TENCENT_COS_BUCKET", "").strip()
    return {
        "active_generation": "aliyun" if aliyun["api_key"] else "unconfigured",
        "aliyun": {
            "configured": bool(aliyun["api_key"]),
            "model": aliyun["model"],
            "role": "当前备用生图；后续负责背景生成与图像编辑",
        },
        "tencent": {
            "configured": bool(tencent_secret_id and tencent_secret_key and tencent_cos_bucket),
            "model": os.getenv("TENCENT_TRYON_MODEL", "WAND-tryon-1.0-flash"),
            "role": "审核通过后作为服装换装主通道",
        },
        "quality_gate": {"enabled": False, "status": "待开发真实服装保真检测"},
    }


def public_settings():
    """Settings safe to expose to the browser; secrets are intentionally absent."""
    return {"environment": ENVIRONMENT, "host": HOST, "port": PORT}


def seedream_config():
    api_key = os.getenv("ARK_API_KEY", "").strip() or os.getenv("VOLCANO_ACCESS_KEY", "").strip()
    model = os.getenv("ARK_IMAGE_MODEL", "").strip() or os.getenv("SEEDREAM_MODEL", "").strip() or "doubao-seedream-5-0-pro-260628"
    models = {
        "fast": os.getenv("ARK_IMAGE_MODEL_FAST", "doubao-seedream-5-0-lite-260128").strip(),
        "standard": os.getenv("ARK_IMAGE_MODEL_STANDARD", "doubao-seedream-5-0-lite-260128").strip(),
        "commercial": os.getenv("ARK_IMAGE_MODEL_COMMERCIAL", model).strip(),
    }
    fallbacks = [item.strip() for item in os.getenv(
        "ARK_IMAGE_MODEL_FALLBACKS",
        "doubao-seedream-5-0-lite-260128,doubao-seedream-4-0-250828,doubao-seedream-5-0-pro-260628",
    ).split(",") if item.strip()]
    return {
        "api_key": api_key,
        "secret_key": os.getenv("VOLCANO_SECRET_KEY", "").strip(),
        "base_url": os.getenv("ARK_BASE_URL", "https://ark.cn-beijing.volces.com/api/v3").strip().rstrip("/"),
        "model": model,
        "models": models,
        "fallbacks": fallbacks,
        "analysis_model": os.getenv("ARK_ANALYSIS_MODEL", "").strip(),
        "detail_analysis_model": os.getenv("ARK_DETAIL_ANALYSIS_MODEL", "doubao-seed-2-0-lite-260428").strip(),
        "analysis_max_cost": float(os.getenv("ARK_ANALYSIS_MAX_COST_CNY", "0")),
        "point_value": float(os.getenv("SUDI_POINT_VALUE_CNY", "0")),
        "cost_safety_multiplier": max(1.0, float(os.getenv("SUDI_COST_SAFETY_MULTIPLIER", "1.5"))),
        "prices": {
            "fast": float(os.getenv("ARK_PRICE_FAST", "0")),
            "standard": float(os.getenv("ARK_PRICE_STANDARD", "0")),
            "commercial": float(os.getenv("ARK_PRICE_COMMERCIAL", "0")),
        },
    }


def nano_banana_config():
    return {"api_key":os.getenv("NANO_BANANA_API_KEY","").strip(),"base_url":os.getenv("NANO_BANANA_BASE_URL","https://generativelanguage.googleapis.com/v1beta").strip().rstrip("/"),"models":{"fast":os.getenv("NANO_BANANA_FAST_MODEL","gemini-3.1-flash-lite-image"),"standard":os.getenv("NANO_BANANA_STANDARD_MODEL","gemini-3.1-flash-image"),"commercial":os.getenv("NANO_BANANA_PRO_MODEL","gemini-3-pro-image")},"prices":{"fast":float(os.getenv("NANO_BANANA_PRICE_FAST","0.04")),"standard":float(os.getenv("NANO_BANANA_PRICE_STANDARD","0.067")),"commercial":float(os.getenv("NANO_BANANA_PRICE_PRO","0.134"))}}
