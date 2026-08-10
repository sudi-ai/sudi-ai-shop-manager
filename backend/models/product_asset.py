from dataclasses import dataclass

@dataclass(slots=True)
class ProductAsset:
    id: str; product_id: str | None; type: str; file_path: str; created_time: str = ""
