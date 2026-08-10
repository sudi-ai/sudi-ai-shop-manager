"""User-scoped product and model-profile persistence."""

import json
from ..database import LEGACY_USER_ID


class ProductsRepository:
    def __init__(self,database): self.database=database

    def _hydrate(self,row):
        product=json.loads(row["legacy_data"]); product["assets"]=[]
        for asset in self.database.query("SELECT legacy_data FROM product_assets WHERE product_id=? ORDER BY rowid",(product["id"],)):
            product["assets"].append(json.loads(asset["legacy_data"]))
        return product

    def list(self,user_id=LEGACY_USER_ID): return [self._hydrate(row) for row in self.database.query("SELECT legacy_data FROM products WHERE user_id=? ORDER BY rowid DESC",(user_id,))]
    def get(self,product_id,user_id=LEGACY_USER_ID):
        rows=self.database.query("SELECT legacy_data FROM products WHERE id=? AND user_id=?",(product_id,user_id)); return self._hydrate(rows[0]) if rows else None
    def add(self,product,user_id=LEGACY_USER_ID):
        product=dict(product); product.pop("user_id",None)
        self.database.execute("INSERT INTO products(id,user_id,name,color,fabric,analysis_data,created_time,sku,legacy_data) VALUES (?,?,?,?,?,?,?,?,?)",(product["id"],user_id,product.get("name",""),product.get("color",""),product.get("fabric",""),json.dumps(product.get("analysis",{}),ensure_ascii=False),product.get("created_at",""),product.get("sku",""),json.dumps({k:v for k,v in product.items() if k!="assets"},ensure_ascii=False)))
        return product
    def update(self,product,user_id=LEGACY_USER_ID):
        if not self.get(product.get("id"),user_id): raise ValueError("商品不存在")
        self.database.execute("UPDATE products SET name=?,color=?,fabric=?,analysis_data=?,sku=?,legacy_data=? WHERE id=? AND user_id=?",(product.get("name",""),product.get("color",""),product.get("fabric",""),json.dumps(product.get("analysis",{}),ensure_ascii=False),product.get("sku",""),json.dumps({k:v for k,v in product.items() if k!="assets"},ensure_ascii=False),product["id"],user_id))
        self.database.execute("DELETE FROM product_assets WHERE product_id=?",(product["id"],))
        for asset in product.get("assets",[]):
            self.database.execute("INSERT INTO product_assets(id,product_id,type,file_path,created_time,name,url,legacy_data) VALUES (?,?,?,?,?,?,?,?)",(asset["id"],product["id"],asset.get("kind","原始商品图"),asset.get("file",""),asset.get("created_at",""),asset.get("name",""),asset.get("url",""),json.dumps(asset,ensure_ascii=False)))
        return product
    def list_models(self,user_id=LEGACY_USER_ID): return [json.loads(row["legacy_data"]) for row in self.database.query("SELECT legacy_data FROM model_profiles WHERE user_id=? ORDER BY rowid DESC",(user_id,))]
    def get_model(self,model_id,user_id=LEGACY_USER_ID):
        rows=self.database.query("SELECT legacy_data FROM model_profiles WHERE id=? AND user_id=?",(model_id,user_id)); return json.loads(rows[0]["legacy_data"]) if rows else None
    def add_model(self,profile,user_id=LEGACY_USER_ID):
        self.database.execute("INSERT INTO model_profiles(id,user_id,name,file_path,created_time,legacy_data) VALUES (?,?,?,?,?,?)",(profile["id"],user_id,profile.get("name",""),profile.get("file",""),profile.get("created_at",""),json.dumps(profile,ensure_ascii=False))); return profile
