
import sys
import os
import sqlite3

# Aseguramos que Python encuentre los módulos del proyecto
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from models.bus    import Bus, Coordenada, EstadoBus
from models.parada import Parada
from models.ruta   import Ruta
from services.servicio_gps import ServicioGPS
from services.servicio_eta import ServicioETA

# Usamos una base de datos temporal solo para los tests
import database.base_datos as bd
import tempfile

_DB_TEMP_PATH = os.path.join(tempfile.gettempdir(), "smartroute_test.db")


def _init_bd():
# Borramos el archivo temporal si ya existía de un test anterior
    if os.path.exists(_DB_TEMP_PATH):
        os.remove(_DB_TEMP_PATH)
    bd.RUTA_DB = _DB_TEMP_PATH
    bd.inicializar_base_datos()


#Tests de modelos

def test_coordenada():
    c = Coordenada(latitud=4.3027, longitud=-74.8022)
    assert c.latitud == 4.3027
    assert c.longitud == -74.8022
    print("OK test_coordenada")


def test_bus_creacion():
    bus = Bus(
        id_bus="B1",
        placa="GIR-001",
        ruta="Rápido El Carmen",
        capacidad=40,
        posicion_actual=Coordenada(4.3027, -74.8022),
        pasajeros_actuales=20,
    )
    assert bus.capacidad == 40
    assert bus.pasajeros_actuales == 20
    assert bus.esta_disponible() is True
    print("OK test_bus_creacion")


def test_bus_ocupacion():
    bus = Bus(
        id_bus="B2", placa="GIR-002", ruta="Circular Norte", capacidad=40,
        posicion_actual=Coordenada(4.30, -74.80), pasajeros_actuales=20,
    )
    pct = bus.calcular_ocupacion()
    assert pct == 50.0, f"Esperaba 50.0 pero obtuve {pct}"
    print("OK test_bus_ocupacion")


def test_bus_actualizar_posicion():
    bus = Bus(
        id_bus="B3", placa="GIR-003", ruta="Cootransgirardot", capacidad=40,
        posicion_actual=Coordenada(4.30, -74.80),
    )
    bus.actualizar_posicion(4.31, -74.79)
    assert bus.posicion_actual.latitud == 4.31
    print("OK test_bus_actualizar_posicion")


def test_parada():
    p = Parada(
        id_parada="P1",
        nombre="Terminal Girardot",
        coordenada=Coordenada(4.3027, -74.8022),
        rutas_que_pasan=["R1"],
    )
    assert p.nombre == "Terminal Girardot"
    assert "R1" in p.rutas_que_pasan
    print("OK test_parada")


def test_ruta():
    p1 = Parada("P1", "Inicio", Coordenada(4.30, -74.80), ["R1"])
    p2 = Parada("P2", "Final",  Coordenada(4.31, -74.79), ["R1"])
    r = Ruta(id_ruta="R1", nombre="Rápido El Carmen",
             origen="Terminal", destino="Acapulco", paradas=[p1, p2])
    assert r.total_paradas() == 2
    print("OK test_ruta")


#Tests de servicios

def test_servicio_gps_creacion():
    gps = ServicioGPS()
    assert len(gps.rutas) == 3
    assert len(gps.buses) == 6
    print("OK test_servicio_gps_creacion")


def test_servicio_gps_buses_por_ruta():
    gps = ServicioGPS()
    primera_ruta = list(gps.rutas.values())[0].nombre
    buses = gps.obtener_buses_por_ruta(primera_ruta)
    assert len(buses) == 2
    print("OK test_servicio_gps_buses_por_ruta")


def test_servicio_gps_buses_activos():
    gps = ServicioGPS()
    activos = gps.obtener_buses_activos()
    assert len(activos) == 6
    print("OK test_servicio_gps_buses_activos")


def test_servicio_eta():
    gps = ServicioGPS()
    eta = ServicioETA(gps)
    bus = list(gps.buses.values())[0]
    ruta = list(gps.rutas.values())[0]
    resultado = eta.calcular_eta(bus, ruta.paradas[0])
    assert "distancia_km" in resultado
    assert "minutos" in resultado
    assert resultado["distancia_km"] >= 0
    print("OK test_servicio_eta")


