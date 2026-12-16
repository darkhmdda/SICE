"""Fase 6: software y licencias, reservaciones y bitácora de laboratorios, consumibles y copia a la nube."""

import io
import sqlite3
from datetime import date, timedelta

import pytest
from openpyxl import load_workbook

from conftest import enviar, iniciar_sesion
from sice import configuracion
from sice.db import conectar
from test_inventario import crear_bien, crear_ubicacion
from test_usuarios import crear_usuario

HOY = date.today()


def proximo(dia_semana: int, semanas: int = 1) -> date:
    """El lunes (0), martes (1)… de dentro de «semanas» semanas (nunca hoy ni un día pasado)."""
    lunes = HOY - timedelta(days=HOY.weekday()) + timedelta(weeks=semanas)
    return lunes + timedelta(days=dia_semana)


def entrar_como(app, admin, usuario, rol):
    """Crea un usuario con ese rol y devuelve su cliente con la sesión iniciada."""
    crear_usuario(admin, usuario=usuario, rol=rol)
    otro = app.test_client()
    iniciar_sesion(otro, usuario, "inicial-123")
    enviar(otro, "/mi-cuenta/contrasena", {"actual": "inicial-123", "nueva": "nueva-clave-9", "confirmacion": "nueva-clave-9"})
    return otro


def ejecutar(app, sql, parametros=()):
    con = conectar(app.config["DATABASE"])
    try:
        con.execute(sql, parametros)
        con.commit()
    finally:
        con.close()


@pytest.fixture
def con_equipos(admin):
    crear_ubicacion(admin)                              # 1 Laboratorio 1
    crear_ubicacion(admin, "Dirección", "oficina")      # 2
    crear_bien(admin)                                   # EQ-00001
    crear_bien(admin, marca="HP")                       # EQ-00002
    crear_bien(admin, tipo="proyector", marca="Epson")  # EQ-00003 (no es computadora)
    crear_bien(admin, ubicacion_id="2")                 # EQ-00004
    return admin


# --- Software y licencias ---------------------------------------------------------

def crear_programa(cliente, **campos):
    datos = {"nombre": "Paquetería de oficina", "version": "2021", "tipo_licencia": "educativa", "licencias": "1"}
    datos.update(campos)
    return enviar(cliente, "/software/nuevo", datos)


def test_software_instalar_en_laboratorio_y_avisar_licencias_de_mas(con_equipos, consultar):
    crear_programa(con_equipos)
    assert consultar("SELECT nombre, licencias FROM software")[0][:] == ("Paquetería de oficina", 1)
    # El repetido (mismo nombre y versión) se rechaza.
    html = crear_programa(con_equipos, nombre="paquetería de OFICINA").get_data(as_text=True)
    assert "ya está en el catálogo" in html
    # Solo ofrece las computadoras de la ubicación (el proyector no).
    html = con_equipos.get("/software/1?ubicacion=1").get_data(as_text=True)
    assert 'value="1"' in html and 'value="2"' in html and "EQ-00003" not in html
    enviar(con_equipos, "/software/1/instalar", {"ubicacion_id": "1", "bienes": ["1", "2", "3", "4"]},
           ruta_formulario="/software/1?ubicacion=1")
    # El proyector y el equipo de otra ubicación se ignoran.
    assert [f[0] for f in consultar("SELECT bien_id FROM software_instalado ORDER BY bien_id")] == [1, 2]
    lista = con_equipos.get("/software/").get_data(as_text=True)
    assert "1 de más" in lista
    assert "1 de más" in con_equipos.get("/").get_data(as_text=True)  # aviso en el tablero
    # Instalar otra vez en el mismo equipo no duplica.
    enviar(con_equipos, "/software/1/instalar", {"ubicacion_id": "1", "bienes": ["1"]}, ruta_formulario="/software/1?ubicacion=1")
    assert consultar("SELECT COUNT(*) FROM software_instalado")[0][0] == 2


