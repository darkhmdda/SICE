import sqlite3

import pytest

from conftest import enviar, iniciar_sesion
from sice.catalogos import folio, id_desde_folio
from sice.db import conectar
from sice.inventario import leer_numero


def crear_ubicacion(cliente, nombre="Laboratorio 1", tipo="laboratorio"):
    return enviar(cliente, "/ubicaciones/nueva", {"nombre": nombre, "tipo": tipo, "activo": "1"})


def crear_bien(cliente, **campos):
    datos = {"tipo": "pc", "marca": "Dell", "modelo": "OptiPlex", "ubicacion_id": "1", "estado": "funciona"}
    datos.update({k: str(v) for k, v in campos.items()})
    return enviar(cliente, "/inventario/nuevo", datos)


@pytest.fixture
def con_lab(admin):
    crear_ubicacion(admin)
    crear_ubicacion(admin, "Laboratorio 2")
    return admin


def bien(consultar, bien_id):
    return consultar("SELECT * FROM bienes WHERE id = ?", (bien_id,))[0]


def movimientos(consultar, bien_id):
    return [r["tipo"] for r in consultar("SELECT tipo FROM movimientos WHERE bien_id = ? ORDER BY id", (bien_id,))]


# --- utilidades -------------------------------------------------------------

def test_folio_ida_y_vuelta():
    assert folio(42) == "EQ-00042"
    assert id_desde_folio("eq-00042") == 42
    assert id_desde_folio("EQ42") == 42
    assert id_desde_folio("Dell") is None


@pytest.mark.parametrize("entrada,esperado", [
    ("8", (8.0, True)), ("8 GB", (8.0, True)), ("0,5", (0.5, True)), ("", (None, True)),
    (None, (None, True)), (16, (16.0, True)), ("mucha", (None, False)), ("0", (None, False)),
])
def test_leer_numero(entrada, esperado):
    assert leer_numero(entrada) == esperado


# --- ubicaciones ------------------------------------------------------------

def test_crear_ubicacion_y_no_repetir(admin, consultar):
    crear_ubicacion(admin)
    respuesta = crear_ubicacion(admin, "laboratorio 1")
    assert "Ya existe" in respuesta.get_data(as_text=True)
    assert consultar("SELECT COUNT(*) FROM ubicaciones")[0][0] == 1


def test_no_se_desactiva_ubicacion_con_bienes(con_lab, consultar):
    crear_bien(con_lab)
    respuesta = enviar(con_lab, "/ubicaciones/1/editar", {"nombre": "Laboratorio 1", "tipo": "laboratorio"})
    assert "No se puede desactivar" in respuesta.get_data(as_text=True)
    assert consultar("SELECT activo FROM ubicaciones WHERE id = 1")[0][0] == 1


# --- alta y edición ---------------------------------------------------------

def test_alta_de_bien_con_historial_y_auditoria(con_lab, consultar):
    respuesta = crear_bien(con_lab, numero_inventario_oficial="CEC-001", ram_gb="8 GB", fecha_adquisicion="2018-05-10")
    assert respuesta.status_code == 302
    b = bien(consultar, 1)
    assert (b["tipo"], b["numero_inventario_oficial"], b["ram_gb"], b["estado"]) == ("pc", "CEC-001", 8.0, "funciona")
    assert movimientos(consultar, 1) == ["alta"]
    assert consultar("SELECT accion FROM auditoria ORDER BY id DESC LIMIT 1")[0][0] == "bien.crear"
    html = con_lab.get("/inventario/1").get_data(as_text=True)
    assert "EQ-00001" in html and "CEC-001" in html


def test_numero_oficial_no_se_repite(con_lab, consultar):
    crear_bien(con_lab, numero_inventario_oficial="CEC-001")
    respuesta = crear_bien(con_lab, numero_inventario_oficial="cec-001")
    assert "ya lo tiene EQ-00001" in respuesta.get_data(as_text=True)
    assert consultar("SELECT COUNT(*) FROM bienes")[0][0] == 1


def test_validaciones_de_alta(con_lab, consultar):
    casos = [
        ({"tipo": "nave_espacial"}, "tipo de bien válido"),
        ({"marca": "", "modelo": ""}, "al menos marca"),
        ({"ram_gb": "mucha"}, "La RAM"),
        ({"fecha_adquisicion": "2999-01-01"}, "no puede ser futura"),
        ({"ubicacion_id": "99"}, "Elige una ubicación"),
        ({"estado": "dado_de_baja"}, "estado válido"),
    ]
    for campos, mensaje in casos:
        assert mensaje in crear_bien(con_lab, **campos).get_data(as_text=True), mensaje
    assert consultar("SELECT COUNT(*) FROM bienes")[0][0] == 0


