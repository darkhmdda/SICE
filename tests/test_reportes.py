"""Fase 5: exportaciones, estadísticas, etiquetas con QR, mantenimiento preventivo y correcciones."""

import io
import re
from datetime import date, timedelta

import pytest
from openpyxl import load_workbook

from conftest import enviar, iniciar_sesion
from sice.db import conectar
from sice.exportar import texto_pdf
from sice.reportes import leer_folios
from test_inventario import crear_bien, crear_ubicacion


@pytest.fixture
def con_equipos(admin):
    crear_ubicacion(admin)
    crear_ubicacion(admin, "Dirección", "oficina")
    crear_bien(admin, marca="Dell", numero_inventario_oficial="CEC-001", fecha_adquisicion="2012-05-01")   # 1
    crear_bien(admin, marca="HP", fecha_adquisicion="2021-01-10")                                          # 2
    crear_bien(admin, tipo="proyector", marca="Epson", ubicacion_id="2")                                   # 3
    crear_bien(admin, tipo="laptop", marca="Lenovo", observaciones="=CMD()")                               # 4
    return admin


def ejecutar(app, sql, parametros=()):
    con = conectar(app.config["DATABASE"])
    con.execute(sql, parametros)
    con.commit()
    con.close()


# --- Exportaciones -----------------------------------------------------------

def test_exportar_inventario_excel_respeta_filtros(con_equipos):
    respuesta = con_equipos.get("/inventario/exportar/xlsx?ubicacion=1")
    assert respuesta.status_code == 200
    assert respuesta.mimetype.endswith("spreadsheetml.sheet")
    assert "inventario-" in respuesta.headers["Content-Disposition"]
    hoja = load_workbook(io.BytesIO(respuesta.data)).active
    assert "Laboratorio 1" in hoja["A2"].value
    filas = [[c.value for c in fila] for fila in hoja.iter_rows(min_row=5)]
    assert sorted(f[0] for f in filas) == ["EQ-00001", "EQ-00002", "EQ-00004"]  # sin el proyector de Dirección
    # Un texto que empieza con «=» se guarda como texto, nunca como fórmula.
    fila_laptop = 5 + [f[0] for f in filas].index("EQ-00004")
    observaciones = hoja.cell(row=fila_laptop, column=18)
    assert observaciones.value == "=CMD()" and observaciones.data_type == "s"


@pytest.mark.parametrize("ruta", [
    "/inventario/exportar/pdf", "/inventario/exportar/pdf?ubicacion=1", "/fallas/exportar/pdf?estado=todas",
    "/prestamos/exportar/pdf?estado=todos", "/mantenimiento/exportar/pdf", "/mantenimiento/preventivo/exportar/pdf",
])
def test_exportar_pdf(con_equipos, ruta):
    enviar(con_equipos, "/fallas/nueva", {"bien": "EQ-00001", "reportado_por": "Prof. Ruiz", "tipo": "lento",
                                          "descripcion": "Tarda — mucho → en abrir", "prioridad": "media",
                                          "estado_equipo": "con_falla"})
    respuesta = con_equipos.get(ruta)
    assert respuesta.status_code == 200
    assert respuesta.mimetype == "application/pdf" and respuesta.data.startswith(b"%PDF")


def test_exportar_excel_de_cada_lista(con_equipos):
    for ruta in ("/fallas/exportar/xlsx", "/prestamos/exportar/xlsx?estado=vencidos", "/mantenimiento/exportar/xlsx",
                 "/mantenimiento/preventivo/exportar/xlsx"):
        respuesta = con_equipos.get(ruta)
        assert respuesta.status_code == 200, ruta
        load_workbook(io.BytesIO(respuesta.data))
    assert con_equipos.get("/inventario/exportar/docx").status_code == 404


def test_texto_pdf_sin_caracteres_raros():
    assert texto_pdf("Tarda — mucho → «sí» ñ") == "Tarda - mucho -> «sí» ñ"
    assert texto_pdf("emoji 😀") == "emoji ?"
    assert texto_pdf(None) == ""


# --- Estadísticas --------------------------------------------------------------

def test_tablero_de_reportes(con_equipos):
    enviar(con_equipos, "/fallas/nueva", {"bien": "EQ-00002", "reportado_por": "X", "tipo": "virus",
                                          "descripcion": "Virus de USB", "prioridad": "alta", "causa": "virus",
                                          "estado_equipo": "con_falla"})
    html = con_equipos.get("/reportes/").get_data(as_text=True)
    assert "Virus o programas extraños" in html and "Virus (USB u otro medio)" in html
    assert "Equipos más viejos" in html and "EQ-00001" in html  # el de 2012 es el más viejo
    assert "8 años o más" in html
    assert con_equipos.get("/reportes/?anio=todos").status_code == 200


