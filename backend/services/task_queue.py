"""Small persistent-aware in-process generation worker queue."""
import queue,threading
from ..logging_config import logger

class GenerationTaskQueue:
    def __init__(self,worker,workers=2):
        self.worker=worker;self.queue=queue.Queue();self.threads=[]
        for index in range(workers):
            thread=threading.Thread(target=self._run,name=f"generation-worker-{index+1}",daemon=True);thread.start();self.threads.append(thread)
    def submit(self,task_id,user_id,data):self.queue.put((task_id,user_id,data))
    def _run(self):
        while True:
            task_id,user_id,data=self.queue.get()
            try:self.worker(task_id,user_id,data)
            except Exception:logger.exception("generation worker crashed task_id=%s",task_id)
            finally:self.queue.task_done()
    def pending_count(self):return self.queue.qsize()
