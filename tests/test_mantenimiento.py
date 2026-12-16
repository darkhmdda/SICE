import sqlite3
from datetime import date, timedelta

import pytest

from conftest import enviar
from sice.db import conectar
from test_inventario import crear_bien, crear_ubicacion

HOY = date.today().isoformat()


@pytest.fixture
def con_lab(admin):
    crear_ubicacion(admin)
    crear_ubicacion(admin, "Laboratorio 2")
    crear_bien(admin)                                    # 1 PC lab 1
    crear_bien(admin)                                    # 2 PC lab 1
    crear_bien(admin, tipo="proyector", marca="Epson")   # 3 proyector lab 1
    crear_bien(admin, ubicacion_id="2")                  # 4 PC lab 2
    return admin


def test_registrar_un_equipo(con_lab, consultar):
    respuesta = enviar(con_lab, "/mantenimiento/nuevo",
                       {"bien": "EQ-00001", "tipo": "limpieza", "fecha": HOY, "realizado_por": "Técnico"})
    assert respuesta.headers["Location"].endswith("/inventario/1")
    fila = consultar("SELECT bien_id, tipo, fecha, realizado_por, usuario_id FROM mantenimientos")[0]
    assert tuple(fila) == (1, "limpieza", HOY, "Técnico", 1)
    assert "Limpieza" in con_lab.get("/inventario/1").get_data(as_text=True)


def test_registrar_varios_de_una_ubicacion(con_lab, consultar):
    html = con_lab.get("/mantenimiento/nuevo?ubicacion=1").get_data(as_text=True)
    assert 'value="1" id="b1" checked' in html and 'value="3" id="b3" >' in html  # PCs marcadas, proyector no
    assert 'id="b4"' not in html                                                 # otra ubicación
    enviar(con_lab, "/mantenimiento/nuevo?ubicacion=1",
           {"ubicacion": "1", "bien_ids": ["1", "3", "4"], "tipo": "antivirus", "fecha": HOY},
           ruta_formulario="/mantenimiento/nuevo?ubicacion=1")
    ids = [r[0] for r in consultar("SELECT bien_id FROM mantenimientos ORDER BY bien_id")]
    assert ids == [1, 3]  # el 4 no es de esa ubicación: se ignora
    assert consultar("SELECT COUNT(*) FROM auditoria WHERE accion = 'mantenimiento.registrar'")[0][0] == 2


def test_validaciones(con_lab, consultar):
    casos = [({"bien": "nada"}, "Elige el equipo"), ({"tipo": "magia"}, "tipo de servicio"),
             ({"fecha": (date.today() + timedelta(days=1)).isoformat()}, "no puede ser futura"),
             ({"fecha": "31/12/2026"}, "no es válida")]
    for campos, mensaje in casos:
        datos = {"bien": "EQ-00001", "tipo": "limpieza", "fecha": HOY, **campos}
        assert mensaje in enviar(con_lab, "/mantenimiento/nuevo", datos).get_data(as_text=True), mensaje
    respuesta = enviar(con_lab, "/mantenimiento/nuevo?ubicacion=1",
                       {"ubicacion": "1", "tipo": "limpieza", "fecha": HOY}, ruta_formulario="/mantenimiento/nuevo?ubicacion=1")
    assert "Marca al menos un equipo" in respuesta.get_data(as_text=True)
    assert consultar("SELECT COUNT(*) FROM mantenimientos")[0][0] == 0


def test_lista_y_filtros(con_lab):
    enviar(con_lab, "/mantenimiento/nuevo", {"bien": "EQ-00001", "tipo": "limpieza", "fecha": HOY})
    enviar(con_lab, "/mantenimiento/nuevo", {"bien": "EQ-00004", "tipo": "formateo", "fecha": HOY})
    lista = lambda q: con_lab.get(f"/mantenimiento/?{q}").get_data(as_text=True)
    assert "EQ-00001" in lista("") and "EQ-00004" in lista("")
    assert "EQ-00004" not in lista("tipo=limpieza")
    assert "EQ-00001" not in lista("ubicacion=2")
    assert "EQ-00001" not in lista("q=EQ-4")


def test_mantenimientos_no_se_modifican(con_lab, app):
    enviar(con_lab, "/mantenimiento/nuevo", {"bien": "EQ-00001", "tipo": "limpieza", "fecha": HOY})
    con = conectar(app.config["DATABASE"])
    for sql in ("UPDATE mantenimientos SET tipo = 'otro'", "DELETE FROM mantenimientos"):
        with pytest.raises(sqlite3.IntegrityError):
            con.execute(sql)
