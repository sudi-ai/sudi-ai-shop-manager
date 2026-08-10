from dataclasses import dataclass

@dataclass(slots=True)
class AIProviderModel:
    id: str; name: str; model: str = ""; enabled: bool = False; config_data: str = "{}"; created_time: str = ""
