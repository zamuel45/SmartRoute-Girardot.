# SmartRoute — Girardot 

**Sistema de Optimización del Transporte Público Urbano**  
Proyecto de Tercer Semestre · Programación Orientada a Objetos · Python 3.10

---

## Descripción

SmartRoute es una aplicación de escritorio desarrollada con Python y Flet que simula y optimiza el transporte público de la ciudad de **Girardot, Cundinamarca**. Permite a pasajeros, conductores y administradores interactuar con el sistema a través de paneles personalizados según su rol, con datos que se persisten en una base de datos SQLite local.

---

## Funcionalidades principales

| # | Funcionalidad | Descripción |
|---|---|---|
| F1 | **Rutas y paradas simuladas de Girardot** | Permite construir y visualizar las rutas de los buses rutas predefinidas con coordenadas aproximadas de Girardot. Hay 3 rutas disponibles: Rápido El Carmen, Cootransgirardot y Circular Norte con sus respectivas paradas cada una. |
| F2 | **Simulación de Rastreo GPS en tiempo real** | Los buses se mueven automáticamente de manera simulada cada 3 segundos entre las paradas de su ruta. El mapa se actualiza en vivo y también cuenta con un botón de refresco manual y con un botón para ver el mapa de Girardot en la web. |
| F3 | **Simulación de Tiempo estimado de llegada (ETA)** | Calcula la distancia real entre un bus y una parada usando la fórmula de Haversine, y estima el tiempo de llegada en minutos según la velocidad promedio urbana. |
| F4 | **Asignación de rutas a conductores** | El administrador puede asignar una ruta a un conductor. El administrador selecciona: un conductor y una ruta. Después le asigna una ruta. si el conductor ya tenía una ruta asignada, el sistema primero desactiva la asignación anterior. Luego crea una nueva asignación activa. Esto permite mantener un historial de cambios de ruta. |
| F5 | **Consulta de ruta asignada** | El administrador puede consultar qué ruta tiene asignada actualmente un conductor. Esta funcionalidad se usa especialmente en el panel del conductor. Si el conductor no tiene ruta asignada, la app muestra: Sin ruta asignada. Contacta al administrador. |

---

## Rutas simuladas

| ID | Nombre | Origen | Destino | Paradas |
|---|---|---|---|---|
| R1 | Rápido El Carmen | Terminal Girardot | Barrio Acapulco | 6 |
| R2 | Cootransgirardot | Plaza de Mercado | Barrio Arrayanes | 5 |
| R3 | Circular Norte | Entrada Espinal | Barrio San Jorge | 4 |

Cada ruta tiene **2 buses asignados** al iniciar la aplicación (6 buses en total).

---

## Roles de usuario

###  Pasajero
- Ve el mapa completo con todas las rutas y buses en tiempo real.
- Puede filtrar los buses por ruta desde un menú desplegable.
- Ve el ETA de cada bus hacia la primera parada de la ruta.
- Botón **Actualizar mapa** para forzar un ciclo de movimiento al instante.

###  Conductor
- Ve únicamente su ruta asignada en el mapa.
- Visualiza los buses de su ruta y su ETA.
- Ve la lista ordenada de paradas de su ruta.
- Si no tiene ruta asignada, el sistema lo notifica con un mensaje.
- Botón **Actualizar mapa** disponible.

###  Administrador
- **Pestaña Usuarios:** lista completa de todos los usuarios registrados con opción de eliminar.
- **Pestaña Asignar Rutas:** selecciona un conductor y le asigna una ruta activa.
- **Pestaña Asignaciones:** visualiza qué conductor opera cada ruta en este momento.
- **Pestaña Mapa:** mapa general en tiempo real con botón **Actualizar mapa**.

---

## Estructura del proyecto

```
SmartRoute_Girardot/
│
├── main.py                     # Punto de entrada. Interfaz gráfica completa.
│
├── models/                     # Clases que representan las "cosas" del mundo real
│   ├── bus.py                  # Clase Bus, Coordenada y EstadoBus
│   ├── parada.py               # Clase Parada
│   └── ruta.py                 # Clase Ruta
│
├── services/                   # Servicios que hacen el trabajo de cálculo
│   ├── servicio_gps.py         # F1: Simulación GPS en tiempo real (hilo en segundo plano)
│   └── servicio_eta.py         # F2: Cálculo de ETA con fórmula Haversine
│
├── database/                   # Persistencia de datos
│   └── base_datos.py           # F3: Todas las operaciones SQLite (usuarios, asignaciones)
│
├── tests/
│   └── test_smartroute.py      # Pruebas automáticas de modelos, servicios y base de datos
│
└── requirements.txt            # Dependencias del proyecto
```