def test_software_desinstalar_conserva_historial_y_ficha(con_equipos, consultar, app):
    crear_programa(con_equipos, licencias="")
    enviar(con_equipos, "/software/en-equipo/1", {"software_id": "1"}, ruta_formulario="/inventario/1")
    ficha = con_equipos.get("/inventario/1").get_data(as_text=True)
    assert 'id="software"' in ficha and "Paquetería de oficina" in ficha
    assert "Software instalado" not in con_equipos.get("/inventario/3").get_data(as_text=True)  # proyector
    enviar(con_equipos, "/software/instalacion/1/desinstalar", {"volver": "ficha"}, ruta_formulario="/inventario/1")
    fila = consultar("SELECT fecha_desinstalacion FROM software_instalado WHERE id = 1")[0]
    assert fila[0] == HOY.isoformat()
    assert "Sin programas registrados" in con_equipos.get("/inventario/1").get_data(as_text=True)
    assert "Historial de desinstalaciones" in con_equipos.get("/software/1").get_data(as_text=True)
    # Se puede volver a instalar después de desinstalar.
    enviar(con_equipos, "/software/en-equipo/1", {"software_id": "1"}, ruta_formulario="/inventario/1")
    assert consultar("SELECT COUNT(*) FROM software_instalado")[0][0] == 2
    acciones = [f[0] for f in consultar("SELECT accion FROM auditoria WHERE accion LIKE 'software.%' ORDER BY id")]
    assert acciones == ["software.crear", "software.instalar", "software.desinstalar", "software.instalar"]
    with pytest.raises(sqlite3.IntegrityError):
        ejecutar(app, "DELETE FROM software_instalado WHERE id = 1")
    with pytest.raises(sqlite3.IntegrityError):
        ejecutar(app, "DELETE FROM software WHERE id = 1")


def test_software_aviso_de_vencimiento_y_exportacion(con_equipos):
    crear_programa(con_equipos, nombre="Antivirus", version="", tipo_licencia="comercial", licencias="40",
                   vence=(HOY + timedelta(days=10)).isoformat(), clave_o_contrato="=FACTURA-1")
    crear_programa(con_equipos, nombre="Diseño", version="", tipo_licencia="comercial", licencias="",
                   vence=(HOY - timedelta(days=1)).isoformat())
    lista = con_equipos.get("/software/").get_data(as_text=True)
    assert "Vence en 10 d" in lista and "Vencida" in lista
    respuesta = con_equipos.get("/software/exportar/xlsx")
    hoja = load_workbook(io.BytesIO(respuesta.data)).active
    valores = [[c.value for c in fila] for fila in hoja.iter_rows(min_row=4)]
    antivirus = next(f for f in valores if f[0] == "Antivirus")
    assert antivirus[6] == "=FACTURA-1"
    assert con_equipos.get("/software/exportar/pdf").mimetype == "application/pdf"


def test_software_permisos(app, con_equipos):
    crear_programa(con_equipos)
    docente = entrar_como(app, con_equipos, "docente1", "docente")
    assert docente.get("/software/").status_code == 200
    assert docente.get("/software/nuevo").status_code == 403
    html = docente.get("/inventario/1").get_data(as_text=True)
    assert "Agregar programa" not in html and "Desinstalar" not in html


# --- Reservaciones ----------------------------------------------------------------

def reservar(cliente, fecha, inicio="08:00", fin="10:00", **campos):
    datos = {"ubicacion_id": "1", "fecha": fecha.isoformat() if isinstance(fecha, date) else fecha,
             "hora_inicio": inicio, "hora_fin": fin, "grupo": "3° B", "responsable": "Prof. Ruiz"}
    datos.update(campos)
    return enviar(cliente, "/laboratorio/reservar", datos, follow_redirects=True)


def test_reservar_y_no_encimar(con_equipos, consultar):
    martes = proximo(1)
    reservar(con_equipos, martes)
    assert consultar("SELECT grupo, estado FROM reservaciones")[0][:] == ("3° B", "activa")
    html = reservar(con_equipos, martes, "09:00", "11:00", grupo="5° A").get_data(as_text=True)
    assert "ya está apartado de 08:00 a 10:00" in html
    reservar(con_equipos, martes, "10:00", "11:00", grupo="5° A")  # justo después: sí cabe
    crear_ubicacion(con_equipos, "Laboratorio 2")  # 3
    reservar(con_equipos, martes, "08:00", "10:00", ubicacion_id="3")  # otro laboratorio: sí cabe
    # La Dirección es oficina: con laboratorios registrados, solo se reservan laboratorios.
    assert "Elige el laboratorio" in reservar(con_equipos, martes, ubicacion_id="2").get_data(as_text=True)
    assert consultar("SELECT COUNT(*) FROM reservaciones")[0][0] == 3
    semana = con_equipos.get(f"/laboratorio/?ubicacion=1&semana={martes.isoformat()}").get_data(as_text=True)
    assert "08:00–10:00" in semana and "10:00–11:00" in semana and "3° B" in semana


