

import flet as ft
import flet.canvas as cv
import webbrowser
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from services.servicio_gps import ServicioGPS
from services.servicio_eta import ServicioETA
from database.base_datos import (
    inicializar_base_datos,
    registrar_usuario,
    iniciar_sesion,
    obtener_todos_los_usuarios,
    obtener_conductores,
    eliminar_usuario,
    asignar_ruta,
    obtener_ruta_conductor,
    obtener_asignaciones_activas,
)

# Constantes de paleta de colores
BG     = "#0D1B2A"
CARD   = "#162032"
BORDER = "#1E3048"
TEAL   = "#00C9A7"
ORANGE = "#FF9F43"
BLUE   = "#5B8AF0"
RED    = "#E74C3C"
TXT    = "#FFFFFF"
TXT2   = "#A8BACA"
GREEN  = "#2ECC71"

# Proyección geográfica que se convierten a píxeles 
LAT_MIN, LAT_MAX = 4.295, 4.318
LON_MIN, LON_MAX = -74.810, -74.785
MAP_W, MAP_H = 620, 370


def geo_a_px(lat: float, lon: float) -> tuple:
    x = (lon - LON_MIN) / (LON_MAX - LON_MIN) * MAP_W
    y = MAP_H - (lat - LAT_MIN) / (LAT_MAX - LAT_MIN) * MAP_H
    return round(x), round(y)


def color_de_ruta(nombre: str, rutas: dict) -> str:
    for r in rutas.values():
        if r.nombre == nombre:
            return r.color_hex
    return TEAL


#Canvas del mapa
def construir_mapa(gps: ServicioGPS) -> tuple:
    shapes = []

    def fondo():
        shapes.append(cv.Fill(ft.Paint(color="#0A1628")))
        for i in range(0, MAP_W, 55):
            shapes.append(cv.Line(i, 0, i, MAP_H,
                ft.Paint(color="#142030", stroke_width=0.5)))
        for j in range(0, MAP_H, 40):
            shapes.append(cv.Line(0, j, MAP_W, j,
                ft.Paint(color="#142030", stroke_width=0.5)))

    def dibujar_rutas(filtro_ruta=None):
        for ruta in gps.rutas.values():
            if filtro_ruta and ruta.nombre != filtro_ruta:
                continue
            ps = ruta.paradas
            for k in range(len(ps) - 1):
                x1, y1 = geo_a_px(ps[k].coordenada.latitud, ps[k].coordenada.longitud)
                x2, y2 = geo_a_px(ps[k+1].coordenada.latitud, ps[k+1].coordenada.longitud)
                shapes.append(cv.Line(x1, y1, x2, y2,
                    ft.Paint(color=ruta.color_hex, stroke_width=2.5)))
            for p in ps:
                px, py = geo_a_px(p.coordenada.latitud, p.coordenada.longitud)
                shapes.append(cv.Circle(px, py, 5,
                    ft.Paint(color=ruta.color_hex, style=ft.PaintingStyle.FILL)))
                shapes.append(cv.Circle(px, py, 5,
                    ft.Paint(color="#FFFFFF", stroke_width=1,
                             style=ft.PaintingStyle.STROKE)))

    def dibujar_buses(buses_dict: dict, filtro_ruta=None):
        for bus in buses_dict.values():
            if filtro_ruta and bus.ruta != filtro_ruta:
                continue
            color = color_de_ruta(bus.ruta, gps.rutas)
            bx, by = geo_a_px(bus.posicion_actual.latitud,
                               bus.posicion_actual.longitud)
            shapes.append(cv.Circle(bx + 2, by + 2, 11,
                ft.Paint(color="#00000055", style=ft.PaintingStyle.FILL)))
            shapes.append(cv.Circle(bx, by, 11,
                ft.Paint(color=color, style=ft.PaintingStyle.FILL)))
            shapes.append(cv.Circle(bx, by, 11,
                ft.Paint(color="#FFFFFF", stroke_width=1.5,
                         style=ft.PaintingStyle.STROKE)))
            shapes.append(cv.Circle(bx, by, 4,
                ft.Paint(color="#0D1B2A", style=ft.PaintingStyle.FILL)))

    fondo()
    dibujar_rutas()
    dibujar_buses(gps.buses)

    canvas = cv.Canvas(shapes=shapes, width=MAP_W, height=MAP_H)

    def actualizar(buses_dict: dict, filtro_ruta=None):
        shapes.clear()
        fondo()
        dibujar_rutas(filtro_ruta)
        dibujar_buses(buses_dict, filtro_ruta)
        canvas.shapes = shapes
        try:
            canvas.update()
        except Exception:
            pass

    return canvas, actualizar


# Tarjeta de bus (sin ocupación)
def bus_card(bus, eta_txt: str = "") -> ft.Container:
    controles = [
        ft.Row([
            ft.Icon(ft.Icons.DIRECTIONS_BUS, color=ft.Colors.WHITE, size=30),
            ft.Text(bus.placa, size=11, weight=ft.FontWeight.BOLD,
                    color=TXT, expand=True),
            ft.Container(
                ft.Text(bus.ruta, size=8, color=BG, weight=ft.FontWeight.BOLD),
                bgcolor=color_de_ruta_simple(bus.ruta),
                border_radius=4,
                padding=ft.Padding(left=6, right=6, top=2, bottom=2),
            ),
        ]),
    ]
    if eta_txt:
        controles.append(ft.Text(eta_txt, size=9, color=TEAL))
    return ft.Container(
        content=ft.Column(controles, spacing=4, tight=True),
        bgcolor=CARD,
        border=ft.Border.all(1, BORDER),
        border_radius=8,
        padding=ft.Padding(left=9, right=9, top=9, bottom=9),
    )


