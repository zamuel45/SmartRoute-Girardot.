
import sqlite3
import hashlib
import os

RUTA_DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "smartroute.db")


def _conectar():
    import database.base_datos as _modulo_actual
    conexion = sqlite3.connect(_modulo_actual.RUTA_DB)
# row_factory hace que las filas se lean como diccionarios
    conexion.row_factory = sqlite3.Row
    return conexion


def _encriptar_clave(clave: str) -> str:
    return hashlib.sha256(clave.encode()).hexdigest()


def inicializar_base_datos():
    conexion = _conectar()
    cursor = conexion.cursor()

# Tabla principal de usuarios. El rol puede ser: 'pasajero', 'conductor' o 'administrador'
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre         TEXT    NOT NULL,
            correo         TEXT    NOT NULL UNIQUE,
            clave_hash     TEXT    NOT NULL,
            rol            TEXT    NOT NULL DEFAULT 'pasajero',
            fecha_registro TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
        )
    """)

# Tabla de asignaciones: qué ruta opera cada conductor
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS asignaciones (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            conductor_id     INTEGER NOT NULL,
            ruta_nombre      TEXT    NOT NULL,
            fecha_asignacion TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
            activa           INTEGER NOT NULL DEFAULT 1,
            FOREIGN KEY (conductor_id) REFERENCES usuarios(id)
        )
    """)

# Crear un administrador por defecto si no existe ninguno todavía
    cursor.execute("SELECT COUNT(*) as total FROM usuarios WHERE rol = 'administrador'")
    fila = cursor.fetchone()
    if fila["total"] == 0:
        cursor.execute("""
            INSERT INTO usuarios (nombre, correo, clave_hash, rol)
            VALUES (?, ?, ?, ?)
        """, (
            "Administrador",
            "admin@smartroute.co",
            _encriptar_clave("admin123"),
            "administrador"
        ))

    conexion.commit()
    conexion.close()


#Operaciones de Usuarios 

def registrar_usuario(nombre: str, correo: str, clave: str, rol: str) -> dict:
    roles_permitidos = ["pasajero", "conductor", "administrador"]
    if rol not in roles_permitidos:
        return {"ok": False, "mensaje": "Rol no válido."}

    conexion = _conectar()
    cursor = conexion.cursor()
    try:
        cursor.execute("""
            INSERT INTO usuarios (nombre, correo, clave_hash, rol)
            VALUES (?, ?, ?, ?)
        """, (nombre.strip(), correo.strip().lower(), _encriptar_clave(clave), rol))
        conexion.commit()
        return {"ok": True, "mensaje": "Usuario registrado correctamente."}
    except sqlite3.IntegrityError:
# Ocurre cuando el correo ya existe (columna UNIQUE)
        return {"ok": False, "mensaje": "Ese correo ya está registrado."}
    finally:
        conexion.close()


def iniciar_sesion(correo: str, clave: str) -> dict:
    conexion = _conectar()
    cursor = conexion.cursor()

    cursor.execute("""
        SELECT id, nombre, correo, rol
        FROM usuarios
        WHERE correo = ? AND clave_hash = ?
    """, (correo.strip().lower(), _encriptar_clave(clave)))

    fila = cursor.fetchone()
    conexion.close()

    if fila is None:
        return {"ok": False, "mensaje": "Correo o contraseña incorrectos.", "usuario": None}

    usuario = {
        "id":     fila["id"],
        "nombre": fila["nombre"],
        "correo": fila["correo"],
        "rol":    fila["rol"],
    }
    return {"ok": True, "mensaje": "Bienvenido.", "usuario": usuario}


def obtener_todos_los_usuarios() -> list:
    conexion = _conectar()
    cursor = conexion.cursor()
    cursor.execute("""
        SELECT id, nombre, correo, rol, fecha_registro
        FROM usuarios
        ORDER BY rol, nombre
    """)
    filas = cursor.fetchall()
    conexion.close()

    usuarios = []
    for fila in filas:
        usuarios.append({
            "id":             fila["id"],
            "nombre":         fila["nombre"],
            "correo":         fila["correo"],
            "rol":            fila["rol"],
            "fecha_registro": fila["fecha_registro"],
        })
    return usuarios


def obtener_conductores() -> list:
    conexion = _conectar()
    cursor = conexion.cursor()
    cursor.execute("""
        SELECT id, nombre, correo
        FROM usuarios
        WHERE rol = 'conductor'
        ORDER BY nombre
    """)
    filas = cursor.fetchall()
    conexion.close()

    conductores = []
    for fila in filas:
        conductores.append({
            "id":     fila["id"],
            "nombre": fila["nombre"],
            "correo": fila["correo"],
        })
    return conductores


def eliminar_usuario(usuario_id: int) -> dict:
    conexion = _conectar()
    cursor = conexion.cursor()
    try:
        cursor.execute("DELETE FROM usuarios WHERE id = ?", (usuario_id,))
        conexion.commit()
        if cursor.rowcount == 0:
            return {"ok": False, "mensaje": "Usuario no encontrado."}
        return {"ok": True, "mensaje": "Usuario eliminado."}
    finally:
        conexion.close()


#Operaciones de Asignaciones 

def asignar_ruta(conductor_id: int, ruta_nombre: str) -> dict:

    conexion = _conectar()
    cursor = conexion.cursor()

#Desactivar asignación anterior si existe
    cursor.execute("""
        UPDATE asignaciones SET activa = 0
        WHERE conductor_id = ? AND activa = 1
    """, (conductor_id,))

#Crear la nueva asignación
    cursor.execute("""
        INSERT INTO asignaciones (conductor_id, ruta_nombre, activa)
        VALUES (?, ?, 1)
    """, (conductor_id, ruta_nombre))

    conexion.commit()
    conexion.close()
    return {"ok": True, "mensaje": f"Ruta '{ruta_nombre}' asignada correctamente."}


def obtener_ruta_conductor(conductor_id: int):
    conexion = _conectar()
    cursor = conexion.cursor()
    cursor.execute("""
        SELECT ruta_nombre FROM asignaciones
        WHERE conductor_id = ? AND activa = 1
        ORDER BY id DESC LIMIT 1
    """, (conductor_id,))
    fila = cursor.fetchone()
    conexion.close()

    if fila is None:
        return None
    return fila["ruta_nombre"]


def obtener_asignaciones_activas() -> list:
    conexion = _conectar()
    cursor = conexion.cursor()
    cursor.execute("""
        SELECT u.nombre AS conductor, a.ruta_nombre, a.fecha_asignacion
        FROM asignaciones a
        JOIN usuarios u ON u.id = a.conductor_id
        WHERE a.activa = 1
        ORDER BY u.nombre
    """)
    filas = cursor.fetchall()
    conexion.close()

    asignaciones = []
    for fila in filas:
        asignaciones.append({
            "conductor":        fila["conductor"],
            "ruta_nombre":      fila["ruta_nombre"],
            "fecha_asignacion": fila["fecha_asignacion"],
        })
    return asignaciones