@pytest.mark.parametrize("campos, mensaje", [
    ({"fecha": (HOY - timedelta(days=1)).isoformat()}, "ya pasó"),
    ({"fecha": proximo(6).isoformat()}, "domingo"),
    ({"hora_inicio": "10:00", "hora_fin": "09:00"}, "después de la de inicio"),
    ({"hora_inicio": "06:00", "hora_fin": "08:00"}, "debe estar entre"),
    ({"grupo": ""}, "Escribe el grupo"),
    ({"repetir_hasta": proximo(1, 40).isoformat()}, "como máximo"),
])
def test_reservacion_invalida(con_equipos, consultar, campos, mensaje):
    datos = {"inicio": campos.pop("hora_inicio", "08:00"), "fin": campos.pop("hora_fin", "10:00")}
    fecha = campos.pop("fecha", proximo(1))
    html = reservar(con_equipos, fecha, datos["inicio"], datos["fin"], **campos).get_data(as_text=True)
    assert mensaje in html
    assert consultar("SELECT COUNT(*) FROM reservaciones")[0][0] == 0


def test_reservar_cada_semana_es_todo_o_nada(con_equipos, consultar):
    reservar(con_equipos, proximo(2, 3), "12:00", "13:00", grupo="Otro")
    html = reservar(con_equipos, proximo(2), "11:00", "13:00", repetir_hasta=proximo(2, 4).isoformat()).get_data(as_text=True)
    assert "ya está apartado" in html
    assert consultar("SELECT COUNT(*) FROM reservaciones")[0][0] == 1
    reservar(con_equipos, proximo(2), "09:00", "11:00", repetir_hasta=proximo(2, 4).isoformat())
    fechas = [f[0] for f in consultar("SELECT fecha FROM reservaciones WHERE grupo = '3° B' ORDER BY fecha")]
    assert fechas == [proximo(2, n).isoformat() for n in range(1, 5)]


def test_cancelar_solo_lo_propio(app, con_equipos, consultar):
    docente = entrar_como(app, con_equipos, "docente1", "docente")
    otro = entrar_como(app, con_equipos, "docente2", "docente")
    reservar(docente, proximo(3))
    assert "Cancelar reservación" not in otro.get("/laboratorio/reservaciones/1").get_data(as_text=True)
    respuesta = enviar(otro, "/laboratorio/reservaciones/1/cancelar", {"motivo_cancelacion": "x"},
                       ruta_formulario="/laboratorio/reservar")
    assert respuesta.status_code == 403
    sin_motivo = enviar(docente, "/laboratorio/reservaciones/1/cancelar", {"motivo_cancelacion": ""},
                        ruta_formulario="/laboratorio/reservaciones/1", follow_redirects=True)
    assert "por qué se cancela" in sin_motivo.get_data(as_text=True)
    enviar(docente, "/laboratorio/reservaciones/1/cancelar", {"motivo_cancelacion": "Suspensión de clases"},
           ruta_formulario="/laboratorio/reservaciones/1")
    assert consultar("SELECT estado, motivo_cancelacion FROM reservaciones")[0][:] == ("cancelada", "Suspensión de clases")
    # El horario quedó libre y la cancelada ya no cambia.
    reservar(docente, proximo(3))
    assert consultar("SELECT COUNT(*) FROM reservaciones WHERE estado = 'activa'")[0][0] == 1
    with pytest.raises(sqlite3.IntegrityError):
        ejecutar(app, "UPDATE reservaciones SET grupo = 'x' WHERE id = 1")
    # El administrador sí puede cancelar la de otro.
    enviar(con_equipos, "/laboratorio/reservaciones/2/cancelar", {"motivo_cancelacion": "Mantenimiento"},
           ruta_formulario="/laboratorio/reservaciones/2")
    assert consultar("SELECT estado FROM reservaciones WHERE id = 2")[0][0] == "cancelada"


# --- Bitácora de uso --------------------------------------------------------------

def registrar_uso(cliente, **campos):
    datos = {"ubicacion_id": "1", "fecha": HOY.isoformat(), "hora_inicio": "00:00", "hora_fin": "23:58",
             "grupo": "4° C", "responsable": "Prof. Díaz", "actividad": "Práctica de redes", "alumnos": "28"}
    datos.update(campos)
    return enviar(cliente, "/laboratorio/bitacora/nueva", datos, follow_redirects=True)


