
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class EstadoBus(Enum):
    EN_RUTA = "En ruta"
    DETENIDO = "Detenido"
    FUERA_SERVICIO = "Fuera de servicio"


@dataclass
class Coordenada:
    latitud: float
    longitud: float

    def __str__(self) -> str:
        return f"({self.latitud:.6f}, {self.longitud:.6f})"


@dataclass
class Bus:
    id_bus: str
    placa: str
    ruta: str
    capacidad: int
    posicion_actual: Coordenada
    estado: EstadoBus = EstadoBus.EN_RUTA
    pasajeros_actuales: int = 0
    ultima_actualizacion: datetime = field(default_factory=datetime.now)

    def actualizar_posicion(self, nueva_lat: float, nueva_lon: float) -> None:
        self.posicion_actual = Coordenada(nueva_lat, nueva_lon)
        self.ultima_actualizacion = datetime.now()

    def calcular_ocupacion(self) -> float:
        if self.capacidad == 0:
            return 0.0
        return (self.pasajeros_actuales / self.capacidad) * 100

    def esta_disponible(self) -> bool:
        return self.estado == EstadoBus.EN_RUTA

    def __str__(self) -> str:
        return f"Bus {self.placa} | Ruta: {self.ruta} | Estado: {self.estado.value}"
