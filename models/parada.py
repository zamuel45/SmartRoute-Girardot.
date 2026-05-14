
from dataclasses import dataclass, field
from models.bus import Coordenada


@dataclass
class Parada:
    id_parada: str
    nombre: str
    coordenada: Coordenada
    rutas_que_pasan: list = field(default_factory=list)

    def __str__(self) -> str:
        return f"Parada {self.nombre} — Rutas: {', '.join(self.rutas_que_pasan)}"
