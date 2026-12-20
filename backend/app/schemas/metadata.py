from pydantic import BaseModel


class DiseaseOption(BaseModel):
    code: str
    name_zh: str
    canonical_name: str


class PanelOption(BaseModel):
    code: str
    display_name: str
    canonical_name: str
    is_default: bool = False
