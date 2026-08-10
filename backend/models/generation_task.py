from dataclasses import dataclass
from typing import Any

@dataclass(slots=True)
class GenerationTask:
    id: str; user_id: str; product_id: str; provider: str; model: str; prompt: str; status: str; result: dict[str, Any] | None = None; cost: float = 0; created_time: str = ""
