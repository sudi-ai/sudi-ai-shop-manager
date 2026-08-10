"""Generation HTTP use-cases."""


class GenerationAPI:
    def __init__(self, service): self.service = service
    def preview(self, data, user_id): return self.service.preview(data, user_id)
    def generate(self, data, user_id): return self.service.generate(data, user_id, data.get("provider"))
    def approve(self, data, user_id): return self.service.approve(data.get("output_id"), data.get("approved"), user_id)
    def get_task(self, task_id, user_id): return self.service.get_task(task_id, user_id)
    def delete_failed(self, task_id, user_id): return self.service.delete_task(task_id, user_id)
    def get_output(self, output_id, user_id): return self.service.get_output(output_id, user_id)