def color_de_ruta_simple(nombre: str) -> str:
    colores = {
        "Rápido El Carmen": TEAL,
        "Cootransgirardot": ORANGE,
        "Circular Norte":   BLUE,
    }
    return colores.get(nombre, TEAL)


# 
#  Pestañas/ pantallas
# 
def pantalla_login(page: ft.Page, gps: ServicioGPS, eta: ServicioETA):
    page.clean()
    page.bgcolor = BG

#formulario inicio sesion
    campo_correo = ft.TextField(
        label="Correo electrónico",
        border_color=BORDER,
        focused_border_color=TEAL,
        color=TXT,
        bgcolor=CARD,
        label_style=ft.TextStyle(color=TXT2),
        width=320,
    )
    campo_clave     = ft.TextField(
        label="Contraseña",
        password=True,
        can_reveal_password=True,
        border_color=BORDER,
        focused_border_color=TEAL,
        color=TXT,
        bgcolor=CARD,
        label_style=ft.TextStyle(color=TXT2),
        width=320,
    )
    texto_error     = ft.Text("", color=RED, size=12, text_align=ft.TextAlign.CENTER)
    texto_exito     = ft.Text("", color=GREEN, size=12, text_align=ft.TextAlign.CENTER)

#Registro formulario
    reg_nombre  = ft.TextField(
        label="Nombre completo",
        border_color=BORDER, focused_border_color=TEAL,
        color=TXT, bgcolor=CARD, label_style=ft.TextStyle(color=TXT2), width=320,
    )
    reg_correo  = ft.TextField(
        label="Correo electrónico",
        border_color=BORDER, focused_border_color=TEAL,
        color=TXT, bgcolor=CARD, label_style=ft.TextStyle(color=TXT2), width=320,
    )
    reg_clave   = ft.TextField(
        label="Contraseña",
        password=True, can_reveal_password=True,
        border_color=BORDER, focused_border_color=TEAL,
        color=TXT, bgcolor=CARD, label_style=ft.TextStyle(color=TXT2), width=320,
    )
    reg_rol     = ft.Dropdown(
        label="Tipo de cuenta",
        options=[
            ft.dropdown.Option(
                "pasajero",  
                "Pasajero",
                style=ft.ButtonStyle(color=BG),
            ),
            ft.dropdown.Option(
                "conductor", 
                "Conductor",
                style=ft.ButtonStyle(color= BG),
            ),
        ],
        value="pasajero",
        bgcolor=TXT, color=TXT, border_color=BORDER,
        focused_border_color=TEAL, width=320,
        label_style=ft.TextStyle(color=TXT2),
    )
    reg_error   = ft.Text("", color=RED,   size=12, text_align=ft.TextAlign.CENTER)
    reg_exito   = ft.Text("", color=GREEN, size=12, text_align=ft.TextAlign.CENTER)

    # Vista activa: "login" o "registro"
    vista_actual = ["login"]

    contenido = ft.Column([], horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                          spacing=0)

    def construir_vista_login():
        texto_error.value = ""
        texto_exito.value = ""
        return [
            ft.Text("Iniciar sesión", size=18, color=TXT,
                    weight=ft.FontWeight.BOLD,
                    text_align=ft.TextAlign.CENTER),
            ft.Container(height=18),
            campo_correo,
            ft.Container(height=10),
            campo_clave,
            ft.Container(height=6),
            texto_error,
            texto_exito,
            ft.Container(height=10),
            ft.ElevatedButton(
                "Ingresar",
                on_click=on_login,
                bgcolor=TEAL,
                color=BG,
                width=320,
                style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8)),
            ),
            ft.Container(height=12),
            ft.TextButton(
                "¿No tienes cuenta? Regístrate aquí",
                on_click=lambda e: cambiar_vista("registro"),
                style=ft.ButtonStyle(color=TEAL),
            ),
        ]

    def construir_vista_registro():
        reg_error.value = ""
        reg_exito.value = ""
        return [
            ft.Text("Crear cuenta", size=18, color=TXT,
                    weight=ft.FontWeight.BOLD,
                    text_align=ft.TextAlign.CENTER),
            ft.Container(height=18),
            reg_nombre,
            ft.Container(height=10),
            reg_correo,
            ft.Container(height=10),
            reg_clave,
            ft.Container(height=10),
            reg_rol,
            ft.Container(height=6),
            reg_error,
            reg_exito,
            ft.Container(height=10),
            ft.ElevatedButton(
                "Registrarse",
                on_click=on_registro,
                bgcolor=TEAL,
                color=BG,
                width=320,
                style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8)),
            ),
            ft.Container(height=12),
            ft.TextButton(
                "¿Ya tienes cuenta? Inicia sesión",
                on_click=lambda e: cambiar_vista("login"),
                style=ft.ButtonStyle(color=TEAL),
            ),
        ]

    def cambiar_vista(nueva_vista: str):
        vista_actual[0] = nueva_vista
        if nueva_vista == "login":
            contenido.controls = construir_vista_login()
        else:
            contenido.controls = construir_vista_registro()
        page.update()

