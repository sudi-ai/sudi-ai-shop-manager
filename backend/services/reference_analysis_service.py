"""Paid competitor-reference analysis with strict margin protection."""

import math
import json
import tempfile
import uuid
import time
from pathlib import Path

from ..config import seedream_config
from ..services.auth_service import iso


class ReferenceAnalysisService:
    def __init__(self,provider,points,database):
        self.provider=provider;self.points=points;self.database=database;self.blocked_until=0;self.blocked_reason=""

    def estimate(self,user_id,image_count=1,analysis_type=""):
        config=seedream_config();count=max(1,min(int(image_count),10))
        model=config.get("detail_analysis_model") if str(analysis_type).startswith("AI详情页策划") else config.get("analysis_model")
        max_cost=float(config.get("analysis_max_cost") or 0);point_value=float(config.get("point_value") or 0)
        configured=bool(config.get("api_key") and model and max_cost>0 and point_value>0)
        if self.blocked_until>time.time():
            return {"available":False,"provider":"seedream","model":model or "","image_count":count,"estimated_credits":0,"max_cost_cny":max_cost,"balance":int(self.points.balance(user_id) or 0),"reason":self.blocked_reason,"activation_url":""}
        access=self.provider.test_analysis_access(analysis_type) if configured else {"available":False}
        available=bool(configured and access.get("available"))
        if available:model=access.get("model") or model
        credits=math.ceil(max_cost*float(config.get("cost_safety_multiplier",1.5))/point_value) if available else 0
        reason="" if available else (access.get("reason") if configured else "请管理员配置 ARK_ANALYSIS_MODEL、ARK_ANALYSIS_MAX_COST_CNY 和 SUDI_POINT_VALUE_CNY；当前不会调用或扣积分")
        return {"available":available,"provider":"seedream","model":model or "","image_count":count,"estimated_credits":credits,"max_cost_cny":max_cost,"balance":int(self.points.balance(user_id) or 0),"reason":reason,"activation_url":"https://console.volcengine.com/ark/region:cn-beijing/openManagement?advancedActiveKey=model" if not available else ""}

    def analyze(self,user_id,images,analysis_type):
        if not 1<=len(images)<=10:raise ValueError("竞品参考图需为 1–10 张")
        estimate=self.estimate(user_id,len(images),analysis_type)
        if not estimate["available"]:raise ValueError(estimate["reason"])
        request_id=uuid.uuid4().hex;created=iso();credits=estimate["estimated_credits"]
        self.points.reserve(user_id,credits,f"竞品视觉分析预留 {request_id}",created)
        temp_paths=[]
        try:
            for index,item in enumerate(images):
                raw=__import__("base64").b64decode(item.get("data","") or "",validate=True)
                if not raw or len(raw)>3*1024*1024:raise ValueError("单张分析图压缩后不能超过 3MB")
                suffix={"image/png":".png","image/webp":".webp"}.get(item.get("type"),".jpg")
                handle=tempfile.NamedTemporaryFile(prefix="sudi-ref-",suffix=suffix,delete=False);handle.write(raw);handle.close();temp_paths.append(Path(handle.name))
            is_detail_plan=str(analysis_type).startswith("AI详情页策划")
            default=self.default_template(user_id).get("template") if is_detail_plan else None
            result,model,duration=self.provider.analyze_references(temp_paths,analysis_type,default.get("analysis") if default else None,estimate.get("model"))
            self.database.execute("INSERT INTO ai_call_logs(id,task_id,user_id,provider,model,duration,success,cost,created_time,legacy_data) VALUES (?,?,?,?,?,?,?,?,?,?)",(uuid.uuid4().hex,None,user_id,"seedream",model,float(duration),1,float(estimate["max_cost_cny"]),iso(),"{}"))
            template_id=None;saved_default=False
            if not is_detail_plan:
                template_id=uuid.uuid4().hex;template_time=iso();self.database.execute("UPDATE reference_analysis_templates SET is_default=0 WHERE user_id=?",(user_id,));self.database.execute("INSERT INTO reference_analysis_templates(id,user_id,name,analysis_type,model,analysis_data,is_default,created_time) VALUES (?,?,?,?,?,?,?,?)",(template_id,user_id,f"{analysis_type} · {template_time[:10]}",analysis_type,model,json.dumps(result,ensure_ascii=False),1,template_time));saved_default=True
            return {"ok":True,"analysis":result,"provider":"seedream","model":model,"credits_charged":credits,"balance":int(self.points.balance(user_id) or 0),"template_id":template_id,"saved_as_default":saved_default}
        except Exception as exc:
            self.points.refund(user_id,credits,f"竞品视觉分析失败退款 {request_id}",iso())
            self.database.execute("INSERT INTO ai_call_logs(id,task_id,user_id,provider,model,duration,success,cost,created_time,legacy_data) VALUES (?,?,?,?,?,?,?,?,?,?)",(uuid.uuid4().hex,None,user_id,"seedream",estimate.get("model",""),0,0,0,iso(),"{}"))
            if "403" in str(exc) or "AccessDenied" in str(exc) or "access" in str(exc).lower():
                self.blocked_until=time.time()+600;self.blocked_reason="视觉分析已因权限错误暂停10分钟，防止重复消耗；本次积分已自动退回"
            raise
        finally:
            for path in temp_paths:
                try:path.unlink(missing_ok=True)
                except OSError:pass

    def default_template(self,user_id):
        rows=self.database.query("SELECT id,name,analysis_type,model,analysis_data,created_time FROM reference_analysis_templates WHERE user_id=? AND is_default=1 ORDER BY rowid DESC LIMIT 1",(user_id,))
        if not rows:return {"template":None}
        row=rows[0];row["analysis"]=json.loads(row.pop("analysis_data") or "{}") if isinstance(row.get("analysis_data"),str) else row.pop("analysis_data",{})
        return {"template":row}
