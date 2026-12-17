import sqlite3
from datetime import date, datetime, timedelta

import pytest

from conftest import enviar, iniciar_sesion
from sice.catalogos import folio_prestamo, partes_folio_prestamo
from sice.db import conectar
from sice.prestamos import leer_fecha_hora
from test_inventario import crear_bien, crear_ubicacion

ANIO = date.today().year
MANANA = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")


@pytest.fixture
def con_equipos(admin):
    crear_ubicacion(admin)
    crear_bien(admin, tipo="proyector", marca="Epson")      # EQ-00001
    crear_bien(admin, tipo="cable", marca="HDMI")           # EQ-00002
    crear_bien(admin, tipo="laptop", marca="Lenovo")        # EQ-00003
    return admin


def prestar(cliente, bienes=("EQ-00001 · Proyector Epson",), **campos):
    datos = {"solicitante": "Prof. Ana López", "area": "5°B", "motivo": "Exposición",
             "fecha_compromiso": MANANA, "bien": list(bienes)}
    datos.update(campos)
    return enviar(cliente, "/prestamos/nuevo", datos)


def devolver(cliente, prestamo_id=1, **datos):
    return enviar(cliente, f"/prestamos/{prestamo_id}/devolver", datos, ruta_formulario=f"/prestamos/{prestamo_id}")


def prestamo(consultar, prestamo_id=1):
    return consultar("SELECT * FROM prestamos WHERE id = ?", (prestamo_id,))[0]


def items(consultar, prestamo_id=1):
    return consultar("SELECT * FROM prestamo_bienes WHERE prestamo_id = ? ORDER BY id", (prestamo_id,))


def vencer(app, prestamo_id=1):
    """Pone la fecha de devolución en el pasado (como si hubiera pasado el tiempo)."""
    con = conectar(app.config["DATABASE"])
    con.execute("UPDATE prestamos SET fecha_salida = '2020-01-01 08:00:00', fecha_compromiso = '2020-01-01 15:00:00' "
                "WHERE id = ?", (prestamo_id,))
    con.commit()
    con.close()


def test_folio_y_fecha():
    assert folio_prestamo(2027, 7) == "P-2027-0007"
    assert partes_folio_prestamo("p2027-7") == (2027, 7)
    assert partes_folio_prestamo("F-2027-0001") is None
    assert leer_fecha_hora("2027-01-15T15:00") == "2027-01-15 15:00:00"
    assert leer_fecha_hora("mañana") is None


def test_prestar_varios_equipos_en_un_vale(con_equipos, consultar):
    respuesta = prestar(con_equipos, bienes=["EQ-00001 · Proyector", "EQ-00002 · Cable"])
    assert respuesta.status_code == 302
    p = prestamo(consultar)
    assert (p["anio"], p["numero"], p["estado"], p["solicitante"]) == (ANIO, 1, "activo", "Prof. Ana López")
    assert [(i["bien_id"], i["pendiente"]) for i in items(consultar)] == [(1, 1), (2, 1)]
    detalle = con_equipos.get("/prestamos/1").get_data(as_text=True)
    assert f"P-{ANIO}-0001" in detalle and "EQ-00002" in detalle
    vale = con_equipos.get("/prestamos/1/vale").get_data(as_text=True)
    assert "Vale de préstamo" in vale and "Prof. Ana López" in vale
    assert "navbar-sice" in vale and "window.print()" in vale
    assert consultar("SELECT accion FROM auditoria WHERE accion = 'prestamo.crear'")


def test_validaciones(con_equipos, consultar):
    html = prestar(con_equipos, bienes=["EQ-00099"], solicitante="").get_data(as_text=True)
    assert "Escribe quién se lleva" in html and "no es un equipo del inventario" in html
    html = prestar(con_equipos, bienes=["EQ-00001", "EQ-00001"]).get_data(as_text=True)
    assert "está repetido" in html
    html = prestar(con_equipos, fecha_compromiso="2020-01-01T10:00").get_data(as_text=True)
    assert "posterior a este momento" in html
    assert consultar("SELECT COUNT(*) FROM prestamos")[0][0] == 0


def test_no_se_presta_dos_veces_ni_fuera_de_servicio(con_equipos, app, consultar):
    prestar(con_equipos)
    html = prestar(con_equipos).get_data(as_text=True)
    assert "ya está prestado" in html
    crear_bien(con_equipos, tipo="proyector", estado="fuera_de_servicio")  # EQ-00004
    html = prestar(con_equipos, bienes=["EQ-00004"]).get_data(as_text=True)
    assert "no se puede prestar" in html
    # La base también lo impide aunque alguien se salte la validación.
    con = conectar(app.config["DATABASE"])
    with pytest.raises(sqlite3.IntegrityError):
        con.execute("INSERT INTO prestamo_bienes (prestamo_id, bien_id) VALUES (1, 1)")
    con.close()


def test_devolucion_parcial_y_total(con_equipos, consultar):
    prestar(con_equipos, bienes=["EQ-00001", "EQ-00002"])
    devolver(con_equipos, equipo=["1"], condicion_1="bien")
    assert prestamo(consultar)["estado"] == "activo"
    assert [i["pendiente"] for i in items(consultar)] == [0, 1]
    respuesta = devolver(con_equipos, equipo=["2"], condicion_2="con_detalles", observaciones_2="Punta doblada")
    assert respuesta.status_code == 302
    p = prestamo(consultar)
    assert p["estado"] == "devuelto" and p["fecha_cierre"]
    assert items(consultar)[1]["observaciones_devolucion"] == "Punta doblada"
    # Se puede volver a prestar.
    prestar(con_equipos)
    assert prestamo(consultar, 2)["numero"] == 2


