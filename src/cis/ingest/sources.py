from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date
from typing import Optional

@dataclass
class RawPricePoint:
    fuente: str
    fecha: date
    corredor: str
    sector: str
    valor: float
    texto_origen: Optional[str] = None

class DataSource(ABC):
    @abstractmethod
    def fetch(self, corredor: str, sector: str, fecha: date) -> list[RawPricePoint]:
        """Retorna lista vacía si la fuente no tiene datos para esa combinación."""
        pass