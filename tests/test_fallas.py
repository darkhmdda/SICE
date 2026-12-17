import sqlite3
from datetime import date, timedelta

import pytest

from conftest import enviar, iniciar_sesion
from sice.catalogos import folio_falla, partes_folio_falla
from sice.db import conectar
from test_inventario import crear_bien, crear_ubicacion

ANIO = date.today().year


@pytest.fixture
def con_equipos(admin):
    crear_ubicacion(admin)
    crear_ubicacion(admin, "Laboratorio 2")
    crear_bien(admin)                                   # EQ-00001 PC
    crear_bien(admin, tipo="monitor", asignado_a_id="1")  # EQ-00002 monitor
    return admin


def reportar(cliente, bien="EQ-00001 · Dell OptiPlex", **campos):
    datos = {"bien": bien, "reportado_por": "Prof. Ana", "tipo": "no_enciende",
             "descripcion": "No enciende", "prioridad": "media", "estado_equipo": "con_falla"}
    datos.update(campos)
    return enviar(cliente, "/fallas/nueva", datos)


def accion(cliente, falla_id, nombre, **datos):
    return enviar(cliente, f"/fallas/{falla_id}/{nombre}", datos, ruta_formulario=f"/fallas/{falla_id}")


def falla(consultar, falla_id=1):
    return consultar("SELECT * FROM fallas WHERE id = ?", (falla_id,))[0]


def estado_bien(consultar, bien_id=1):
    return consultar("SELECT estado FROM bienes WHERE id = ?", (bien_id,))[0][0]


def seguimiento(consultar, falla_id=1):
    return [r[0] for r in consultar("SELECT tipo FROM fallas_seguimiento WHERE falla_id = ? ORDER BY id", (falla_id,))]


def test_folio():
    assert folio_falla(2027, 3) == "F-2027-0003"
    assert partes_folio_falla("f2027-3") == (2027, 3)
    assert partes_folio_falla("EQ-00001") is None


def test_reportar_falla_crea_folio_y_marca_el_equipo(con_equipos, consultar):
    respuesta = reportar(con_equipos, grupo="3A", causa="mal_uso")
    assert respuesta.status_code == 302
    f = falla(consultar)
    assert (f["anio"], f["numero"], f["estado"], f["grupo"], f["causa"]) == (ANIO, 1, "abierta", "3A", "mal_uso")
    assert estado_bien(consultar) == "con_falla"
    assert seguimiento(consultar) == ["reporte"]
    mov = consultar("SELECT observaciones FROM movimientos WHERE tipo = 'cambio_estado'")[0][0]
    assert mov == f"Falla F-{ANIO}-0001"
    reportar(con_equipos)
    assert falla(consultar, 2)["numero"] == 2  # consecutivo
    html = con_equipos.get("/fallas/2").get_data(as_text=True)
    assert f"F-{ANIO}-0002" in html and "otras 1 falla" in html


def test_reporte_no_mejora_el_estado_del_equipo(con_equipos, consultar):
    reportar(con_equipos, estado_equipo="fuera_de_servicio")
    reportar(con_equipos, estado_equipo="con_falla")
    assert estado_bien(consultar) == "fuera_de_servicio"


def test_validaciones_de_reporte(con_equipos, consultar):
    casos = [({"bien": "lo que sea"}, "Elige el equipo"), ({"tipo": ""}, "tipo de falla"),
             ({"descripcion": ""}, "Describe"), ({"reportado_por": ""}, "quién vio"),
             ({"prioridad": "urgentisima"}, "prioridad"), ({"estado_equipo": "funciona"}, "se puede usar")]
    for campos, mensaje in casos:
        assert mensaje in reportar(con_equipos, **campos).get_data(as_text=True), mensaje
    assert consultar("SELECT COUNT(*) FROM fallas")[0][0] == 0


def test_no_se_reporta_en_equipo_dado_de_baja(con_equipos, consultar):
    enviar(con_equipos, "/inventario/1/baja", {"motivo": "obsoleto"}, ruta_formulario="/inventario/1")
    assert "Elige el equipo" in reportar(con_equipos).get_data(as_text=True)