#Lógica de Login
    def on_login(e):
        texto_error.value = ""
        texto_exito.value = ""
        correo = campo_correo.value.strip()
        clave  = campo_clave.value

        if not correo or not clave:
            texto_error.value = "Por favor completa todos los campos."
            page.update()
            return

        resultado = iniciar_sesion(correo, clave)
        if not resultado["ok"]:
            texto_error.value = resultado["mensaje"]
            page.update()
            return

        usuario = resultado["usuario"]

        if usuario["rol"] == "administrador":
            pantalla_admin(page, gps, eta, usuario)
        elif usuario["rol"] == "conductor":
            pantalla_conductor(page, gps, eta, usuario)
        else:
            pantalla_pasajero(page, gps, eta, usuario)

#Lógica de Registro
    def on_registro(e):
        reg_error.value  = ""
        reg_exito.value  = ""
        nombre = reg_nombre.value.strip()
        correo = reg_correo.value.strip()
        clave  = reg_clave.value
        rol    = reg_rol.value

        if not nombre or not correo or not clave or not rol:
            reg_error.value = "Por favor completa todos los campos."
            page.update()
            return
        if len(clave) < 6:
            reg_error.value = "La contraseña debe tener al menos 6 caracteres."
            page.update()
            return

        resultado = registrar_usuario(nombre, correo, clave, rol)
        if not resultado["ok"]:
            reg_error.value = resultado["mensaje"]
        else:
            reg_exito.value = "Cuenta creada. Ya puedes iniciar sesión."
            reg_nombre.value = ""
            reg_correo.value = ""
            reg_clave.value  = ""

        page.update()