---

## Requisitos

| Requisito | Versión |
|---|---|
| Python | 3.10.x |
| Flet | 0.84. |

> **Nota:** la versión de Flet en `requirements.txt` es `0.84.`y el código es compatible con la interfaz de **Flet 0.84** que se instala en el entorno de escritorio Windows. Si se instala desde `requirements.txt`, usar el comando de abajo.

---

## Instalación y ejecución

### 1. Clonar o descomprimir el proyecto

```bash
# Si se descargó como .zip, descomprimirlo y entrar a la carpeta
cd SmartRoute_Girardot
```

### 2. (Opcional) Crear un entorno virtual

```bash
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # macOS / Linux
```

### 3. Instalar dependencias

```bash
pip install flet
```

### 4. Ejecutar la aplicación

```bash
python main.py
```

La base de datos `smartroute.db` se crea automáticamente en la carpeta `database/` la primera vez que se ejecuta la aplicación.

---

## Credenciales del administrador por defecto

Al ejecutar la aplicación por primera vez se crea automáticamente un administrador con estas credenciales:

| Campo | Valor |
|---|---|
| Correo | `admin@smartroute.co` |
| Contraseña | `admin123` |

> Se recomienda cambiar la contraseña después del primer acceso registrando un nuevo administrador desde el código si se despliega en producción.

---

## Base de datos

La persistencia se maneja con **SQLite** a través del módulo estándar de Python `sqlite3`. No se requiere instalar ningún servidor de base de datos.

### Tabla `usuarios`

| Columna | Tipo | Descripción |
|---|---|---|
| `id` | INTEGER | Clave primaria autoincremental |
| `nombre` | TEXT | Nombre completo del usuario |
| `correo` | TEXT | Correo electrónico (único) |
| `clave_hash` | TEXT | Contraseña cifrada con SHA-256 |
| `rol` | TEXT | `'pasajero'`, `'conductor'` o `'administrador'` |
| `fecha_registro` | TEXT | Fecha y hora de creación de la cuenta |

### Tabla `asignaciones`

| Columna | Tipo | Descripción |
|---|---|---|
| `id` | INTEGER | Clave primaria autoincremental |
| `conductor_id` | INTEGER | FK → `usuarios.id` |
| `ruta_nombre` | TEXT | Nombre de la ruta asignada |
| `fecha_asignacion` | TEXT | Fecha y hora de la asignación |
| `activa` | INTEGER | `1` = vigente, `0` = histórico |

---

## Ejecutar los tests

```bash
python tests/test_smartroute.py
```

Los tests cubren:

- Creación y comportamiento de `Coordenada`, `Bus`, `Parada` y `Ruta`.
- `ServicioGPS`: construcción de rutas, buses y filtros.
- `ServicioETA`: cálculo de distancia y tiempo.
- `base_datos`: registro, login, contraseña incorrecta, correo duplicado, asignación de rutas, cambio de ruta, eliminación de usuarios y admin por defecto.

---

## Conceptos de POO aplicados

| Concepto | Dónde se aplica |
|---|---|
| **Clases y objetos** | `Bus`, `Parada`, `Ruta`, `Coordenada`, `ServicioGPS`, `ServicioETA` |
| **Encapsulamiento** | Atributos privados (`_activo`, `_callbacks`, `_indices`) en `ServicioGPS` |
| **@dataclass** | `Bus`, `Parada`, `Ruta`, `Coordenada` — genera `__init__` automáticamente |
| **field()** | Valores por defecto "vivos" como listas y `datetime.now` en `Bus` |
| **Enumeraciones** | `EstadoBus` con `EN_RUTA`, `DETENIDO`, `FUERA_SERVICIO` |
| **Patrón Observer** | `ServicioGPS.suscribir()` notifica a la UI cada vez que hay nuevas posiciones |
| **Separación de responsabilidades** | `models/` solo datos · `services/` solo lógica · `database/` solo persistencia · `main.py` solo UI |

---

## Autores

Proyecto universitario desarrollado por Zamuel Murcia y Leonardo Sánchez para la carrera: **Ingeniería de Software — Tercer Semestre**.  
Ciudad: Girardot, Cundinamarca, Colombia.

---

## Licencia

Proyecto académico. Uso educativo únicamente.