def test_ciclo_completo_atender_y_resolver_con_mantenimiento(con_equipos, consultar):
    reportar(con_equipos)
    accion(con_equipos, 1, "atender", nota="Voy en camino")
    assert falla(consultar)["estado"] == "en_proceso"
    assert falla(consultar)["atendida_por_id"] == 1
    accion(con_equipos, 1, "resolver", solucion="Se cambió la fuente", causa="electrica",
           estado_equipo="funciona", registrar_mantenimiento="1", tipo_mantenimiento="cambio_pieza",
           fecha_mantenimiento=date.today().isoformat(), realizado_por="Técnico")
    f = falla(consultar)
    assert (f["estado"], f["causa"], f["solucion"], f["cerrada_por_id"]) == ("resuelta", "electrica", "Se cambió la fuente", 1)
    assert estado_bien(consultar) == "funciona"
    mant = consultar("SELECT bien_id, falla_id, tipo, realizado_por FROM mantenimientos")
    assert [tuple(m) for m in mant] == [(1, 1, "cambio_pieza", "Técnico")]
    assert seguimiento(consultar) == ["reporte", "atencion", "resolucion"]
    acciones = {r[0] for r in consultar("SELECT accion FROM auditoria")}
    assert {"falla.reportar", "falla.atender", "falla.resolver", "mantenimiento.registrar"} <= acciones


def test_resolver_exige_causa_y_solucion(con_equipos, consultar):
    reportar(con_equipos)
    accion(con_equipos, 1, "resolver", solucion="", causa="", estado_equipo="funciona")
    assert falla(consultar)["estado"] == "abierta"
    accion(con_equipos, 1, "resolver", solucion="x", causa="desgaste", estado_equipo="funciona",
           registrar_mantenimiento="1", tipo_mantenimiento="reparacion",
           fecha_mantenimiento=(date.today() + timedelta(days=3)).isoformat())
    assert falla(consultar)["estado"] == "abierta"  # fecha futura rechazada


def test_resolver_sin_mantenimiento(con_equipos, consultar):
    reportar(con_equipos)
    accion(con_equipos, 1, "resolver", solucion="Se reinició", causa="software", estado_equipo="funciona")
    assert falla(consultar)["estado"] == "resuelta"
    assert consultar("SELECT COUNT(*) FROM mantenimientos")[0][0] == 0


def test_cancelar_y_reabrir(con_equipos, consultar):
    reportar(con_equipos)
    accion(con_equipos, 1, "cancelar", motivo="")
    assert falla(consultar)["estado"] == "abierta"  # el motivo es obligatorio
    accion(con_equipos, 1, "cancelar", motivo="No era falla", estado_equipo="funciona")
    assert falla(consultar)["estado"] == "cancelada" and estado_bien(consultar) == "funciona"
    accion(con_equipos, 1, "reabrir", motivo="Volvió a fallar")
    f = falla(consultar)
    assert (f["estado"], f["fecha_cierre"], f["cerrada_por_id"]) == ("abierta", None, None)
    assert estado_bien(consultar) == "con_falla"
    assert seguimiento(consultar) == ["reporte", "cancelacion", "reapertura"]


def test_transiciones_invalidas(con_equipos, consultar):
    reportar(con_equipos)
    accion(con_equipos, 1, "reabrir", motivo="x")
    assert falla(consultar)["estado"] == "abierta"
    accion(con_equipos, 1, "resolver", solucion="ok", causa="otra", estado_equipo="funciona")
    accion(con_equipos, 1, "atender")
    accion(con_equipos, 1, "cancelar", motivo="x")
    assert falla(consultar)["estado"] == "resuelta"


def test_prioridad_y_notas(con_equipos, consultar):
    reportar(con_equipos)
    accion(con_equipos, 1, "prioridad", prioridad="alta")
    accion(con_equipos, 1, "nota", nota="Se pidió la pieza")
    assert falla(consultar)["prioridad"] == "alta"
    assert seguimiento(consultar) == ["reporte", "prioridad", "nota"]


def test_baja_del_equipo_cancela_sus_fallas(con_equipos, consultar):
    reportar(con_equipos)
    respuesta = enviar(con_equipos, "/inventario/1/baja", {"motivo": "obsoleto"}, ruta_formulario="/inventario/1",
                       follow_redirects=True)
    assert "Se cancelaron 1 falla" in respuesta.get_data(as_text=True)
    assert falla(consultar)["estado"] == "cancelada"
    accion(con_equipos, 1, "reabrir", motivo="x")
    assert falla(consultar)["estado"] == "cancelada"


def test_lista_pendientes_ordenada_y_filtros(con_equipos, consultar, app):
    reportar(con_equipos, prioridad="baja", descripcion="Lenta")
    reportar(con_equipos, prioridad="alta", descripcion="Sin imagen", bien="EQ-00002")
    reportar(con_equipos, prioridad="media", descripcion="Ya resuelta")
    accion(con_equipos, 3, "resolver", solucion="ok", causa="otra", estado_equipo="funciona")
    html = con_equipos.get("/fallas/").get_data(as_text=True)
    assert html.index("Sin imagen") < html.index("Lenta") and "Ya resuelta" not in html
    assert "Ya resuelta" in con_equipos.get("/fallas/?estado=resuelta").get_data(as_text=True)
    assert "Lenta" not in con_equipos.get("/fallas/?q=EQ-00002").get_data(as_text=True)
    assert "Sin imagen" in con_equipos.get(f"/fallas/?q=F-{ANIO}-2&estado=todas").get_data(as_text=True)


