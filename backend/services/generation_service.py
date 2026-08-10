"""Asynchronous multi-provider generation orchestration and cost control."""
import time,uuid
from ..logging_config import logger
from ..providers.aliyun import garment_assets

class GenerationService:
    def __init__(self,products,tasks,storage,providers,prompt_builder,clock,protection_version):
        self.products=products;self.tasks=tasks;self.storage=storage;self.providers=providers;self.prompt_builder=prompt_builder;self.clock=clock;self.protection_version=protection_version;self.queue=None
    def set_queue(self,task_queue):self.queue=task_queue
    def preview(self,data,user_id):
        product=self.products.get(data.get("product_id"),user_id)
        if not product:raise ValueError("请选择商品")
        profile=self.products.get_model(data.get("model_id"),user_id);prompt,locks=self.prompt_builder(product,data.get("style","淘宝女装摄影"),data.get("locks",[]),profile,data.get("template",""),data.get("user_prompt",""),data.get("workflow","tryon"),data.get("negative_prompt",""))
        return {"prompt":prompt,"locks":locks,"protection_version":self.protection_version,"garment_image_count":len(garment_assets(product))}
    def generate(self,data,user_id,provider_name=None):
        if not self.queue:raise RuntimeError("生成队列尚未启动")
        product=self.products.get(data.get("product_id"),user_id)
        if not product:raise ValueError("请选择商品")
        if not product.get("assets"):raise ValueError("请先上传至少一张服装图片")
        mode=data.get("mode","standard");workflow=data.get("workflow","tryon");count=max(1,min(int(data.get("count",1)),20));profile=self.products.get_model(data.get("model_id"),user_id)
        prompt,locks=self.prompt_builder(product,data.get("style","通勤高级感"),data.get("locks",[]),profile,data.get("template",""),data.get("user_prompt",""),workflow,data.get("negative_prompt",""))
        provider=self.providers.select(mode,workflow,provider_name or data.get("provider"));estimate=provider.estimate_cost(count,data.get("quality","hd"),mode);credits=int(estimate.get("credits",count));task_id=uuid.uuid4().hex[:10]
        request_data={**data,"count":count,"mode":mode,"provider":provider.name,"prompt":prompt,"locks":locks}
        task={"id":task_id,"product_id":product["id"],"product_name":product["name"],"style":data.get("style","通勤高级感"),"workflow":workflow,"ratio":data.get("ratio","3:4"),"quality":data.get("quality","hd"),"mode":mode,"template_prompt":data.get("template",""),"user_prompt":data.get("user_prompt",""),"final_prompt":prompt,"locks":locks,"protection_version":self.protection_version,"model_name":profile["name"] if profile else "随机AI模特","status":"pending","generation_status":"pending","created_at":self.clock(),"outputs":[],"provider":provider.name,"provider_key":provider.name,"provider_model":estimate.get("model",""),"estimated_cost":estimate.get("currency_cost",0),"reserved_credits":credits,"request_data":request_data}
        self.tasks.create_pending(task,user_id,credits);self.queue.submit(task_id,user_id,request_data);logger.info("task queued task_id=%s provider=%s mode=%s",task_id,provider.name,mode);return task
    def process(self,task_id,user_id,data):
        started=time.perf_counter();provider_name=data.get("provider","aliyun");mode=data.get("mode","standard");count=int(data.get("count",1));estimate={"credits":count,"currency_cost":0,"model":""}
        try:
            task=self.tasks.mark_running(task_id,user_id);product=self.products.get(task["product_id"],user_id);profile=self.products.get_model(data.get("model_id"),user_id);provider=self.providers.get(provider_name);estimate=provider.estimate_cost(count,data.get("quality","hd"),mode)
            urls,model=provider.generate_image(product,data["prompt"],count,profile,data.get("ratio","3:4"),data.get("quality","hd"),mode);task["outputs"]=[];task["provider_key"]=provider.name;task["provider_model"]=model;task["provider"]=f"{provider.name} · {model}";task["completed_at"]=self.clock()
            for index,url in enumerate(urls,1):
                key=self.storage.save_remote_output(task_id,index,url);task["outputs"].append({"id":uuid.uuid4().hex[:8],"file":key,"url":"/files/"+key,"name":f"{product.get('sku') or product['name']}_{index}.png","approved":False})
            duration=time.perf_counter()-started;usage={"at":task["completed_at"],"type":f"{provider.name}生图 · {model}","credits":int(estimate.get("credits",len(urls))),"product":product["name"]};self.tasks.complete(task,user_id,duration,float(estimate.get("currency_cost") or 0),int(estimate.get("credits",len(urls))),usage);logger.info("task success task_id=%s duration=%.3f",task_id,duration)
        except Exception as exc:
            duration=time.perf_counter()-started;self.tasks.fail(task_id,user_id,exc,duration,provider_name,estimate.get("model",""),0,int(estimate.get("credits",count)),self.clock());logger.exception("task failed task_id=%s",task_id)
    def recover(self):
        for user_id,task in self.tasks.pending():
            data=task.get("request_data")
            if data:self.queue.submit(task["id"],user_id,data)
    def get_task(self,task_id,user_id):return self.tasks.get(task_id,user_id)
    def approve(self,output_id,approved,user_id):return self.tasks.approve(output_id,approved,user_id)
    def get_output(self,output_id,user_id):return self.tasks.get_output(output_id,user_id)
    def delete_task(self,task_id,user_id):
        task=self.tasks.get(task_id,user_id)
        if not task:raise ValueError("任务不存在")
        if task.get("generation_status") in {"pending","running"} or task.get("status") in {"pending","running"}:raise ValueError("生成中的任务不能删除")
        for output in task.get("outputs",[]):self.storage.delete(output.get("file",""))
        return self.tasks.delete(task_id,user_id)