def test_guardar_y_capturar_otro_igual(con_lab):
    respuesta = crear_bien(con_lab, numero_inventario_oficial="CEC-001", numero_serie="S1", otro="1")
    assert "copiar=1" in respuesta.headers["Location"]
    html = con_lab.get(respuesta.headers["Location"]).get_data(as_text=True)
    assert 'value="OptiPlex"' in html and 'value="CEC-001"' not in html and 'value="S1"' not in html


def test_editar_registra_solo_cambios_y_no_toca_ubicacion_ni_estado(con_lab, consultar):
    crear_bien(con_lab)
    enviar(con_lab, "/inventario/1/editar", {"tipo": "pc", "marca": "HP", "modelo": "OptiPlex",
                                              "ubicacion_id": "2", "estado": "con_falla"})
    b = bien(consultar, 1)
    assert (b["marca"], b["ubicacion_id"], b["estado"]) == ("HP", 1, "funciona")
    detalle = consultar("SELECT detalle FROM auditoria WHERE accion = 'bien.editar'")[0][0]
    assert "HP" in detalle and "modelo" not in detalle


# --- traslados, periféricos, estados y bajas --------------------------------

def test_traslado_simple(con_lab, consultar):
    crear_bien(con_lab)
    enviar(con_lab, "/inventario/1/trasladar", {"ubicacion_id": "2", "responsable": "Ana"},
           ruta_formulario="/inventario/1")
    assert bien(consultar, 1)["ubicacion_id"] == 2
    mov = consultar("SELECT * FROM movimientos WHERE tipo = 'traslado'")[0]
    assert (mov["ubicacion_origen_id"], mov["ubicacion_destino_id"], mov["responsable"]) == (1, 2, "Ana")


def test_periferico_toma_la_ubicacion_de_su_pc_y_viaja_con_ella(con_lab, consultar):
    crear_bien(con_lab)                                              # 1: PC en Lab 1
    crear_bien(con_lab, tipo="monitor", ubicacion_id="2", asignado_a_id="1")  # 2: monitor de la PC
    assert bien(consultar, 2)["ubicacion_id"] == 1                   # se ubicó con su PC
    enviar(con_lab, "/inventario/1/trasladar", {"ubicacion_id": "2"}, ruta_formulario="/inventario/1")
    assert bien(consultar, 1)["ubicacion_id"] == 2
    assert bien(consultar, 2)["ubicacion_id"] == 2
    assert bien(consultar, 2)["asignado_a_id"] == 1
    assert movimientos(consultar, 2) == ["alta", "traslado"]


def test_trasladar_solo_el_periferico_lo_desasigna(con_lab, consultar):
    crear_bien(con_lab)
    crear_bien(con_lab, tipo="mouse", asignado_a_id="1")
    enviar(con_lab, "/inventario/2/trasladar", {"ubicacion_id": "2"}, ruta_formulario="/inventario/2")
    assert bien(consultar, 2)["asignado_a_id"] is None
    assert movimientos(consultar, 2) == ["alta", "traslado", "asignacion"]


def test_asignar_por_edicion_mueve_el_periferico(con_lab, consultar):
    crear_bien(con_lab)                                   # PC en Lab 1
    crear_bien(con_lab, tipo="teclado", ubicacion_id="2")  # teclado en Lab 2
    enviar(con_lab, "/inventario/2/editar", {"tipo": "teclado", "marca": "Dell", "asignado_a_id": "1"})
    b = bien(consultar, 2)
    assert (b["asignado_a_id"], b["ubicacion_id"]) == (1, 1)
    assert movimientos(consultar, 2) == ["alta", "asignacion", "traslado"]


def test_reglas_de_asignacion(con_lab):
    crear_bien(con_lab)
    crear_bien(con_lab, tipo="monitor")
    assert "no se puede asignar a otra computadora" in crear_bien(con_lab, asignado_a_id="1").get_data(as_text=True)
    assert "Solo se puede asignar" in crear_bien(con_lab, tipo="mouse", asignado_a_id="2").get_data(as_text=True)


