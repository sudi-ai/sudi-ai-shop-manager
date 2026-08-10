from dataclasses import dataclass
from typing import Any

@dataclass(slots=True)
class Product:
    id: str; user_id: str; name: str; color: str = ""; fabric: str = ""; analysis_data: dict[str, Any] | None = None; created_time: str = ""
