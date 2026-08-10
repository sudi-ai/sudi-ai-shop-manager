"""Product HTTP use-cases kept separate from the request handler."""


class ProductsAPI:
    def __init__(self, service): self.service = service
    def create(self, data, user_id): return self.service.create(data, user_id)
    def upload(self, product_id, filename, kind, raw, user_id): return self.service.upload_asset(product_id, filename, kind, raw, user_id)
    def analyze(self, data, user_id): return self.service.analyze(data.get("product_id"), user_id, data.get("provider"))
    def save_detail_plan(self, data, user_id): return self.service.save_detail_plan(data.get("product_id"), data.get("plan"), user_id)
    def upload_model(self, name, filename, raw, user_id, height="", weight="", body_type=""):
        return self.service.upload_model(name, filename, raw, user_id, height, weight, body_type)
