"""Thin HTTP adapter preserving every existing V2.1/V2.2 route and payload."""

import json
import io
import mimetypes
import urllib.parse
from http.server import BaseHTTPRequestHandler
from http.cookies import SimpleCookie
from pathlib import Path

from .logging_config import logger
from .services.auth_service import AuthenticationError, RateLimitError, iso
from .config import ENVIRONMENT, SESSION_HOURS


def create_handler(app):
    class ApiHandler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def json(self, payload, status=200, headers=None):
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            for name,value in (headers or {}).items(): self.send_header(name,value)
            self.end_headers()
            self.wfile.write(raw)

        def body_json(self):
            size = int(self.headers.get("Content-Length", 0))
            return json.loads(self.rfile.read(size).decode("utf-8"))

        def session_token(self):
            cookie=SimpleCookie();cookie.load(self.headers.get("Cookie",""));item=cookie.get("sudi_session");return item.value if item else ""

        def current_user(self):
            user=app.auth.authenticate(self.session_token())
            if user: return user
            if not app.require_auth:
                return app.auth.users.get(app.legacy_user_id)
            return None

        def require_user(self):
            user=self.current_user()
            if not user: raise AuthenticationError("请先登录")
            return user

        def client_ip(self): return self.client_address[0] if self.client_address else ""
        def audit(self,user,action,resource_type="",resource_id="",success=True,detail=""):
            app.audit.add(user.get("id") if user else None,action,resource_type,resource_id,self.client_ip(),success,detail,iso())

        def do_GET(self):
            path = urllib.parse.urlparse(self.path).path
            try:
                if path == "/api/auth/me":
                    user=self.current_user(); return self.json({"authenticated":bool(user),"user":app.auth.profile(user) if user else None})
                if path == "/api/health":
                    status = app.provider_status()
                    return self.json({"ok": True, "version": "2.3.9", "mode": status["active_generation"], "providers": status})
                if path == "/api/providers":
                    user=self.require_user()
                    if user.get("role") not in {"admin","owner"}:return self.json({"ok":False,"error":"无权限"},403)
                    return self.json(app.provider_status())
                if path == "/api/models/options":
                    user=self.require_user();is_admin=user.get("role") in {"admin","owner"}
                    return self.json({"providers":app.providers.statuses() if is_admin else {},"modes":[{"id":"fast","name":"快速生成"},{"id":"standard","name":"标准生成"},{"id":"commercial","name":"高清商业"}],"queue":{"pending":app.generation_queue.pending_count()}})
                if path == "/api/reference/estimate":
                    user=self.require_user();query=urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
                    return self.json(app.reference_analysis.estimate(user["id"],query.get("count",["1"])[0]))
                if path == "/api/reference/templates/default":
                    user=self.require_user();return self.json(app.reference_analysis.default_template(user["id"]))
                if not path.startswith("/api/") and not path.startswith("/files/"):
                    return self._serve_file(app.PUBLIC, "index.html" if path == "/" else path.lstrip("/"))
                user=self.require_user()
                if path == "/api/state":
                    return self.json(app.database.read(user["id"]))
                if path.startswith("/api/tasks/"):
                    task=app.generation.get_task(path.rsplit("/",1)[1],user["id"])
                    if not task:self.send_error(404);return
                    return self.json(task)
                if path.startswith("/api/download/"):
                    from PIL import Image
                    output_id=path.rsplit("/",1)[1];query=urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query);format_name=query.get("format",["png"])[0].lower()
                    if format_name not in {"png","jpg","jpeg","webp"}:raise ValueError("下载格式仅支持 PNG、JPG 或 WebP")
                    output=app.generation.get_output(output_id,user["id"])
                    if not output:self.send_error(404);return
                    source=app.storage.resolve(output["file_path"])
                    if not source:self.send_error(404);return
                    with Image.open(source) as image:
                        target_format="JPEG" if format_name in {"jpg","jpeg"} else format_name.upper()
                        if target_format=="JPEG" and image.mode not in {"RGB","L"}:
                            background=Image.new("RGB",image.size,"white");alpha=image.getchannel("A") if "A" in image.getbands() else None;background.paste(image.convert("RGB"),mask=alpha);image=background
                        elif target_format=="WEBP" and image.mode not in {"RGB","RGBA"}:image=image.convert("RGBA")
                        buffer=io.BytesIO();save_args={"quality":94} if target_format in {"JPEG","WEBP"} else {};image.save(buffer,target_format,**save_args);raw=buffer.getvalue()
                    extension="jpg" if target_format=="JPEG" else format_name
                    self.send_response(200);self.send_header("Content-Type",f"image/{'jpeg' if extension=='jpg' else extension}");self.send_header("Content-Disposition",f'attachment; filename="sudi-{output_id}.{extension}"');self.send_header("Content-Length",str(len(raw)));self.end_headers();self.wfile.write(raw);return
                if path == "/api/admin/ai-stats":
                    if user.get("role") not in {"admin","owner"}:return self.json({"ok":False,"error":"无权限"},403)
                    return self.json(app.ai_logs.admin_summary())
                if path.startswith("/files/"):
                    relative=path.removeprefix("/files/")
                    if not app.database.user_owns_file(relative,user["id"]): self.send_error(404); return
                    return self._serve_file(app.DATA, relative)
                self.send_error(404)
            except AuthenticationError as exc:
                return self.json({"ok":False,"error":str(exc)},401)
            except Exception as exc:
                logger.exception("GET failed path=%s", path)
                return self.json({"ok": False, "error": str(exc)}, 400)

        def _serve_file(self, base, relative):
            target = (base / relative).resolve()
            if base.resolve() not in target.parents or not target.is_file():
                self.send_error(404)
                return
            raw = target.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", mimetypes.guess_type(target.name)[0] or "application/octet-stream")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_POST(self):
            path = urllib.parse.urlparse(self.path).path
            try:
                if path == "/api/auth/login":
                    data=self.body_json(); result=app.auth.login(data.get("username") or data.get("identity"),data.get("password"),self.client_ip(),self.headers.get("User-Agent",""))
                    secure="; Secure" if ENVIRONMENT=="production" else ""
                    cookie=f"sudi_session={result.pop('token')}; Path=/; HttpOnly; SameSite=Strict; Max-Age={SESSION_HOURS*3600}{secure}"
                    return self.json(result,200,{"Set-Cookie":cookie})
                if path == "/api/auth/register":
                    data=self.body_json();result=app.auth.register(data.get("username"),data.get("password"),data.get("email"),data.get("phone"),self.client_ip(),self.headers.get("User-Agent",""))
                    secure="; Secure" if ENVIRONMENT=="production" else ""
                    cookie=f"sudi_session={result.pop('token')}; Path=/; HttpOnly; SameSite=Strict; Max-Age={SESSION_HOURS*3600}{secure}"
                    return self.json(result,201,{"Set-Cookie":cookie})
                if path == "/api/auth/logout":
                    result=app.auth.logout(self.session_token(),self.client_ip());return self.json(result,200,{"Set-Cookie":"sudi_session=; Path=/; HttpOnly; SameSite=Strict; Max-Age=0"})
                user=self.require_user(); user_id=user["id"]
                if path == "/api/products":
                    result=app.products.create(self.body_json(),user_id);self.audit(user,"create","product",result["id"]);return self.json(result, 201)
                if path == "/api/upload":
                    query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
                    raw = self.rfile.read(int(self.headers.get("Content-Length", 0)))
                    result = app.products.upload(query.get("product_id", [""])[0], Path(query.get("filename", ["image.jpg"])[0]).name, query.get("kind", ["商品图片"])[0], raw,user_id)
                    self.audit(user,"upload","asset",result["id"])
                    return self.json(result, 201)
                if path == "/api/analyze":
                    data=self.body_json();result=app.products.analyze(data,user_id);self.audit(user,"analyze","product",data.get("product_id"));return self.json(result)
                if path == "/api/products/detail-plan":
                    data=self.body_json();result=app.products.save_detail_plan(data,user_id);self.audit(user,"save","detail_plan",data.get("product_id"));return self.json(result)
                if path == "/api/reference/analyze":
                    data=self.body_json();result=app.reference_analysis.analyze(user_id,data.get("images") or [],data.get("analysis_type") or "主图视觉分析")
                    self.audit(user,"analyze","competitor_reference","",True,f"images={len(data.get('images') or [])}; credits={result.get('credits_charged',0)}")
                    return self.json(result)
                if path == "/api/models/upload":
                    query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
                    raw = self.rfile.read(int(self.headers.get("Content-Length", 0)))
                    result = app.products.upload_model(query.get("name", [""])[0], Path(query.get("filename", ["model.jpg"])[0]).name, raw,user_id, query.get("height", [""])[0], query.get("weight", [""])[0], query.get("body_type", [""])[0])
                    self.audit(user,"upload","model",result["id"])
                    return self.json(result, 201)
                if path == "/api/prompt/preview":
                    return self.json(app.generation.preview(self.body_json(),user_id))
                if path == "/api/generate":
                    result=app.generation.generate(self.body_json(),user_id);self.audit(user,"generate","task",result["id"]);return self.json(result, 201)
                if path == "/api/approve":
                    data=self.body_json();result=app.generation.approve(data,user_id);self.audit(user,"approve","output",data.get("output_id"));return self.json(result)
                if path == "/api/tasks/delete":
                    data=self.body_json();result=app.generation.delete_failed(data.get("task_id"),user_id);self.audit(user,"delete","task",data.get("task_id"));return self.json(result)
                if path == "/api/providers/seedream/test":
                    if user.get("role") not in {"admin","owner"}:return self.json({"ok":False,"error":"无权限"},403)
                    result=app.providers.get("seedream").test_connection()
                    self.audit(user,"test_connection","provider","seedream",bool(result.get("connected")),result.get("error",""))
                    return self.json(result,200 if result.get("connected") else 400)
                self.send_error(404)
            except RateLimitError as exc:
                return self.json({"ok":False,"error":str(exc)},429)
            except AuthenticationError as exc:
                return self.json({"ok":False,"error":str(exc)},401)
            except Exception as exc:
                logger.exception("POST failed path=%s", path)
                self.json({"ok": False, "error": str(exc)}, 400)

    return ApiHandler