#Armar la pantalla
    contenido.controls = construir_vista_login()

    tarjeta = ft.Container(
        content=contenido,
        bgcolor=CARD,
        border=ft.Border.all(1, BORDER),
        border_radius=14,
        padding=ft.Padding(left=36, right=36, top=32, bottom=32),
        width=420,
    )

    page.add(
        ft.Column(
            [
                ft.Row(
                    [
                        ft.Column([
                            ft.Text("SmartRoute", size=26, color=TEAL,
                                    weight=ft.FontWeight.BOLD),
                            ft.Text("Optimización del Transporte Público — Girardot",
                                    size=11, color=TXT2),
                        ], spacing=2, tight=True),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                ),
                ft.Container(height=24),
                ft.Row([tarjeta], alignment=ft.MainAxisAlignment.CENTER),
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            expand=True,
        )
    )

#Ventana del pasajero
def pantalla_pasajero(page: ft.Page, gps: ServicioGPS, eta: ServicioETA, usuario: dict):
    page.clean()
    page.bgcolor = BG

    ruta_sel = [list(gps.rutas.values())[0].nombre]
    canvas_mapa, fn_update_mapa = construir_mapa(gps)
    lista_buses = ft.Column(scroll=ft.ScrollMode.AUTO, spacing=6, expand=True)

#Estadisticas
    s_activos = ft.Text("0", size=18, color=TEAL, weight=ft.FontWeight.BOLD)
    s_buses   = ft.Text("0", size=18, color=BLUE, weight=ft.FontWeight.BOLD)

    def stat_box(ico, titulo, widget,  color_icono):
        return ft.Container(
            ft.Column([
                ft.Row([ft.Icon(ico, size=13, color=color_icono),
                        ft.Text(titulo, size=8, color=TXT2)], spacing=4),
                widget,
            ], spacing=2, tight=True),
            bgcolor=CARD, border=ft.Border.all(1, BORDER),
            border_radius=8,
            padding=ft.Padding(left=12, right=12, top=10, bottom=10),
            expand=True,
        )

    stats_row = ft.Row([
        stat_box(ft.Icons.DIRECTIONS_BUS, "Buses activos", s_activos, ORANGE),
        stat_box(ft.Icons.LOCATION_ON, "Total buses",   s_buses, RED),
    ], spacing=6)

    def on_ruta_select(e):
        ruta_sel[0] = e.data
        refrescar_lista()

    opciones = []
    for r in gps.rutas.values():
        opciones.append(ft.dropdown.Option(r.nombre))

    dropdown = ft.Dropdown(
        label="Filtrar ruta",
        options=opciones,
        value=ruta_sel[0],
        bgcolor=TXT, color=ft.Colors.WHITE,
        border_color=BORDER, focused_border_color=TEAL,
        width=230,
        label_style=ft.TextStyle(color=TXT2),
        on_select=on_ruta_select,
    )

    def refrescar_lista():
        lista_buses.controls.clear()
        ruta = ruta_sel[0]
        filtrados = []
        for b in gps.buses.values():
            if b.ruta == ruta:
                filtrados.append(b)

        for b in filtrados:
            ruta_obj = None
            for r in gps.rutas.values():
                if r.nombre == ruta:
                    ruta_obj = r
                    break
            eta_txt = ""
            if ruta_obj and ruta_obj.paradas:
                res = eta.calcular_eta(b, ruta_obj.paradas[0])
                eta_txt = f"ETA parada inicial: {res['descripcion']} ({res['distancia_km']} km)"
            lista_buses.controls.append(bus_card(b, eta_txt))
        try:
            lista_buses.update()
        except Exception:
            pass

#hora de la última actualización del mapa
    lbl_ultima_act = ft.Text("", size=9, color=TXT2)

    def _actualizar_todo(buses: dict):
        from datetime import datetime
        s_activos.value = str(len(gps.obtener_buses_activos()))
        s_buses.value   = str(len(buses))
        fn_update_mapa(buses)
        refrescar_lista()
        lbl_ultima_act.value = f"Última act.: {datetime.now().strftime('%H:%M:%S')}"

    def on_gps_update(buses: dict):
# Callback automático del hilo GPS (cada 3 segundos)
        _actualizar_todo(buses)
        try:
            page.update()
        except Exception:
            pass

    def _refrescar_manual(e):
        for bus in gps.buses.values():
            if bus.esta_disponible():
                gps._avanzar_bus(bus)
        _actualizar_todo(gps.buses)
        try:
            page.update()
        except Exception:
            pass

# Botón de actualización manual del mapa
    btn_refrescar = ft.ElevatedButton(
        " Actualizar mapa",
        icon=ft.Icons.REFRESH,
        on_click=_refrescar_manual,
        bgcolor=CARD,
        color=TEAL,
        style=ft.ButtonStyle(
            shape=ft.RoundedRectangleBorder(radius=8),
            side=ft.BorderSide(1, TEAL),
        ),
    )

    gps.suscribir(on_gps_update)
    if not gps._activo:
        gps.iniciar()
    _actualizar_todo(gps.buses)

    def cerrar_sesion(e):
        gps._callbacks.clear()
        gps.detener()
# Crear nuevo GPS para la próxima sesión
        nuevo_gps = ServicioGPS()
        nuevo_eta = ServicioETA(nuevo_gps)
        pantalla_login(page, nuevo_gps, nuevo_eta)

    def abrir_osm(e):
        webbrowser.open("https://www.openstreetmap.org/#map=14/4.3055/-74.7985")

#Encabezado
    header = ft.Container(
        ft.Row([
            ft.Column([
                ft.Text("SmartRoute", size=20, color=TEAL, weight=ft.FontWeight.BOLD),
                ft.Text("Optimización del Transporte — Girardot", size=9, color=TXT2),
            ], spacing=0, tight=True),
            ft.Container(expand=True),
            ft.Container(
                content=ft.Row([
                    ft.Icon(ft.Icons.PERSON, color=GREEN),
                    ft.Text(f" {usuario['nombre']}  •  Pasajero",
                        size=10, color=TEAL, weight=ft.FontWeight.BOLD)
                        ]),
                bgcolor="#0A2A1E", border_radius=6,
                padding=ft.Padding(left=10, right=10, top=5, bottom=5),
            ),
            ft.Container(width=8),
            ft.TextButton("Cerrar sesión", on_click=cerrar_sesion,
                          style=ft.ButtonStyle(color=TXT2)),
        ], vertical_alignment=ft.CrossAxisAlignment.CENTER),
        bgcolor=CARD,
        border=ft.Border.only(bottom=ft.BorderSide(1, BORDER)),
        padding=ft.Padding(left=18, right=18, top=12, bottom=12),
        height=56,
    )

    leyenda = ft.Row(spacing=10, wrap=True)
    for r in gps.rutas.values():
        leyenda.controls.append(
            ft.Row([
                ft.Container(width=10, height=10, bgcolor=r.color_hex, border_radius=2),
                ft.Text(r.nombre, size=9, color=TXT2),
            ], spacing=4, tight=True)
        )

    panel_mapa = ft.Container(
        ft.Column([
            ft.Row([
                ft.Text("MAPA EN TIEMPO REAL", size=9, color=TXT2,
                        weight=ft.FontWeight.BOLD, expand=True),
                lbl_ultima_act,
                ft.Container(width=8),
                btn_refrescar,
                ft.Container(width=8),
                ft.FilledButton(" OpenStreetMap",ft.Icons.LANGUAGE, on_click=abrir_osm,
                                bgcolor=TEAL, color=BG,
                                style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8))),
            ]),
            leyenda,
            ft.Container(
                content=canvas_mapa, border_radius=10,
                clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                border=ft.Border.all(1, BORDER),
            ),
        ], spacing=8),
        expand=True,
        padding=ft.Padding(left=14, right=14, top=14, bottom=14),
    )

    panel_flota = ft.Container(
        ft.Column([
            ft.Text("BUSES EN RUTA", size=9, color=TXT2, weight=ft.FontWeight.BOLD),
            dropdown,
            ft.Divider(color=BORDER, height=1),
            lista_buses,
        ], spacing=8, expand=True),
        width=260,
        bgcolor=BG,
        padding=ft.Padding(left=12, right=12, top=12, bottom=12),
        border=ft.Border.only(left=ft.BorderSide(1, BORDER)),
    )

    page.add(
        header,
        ft.Container(content=stats_row,
                     padding=ft.Padding(left=14, right=14, top=6, bottom=6)),
        ft.Row([panel_mapa, panel_flota], expand=True, spacing=0),
    ) 
# ventana del conductor

def pantalla_conductor(page: ft.Page, gps: ServicioGPS, eta: ServicioETA, usuario: dict):
    page.clean()
    page.bgcolor = BG

    ruta_asignada = obtener_ruta_conductor(usuario["id"])
    canvas_mapa, fn_update_mapa = construir_mapa(gps)
    lista_buses = ft.Column(scroll=ft.ScrollMode.AUTO, spacing=6, expand=True)

