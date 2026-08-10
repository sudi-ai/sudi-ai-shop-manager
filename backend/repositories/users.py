"""User, session, and login-attempt persistence."""

import uuid


class UsersRepository:
    def __init__(self, database): self.database=database
    def get(self, user_id):
        rows=self.database.query("SELECT * FROM users WHERE id=?",(user_id,)); return rows[0] if rows else None
    def get_by_identity(self, identity):
        rows=self.database.query("SELECT * FROM users WHERE lower(username)=lower(?) OR lower(email)=lower(?) OR phone=? LIMIT 1",(identity,identity,identity)); return rows[0] if rows else None
    def username_exists(self,username): return bool(self.database.scalar("SELECT COUNT(*) FROM users WHERE lower(username)=lower(?)",(username,)))
    def email_exists(self,email): return bool(email and self.database.scalar("SELECT COUNT(*) FROM users WHERE lower(email)=lower(?)",(email,)))
    def phone_exists(self,phone): return bool(phone and self.database.scalar("SELECT COUNT(*) FROM users WHERE phone=?",(phone,)))
    def generation_count(self,user_id): return int(self.database.scalar("SELECT COUNT(*) FROM generation_tasks WHERE user_id=?",(user_id,)) or 0)
    def list(self): return self.database.query("SELECT id,username,email,phone,role,points,created_time FROM users ORDER BY created_time")
    def update_password(self,user_id,password_hash): return self.database.execute("UPDATE users SET password_hash=? WHERE id=?",(password_hash,user_id))
    def create(self,user):
        points=int(user.get("points",0))
        self.database.execute("INSERT INTO users(id,username,email,phone,password_hash,role,points,created_time) VALUES (?,?,?,?,?,?,?,?)",(user["id"],user["username"],user.get("email","") or None,user.get("phone","") or None,user["password_hash"],user.get("role","user"),points,user["created_time"]))
        if points:self.database.execute("INSERT INTO point_transactions(id,user_id,amount,type,description,created_time) VALUES (?,?,?,?,?,?)",(uuid.uuid4().hex,user["id"],points,"register","注册赠送积分",user["created_time"]))
        return self.get(user["id"])
    def create_session(self,user_id,token_hash,created,expires,ip_address,user_agent):
        session_id=uuid.uuid4().hex
        self.database.execute("INSERT INTO auth_sessions(id,user_id,token_hash,created_time,expires_time,last_seen_time,ip_address,user_agent) VALUES (?,?,?,?,?,?,?,?)",(session_id,user_id,token_hash,created,expires,created,ip_address,user_agent[:500])); return session_id
    def session_user(self,token_hash,now):
        rows=self.database.query("SELECT u.* FROM auth_sessions s JOIN users u ON u.id=s.user_id WHERE s.token_hash=? AND s.revoked=0 AND s.expires_time>? LIMIT 1",(token_hash,now)); return rows[0] if rows else None
    def touch_session(self,token_hash,now): self.database.execute("UPDATE auth_sessions SET last_seen_time=? WHERE token_hash=?",(now,token_hash))
    def revoke_session(self,token_hash): self.database.execute("UPDATE auth_sessions SET revoked=1 WHERE token_hash=?",(token_hash,))
    def revoke_user_sessions(self,user_id): self.database.execute("UPDATE auth_sessions SET revoked=1 WHERE user_id=?",(user_id,))
    def record_attempt(self,identity,ip_address,success,created): self.database.execute("INSERT INTO login_attempts(identity,ip_address,success,created_time) VALUES (?,?,?,?)",(identity.lower(),ip_address,int(success),created))
    def failed_attempts(self,identity,ip_address,since): return int(self.database.scalar("SELECT COUNT(*) FROM login_attempts WHERE identity=? AND ip_address=? AND success=0 AND created_time>=?",(identity.lower(),ip_address,since)) or 0)
    def clear_attempts(self,identity,ip_address): self.database.execute("DELETE FROM login_attempts WHERE identity=? AND ip_address=?",(identity.lower(),ip_address))