#Tests de base de datos

def test_registro_y_login():
    _init_bd()
    res = bd.registrar_usuario("Juan Pérez", "juan@test.co", "clave123", "pasajero")
    assert res["ok"] is True, res["mensaje"]

    login = bd.iniciar_sesion("juan@test.co", "clave123")
    assert login["ok"] is True
    assert login["usuario"]["nombre"] == "Juan Pérez"
    assert login["usuario"]["rol"] == "pasajero"
    print("OK test_registro_y_login")


def test_login_clave_incorrecta():
    _init_bd()
    bd.registrar_usuario("Ana Torres", "ana@test.co", "correcta", "pasajero")
    login = bd.iniciar_sesion("ana@test.co", "incorrecta")
    assert login["ok"] is False
    print("OK test_login_clave_incorrecta")


def test_correo_duplicado():
    _init_bd()
    bd.registrar_usuario("Usuario A", "duplicado@test.co", "clave1", "pasajero")
    res2 = bd.registrar_usuario("Usuario B", "duplicado@test.co", "clave2", "conductor")
    assert res2["ok"] is False
    print("OK test_correo_duplicado")


def test_asignacion_ruta():
    _init_bd()
    bd.registrar_usuario("Carlos López", "carlos@test.co", "clave123", "conductor")
    login = bd.iniciar_sesion("carlos@test.co", "clave123")
    conductor_id = login["usuario"]["id"]

    res = bd.asignar_ruta(conductor_id, "Rápido El Carmen")
    assert res["ok"] is True

    ruta = bd.obtener_ruta_conductor(conductor_id)
    assert ruta == "Rápido El Carmen"
    print("OK test_asignacion_ruta")


def test_asignacion_ruta_cambio():
    _init_bd()
    bd.registrar_usuario("Pedro Gómez", "pedro@test.co", "clave123", "conductor")
    login = bd.iniciar_sesion("pedro@test.co", "clave123")
    cid = login["usuario"]["id"]

    bd.asignar_ruta(cid, "Rápido El Carmen")
    bd.asignar_ruta(cid, "Circular Norte")   # cambia la ruta
    ruta = bd.obtener_ruta_conductor(cid)
    assert ruta == "Circular Norte", f"Esperaba 'Circular Norte' pero obtuve '{ruta}'"
    print("OK test_asignacion_ruta_cambio")


def test_eliminar_usuario():
    _init_bd()
    bd.registrar_usuario("Temp User", "temp@test.co", "clave123", "pasajero")
    login = bd.iniciar_sesion("temp@test.co", "clave123")
    uid = login["usuario"]["id"]

    res = bd.eliminar_usuario(uid)
    assert res["ok"] is True

    login2 = bd.iniciar_sesion("temp@test.co", "clave123")
    assert login2["ok"] is False
    print("OK test_eliminar_usuario")


def test_admin_por_defecto():
    _init_bd()
    login = bd.iniciar_sesion("admin@smartroute.co", "admin123")
    assert login["ok"] is True
    assert login["usuario"]["rol"] == "administrador"
    print("OK test_admin_por_defecto")


# ── Ejecutar todos ────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("\n=== SmartRoute v3 — Tests ===\n")
    test_coordenada()
    test_bus_creacion()
    test_bus_ocupacion()
    test_bus_actualizar_posicion()
    test_parada()
    test_ruta()
    test_servicio_gps_creacion()
    test_servicio_gps_buses_por_ruta()
    test_servicio_gps_buses_activos()
    test_servicio_eta()
    test_registro_y_login()
    test_login_clave_incorrecta()
    test_correo_duplicado()
    test_asignacion_ruta()
    test_asignacion_ruta_cambio()
    test_eliminar_usuario()
    test_admin_por_defecto()
    print("\n Todos los tests pasaron correctamente.\n")
