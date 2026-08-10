"""Small JSON/image HTTP client used by generation providers."""

import json
import urllib.error
import urllib.request


def request_json(url, payload, api_key, timeout=300):
    request = urllib.request.Request(
        url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        try:
            message = json.loads(detail).get("message", detail)
        except json.JSONDecodeError:
            message = detail
        raise ValueError(f"阿里云百炼调用失败（HTTP {exc.code}）：{message}") from exc
    except urllib.error.URLError as exc:
        raise ValueError(f"无法连接阿里云百炼：{exc.reason}") from exc


def download_image(url, target, timeout=120):
    request = urllib.request.Request(url, headers={"User-Agent": "Sudi-AI-Image-Assistant/2.3"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        target.write_bytes(response.read())