def test_cambiar_estado(con_lab, consultar):
    crear_bien(con_lab)
    enviar(con_lab, "/inventario/1/estado", {"estado": "con_falla", "observaciones": "No enciende"},
           ruta_formulario="/inventario/1")
    assert bien(consultar, 1)["estado"] == "con_falla"
    mov = consultar("SELECT * FROM movimientos WHERE tipo = 'cambio_estado'")[0]
    assert (mov["estado_anterior"], mov["estado_nuevo"], mov["observaciones"]) == ("funciona", "con_falla", "No enciende")


def test_baja_definitiva_libera_perifericos_y_conserva_historial(con_lab, consultar):
    crear_bien(con_lab)
    crear_bien(con_lab, tipo="monitor", asignado_a_id="1")
    respuesta = enviar(con_lab, "/inventario/1/baja", {"motivo": "obsoleto", "fecha_baja": "2026-12-01"},
                       ruta_formulario="/inventario/1")
    assert respuesta.status_code == 302
    b = bien(consultar, 1)
    assert (b["estado"], b["motivo_baja"], b["fecha_baja"]) == ("dado_de_baja", "Obsoleto", "2026-12-01")
    assert bien(consultar, 2)["asignado_a_id"] is None
    # No vuelve: ni por la interfaz…
    enviar(con_lab, "/inventario/1/estado", {"estado": "funciona"}, ruta_formulario="/inventario/2")
    assert bien(consultar, 1)["estado"] == "dado_de_baja"
    # …ni editando la base directamente.
    with pytest.raises(sqlite3.IntegrityError):
        con = conectar(con_lab.application.config["DATABASE"])
        con.execute("UPDATE bienes SET estado = 'funciona' WHERE id = 1")
    # La lista normal no muestra las bajas; el filtro sí.
    assert "EQ-00001" not in con_lab.get("/inventario/").get_data(as_text=True)
    assert "EQ-00001" in con_lab.get("/inventario/?estado=dado_de_baja").get_data(as_text=True)


def test_baja_con_motivo_otro_pide_detalle(con_lab, consultar):
    crear_bien(con_lab)
    enviar(con_lab, "/inventario/1/baja", {"motivo": "otro"}, ruta_formulario="/inventario/1")
    assert bien(consultar, 1)["estado"] == "funciona"


def test_bienes_y_movimientos_no_se_borran(con_lab):
    crear_bien(con_lab)
    con = conectar(con_lab.application.config["DATABASE"])
    for sql in ("DELETE FROM bienes", "DELETE FROM movimientos", "UPDATE movimientos SET tipo = 'baja'",
                "DELETE FROM ubicaciones"):
        with pytest.raises(sqlite3.IntegrityError):
            con.execute(sql)


# --- búsqueda y permisos ----------------------------------------------------

def test_busqueda_y_filtros(con_lab):
    crear_bien(con_lab, numero_serie="SERIE-XYZ")
    crear_bien(con_lab, tipo="proyector", marca="Epson", modelo="X41", ubicacion_id="2")
    lista = lambda q: con_lab.get(f"/inventario/?{q}").get_data(as_text=True)
    assert "EQ-00002" in lista("q=epson") and "EQ-00001" not in lista("q=epson")
    assert "EQ-00001" in lista("q=xyz")
    assert "EQ-00002" in lista("q=EQ-2")
    assert "EQ-00001" not in lista("tipo=proyector")
    assert "EQ-00002" not in lista("ubicacion=1")


def test_oficina_consulta_pero_no_edita(app, con_lab):
    crear_bien(con_lab)
    enviar(con_lab, "/usuarios/nuevo", {"nombre": "Ofi", "usuario": "ofi", "rol": "oficina",
                                        "password": "inicial-123", "confirmacion": "inicial-123"})
    otro = app.test_client()
    iniciar_sesion(otro, "ofi", "inicial-123")
    enviar(otro, "/mi-cuenta/contrasena", {"actual": "inicial-123", "nueva": "nueva-clave-9",
                                           "confirmacion": "nueva-clave-9"})
    assert otro.get("/inventario/").status_code == 200
    html = otro.get("/inventario/1").get_data(as_text=True)
    assert otro.get("/inventario/1").status_code == 200 and "Dar de baja" not in html
    for ruta in ("/inventario/nuevo", "/inventario/1/editar", "/ubicaciones/", "/inventario/importar/"):
        assert otro.get(ruta).status_code == 403, ruta


def test_tablero_muestra_resumen(con_lab):
    crear_bien(con_lab, estado="con_falla")
    html = con_lab.get("/").get_data(as_text=True)
    assert "bienes vigentes" in html and "Laboratorio 1" in html