#estado de la ruta
    if ruta_asignada:
        txt_ruta = ft.Text(f"Tu ruta: {ruta_asignada}", size=13, color=TEAL,
                           weight=ft.FontWeight.BOLD)
    else:
        txt_ruta = ft.Text("Sin ruta asignada. Contacta al administrador.",
                           size=12, color=ORANGE)

    def refrescar_lista():
        lista_buses.controls.clear()
        if not ruta_asignada:
            lista_buses.controls.append(
                ft.Text("No tienes ruta asignada aún.", size=11, color=TXT2)
            )
            try:
                lista_buses.update()
            except Exception:
                pass
            return

        filtrados = []
        for b in gps.buses.values():
            if b.ruta == ruta_asignada:
                filtrados.append(b)

        for b in filtrados:
            ruta_obj = None
            for r in gps.rutas.values():
                if r.nombre == ruta_asignada:
                    ruta_obj = r
                    break
            eta_txt = ""
            if ruta_obj and ruta_obj.paradas:
                res = eta.calcular_eta(b, ruta_obj.paradas[0])
                eta_txt = f"ETA: {res['descripcion']}"
            lista_buses.controls.append(bus_card(b, eta_txt))
        try:
            lista_buses.update()
        except Exception:
            pass

#hora de la última actualización del mapa
    lbl_ultima_act = ft.Text("", size=9, color=TXT2)

    def _actualizar_todo(buses: dict):
        from datetime import datetime
        fn_update_mapa(buses, filtro_ruta=ruta_asignada)
        refrescar_lista()
        lbl_ultima_act.value = f"Última act.: {datetime.now().strftime('%H:%M:%S')}"

    def on_gps_update(buses: dict):
        # Callback automático del hilo GPS (cada 3 segundos)
        _actualizar_todo(buses)
        try:
            page.update()
        except Exception:
            pass

    def _refrescar_manual(e):
        for bus in gps.buses.values():
            if bus.esta_disponible():
                gps._avanzar_bus(bus)
        _actualizar_todo(gps.buses)
        try:
            page.update()
        except Exception:
            pass

# actualización manual del mapa
    btn_refrescar = ft.ElevatedButton(
        " Actualizar mapa",
        icon=ft.Icons.REFRESH,
        on_click=_refrescar_manual,
        bgcolor=CARD,
        color=ORANGE,
        style=ft.ButtonStyle(
            shape=ft.RoundedRectangleBorder(radius=8),
            side=ft.BorderSide(1, ORANGE),
        ),
    )

    gps.suscribir(on_gps_update)
    if not gps._activo:
        gps.iniciar()
    _actualizar_todo(gps.buses)

    def cerrar_sesion(e):
        gps._callbacks.clear()
        gps.detener()
        nuevo_gps = ServicioGPS()
        nuevo_eta = ServicioETA(nuevo_gps)
        pantalla_login(page, nuevo_gps, nuevo_eta)

#Paradas de la ruta
    col_paradas = ft.Column(spacing=4)
    if ruta_asignada:
        for ruta in gps.rutas.values():
            if ruta.nombre == ruta_asignada:
                for i, p in enumerate(ruta.paradas):
                    col_paradas.controls.append(
                        ft.Row([
                            ft.Container(
                                ft.Text(str(i+1), size=9, color=BG,
                                        weight=ft.FontWeight.BOLD),
                                bgcolor=color_de_ruta_simple(ruta_asignada),
                                border_radius=10, width=22, height=22,
                                alignment=ft.alignment.Alignment(0,0),
                            ),
                            ft.Text(p.nombre, size=10, color=TXT2, expand=True),
                        ], spacing=8)
                    )

#Encabezado
    header = ft.Container(
        ft.Row([
            ft.Column([
                ft.Text("SmartRoute", size=20, color=TEAL, weight=ft.FontWeight.BOLD),
                ft.Text("Panel del Conductor", size=9, color=TXT2),
            ], spacing=0, tight=True),
            ft.Container(expand=True),
            ft.Container(
                content=ft.Row([
                    ft.Icon(ft.Icons.DIRECTIONS_BUS, color=ORANGE),
                    ft.Text(f"{usuario['nombre']}  •  Conductor",
                        size=10, color=ORANGE, weight=ft.FontWeight.BOLD),

                ]),
                
                bgcolor="#2A1A08", border_radius=6,
                padding=ft.Padding(left=10, right=10, top=5, bottom=5),
            ),
            ft.Container(width=8),
            ft.TextButton("Cerrar sesión", on_click=cerrar_sesion,
                          style=ft.ButtonStyle(color=TXT2)),
        ], vertical_alignment=ft.CrossAxisAlignment.CENTER),
        bgcolor=CARD,
        border=ft.Border.only(bottom=ft.BorderSide(1, BORDER)),
        padding=ft.Padding(left=18, right=18, top=12, bottom=12),
        height=56,
    )

    panel_mapa = ft.Container(
        ft.Column([
            ft.Row([
                ft.Text("MI RUTA EN TIEMPO REAL", size=9, color=TXT2,
                        weight=ft.FontWeight.BOLD, expand=True),
                lbl_ultima_act,
                ft.Container(width=8),
                btn_refrescar,
            ]),
            ft.Container(
                content=canvas_mapa, border_radius=10,
                clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                border=ft.Border.all(1, BORDER),
            ),
        ], spacing=8),
        expand=True,
        padding=ft.Padding(left=14, right=14, top=14, bottom=14),
    )

    panel_lateral = ft.Container(
        ft.Column([
            txt_ruta,
            ft.Divider(color=BORDER, height=1),
            ft.Text("BUSES EN MI RUTA", size=9, color=TXT2,
                    weight=ft.FontWeight.BOLD),
            lista_buses,
            ft.Divider(color=BORDER, height=1),
            ft.Text("PARADAS", size=9, color=TXT2, weight=ft.FontWeight.BOLD),
            ft.Container(
                content=col_paradas,
                height=180,
            ),
        ], spacing=8, expand=True, scroll=ft.ScrollMode.AUTO),
        width=260,
        bgcolor=BG,
        padding=ft.Padding(left=12, right=12, top=12, bottom=12),
        border=ft.Border.only(left=ft.BorderSide(1, BORDER)),
    )

    page.add(
        header,
        ft.Row([panel_mapa, panel_lateral], expand=True, spacing=0),
    )

