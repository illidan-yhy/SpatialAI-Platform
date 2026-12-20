from app.core.config import settings
from app.schemas.metadata import DiseaseOption
from app.schemas.metadata import PanelOption


class MedicalMetadataService:
    diseases = (
        DiseaseOption(code="lung_cancer", name_zh="肺癌", canonical_name="Lung Cancer"),
        DiseaseOption(code="breast_cancer", name_zh="乳腺癌", canonical_name="Breast Cancer"),
        DiseaseOption(code="colorectal_cancer", name_zh="结直肠癌", canonical_name="Colorectal Cancer"),
        DiseaseOption(code="hepatocellular_carcinoma", name_zh="肝细胞癌", canonical_name="Hepatocellular Carcinoma"),
        DiseaseOption(code="gastric_cancer", name_zh="胃癌", canonical_name="Gastric Cancer"),
        DiseaseOption(code="pancreatic_cancer", name_zh="胰腺癌", canonical_name="Pancreatic Cancer"),
        DiseaseOption(code="prostate_cancer", name_zh="前列腺癌", canonical_name="Prostate Cancer"),
        DiseaseOption(code="ovarian_cancer", name_zh="卵巢癌", canonical_name="Ovarian Cancer"),
        DiseaseOption(code="cervical_cancer", name_zh="宫颈癌", canonical_name="Cervical Cancer"),
        DiseaseOption(code="endometrial_cancer", name_zh="子宫内膜癌", canonical_name="Endometrial Cancer"),
        DiseaseOption(code="renal_cell_carcinoma", name_zh="肾细胞癌", canonical_name="Renal Cell Carcinoma"),
        DiseaseOption(code="bladder_cancer", name_zh="膀胱癌", canonical_name="Bladder Cancer"),
        DiseaseOption(code="glioma", name_zh="脑胶质瘤", canonical_name="Glioma"),
        DiseaseOption(code="melanoma", name_zh="黑色素瘤", canonical_name="Melanoma"),
        DiseaseOption(code="thyroid_cancer", name_zh="甲状腺癌", canonical_name="Thyroid Cancer"),
        DiseaseOption(code="esophageal_cancer", name_zh="食管癌", canonical_name="Esophageal Cancer"),
    )

    panels = (
        PanelOption(
            code="xenium_prime_5k_pan_tissue_plus_multi_tissue_cancer",
            display_name="Xenium Prime 5K 泛组织与癌症组合 Panel",
            canonical_name=(
                "Xenium Prime 5K Human Pan Tissue and Pathways Panel plus "
                "Xenium Human Multi-Tissue and Cancer Panel"
            ),
        ),
    )

    @classmethod
    def list_diseases(cls) -> list[dict]:
        return [item.model_dump() for item in cls.diseases]

    @classmethod
    def list_panels(cls) -> list[dict]:
        return [
            item.model_copy(
                update={
                    "is_default": (
                        item.code == settings.spatialomics_default_panel_code
                    )
                }
            ).model_dump()
            for item in cls.panels
        ]

    @classmethod
    def get_disease(cls, code: str) -> DiseaseOption | None:
        normalized = code.strip().lower()
        return next((item for item in cls.diseases if item.code == normalized), None)

    @classmethod
    def get_panel(cls, code: str) -> PanelOption | None:
        normalized = code.strip().lower()
        return next((item for item in cls.panels if item.code == normalized), None)

    @classmethod
    def get_panel_by_name(cls, name: str) -> PanelOption | None:
        normalized = name.strip().casefold()
        return next(
            (
                item for item in cls.panels
                if item.canonical_name.casefold() == normalized
            ),
            None,
        )
