"""User-scoped generation tasks, history, outputs, and point spending."""

import json
import uuid
from ..database import LEGACY_USER_ID


class TasksRepository:
    def __init__(self,database): self.database=database
    def _hydrate(self,row):
        task=json.loads(row["result"]);task["outputs"]=[]
        for output in self.database.query("SELECT legacy_data FROM generation_outputs WHERE task_id=? ORDER BY rowid",(task["id"],)):
            task["outputs"].append(json.loads(output["legacy_data"]))
        return task
    def list(self,user_id=LEGACY_USER_ID): return [self._hydrate(row) for row in self.database.query("SELECT result FROM generation_tasks WHERE user_id=? ORDER BY rowid DESC",(user_id,))]
    def get(self,task_id,user_id=LEGACY_USER_ID):
        rows=self.database.query("SELECT result FROM generation_tasks WHERE id=? AND user_id=?",(task_id,user_id)); return self._hydrate(rows[0]) if rows else None
    def add(self,task,usage=None,credit_cost=0,user_id=LEGACY_USER_ID):
        status_map={"待审核":"success","已审核":"success","pending":"pending","running":"running","success":"success","failed":"failed"}
        self.database.execute("INSERT INTO generation_tasks(id,user_id,product_id,provider,model,prompt,status,result,cost,created_time) VALUES (?,?,?,?,?,?,?,?,?,?)",(task["id"],user_id,task.get("product_id"),task.get("provider",""),task.get("model_name",""),task.get("final_prompt",""),status_map.get(task.get("status"),"success"),json.dumps({k:v for k,v in task.items() if k!="outputs"},ensure_ascii=False),float(credit_cost),task.get("created_at","")))
        for output in task.get("outputs",[]): self.database.execute("INSERT INTO generation_outputs(id,task_id,file_path,url,name,approved,legacy_data) VALUES (?,?,?,?,?,?,?)",(output["id"],task["id"],output.get("file",""),output.get("url",""),output.get("name",""),int(bool(output.get("approved"))),json.dumps(output,ensure_ascii=False)))
        self.database.execute("UPDATE users SET points=points-? WHERE id=?",(int(credit_cost),user_id))
        point_id=uuid.uuid4().hex; created=usage.get("at",task.get("created_at","")) if usage else task.get("created_at","")
        self.database.execute("INSERT INTO point_transactions(id,user_id,amount,type,description,created_time) VALUES (?,?,?,?,?,?)",(point_id,user_id,-int(credit_cost),"consume",usage.get("type","AI生成消耗") if usage else "AI生成消耗",created))
        if usage:
            self.database.execute("INSERT INTO ai_call_logs(id,task_id,provider,model,duration,success,cost,created_time,legacy_data) VALUES (?,?,?,?,?,?,?,?,?)",(uuid.uuid4().hex,task["id"],task.get("provider",""),task.get("model_name",""),0,1,float(credit_cost),created,json.dumps(usage,ensure_ascii=False)))
        return task
    def approve(self,output_id,approved,user_id=LEGACY_USER_ID):
        rows=self.database.query("SELECT o.legacy_data,o.task_id FROM generation_outputs o JOIN generation_tasks t ON t.id=o.task_id WHERE o.id=? AND t.user_id=?",(output_id,user_id))
        if not rows: raise ValueError("图片不存在")
        output=json.loads(rows[0]["legacy_data"]);output["approved"]=bool(approved)
        self.database.execute("UPDATE generation_outputs SET approved=?,legacy_data=? WHERE id=?",(int(bool(approved)),json.dumps(output,ensure_ascii=False),output_id))
        task_rows=self.database.query("SELECT result FROM generation_tasks WHERE id=? AND user_id=?",(rows[0]["task_id"],user_id));task=json.loads(task_rows[0]["result"]);task["status"]="已审核"
        self.database.execute("UPDATE generation_tasks SET result=? WHERE id=?",(json.dumps(task,ensure_ascii=False),rows[0]["task_id"]));return output
    def get_output(self,output_id,user_id=LEGACY_USER_ID):
        rows=self.database.query("SELECT o.id,o.file_path,o.url,o.name,o.approved FROM generation_outputs o JOIN generation_tasks t ON t.id=o.task_id WHERE o.id=? AND t.user_id=?",(output_id,user_id))
        return rows[0] if rows else None
    def credits(self,user_id=LEGACY_USER_ID): return int(self.database.scalar("SELECT points FROM users WHERE id=?",(user_id,)) or 0)

    def create_pending(self,task,user_id,credit_cost):
        if self.database.execute("UPDATE users SET points=points-? WHERE id=? AND points>=?",(int(credit_cost),user_id,int(credit_cost)))!=1: raise ValueError("积分不足")
        try:
            self.database.execute("INSERT INTO generation_tasks(id,user_id,product_id,provider,model,prompt,status,result,cost,created_time) VALUES (?,?,?,?,?,?,?,?,?,?)",(task["id"],user_id,task.get("product_id"),task.get("provider",""),task.get("model_name",""),task.get("final_prompt",""),"pending",json.dumps(task,ensure_ascii=False),0,task.get("created_at","")))
            self.database.execute("INSERT INTO point_transactions(id,user_id,amount,type,description,created_time) VALUES (?,?,?,?,?,?)",(uuid.uuid4().hex,user_id,-int(credit_cost),"reserve",f"生成任务预留 {task['id']}",task.get("created_at","")))
        except Exception:
            self.database.execute("UPDATE users SET points=points+? WHERE id=?",(int(credit_cost),user_id));raise
        return task

    def mark_running(self,task_id,user_id):
        task=self.get(task_id,user_id)
        if not task: raise ValueError("任务不存在")
        task["status"]="running";task["generation_status"]="running";self.database.execute("UPDATE generation_tasks SET status='running',result=? WHERE id=? AND user_id=?",(json.dumps({k:v for k,v in task.items() if k!='outputs'},ensure_ascii=False),task_id,user_id));return task

    def complete(self,task,user_id,duration,currency_cost,credit_cost,usage):
        task["status"]="待审核";task["generation_status"]="success"
        for output in task.get("outputs",[]):self.database.execute("INSERT INTO generation_outputs(id,task_id,file_path,url,name,approved,legacy_data) VALUES (?,?,?,?,?,?,?)",(output["id"],task["id"],output.get("file",""),output.get("url",""),output.get("name",""),0,json.dumps(output,ensure_ascii=False)))
        self.database.execute("INSERT INTO ai_call_logs(id,task_id,user_id,provider,model,duration,success,cost,created_time,legacy_data) VALUES (?,?,?,?,?,?,?,?,?,?)",(uuid.uuid4().hex,task["id"],user_id,task.get("provider_key",""),task.get("provider_model",""),float(duration),1,float(currency_cost),task.get("completed_at",task.get("created_at","")),json.dumps(usage,ensure_ascii=False)))
        self.database.execute("UPDATE generation_tasks SET status='success',model=?,provider=?,result=?,cost=? WHERE id=? AND user_id=?",(task.get("provider_model",task.get("model_name","")),task.get("provider",""),json.dumps({k:v for k,v in task.items() if k!='outputs'},ensure_ascii=False),float(currency_cost),task["id"],user_id))
        return task

    def fail(self,task_id,user_id,error,duration,provider,model,currency_cost,credit_refund,created_time):
        task=self.get(task_id,user_id) or {"id":task_id,"outputs":[]};task["status"]="failed";task["generation_status"]="failed";task["error"]=str(error)
        self.database.execute("DELETE FROM generation_outputs WHERE task_id=?",(task_id,))
        self.database.execute("UPDATE generation_tasks SET status='failed',result=?,cost=? WHERE id=? AND user_id=?",(json.dumps({k:v for k,v in task.items() if k!='outputs'},ensure_ascii=False),float(currency_cost),task_id,user_id))
        self.database.execute("INSERT INTO ai_call_logs(id,task_id,user_id,provider,model,duration,success,cost,created_time,legacy_data) VALUES (?,?,?,?,?,?,?,?,?,?)",(uuid.uuid4().hex,task_id,user_id,provider,model,float(duration),0,float(currency_cost),created_time,"{}"))
        if credit_refund:
            self.database.execute("UPDATE users SET points=points+? WHERE id=?",(int(credit_refund),user_id));self.database.execute("INSERT INTO point_transactions(id,user_id,amount,type,description,created_time) VALUES (?,?,?,?,?,?)",(uuid.uuid4().hex,user_id,int(credit_refund),"refund",f"失败任务退款 {task_id}",created_time))
        return task

    def pending(self):
        rows=self.database.query("SELECT user_id,result FROM generation_tasks WHERE status IN ('pending','running') ORDER BY rowid")
        return [(row["user_id"],json.loads(row["result"])) for row in rows]

    def delete_failed(self,task_id,user_id):
        task=self.get(task_id,user_id)
        if not task: raise ValueError("任务不存在")
        if task.get("generation_status")!="failed" and task.get("status")!="failed": raise ValueError("只能删除生成失败的任务")
        if task.get("outputs"): raise ValueError("已有生成图片的任务不能删除")
        self.database.execute("DELETE FROM ai_call_logs WHERE task_id=? AND user_id=?",(task_id,user_id))
        self.database.execute("DELETE FROM generation_tasks WHERE id=? AND user_id=?",(task_id,user_id))
        return {"ok":True,"task_id":task_id}

    def delete(self,task_id,user_id):
        task=self.get(task_id,user_id)
        if not task: raise ValueError("任务不存在")
        if task.get("generation_status") in {"pending","running"} or task.get("status") in {"pending","running"}: raise ValueError("生成中的任务不能删除")
        self.database.execute("UPDATE ai_call_logs SET task_id=NULL WHERE task_id=? AND user_id=?",(task_id,user_id))
        self.database.execute("DELETE FROM generation_tasks WHERE id=? AND user_id=?",(task_id,user_id))
        return {"ok":True,"task_id":task_id,"credits_refunded":False}