#Pestaña del administrador

def pantalla_admin(page: ft.Page, gps: ServicioGPS, eta: ServicioETA, usuario: dict):

    page.clean()
    page.bgcolor = BG

# Estado de las pestañas 
    pestana_actual = [0]
#Contenedor principal del panel 
    cuerpo = ft.Container(expand=True)

#Encabezado
    def cerrar_sesion(e):
        gps._callbacks.clear()
        gps.detener()
        nuevo_gps = ServicioGPS()
        nuevo_eta = ServicioETA(nuevo_gps)
        pantalla_login(page, nuevo_gps, nuevo_eta)

    header = ft.Container(
        ft.Row([
            ft.Column([
                ft.Text("SmartRoute", size=20, color=TEAL, weight=ft.FontWeight.BOLD),
                ft.Text("Panel del Administrador", size=9, color=TXT2),
            ], spacing=0, tight=True),
            ft.Container(expand=True),
            ft.Container(ft.Row([

                ft.Icon(ft.Icons.SETTINGS, color=TXT2),
                ft.Text(f"{usuario['nombre']}  •  Admin",
                        size=10, color=BLUE, weight=ft.FontWeight.BOLD),
            ]),
                
                bgcolor="#0A1030", border_radius=6,
                padding=ft.Padding(left=10, right=10, top=5, bottom=5),
            ),
            ft.Container(width=8),
            ft.TextButton("Cerrar sesión", on_click=cerrar_sesion,
                          style=ft.ButtonStyle(color=TXT2)),
        ], vertical_alignment=ft.CrossAxisAlignment.CENTER),
        bgcolor=CARD,
        border=ft.Border.only(bottom=ft.BorderSide(1, BORDER)),
        padding=ft.Padding(left=18, right=18, top=12, bottom=12),
        height=56,
    )

#Botones de navegación entre pestañas
    TABS = ["Usuarios", "Asignar Rutas", "Asignaciones", "Mapa"]
    btn_tabs = []

    def on_tab(e, idx):
        pestana_actual[0] = idx
        for i, b in enumerate(btn_tabs):
            b.bgcolor = TEAL if i == idx else CARD
            b.color   = BG   if i == idx else TXT2
        cuerpo.content = construir_pestana(idx)
        try:
            page.update()
        except Exception:
            pass

    for i, nombre_tab in enumerate(TABS):
        btn = ft.ElevatedButton(
            nombre_tab,
            bgcolor=TEAL if i == 0 else CARD,
            color=BG if i == 0 else TXT2,
            style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=6)),
            on_click=lambda e, idx=i: on_tab(e, idx),
        )
        btn_tabs.append(btn)

    barra_tabs = ft.Container(
        ft.Row(btn_tabs, spacing=6),
        bgcolor=CARD,
        padding=ft.Padding(left=14, right=14, top=8, bottom=8),
        border=ft.Border.only(bottom=ft.BorderSide(1, BORDER)),
    )

