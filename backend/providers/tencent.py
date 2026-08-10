import os
from .base import AIProvider,ProviderNotConfigured
class TencentProvider(AIProvider):
    name="tencent"
    def test_connection(self):
        configured=all(os.getenv(k) for k in ("TENCENTCLOUD_SECRET_ID","TENCENTCLOUD_SECRET_KEY","TENCENT_COS_BUCKET"));return {"ok":False,"configured":configured,"provider":self.name,"status":"reserved"}
    def analyze_product(self,product):raise ProviderNotConfigured("腾讯云接口已预留，V2.3 暂未启用")
    def generate_image(self,product,prompt,count=1,model_profile=None,ratio="3:4",quality="hd",mode="standard"):raise ProviderNotConfigured("腾讯云接口已预留，V2.3 暂未启用")
    def estimate_cost(self,count=1,quality="hd",mode="standard"):return {"provider":self.name,"images":max(1,int(count)),"currency_cost":None,"status":"reserved"}