def test_bitacora_desde_reservacion(app, con_equipos, consultar):
    ejecutar(app, """INSERT INTO reservaciones (ubicacion_id, fecha, hora_inicio, hora_fin, grupo, responsable, motivo,
                                                usuario_id, creado_en, actualizado_en)
                     VALUES (1, ?, '08:00', '10:00', '2° A', 'Prof. Ruiz', 'Hoja de cálculo', 1, 'x', 'x')""",
             (HOY.isoformat(),))
    formulario = con_equipos.get("/laboratorio/bitacora/nueva?reservacion=1").get_data(as_text=True)
    assert 'value="2° A"' in formulario and 'value="Hoja de cálculo"' in formulario
    enviar(con_equipos, "/laboratorio/bitacora/nueva", {
        "reservacion": "1", "ubicacion_id": "1", "fecha": HOY.isoformat(), "hora_inicio": "08:00", "hora_fin": "10:00",
        "grupo": "2° A", "responsable": "Prof. Ruiz"}, ruta_formulario="/laboratorio/bitacora/nueva?reservacion=1")
    assert consultar("SELECT reservacion_id, grupo FROM bitacora_uso")[0][:] == (1, "2° A")
    # Una segunda vez lleva al registro que ya existe.
    respuesta = con_equipos.get("/laboratorio/bitacora/nueva?reservacion=1")
    assert respuesta.status_code == 302 and "/laboratorio/bitacora/1" in respuesta.headers["Location"]
    assert "en bitácora" in con_equipos.get("/").get_data(as_text=True)


def test_bitacora_y_fallas_se_cruzan(con_equipos, consultar):
    registrar_uso(con_equipos, incidencias="Un mouse no sirve")
    enviar(con_equipos, "/fallas/nueva", {"bien": "EQ-00001", "reportado_por": "Prof. Díaz", "tipo": "otro",
                                          "descripcion": "No enciende", "prioridad": "media",
                                          "estado_equipo": "con_falla"})
    falla = con_equipos.get("/fallas/1").get_data(as_text=True)
    assert "grupo 4° C" in falla and "según la bitácora" in falla
    registro = con_equipos.get("/laboratorio/bitacora/1").get_data(as_text=True)
    assert "No enciende" in registro and "Un mouse no sirve" in registro
    lista = con_equipos.get("/laboratorio/bitacora?incidencias=1").get_data(as_text=True)
    assert "Un mouse no sirve" in lista
    respuesta = con_equipos.get("/laboratorio/bitacora/exportar/xlsx?ubicacion=1")
    hoja = load_workbook(io.BytesIO(respuesta.data)).active
    assert any(c.value == "4° C" for fila in hoja.iter_rows() for c in fila)
    assert con_equipos.get("/laboratorio/bitacora/exportar/pdf").mimetype == "application/pdf"


def test_bitacora_validaciones_y_correcciones(app, con_equipos, consultar):
    html = registrar_uso(con_equipos, fecha=(HOY + timedelta(days=1)).isoformat()).get_data(as_text=True)
    assert "no puede ser futura" in html
    html = registrar_uso(con_equipos, hora_inicio="10:00", hora_fin="09:00").get_data(as_text=True)
    assert "después de la de entrada" in html
    assert consultar("SELECT COUNT(*) FROM bitacora_uso")[0][0] == 0
    docente = entrar_como(app, con_equipos, "docente1", "docente")
    otro = entrar_como(app, con_equipos, "docente2", "docente")
    registrar_uso(docente)
    assert otro.get("/laboratorio/bitacora/1/editar").status_code == 403
    enviar(docente, "/laboratorio/bitacora/1/editar", {
        "ubicacion_id": "1", "fecha": HOY.isoformat(), "hora_inicio": "07:00", "hora_fin": "09:00",
        "grupo": "4° C", "responsable": "Prof. Díaz", "alumnos": "30"})
    assert consultar("SELECT hora_inicio, alumnos FROM bitacora_uso")[0][:] == ("07:00", 30)
    cambios = consultar("SELECT detalle FROM auditoria WHERE accion = 'bitacora.editar'")[0][0]
    assert "07:00" in cambios and "alumnos" in cambios
    with pytest.raises(sqlite3.IntegrityError):
        ejecutar(app, "DELETE FROM bitacora_uso")