# Usuarios
    def construir_pestana_usuarios():
        usuarios = obtener_todos_los_usuarios()
        msg = ft.Text("", color=GREEN, size=12)

        filas = []
        for u in usuarios:
            color_rol = {
                "administrador": BLUE,
                "conductor": ORANGE,
                "pasajero": TEAL,
            }.get(u["rol"], TXT2)

            def hacer_eliminar(uid, unombre):
                def eliminar(e):
                    resultado = eliminar_usuario(uid)
                    if resultado["ok"]:
                        msg.value = f"Usuario '{unombre}' eliminado."
                    else:
                        msg.value = resultado["mensaje"]
                    cuerpo.content = construir_pestana(0)
                    try:
                        page.update()
                    except Exception:
                        pass
                return eliminar

            fila = ft.Container(
                ft.Row([
                    ft.Text(u["nombre"], size=12, color=TXT, expand=2),
                    ft.Text(u["correo"], size=11, color=TXT2, expand=3),
                    ft.Container(
                        ft.Text(u["rol"], size=9, color=BG, weight=ft.FontWeight.BOLD),
                        bgcolor=color_rol, border_radius=4,
                        padding=ft.Padding(left=6, right=6, top=2, bottom=2),
                        expand=1,
                    ),
                    ft.Text(u["fecha_registro"][:10], size=10, color=TXT2, expand=2),
                    ft.IconButton(
                        icon=ft.Icons.DELETE_OUTLINE,
                        icon_color=RED,
                        icon_size=16,
                        tooltip="Eliminar usuario",
                        on_click=hacer_eliminar(u["id"], u["nombre"]),
                        disabled=(u["rol"] == "administrador"),
                    ),
                ], spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                bgcolor=CARD,
                border=ft.Border.all(1, BORDER),
                border_radius=8,
                padding=ft.Padding(left=12, right=12, top=8, bottom=8),
            )
            filas.append(fila)

        encabezado = ft.Container(
            ft.Row([
                ft.Text("Nombre", size=10, color=TXT2, weight=ft.FontWeight.BOLD, expand=2),
                ft.Text("Correo", size=10, color=TXT2, weight=ft.FontWeight.BOLD, expand=3),
                ft.Text("Rol", size=10, color=TXT2, weight=ft.FontWeight.BOLD, expand=1),
                ft.Text("Registro", size=10, color=TXT2, weight=ft.FontWeight.BOLD, expand=2),
                ft.Container(width=40),
            ], spacing=8),
            padding=ft.Padding(left=12, right=12, top=4, bottom=4),
        )

        return ft.Container(
            ft.Column(
                [
                    ft.Text("Gestión de Usuarios", size=15, color=TXT,
                            weight=ft.FontWeight.BOLD),
                    ft.Text(f"Total: {len(usuarios)} usuarios registrados",
                            size=11, color=TXT2),
                    msg,
                    encabezado,
                    ft.Column(filas, spacing=6, scroll=ft.ScrollMode.AUTO, expand=True),
                ],
                spacing=10, expand=True,
            ),
            expand=True,
            padding=ft.Padding(left=20, right=20, top=16, bottom=16),
        )

# Asignar rutas a conductores
    def construir_pestana_asignar():
        conductores = obtener_conductores()
        msg_asig = ft.Text("", size=12, color=GREEN)

        if not conductores:
            return ft.Container(
                ft.Column([
                    ft.Text("Asignar Rutas a Conductores", size=15, color=TXT,
                            weight=ft.FontWeight.BOLD),
                    ft.Container(height=20),
                    ft.Text("No hay conductores registrados aún.", size=13, color=TXT2),
                ], spacing=10),
                padding=ft.Padding(left=20, right=20, top=16, bottom=16),
                expand=True,
            )

        opciones_conductores = []
        for c in conductores:
            ruta_actual = obtener_ruta_conductor(c["id"])
            etiqueta = f"{c['nombre']} ({ruta_actual if ruta_actual else 'sin ruta'})"
            opciones_conductores.append(ft.dropdown.Option(str(c["id"]), etiqueta))

        opciones_rutas = []
        for r in gps.rutas.values():
            opciones_rutas.append(ft.dropdown.Option(r.nombre))

        dd_conductor = ft.Dropdown(
            label="Seleccionar conductor",
            options=opciones_conductores,
            bgcolor=TXT, color=TXT,
            border_color=BORDER, focused_border_color=TEAL,
            width=340,
            label_style=ft.TextStyle(color=TXT2),
        )
        dd_ruta = ft.Dropdown(
            label="Asignar ruta",
            options=opciones_rutas,
            bgcolor=TXT, color=TXT,
            border_color=BORDER, focused_border_color=TEAL,
            width=340,
            label_style=ft.TextStyle(color=TXT2),
        )

        def on_asignar(e):
            msg_asig.value = ""
            if not dd_conductor.value or not dd_ruta.value:
                msg_asig.value = "Selecciona un conductor y una ruta."
                msg_asig.color = RED
                try:
                    page.update()
                except Exception:
                    pass
                return
            resultado = asignar_ruta(int(dd_conductor.value), dd_ruta.value)
            msg_asig.value = resultado["mensaje"]
            msg_asig.color = GREEN
# Refrescar para mostrar la nueva ruta en el dropdown
            cuerpo.content = construir_pestana(1)
            try:
                page.update()
            except Exception:
                pass

        return ft.Container(
            ft.Column([
                ft.Text("Asignar Rutas a Conductores", size=15, color=TXT,
                        weight=ft.FontWeight.BOLD),
                ft.Text("Selecciona un conductor y asígnale una ruta activa.",
                        size=11, color=TXT2),
                ft.Container(height=10),
                dd_conductor,
                ft.Container(height=10),
                dd_ruta,
                ft.Container(height=10),
                msg_asig,
                ft.ElevatedButton(
                    "Asignar ruta",
                    on_click=on_asignar,
                    bgcolor=TEAL, color=BG, width=200,
                    style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8)),
                ),
            ], spacing=8),
            padding=ft.Padding(left=20, right=20, top=16, bottom=16),
            expand=True,
        )

