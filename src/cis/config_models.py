from __future__ import annotations
from enum import Enum
from typing import Optional, Literal
from pydantic import BaseModel, model_validator


class Endpoint(BaseModel):
    """
    Un extremo de corredor (origen, destino o tránsito) puede apuntar a
    un nodo primario, a una región de radar, o a ambos simultáneamente.
    Region-sola = tracking agregado, sin resolver a país específico
    (válido para corredores radar_only o regional_distribution).
    Nodo-solo = tracking de máxima granularidad.
    Nodo+región = el caso típico, validado contra la región ancla real del nodo.
    """
    node_id: Optional[str] = None
    region_id: Optional[str] = None

    @model_validator(mode="after")
    def al_menos_uno(self):
        if not self.node_id and not self.region_id:
            raise ValueError("Endpoint vacío: requiere node_id, region_id, o ambos")
        return self

    def __str__(self):
        if self.node_id and self.region_id:
            return f"{self.node_id}@{self.region_id}"
        return self.node_id or self.region_id


class CorridorType(str, Enum):
    bilateral = "bilateral"
    transit_hub = "transit_hub"
    regional_distribution = "regional_distribution"
    emerging = "emerging"


class Corridor(BaseModel):
    """
    side_a / side_b reemplazan origin/destination del YAML original.
    El corredor es una relación NO ordenada entre dos endpoints: el flujo
    real se rastrea en ambas direcciones bajo el mismo corridor_id.
    dominant_direction es solo informativo, para sesgo narrativo en el
    reporte, nunca restringe qué datos se ingieren.
    """
    id: str
    side_a: Endpoint
    side_b: Endpoint
    via: Optional[Endpoint] = None
    type: CorridorType
    sectors: list[str]
    horizon_types: list[Literal["commercial", "investment"]]
    pipeline: Literal["full", "radar_only"]
    dominant_direction: Optional[Literal["a_to_b", "b_to_a"]] = None
    notes: Optional[str] = None


class FlowDirection(str, Enum):
    a_to_b = "a_to_b"
    b_to_a = "b_to_a"


def resolve_direction(corridor: Corridor, origen: Endpoint, destino: Endpoint) -> FlowDirection:
    """
    Dado un corredor configurado y un par origen/destino real extraído
    de una señal (ej. UN Comtrade reporta exportaciones POL -> CHN),
    determina en qué dirección del corredor cae ese flujo.
    Compara por node_id primero (más específico), cae a region_id si
    el endpoint del corredor solo tiene región.
    """
    def coincide(real: Endpoint, config: Endpoint) -> bool:
        if config.node_id:
            return real.node_id == config.node_id
        return real.region_id == config.region_id

    if coincide(origen, corridor.side_a) and coincide(destino, corridor.side_b):
        return FlowDirection.a_to_b
    if coincide(origen, corridor.side_b) and coincide(destino, corridor.side_a):
        return FlowDirection.b_to_a

    raise ValueError(
        f"El flujo {origen} -> {destino} no corresponde a ninguna "
        f"dirección del corredor {corridor.id}"
    )


from typing import Literal
from pydantic import Field, field_validator

class DataQualityConfig(BaseModel):
    min_sources_for_triangulation: int = Field(ge=1, le=3, default=2)
    max_std_deviation_percent: float = Field(gt=0, le=100, default=15.0)
    p90_buffer_factor: float = Field(gt=0, default=1.0)

class HSClassificationConfig(BaseModel):
    method: Literal["rule_based"] = "rule_based"
    fallback: Literal["manual_review_required"] = "manual_review_required"

class FilterWeights(BaseModel):
    regulatorio: float = 30.0
    vigencia: float = 20.0
    logistico: float = 25.0
    financiero: float = 25.0

    @field_validator("regulatorio", "vigencia", "logistico", "financiero")
    @classmethod
    def pesos_no_negativos(cls, v: float) -> float:
        if v < 0:
            raise ValueError("pesos de filtro no pueden ser negativos")
        return v

class DecayClassification(BaseModel):
    high_min_days: int = 0
    high_max_days: int = 30
    medium_min_days: int = 31
    medium_max_days: int = 90

class FilterMatrix(BaseModel):
    data_quality: DataQualityConfig
    hs_classification: HSClassificationConfig
    pesos: FilterWeights
    decay_classification: DecayClassification
    liquidez_fase_1_manual: bool = True
    score_minimo_ejecucion: float = 55.0

class HSMappingRule(BaseModel):
    sector: str
    palabra_clave_o_patron: str
    codigo_hs: str
    excepcion: bool = False
    nota_excepcion: Optional[str] = None
    vigencia_hasta: Optional[str] = None  # ISO date
    fuente: Literal["TARIC", "SisArm", "manual", "otra"] = "manual"