def test_laboratorio_permisos(app, con_equipos):
    oficina = entrar_como(app, con_equipos, "oficina1", "oficina")
    assert oficina.get("/laboratorio/").status_code == 200
    assert "Laboratorios" in oficina.get("/").get_data(as_text=True)
    ejecutar(app, "UPDATE usuarios SET rol = 'docente' WHERE usuario = 'oficina1'")
    assert oficina.get("/consumibles/").status_code == 403


# --- Consumibles ------------------------------------------------------------------

def crear_consumible(cliente, **campos):
    datos = {"nombre": "Tóner HP 85A", "unidad": "cartucho", "existencia": "3", "minimo": "1",
             "para_que": "Impresora de Dirección"}
    datos.update(campos)
    return enviar(cliente, "/consumibles/nuevo", datos, follow_redirects=True)


def movimiento(cliente, tipo, cantidad, **campos):
    return enviar(cliente, "/consumibles/1/movimiento", {"tipo": tipo, "cantidad": str(cantidad), **campos},
                  ruta_formulario="/consumibles/1", follow_redirects=True)


def test_consumibles_movimientos_y_aviso(app, con_equipos, consultar):
    crear_consumible(con_equipos)
    assert consultar("SELECT existencia FROM consumibles")[0][0] == 3
    assert consultar("SELECT tipo, cantidad, existencia_nueva FROM consumibles_movimientos")[0][:] == ("entrada", 3, 3)
    html = movimiento(con_equipos, "salida", 5).get_data(as_text=True)
    assert "no puede salir más de lo que hay" in html
    movimiento(con_equipos, "salida", 2, destino="Dirección", bien="EQ-00004")
    assert consultar("SELECT existencia FROM consumibles")[0][0] == 1
    assert consultar("SELECT bien_id, destino FROM consumibles_movimientos WHERE tipo = 'salida'")[0][:] == (4, "Dirección")
    # Llegó al mínimo: aviso en el menú y en el inicio.
    inicio = con_equipos.get("/").get_data(as_text=True)
    assert "Consumibles por pedir" in inicio and 'title="Consumibles por agotarse">1<' in inicio
    movimiento(con_equipos, "entrada", "2,5")
    movimiento(con_equipos, "ajuste", 0, observaciones="Conteo de fin de mes")
    assert consultar("SELECT existencia FROM consumibles")[0][0] == 0
    assert "Agotado" in con_equipos.get("/consumibles/?bajos=1").get_data(as_text=True)
    html = movimiento(con_equipos, "ajuste", 0).get_data(as_text=True)
    assert "no hace falta ajustar" in html
    html = movimiento(con_equipos, "entrada", "-1").get_data(as_text=True)
    assert "mayor que cero" in html
    assert consultar("SELECT COUNT(*) FROM consumibles_movimientos")[0][0] == 4
    with pytest.raises(sqlite3.IntegrityError):
        ejecutar(app, "UPDATE consumibles_movimientos SET cantidad = 9")
    with pytest.raises(sqlite3.IntegrityError):
        ejecutar(app, "DELETE FROM consumibles_movimientos")
    with pytest.raises(sqlite3.IntegrityError):
        ejecutar(app, "DELETE FROM consumibles")


def test_consumibles_nombre_unico_desactivar_y_exportar(con_equipos, consultar):
    crear_consumible(con_equipos)
    html = crear_consumible(con_equipos, nombre="tóner hp 85a").get_data(as_text=True)
    assert "Ya hay un consumible con ese nombre" in html
    enviar(con_equipos, "/consumibles/1/activo", {}, ruta_formulario="/consumibles/1")
    assert consultar("SELECT activo FROM consumibles")[0][0] == 0
    assert "Tóner HP 85A" not in con_equipos.get("/consumibles/").get_data(as_text=True)
    assert "Tóner HP 85A" in con_equipos.get("/consumibles/?inactivos=1").get_data(as_text=True)
    respuesta = con_equipos.get("/consumibles/exportar/xlsx?inactivos=1")
    hoja = load_workbook(io.BytesIO(respuesta.data)).active
    assert any(c.value == "Tóner HP 85A" for fila in hoja.iter_rows() for c in fila)
    assert con_equipos.get("/consumibles/exportar/pdf").mimetype == "application/pdf"


# --- Copia a la nube --------------------------------------------------------------