def test_falla_atrasada(con_equipos, consultar, app):
    reportar(con_equipos, prioridad="alta")
    hace_tres_dias = (date.today() - timedelta(days=3)).isoformat() + " 08:00:00"
    con = conectar(app.config["DATABASE"])
    con.execute("UPDATE fallas SET fecha_reporte = ?", (hace_tres_dias,))
    con.commit()
    assert "atrasada" in con_equipos.get("/fallas/").get_data(as_text=True)
    assert "atrasada" in con_equipos.get("/").get_data(as_text=True)


def test_docente_reporta_pero_no_atiende(app, con_equipos, consultar):
    enviar(con_equipos, "/usuarios/nuevo", {"nombre": "Prof. Luis", "usuario": "luis", "rol": "docente",
                                            "password": "inicial-123", "confirmacion": "inicial-123"})
    docente = app.test_client()
    iniciar_sesion(docente, "luis", "inicial-123")
    enviar(docente, "/mi-cuenta/contrasena", {"actual": "inicial-123", "nueva": "nueva-clave-9",
                                              "confirmacion": "nueva-clave-9"})
    assert reportar(docente).status_code == 302
    assert falla(consultar)["capturada_por_id"] == 2
    assert accion(docente, 1, "nota", nota="Sigue igual").status_code == 302
    for nombre in ("atender", "resolver", "cancelar", "prioridad"):
        assert accion(docente, 1, nombre).status_code == 403, nombre
    html = docente.get("/fallas/1").get_data(as_text=True)
    assert "Resolver" not in html and "Agregar" in html
    assert docente.get("/mantenimiento/nuevo").status_code == 403
    assert docente.get("/inventario/nuevo").status_code == 403


def test_fallas_y_seguimiento_no_se_borran(con_equipos, app):
    reportar(con_equipos)
    con = conectar(app.config["DATABASE"])
    for sql in ("DELETE FROM fallas", "DELETE FROM fallas_seguimiento", "UPDATE fallas_seguimiento SET nota = 'x'"):
        with pytest.raises(sqlite3.IntegrityError):
            con.execute(sql)
    with pytest.raises(sqlite3.IntegrityError):  # resuelta sin solución
        con.execute("UPDATE fallas SET estado = 'resuelta'")


def test_hoja_impresa_de_la_falla_y_del_equipo(con_equipos):
    reportar(con_equipos, descripcion="No enciende <b>nada</b>")
    accion(con_equipos, 1, "atender", nota="Voy en camino")
    accion(con_equipos, 1, "resolver", solucion="Se cambió la fuente", causa="electrica",
           estado_equipo="funciona", registrar_mantenimiento="1", tipo_mantenimiento="cambio_pieza",
           fecha_mantenimiento=date.today().isoformat(), realizado_por="Técnico")
    assert 'href="/fallas/1/hoja"' in con_equipos.get("/fallas/1").get_data(as_text=True)
    hoja = con_equipos.get("/fallas/1/hoja").get_data(as_text=True)
    folio = folio_falla(date.today().year, 1)
    assert "Reporte de falla" in hoja and folio in hoja and "EQ-00001" in hoja
    assert "Se cambió la fuente" in hoja and "Técnico" in hoja and "Voy en camino" in hoja
    assert "Recibe el equipo de conformidad" in hoja and "window.print()" in hoja
    assert "<b>nada</b>" not in hoja and "&lt;b&gt;nada&lt;/b&gt;" in hoja  # el texto se escapa
    assert "navbar-sice" in hoja and 'data-navegar="atras"' in hoja  # con el menú del SICE

    assert 'href="/inventario/1/hoja"' in con_equipos.get("/inventario/1").get_data(as_text=True)
    equipo = con_equipos.get("/inventario/1/hoja").get_data(as_text=True)
    assert "Hoja del equipo" in equipo and folio in equipo and "EQ-00002" in equipo  # su monitor
    assert "navbar-sice" in equipo
    assert "Cambio de pieza" in equipo or "cambio" in equipo.lower()
    assert con_equipos.get("/fallas/99/hoja").status_code == 404
    assert con_equipos.get("/inventario/99/hoja").status_code == 404

