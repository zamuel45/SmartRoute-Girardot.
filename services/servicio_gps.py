

import random
import threading
import time
from models.bus import Bus, Coordenada, EstadoBus
from models.parada import Parada
from models.ruta import Ruta


# Rutas reales de Girardot (coordenadas aproximadas) 
RUTAS_DATA = {
    "R1": {
        "nombre": "Rápido El Carmen",
        "origen": "Terminal",
        "destino": "Acapulco",
        "color": "#00C9A7",
        "paradas": [
            ("P1-1", "Terminal Girardot",     4.3027, -74.8022),
            ("P1-2", "Calle 18 con Cra 9",   4.3045, -74.7998),
            ("P1-3", "Parque Principal",      4.3061, -74.7975),
            ("P1-4", "Hospital San Rafael",   4.3080, -74.7950),
            ("P1-5", "Av. Cedritos",          4.3099, -74.7930),
            ("P1-6", "Barrio Acapulco",       4.3118, -74.7910),
        ],
    },
    "R2": {
        "nombre": "Cootransgirardot",
        "origen": "Centro",
        "destino": "Arrayanes",
        "color": "#FF9F43",
        "paradas": [
            ("P2-1", "Plaza de Mercado",      4.3055, -74.8010),
            ("P2-2", "Cra 10 con Calle 20",   4.3040, -74.7985),
            ("P2-3", "Unidad Deportiva",       4.3025, -74.7960),
            ("P2-4", "Colegio INEM",           4.3008, -74.7940),
            ("P2-5", "Barrio Arrayanes",       4.2990, -74.7918),
        ],
    },
    "R3": {
        "nombre": "Circular Norte",
        "origen": "Espinal",
        "destino": "San Jorge",
        "color": "#5B8AF0",
        "paradas": [
            ("P3-1", "Entrada Espinal",        4.3070, -74.8040),
            ("P3-2", "Av. Panorama",           4.3085, -74.8015),
            ("P3-3", "Polideportivo",          4.3100, -74.7995),
            ("P3-4", "Barrio San Jorge",       4.3115, -74.7970),
        ],
    },
}


def _construir_rutas() -> dict:
    
    rutas = {}
    for id_ruta, data in RUTAS_DATA.items():
        paradas = []
        for p in data["paradas"]:
            nueva_parada = Parada(
                id_parada=p[0],
                nombre=p[1],
                coordenada=Coordenada(p[2], p[3]),
                rutas_que_pasan=[id_ruta],
            )
            paradas.append(nueva_parada)

        rutas[id_ruta] = Ruta(
            id_ruta=id_ruta,
            nombre=data["nombre"],
            origen=data["origen"],
            destino=data["destino"],
            paradas=paradas,
            color_hex=data["color"],
        )
    return rutas


def _construir_buses(rutas: dict) -> dict:

    buses = {}
    placas = ["GIR-001", "GIR-002", "GIR-003", "GIR-004", "GIR-005","GIR-006"]
    idx = 0
    for id_ruta, ruta in rutas.items():
        for _ in range(2):  
            parada_ini = ruta.paradas[0].coordenada
            bus = Bus(
                id_bus=f"B{idx+1}",
                placa=placas[idx % len(placas)],
                ruta=ruta.nombre,
                capacidad=40,
                posicion_actual=Coordenada(parada_ini.latitud, parada_ini.longitud),
                pasajeros_actuales=random.randint(5, 35),
            )
            buses[bus.id_bus] = bus
            idx += 1
    return buses


class ServicioGPS:
    def __init__(self):
        self.rutas: dict = _construir_rutas()
        self.buses: dict = _construir_buses(self.rutas)
        self._indices: dict = {bid: 0 for bid in self.buses}  
        self._activo: bool = False
        self._hilo: threading.Thread | None = None
        self._callbacks: list = []       

#Suscripción 
    def suscribir(self, callback) -> None:
        self._callbacks.append(callback)

    def _notificar(self) -> None:
        for cb in self._callbacks:
            try:
                cb(self.buses)
            except Exception:
                pass

#Simulación 
    def _avanzar_bus(self, bus: Bus) -> None:
        ruta_obj = None
        for r in self.rutas.values():
            if r.nombre == bus.ruta:
                ruta_obj = r
                break 

        if not ruta_obj:
            return
        paradas = ruta_obj.paradas
        idx = self._indices[bus.id_bus]
        siguiente = (idx + 1) % len(paradas)
        self._indices[bus.id_bus] = siguiente
        destino = paradas[siguiente].coordenada
# Interpola suavemente + pequeño ruido GPS
        lat = bus.posicion_actual.latitud  + (destino.latitud  - bus.posicion_actual.latitud)  * 0.35 + random.uniform(-0.0001, 0.0001)
        lon = bus.posicion_actual.longitud + (destino.longitud - bus.posicion_actual.longitud) * 0.35 + random.uniform(-0.0001, 0.0001)
        bus.actualizar_posicion(lat, lon)
        bus.pasajeros_actuales = max(0, min(bus.capacidad, bus.pasajeros_actuales + random.randint(-3, 3)))

    def _loop(self) -> None:
        while self._activo:
            for bus in self.buses.values():
                if bus.esta_disponible():
                    self._avanzar_bus(bus)
            self._notificar()
            time.sleep(3)

    def iniciar(self) -> None:
        if not self._activo:
            self._activo = True
            self._hilo = threading.Thread(target=self._loop, daemon=True)
            self._hilo.start()

    def detener(self) -> None:
        self._activo = False

    def obtener_buses_por_ruta(self, nombre_ruta: str) -> list:
        resultado = []
        for b in self.buses.values():
            if b.ruta == nombre_ruta:
                resultado.append(b)
        return resultado

    def obtener_buses_activos(self) -> list:
        resultado = []
        for b in self.buses.values():
            if b.esta_disponible():
                resultado.append(b)
        return resultado
