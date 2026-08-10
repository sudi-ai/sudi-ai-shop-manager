from dataclasses import dataclass

@dataclass(slots=True)
class User:
    id: str; username: str; email: str = ""; phone: str = ""; password_hash: str = ""; role: str = "owner"; points: int = 0; created_time: str = ""