def test_devolver_con_detalles_pide_observacion(con_equipos, consultar):
    prestar(con_equipos)
    html = enviar(con_equipos, "/prestamos/1/devolver", {"equipo": ["1"], "condicion_1": "con_detalles"},
                  ruta_formulario="/prestamos/1", follow_redirects=True).get_data(as_text=True)
    assert "Describe qué tiene" in html
    assert items(consultar)[0]["pendiente"] == 1


def test_devolver_con_falla_genera_reporte(con_equipos, consultar):
    prestar(con_equipos)
    devolver(con_equipos, equipo=["1"], condicion_1="con_falla", observaciones_1="No prende la lámpara")
    falla = consultar("SELECT * FROM fallas")[0]
    assert "No prende la lámpara" in falla["descripcion"] and f"P-{ANIO}-0001" in falla["descripcion"]
    assert falla["grupo"] == "5°B"
    assert items(consultar)[0]["falla_id"] == falla["id"]
    assert consultar("SELECT estado FROM bienes WHERE id = 1")[0][0] == "con_falla"


def test_prorroga_y_cancelacion(con_equipos, consultar):
    prestar(con_equipos)
    nueva = (datetime.now() + timedelta(days=3)).strftime("%Y-%m-%dT%H:%M")
    enviar(con_equipos, "/prestamos/1/prorroga", {"fecha_compromiso": nueva, "motivo": "La ocupa toda la semana"},
           ruta_formulario="/prestamos/1")
    assert prestamo(consultar)["fecha_compromiso"].startswith(nueva.replace("T", " "))
    enviar(con_equipos, "/prestamos/1/cancelar", {"motivo": ""}, ruta_formulario="/prestamos/1")
    assert prestamo(consultar)["estado"] == "activo"
    enviar(con_equipos, "/prestamos/1/cancelar", {"motivo": "Capturado por error"}, ruta_formulario="/prestamos/1")
    p = prestamo(consultar)
    assert p["estado"] == "cancelado" and items(consultar)[0]["pendiente"] == 0
    acciones = [r[0] for r in consultar("SELECT accion FROM auditoria WHERE entidad = 'prestamos' ORDER BY id")]
    assert acciones == ["prestamo.crear", "prestamo.prorroga", "prestamo.cancelar"]


def test_no_se_cancela_si_ya_se_devolvio_algo(con_equipos, consultar):
    prestar(con_equipos, bienes=["EQ-00001", "EQ-00002"])
    devolver(con_equipos, equipo=["1"], condicion_1="bien")
    enviar(con_equipos, "/prestamos/1/cancelar", {"motivo": "x"}, ruta_formulario="/prestamos/1")
    assert prestamo(consultar)["estado"] == "activo"


def test_vencidos_en_lista_tablero_y_menu(con_equipos, app):
    prestar(con_equipos)
    prestar(con_equipos, bienes=["EQ-00003"], solicitante="Lic. Pedro")
    vencer(app, 1)
    vencidos = con_equipos.get("/prestamos/?estado=vencidos").get_data(as_text=True)
    assert "Prof. Ana López" in vencidos and "Lic. Pedro" not in vencidos
    inicio = con_equipos.get("/").get_data(as_text=True)
    assert "Préstamos vencidos o que vencen hoy" in inicio and "Vencido" in inicio
    assert 'title="Préstamos vencidos">1<' in inicio
    ficha = con_equipos.get("/inventario/1").get_data(as_text=True)
    assert "Prestado a" in ficha and "(vencido)" in ficha
    busqueda = con_equipos.get("/prestamos/?estado=todos&q=EQ-00003").get_data(as_text=True)
    assert "Lic. Pedro" in busqueda and "Prof. Ana López" not in busqueda


def test_inventario_marca_prestados_e_impide_la_baja(con_equipos, consultar):
    prestar(con_equipos)
    lista = con_equipos.get("/inventario/?estado=prestados").get_data(as_text=True)
    assert "EQ-00001" in lista and "EQ-00002" not in lista and "Prestado" in lista
    enviar(con_equipos, "/inventario/1/baja", {"motivo": "obsoleto"}, ruta_formulario="/inventario/1")
    assert consultar("SELECT estado FROM bienes WHERE id = 1")[0][0] != "dado_de_baja"


def test_prestamos_no_se_borran_ni_se_reabren(con_equipos, app):
    prestar(con_equipos)
    devolver(con_equipos, equipo=["1"], condicion_1="bien")
    con = conectar(app.config["DATABASE"])
    for sql in ("DELETE FROM prestamos", "DELETE FROM prestamo_bienes",
                "UPDATE prestamos SET estado = 'activo'", "UPDATE prestamo_bienes SET pendiente = 1"):
        with pytest.raises(sqlite3.IntegrityError):
            con.execute(sql)
    con.close()


def test_permisos(app, con_equipos):
    prestar(con_equipos)
    enviar(con_equipos, "/usuarios/nuevo", {"nombre": "Docente", "usuario": "docente", "rol": "docente",
                                            "password": "temporal-123", "confirmacion": "temporal-123"})
    enviar(con_equipos, "/usuarios/nuevo", {"nombre": "Oficina", "usuario": "oficina", "rol": "oficina",
                                            "password": "temporal-123", "confirmacion": "temporal-123"})
    for usuario, ver in (("docente", 403), ("oficina", 200)):
        cliente = app.test_client()
        iniciar_sesion(cliente, usuario, "temporal-123")
        enviar(cliente, "/mi-cuenta/contrasena", {"actual": "temporal-123", "nueva": "nueva-clave-1", "confirmacion": "nueva-clave-1"})
        assert cliente.get("/prestamos/").status_code == ver
        assert cliente.get("/prestamos/nuevo").status_code == ver
        assert cliente.get("/respaldos/").status_code == 403
