
import math
from models.bus import Bus, Coordenada
from models.parada import Parada


VELOCIDAD_PROMEDIO_KMH = 25.0  
TIEMPO_PARADA_SEG = 20          

#Distancia en km entre dos coordenadas geográficas.
def _haversine(c1: Coordenada, c2: Coordenada) -> float:
    R = 6371.0
    lat1, lon1 = math.radians(c1.latitud), math.radians(c1.longitud)
    lat2, lon2 = math.radians(c2.latitud), math.radians(c2.longitud)
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return R * 2 * math.asin(math.sqrt(a))


class ServicioETA:
    def __init__(self, servicio_gps):
        self._gps = servicio_gps

    def calcular_eta(self, bus: Bus, parada: Parada) -> dict:
        distancia = _haversine(bus.posicion_actual, parada.coordenada)
        horas = distancia / VELOCIDAD_PROMEDIO_KMH
        minutos = horas * 60

        if minutos < 1:
            descripcion = "Llegando ahora"
        elif minutos < 2:
            descripcion = "~1 minuto"
        else:
            descripcion = f"~{int(minutos)} minutos"

        return {
            "distancia_km": round(distancia, 3),
            "minutos": round(minutos, 1),
            "descripcion": descripcion,
        }

    def eta_para_parada(self, nombre_parada: str, nombre_ruta: str) -> list:
        resultados = []
        buses_ruta = self._gps.obtener_buses_por_ruta(nombre_ruta)
        parada_obj = None
        for ruta in self._gps.rutas.values():
            if ruta.nombre == nombre_ruta:
                for p in ruta.paradas:
                    if p.nombre == nombre_parada:
                        parada_obj = p
                        break
        if not parada_obj:
            return resultados
        for bus in buses_ruta:
            eta = self.calcular_eta(bus, parada_obj)
            resultados.append({"bus": bus, "eta": eta})


        def obtener_minutos(elemento):
            return elemento["eta"]["minutos"]

        resultados.sort(key=obtener_minutos)
        return resultados
