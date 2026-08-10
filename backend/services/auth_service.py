"""Authentication, session expiry, rate limiting, and audit orchestration."""

from datetime import datetime, timedelta, timezone

import re
import uuid

from ..config import LOGIN_MAX_ATTEMPTS, LOGIN_WINDOW_MINUTES, REGISTER_POINTS, SESSION_HOURS
from ..security import hash_password, new_session_token, token_digest, verify_password


def utc_now(): return datetime.now(timezone.utc)
def iso(moment=None): return (moment or utc_now()).isoformat(timespec="seconds")


class AuthenticationError(ValueError): pass
class RateLimitError(ValueError): pass


class AuthService:
    def __init__(self,users,audit): self.users=users; self.audit=audit

    @staticmethod
    def public_user(user):
        return {key:user.get(key) for key in ("id","username","email","phone","role","points","created_time","generation_count")}

    def profile(self,user):
        if not user:return None
        profile=dict(user);profile["generation_count"]=self.users.generation_count(user["id"])
        return self.public_user(profile)

    def _new_session(self,user,ip_address,user_agent):
        token=new_session_token();created=utc_now();expires=created+timedelta(hours=SESSION_HOURS)
        self.users.create_session(user["id"],token_digest(token),iso(created),iso(expires),ip_address,user_agent)
        return {"user":self.profile(user),"token":token,"expires_time":iso(expires)}

    def register(self,username,password,email="",phone="",ip_address="",user_agent=""):
        username=str(username or "").strip();email=str(email or "").strip().lower();phone=re.sub(r"[\s-]","",str(phone or "").strip())
        if len(username)<2 or len(username)>40:raise AuthenticationError("用户名需要2–40个字符")
        if not email and not phone:raise AuthenticationError("请填写邮箱或手机号")
        if email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+",email):raise AuthenticationError("邮箱格式不正确")
        if phone and not re.fullmatch(r"\+?\d{6,20}",phone):raise AuthenticationError("手机号格式不正确")
        if self.users.username_exists(username):raise AuthenticationError("用户名已被使用")
        if self.users.email_exists(email):raise AuthenticationError("邮箱已被注册")
        if self.users.phone_exists(phone):raise AuthenticationError("手机号已被注册")
        user=self.users.create({"id":uuid.uuid4().hex,"username":username,"email":email,"phone":phone,"password_hash":hash_password(str(password or "")),"role":"user","points":REGISTER_POINTS,"created_time":iso()})
        self.audit.add(user["id"],"register","user",user["id"],ip_address,True,"",iso())
        return self._new_session(user,ip_address,user_agent)

    def login(self,identity,password,ip_address="",user_agent=""):
        identity=str(identity or "").strip()
        since=iso(utc_now()-timedelta(minutes=LOGIN_WINDOW_MINUTES))
        if self.users.failed_attempts(identity,ip_address,since)>=LOGIN_MAX_ATTEMPTS:
            self.audit.add(None,"login_blocked","user",identity,ip_address,False,"rate_limit",iso())
            raise RateLimitError("登录尝试过多，请稍后再试")
        user=self.users.get_by_identity(identity)
        valid=bool(user and user.get("password_hash") and verify_password(str(password or ""),user["password_hash"]))
        self.users.record_attempt(identity,ip_address,valid,iso())
        if not valid:
            self.audit.add(user.get("id") if user else None,"login_failed","user",identity,ip_address,False,"invalid_credentials",iso())
            raise AuthenticationError("用户名或密码错误")
        self.users.clear_attempts(identity,ip_address)
        self.audit.add(user["id"],"login","user",user["id"],ip_address,True,"",iso())
        return self._new_session(user,ip_address,user_agent)

    def authenticate(self,token):
        if not token: return None
        digest=token_digest(token); user=self.users.session_user(digest,iso())
        if user: self.users.touch_session(digest,iso())
        return user

    def logout(self,token,ip_address=""):
        user=self.authenticate(token)
        if token: self.users.revoke_session(token_digest(token))
        if user: self.audit.add(user["id"],"logout","user",user["id"],ip_address,True,"",iso())
        return {"ok":True}
