

from dataclasses import dataclass, field
from models.parada import Parada


@dataclass
class Ruta:
    id_ruta: str
    nombre: str
    origen: str
    destino: str
    paradas: list = field(default_factory=list)
    color_hex: str = "#00C9A7"

    def total_paradas(self) -> int:
        return len(self.paradas)

    def __str__(self) -> str:
        return f"Ruta {self.nombre}: {self.origen} → {self.destino} ({self.total_paradas()} paradas)"