# --- Etiquetas con QR ------------------------------------------------------------

def test_leer_folios():
    assert leer_folios("EQ-00001, eq2;EQ-2  x") == ([1, 2], ["x"])


def test_etiquetas_con_qr(con_equipos):
    html = con_equipos.get("/reportes/etiquetas?ubicacion=1&direccion=").get_data(as_text=True)
    assert html.count('class="etiqueta mediana"') == 3
    assert html.count("<svg") == 3 and "CEC-001" in html
    html = con_equipos.get("/reportes/etiquetas?ids=EQ-00003,zzz&tamano=chica").get_data(as_text=True)
    assert html.count('class="etiqueta chica"') == 1 and "no es un folio válido" in html


def test_ruta_corta_del_qr(con_equipos):
    respuesta = con_equipos.get("/e/EQ-00003")
    assert respuesta.status_code == 302 and respuesta.headers["Location"].endswith("/inventario/3")
    assert con_equipos.get("/e/EQ-00999").status_code == 404
    assert con_equipos.get("/e/hola").status_code == 404


# --- Mantenimiento preventivo -------------------------------------------------------

def test_planes_iniciales_y_calendario(con_equipos, app):
    html = con_equipos.get("/mantenimiento/preventivo/").get_data(as_text=True)
    assert "Actualizar antivirus" in html and "Limpieza física" in html
    # 3 computadoras (2 PCs y una laptop) nunca han tenido antivirus: toca ya.
    assert "3 tocan ya" in html
    # Registrar el antivirus de todo el laboratorio desde el calendario.
    formulario = con_equipos.get("/mantenimiento/nuevo?ubicacion=1&tipo=antivirus&plan=1").get_data(as_text=True)
    assert formulario.count('name="bien_ids"') == 3 and len(re.findall(r'id="b\d+" checked', formulario)) == 3
    hace_25 = (date.today() - timedelta(days=25)).isoformat()
    enviar(con_equipos, "/mantenimiento/nuevo?ubicacion=1&tipo=antivirus&plan=1",
           {"tipo": "antivirus", "fecha": hace_25, "bien_ids": ["1", "2"], "realizado_por": "Encargado"})
    html = con_equipos.get("/mantenimiento/preventivo/1").get_data(as_text=True)
    assert "En 5 días" in html and "Nunca se ha hecho" in html
    # La ficha muestra el último antivirus y el menú cuenta los equipos a los que les toca.
    ficha = con_equipos.get("/inventario/1").get_data(as_text=True)
    assert "Mantenimiento preventivo" in ficha and "En 5 días" in ficha
    inicio = con_equipos.get("/").get_data(as_text=True)
    assert "Mantenimiento preventivo" in inicio
    # El Excel del inventario trae la fecha del último antivirus.
    hoja = load_workbook(io.BytesIO(con_equipos.get("/inventario/exportar/xlsx").data)).active
    fila = 5 + [c.value for c in hoja["A"][4:]].index("EQ-00001")
    assert hoja.cell(row=fila, column=17).value == date.fromisoformat(hace_25).strftime("%d/%m/%Y")


def test_equipos_fuera_de_servicio_no_cuentan(con_equipos, app):
    ejecutar(app, "UPDATE bienes SET estado = 'fuera_de_servicio' WHERE id IN (1, 2, 4)")
    html = con_equipos.get("/mantenimiento/preventivo/1").get_data(as_text=True)
    assert "Ningún equipo en uso cumple con este plan" in html


