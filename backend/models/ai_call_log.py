from dataclasses import dataclass

@dataclass(slots=True)
class AICallLog:
    id: str; task_id: str | None; provider: str; model: str; duration: float = 0; success: bool = True; cost: float = 0; created_time: str = ""
