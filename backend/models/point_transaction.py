from dataclasses import dataclass

@dataclass(slots=True)
class PointTransaction:
    id: str; user_id: str; amount: int; type: str; description: str = ""; created_time: str = ""