def test_crear_editar_y_desactivar_plan(con_equipos, consultar):
    respuesta = enviar(con_equipos, "/mantenimiento/preventivo/nuevo", {
        "nombre": "Revisión de proyectores", "tipo_mantenimiento": "revision", "frecuencia_dias": "90",
        "tipos_bien": ["proyector"], "ubicacion_id": "2"})
    assert respuesta.status_code == 302
    plan = consultar("SELECT * FROM planes_mantenimiento WHERE nombre = 'Revisión de proyectores'")[0]
    assert plan["tipos_bien"] == "proyector" and plan["ubicacion_id"] == 2
    html = con_equipos.get(f"/mantenimiento/preventivo/{plan['id']}").get_data(as_text=True)
    assert "EQ-00003" in html and "EQ-00001" not in html
    # Errores de validación
    enviar(con_equipos, f"/mantenimiento/preventivo/{plan['id']}/editar",
           {"nombre": "", "tipo_mantenimiento": "x", "frecuencia_dias": "0"})
    assert consultar("SELECT frecuencia_dias FROM planes_mantenimiento WHERE id = ?", (plan["id"],))[0][0] == 90
    enviar(con_equipos, f"/mantenimiento/preventivo/{plan['id']}/editar", {
        "nombre": "Revisión de proyectores", "tipo_mantenimiento": "revision", "frecuencia_dias": "60",
        "tipos_bien": ["proyector"]})
    assert consultar("SELECT frecuencia_dias, ubicacion_id FROM planes_mantenimiento WHERE id = ?",
                     (plan["id"],))[0][:] == (60, None)
    enviar(con_equipos, f"/mantenimiento/preventivo/{plan['id']}/activo", {},
           ruta_formulario=f"/mantenimiento/preventivo/{plan['id']}")
    assert consultar("SELECT activo FROM planes_mantenimiento WHERE id = ?", (plan["id"],))[0][0] == 0
    acciones = [r[0] for r in consultar("SELECT accion FROM auditoria WHERE entidad = 'planes_mantenimiento'")]
    assert acciones == ["plan.crear", "plan.editar", "plan.desactivar"]


def test_planes_no_se_borran(app):
    con = conectar(app.config["DATABASE"])
    with pytest.raises(Exception):
        con.execute("DELETE FROM planes_mantenimiento WHERE id = 1")
    con.close()


# --- Correcciones de la prueba de la versión 0.5.0 -------------------------------------

def test_fallas_avisa_de_equipos_con_falla_sin_reporte(con_equipos, app):
    ejecutar(app, "UPDATE bienes SET estado = 'con_falla', observaciones = 'USB frontal no funciona' WHERE id = 2")
    html = con_equipos.get("/fallas/").get_data(as_text=True)
    assert "marcado con falla sin reporte" in html and "EQ-00002" in html
    ficha = con_equipos.get("/inventario/2").get_data(as_text=True)
    assert "no tiene un reporte de falla pendiente" in ficha
    # El formulario de reporte se llena con lo que ya se sabe.
    formulario = con_equipos.get("/fallas/nueva?bien=2").get_data(as_text=True)
    assert "USB frontal no funciona" in formulario
    enviar(con_equipos, "/fallas/nueva", {"bien": "EQ-00002", "reportado_por": "X", "tipo": "hardware",
                                          "descripcion": "USB frontal", "prioridad": "media",
                                          "estado_equipo": "con_falla"})
    assert "sin reporte" not in con_equipos.get("/fallas/").get_data(as_text=True)


def test_permisos_fase5(app, con_equipos):
    enviar(con_equipos, "/usuarios/nuevo", {"nombre": "Docente", "usuario": "docente", "rol": "docente",
                                            "password": "temporal-123", "confirmacion": "temporal-123"})
    cliente = app.test_client()
    iniciar_sesion(cliente, "docente", "temporal-123")
    enviar(cliente, "/mi-cuenta/contrasena", {"actual": "temporal-123", "nueva": "nueva-clave-1",
                                              "confirmacion": "nueva-clave-1"})
    assert cliente.get("/reportes/").status_code == 200
    assert cliente.get("/inventario/exportar/xlsx").status_code == 200
    assert cliente.get("/prestamos/exportar/xlsx").status_code == 403
    assert cliente.get("/reportes/etiquetas").status_code == 403
    assert cliente.get("/mantenimiento/preventivo/").status_code == 200
    assert cliente.get("/mantenimiento/preventivo/nuevo").status_code == 403
    assert cliente.get("/e/EQ-00001").status_code == 302


def test_equipos_que_no_cumplen(con_equipos):
    enviar(con_equipos, "/inventario/1/editar", {"tipo": "pc", "marca": "Dell", "ram_gb": "4", "disco_gb": "500"})
    enviar(con_equipos, "/inventario/2/editar", {"tipo": "pc", "marca": "HP", "ram_gb": "16", "disco_gb": "1000"})
    html = con_equipos.get("/reportes/?ram=8").get_data(as_text=True)
    assert "RAM de 4 GB" in html and "RAM sin capturar" in html   # EQ-00001 y la laptop sin dato
    assert "2 computadoras por revisar" in html


def test_exportar_registro_de_cambios(con_equipos):
    hoja = load_workbook(io.BytesIO(con_equipos.get("/auditoria/exportar/xlsx").data)).active
    acciones = [c.value for c in hoja["C"][4:]]
    assert "Alta de bien" in acciones and "Configuración inicial del sistema" in acciones
    assert con_equipos.get("/auditoria/exportar/pdf").data.startswith(b"%PDF")