def test_respaldo_se_copia_tambien_a_la_nube(admin, app, tmp_path):
    usb, nube = tmp_path / "usb", tmp_path / "nube"
    usb.mkdir()
    nube.mkdir()
    enviar(admin, "/respaldos/configuracion", {"copia_en": str(usb), "copia_nube": str(nube), "conservar": "30"},
           ruta_formulario="/respaldos/")
    assert configuracion.leer(app.config["DATA_DIR"])["copia_nube"] == str(nube)
    enviar(admin, "/respaldos/crear", {}, ruta_formulario="/respaldos/")
    assert len(list(usb.glob("*.db"))) == 1 and len(list(nube.glob("*.db"))) == 1
    # Si la carpeta de la nube no existe, no se guarda la configuración.
    html = enviar(admin, "/respaldos/configuracion", {"copia_nube": "/no/existe", "conservar": "30"},
                  ruta_formulario="/respaldos/", follow_redirects=True).get_data(as_text=True)
    assert "no existe" in html
    assert configuracion.leer(app.config["DATA_DIR"])["copia_nube"] == str(nube)


def test_menu_muestra_las_secciones_nuevas(con_equipos):
    html = con_equipos.get("/software/").get_data(as_text=True)
    assert "Recursos" in html and "nav-link dropdown-toggle active" in html
    html = con_equipos.get("/laboratorio/bitacora").get_data(as_text=True)
    assert 'class="nav-link active" aria-current="page" href="/laboratorio/"' in html


# --- Revisión completa (después de la fase 6) -----------------------------------

def test_nombres_con_comillas_no_rompen_los_avisos_de_confirmacion(con_equipos):
    """Un nombre con comillas no puede salirse del texto del confirm() (XSS)."""
    crear_programa(con_equipos, nombre="x');alert(1);('", version="")
    enviar(con_equipos, "/software/en-equipo/1", {"software_id": "1"}, ruta_formulario="/inventario/1")
    ficha = con_equipos.get("/inventario/1").get_data(as_text=True)
    assert "alert(1)" in ficha
    assert "confirm('¿Registrar que se desinstaló x');" not in ficha
    assert '\\u0027);alert(1);(\\u0027' in ficha


@pytest.mark.parametrize("ruta", [
    "/inventario/99999999999999999999", "/fallas/99999999999999999999", "/laboratorio/?semana=0001-01-01",
    "/inventario/?q=EQ-99999999999999999999", "/inventario/?ubicacion=99999999999999999999",
    "/fallas/?q=F-2026-99999999999999999999", "/reportes/?anio=99999",
])
def test_numeros_y_fechas_fuera_de_rango_no_dan_error_interno(con_equipos, ruta):
    assert con_equipos.get(ruta).status_code in (200, 404)


def test_numero_gigante_en_formulario_no_da_error_interno(con_equipos, consultar):
    respuesta = enviar(con_equipos, "/inventario/nuevo", {"tipo": "mouse", "marca": "X", "ubicacion_id": "1",
                                                         "estado": "funciona", "asignado_a_id": "99999999999999999999"},
                       ruta_formulario="/inventario/nuevo")
    assert respuesta.status_code == 200
    html = enviar(con_equipos, "/respaldos/configuracion", {"copia_en": "x" * 5000, "conservar": "30"},
                  ruta_formulario="/respaldos/", follow_redirects=True).get_data(as_text=True)
    assert "no existe" in html


def test_bloqueo_tras_varios_intentos_fallidos(app, admin, monkeypatch):
    otro = app.test_client()
    for nombre in ("admin", "Admin", "ADMIN", "aDmin", "admiN"):  # cambiar mayúsculas no reinicia la cuenta
        iniciar_sesion(otro, nombre, "equivocada")
    respuesta = iniciar_sesion(otro, "admin", "clave-segura-1")
    assert respuesta.status_code == 429 and "Demasiados intentos" in respuesta.get_data(as_text=True)
    assert otro.get("/").status_code == 302  # no entró
    # Otro usuario desde la misma PC no está bloqueado.
    assert iniciar_sesion(app.test_client(), "otro", "x").status_code == 200
    # Pasado el tiempo de espera se puede volver a intentar (se simula con una ventana ya vencida).
    monkeypatch.setattr("sice.auth.MINUTOS_BLOQUEO", -1)
    iniciar_sesion(otro, "admin", "clave-segura-1")
    assert otro.get("/").status_code == 200


def test_cabeceras_de_seguridad(client):
    respuesta = client.get("/login")
    assert respuesta.headers["X-Frame-Options"] == "SAMEORIGIN"
    assert respuesta.headers["X-Content-Type-Options"] == "nosniff"
