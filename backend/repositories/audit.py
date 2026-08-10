"""Security and user-operation audit records."""

import json
import uuid

class AuditRepository:
    def __init__(self,database): self.database=database
    def add(self,user_id,action,resource_type,resource_id,ip_address,success,detail,created_time):
        self.database.execute("INSERT INTO audit_logs(id,user_id,action,resource_type,resource_id,ip_address,success,detail,created_time) VALUES (?,?,?,?,?,?,?,?,?)",(uuid.uuid4().hex,user_id,action,resource_type,resource_id,ip_address,int(success),json.dumps(detail,ensure_ascii=False) if isinstance(detail,(dict,list)) else str(detail or ""),created_time))
    def list_for_user(self,user_id,limit=100): return self.database.query("SELECT * FROM audit_logs WHERE user_id=? ORDER BY created_time DESC LIMIT ?",(user_id,int(limit)))