#Asignaciones activas

    def construir_pestana_asignaciones():
        asignaciones = obtener_asignaciones_activas()

        filas = []
        for a in asignaciones:
            color_ruta = color_de_ruta_simple(a["ruta_nombre"])
            fila = ft.Container(
                ft.Row([
                    ft.Text(a["conductor"], size=12, color=TXT, expand=2),
                    ft.Container(
                        ft.Text(a["ruta_nombre"], size=10, color=BG,
                                weight=ft.FontWeight.BOLD),
                        bgcolor=color_ruta, border_radius=4,
                        padding=ft.Padding(left=8, right=8, top=3, bottom=3),
                        expand=2,
                    ),
                    ft.Text(a["fecha_asignacion"][:16], size=10, color=TXT2, expand=2),
                ], spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                bgcolor=CARD,
                border=ft.Border.all(1, BORDER),
                border_radius=8,
                padding=ft.Padding(left=12, right=12, top=8, bottom=8),
            )
            filas.append(fila)

        if not filas:
            filas.append(ft.Text("No hay asignaciones activas.", size=12, color=TXT2))

        encabezado = ft.Container(
            ft.Row([
                ft.Text("Conductor", size=10, color=TXT2,
                        weight=ft.FontWeight.BOLD, expand=2),
                ft.Text("Ruta", size=10, color=TXT2,
                        weight=ft.FontWeight.BOLD, expand=2),
                ft.Text("Fecha asignación", size=10, color=TXT2,
                        weight=ft.FontWeight.BOLD, expand=2),
            ], spacing=8),
            padding=ft.Padding(left=12, right=12, top=4, bottom=4),
        )

        return ft.Container(
            ft.Column(
                [
                    ft.Text("Asignaciones Activas", size=15, color=TXT,
                            weight=ft.FontWeight.BOLD),
                    ft.Text(f"{len(asignaciones)} conductor(es) con ruta asignada",
                            size=11, color=TXT2),
                    encabezado,
                    ft.Column(filas, spacing=6, scroll=ft.ScrollMode.AUTO, expand=True),
                ],
                spacing=10, expand=True,
            ),
            expand=True,
            padding=ft.Padding(left=20, right=20, top=16, bottom=16),
        )

#Mapa general con botón de refresco manual
    canvas_admin, fn_update_admin = construir_mapa(gps)
    lbl_ultima_act_admin = ft.Text("", size=9, color=TXT2)

    def _actualizar_mapa_admin(buses: dict):
        from datetime import datetime
        fn_update_admin(buses)
        lbl_ultima_act_admin.value = f"Última act.: {datetime.now().strftime('%H:%M:%S')}"

    def on_gps_update_admin(buses: dict):
# Callback automático del hilo GPS (cada 3 segundos)
        _actualizar_mapa_admin(buses)
        try:
            page.update()
        except Exception:
            pass

    def _refrescar_manual_admin(e):
        for bus in gps.buses.values():
            if bus.esta_disponible():
                gps._avanzar_bus(bus)
        _actualizar_mapa_admin(gps.buses)
        try:
            page.update()
        except Exception:
            pass

# Botón de actualización manual del mapa admin
    btn_refrescar_admin = ft.ElevatedButton(
        "Actualizar mapa",
        ft.Icons.REFRESH,
        on_click=_refrescar_manual_admin,
        bgcolor=CARD,
        color=BLUE,
        style=ft.ButtonStyle(
            shape=ft.RoundedRectangleBorder(radius=8),
            side=ft.BorderSide(1, BLUE),
        ),
    )

    gps.suscribir(on_gps_update_admin)
    if not gps._activo:
        gps.iniciar()
    _actualizar_mapa_admin(gps.buses)

    def construir_pestana_mapa():
        leyenda = ft.Row(spacing=10, wrap=True)
        for r in gps.rutas.values():
            leyenda.controls.append(
                ft.Row([
                    ft.Container(width=10, height=10,
                                 bgcolor=r.color_hex, border_radius=2),
                    ft.Text(r.nombre, size=9, color=TXT2),
                ], spacing=4, tight=True)
            )
        return ft.Container(
            ft.Column([
                ft.Row([
                    ft.Text("MAPA GENERAL EN TIEMPO REAL", size=9, color=TXT2,
                            weight=ft.FontWeight.BOLD, expand=True),
                    lbl_ultima_act_admin,
                    ft.Container(width=8),
                    btn_refrescar_admin,
                ]),
                leyenda,
                ft.Container(
                    content=canvas_admin, border_radius=10,
                    clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                    border=ft.Border.all(1, BORDER),
                ),
            ], spacing=8),
            expand=True,
            padding=ft.Padding(left=14, right=14, top=14, bottom=14),
        )

# Router de pestañas
    def construir_pestana(idx: int):
        if idx == 0:
            return construir_pestana_usuarios()
        elif idx == 1:
            return construir_pestana_asignar()
        elif idx == 2:
            return construir_pestana_asignaciones()
        else:
            return construir_pestana_mapa()

    cuerpo.content = construir_pestana(0)

    page.add(
        header,
        barra_tabs,
        ft.Container(content=cuerpo, expand=True),
    )

#  Punto de entrada

def main(page: ft.Page):
    page.title = "SmartRoute — Girardot"
    page.bgcolor = BG
    page.window.width  = 1260
    page.window.height = 820
    page.window.min_width = 900
    page.padding = 0

    # Inicializar la base de datos (crea tablas si no existen)
    inicializar_base_datos()

    # Crear los servicios
    gps = ServicioGPS()
    eta = ServicioETA(gps)

    # Mostrar la pantalla de login
    pantalla_login(page, gps, eta)


if __name__ == "__main__":
    ft.app(target=main, view=ft.AppView.WEB_BROWSER, port=8550)

