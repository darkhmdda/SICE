"""Protección contra cortes de luz (v0.8.0, decisión 0015)."""

import sqlite3

import pytest

from sice import _clave_secreta, configuracion, create_app, recuperacion, respaldos
from sice.db import conectar
from sice.utiles import escribir_seguro

from conftest import crear_admin, enviar, iniciar_sesion


def _danar(ruta_db):
    """Simula un daño: basura sobre el encabezado del archivo (como un sector que quedó mal escrito)."""
    with open(ruta_db, "r+b") as archivo:
        archivo.write(b"\x00apagon" * 20)
    for extra in ("-wal", "-shm"):
        ruta = ruta_db.with_name(ruta_db.name + extra)
        if ruta.exists():
            ruta.unlink()


@pytest.fixture
def instalacion(tmp_path, monkeypatch):
    """Una instalación con administrador y un respaldo manual, ya cerrada."""
    monkeypatch.setenv("SICE_DATA_DIR", str(tmp_path))
    app = create_app({"TESTING": True})
    cliente = app.test_client()
    crear_admin(cliente)
    iniciar_sesion(cliente)
    assert enviar(cliente, "/respaldos/crear", {}, "/respaldos/").status_code == 302
    return tmp_path


def test_escritura_segura_no_deja_archivos_a_medias(tmp_path):
    ruta = tmp_path / "ejemplo.txt"
    escribir_seguro(ruta, "uno")
    escribir_seguro(ruta, "dos")
    assert ruta.read_text(encoding="utf-8") == "dos"
    assert not list(tmp_path.glob("*.parcial"))
    configuracion.guardar(tmp_path, conservar=12)
    assert configuracion.leer(tmp_path)["conservar"] == 12
    assert not list(tmp_path.glob("*.parcial"))


def test_clave_secreta_vacia_se_regenera(tmp_path):
    (tmp_path / "secret_key").write_text("", encoding="utf-8")  # un apagón mientras se creaba
    clave = _clave_secreta(tmp_path)
    assert len(clave) == 64
    assert _clave_secreta(tmp_path) == clave


def test_cada_guardado_se_asienta_en_el_disco(app):
    con = conectar(app.config["DATABASE"])
    try:
        assert con.execute("PRAGMA synchronous").fetchone()[0] == 2  # FULL
        assert con.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    finally:
        con.close()


def test_respaldo_se_revisa_antes_de_aceptarlo(app, monkeypatch):
    datos = app.config["DATA_DIR"]
    bueno = respaldos.crear(app.config["DATABASE"], datos, "automatico")
    assert bueno["ruta"].exists() and not list(respaldos.carpeta(datos).glob("*.parcial"))
    # Si la copia sale dañada, no se acepta ni se borran los respaldos anteriores.
    monkeypatch.setattr(respaldos, "_revisar_copia", lambda ruta: "página dañada")
    monkeypatch.setattr(respaldos, "depurar", lambda *a: pytest.fail("no debe depurar"))
    with pytest.raises(sqlite3.DatabaseError):
        respaldos.crear(app.config["DATABASE"], datos, "automatico")
    assert [r["nombre"] for r in respaldos.listar(datos)] == [bueno["ruta"].name]
    assert not list(respaldos.carpeta(datos).glob("*.parcial"))


def test_respaldo_a_medias_se_limpia_al_arrancar(tmp_path, monkeypatch):
    monkeypatch.setenv("SICE_DATA_DIR", str(tmp_path))
    create_app({"TESTING": True})
    parcial = respaldos.carpeta(tmp_path) / "sice-20270101-101010-automatico.db.parcial"
    parcial.write_bytes(b"a medias")
    assert respaldos.listar(tmp_path) == []  # no cuenta como respaldo
    create_app({"TESTING": True})
    assert not parcial.exists()


def test_base_sana_al_arrancar(admin):
    html = admin.get("/respaldos/").get_data(as_text=True)
    assert "Revisión de la base al arrancar" in html and "sana" in html


def test_base_danada_entra_en_modo_de_recuperacion(instalacion):
    ruta_db = instalacion / "sice.db"
    _danar(ruta_db)
    app = create_app({"TESTING": True, "RESPALDO_AUTOMATICO": True})
    assert app.config["BASE_DANADA"]
    copias = list((instalacion / recuperacion.CARPETA_DANADAS).glob("*/sice.db"))
    assert len(copias) == 1  # la base dañada se guarda, no se borra
    cliente = app.test_client()

    pagina = cliente.get("/inventario/")
    html = pagina.get_data(as_text=True)
    assert pagina.status_code == 503 and "necesita recuperarse" in html and "RESTAURAR" in html
    assert cliente.get("/salud").status_code == 200  # el ícono del reloj sigue sabiendo que corre
    # Ningún respaldo automático con la base dañada: los buenos no se reemplazan.
    assert [r["motivo"] for r in respaldos.listar(instalacion)] == ["manual"]

    # Desde otra PC de la red solo se avisa.
    otra = app.test_client()
    html_otra = otra.get("/", environ_base={"REMOTE_ADDR": "192.0.2.5"}).get_data(as_text=True)
    assert "Avísale al encargado" in html_otra and "RESTAURAR" not in html_otra

    nombre = respaldos.listar(instalacion)[0]["nombre"]
    sin_confirmar = enviar(cliente, "/recuperacion/restaurar", {"nombre": nombre, "confirmacion": "no"}, "/")
    assert sin_confirmar.status_code == 302 and app.config["BASE_DANADA"]

    respuesta = enviar(cliente, "/recuperacion/restaurar", {"nombre": nombre, "confirmacion": "restaurar"}, "/")
    assert respuesta.status_code == 302 and "/login" in respuesta.headers["Location"]
    assert app.config["BASE_DANADA"] is None
    assert recuperacion.revisar_base(ruta_db) is None
    # Vuelve a funcionar: el administrador del respaldo inicia sesión.
    assert iniciar_sesion(cliente).status_code == 302
    assert cliente.get("/inventario/").status_code == 200
    con = conectar(str(ruta_db))
    try:
        fila = con.execute("SELECT usuario_nombre FROM auditoria WHERE accion = 'respaldo.recuperar'").fetchone()
    finally:
        con.close()
    assert fila and "recuperación" in fila["usuario_nombre"]


def test_recuperacion_solo_desde_la_pc_del_servidor(instalacion):
    _danar(instalacion / "sice.db")
    app = create_app({"TESTING": True, "CSRF_HABILITADO": False})
    nombre = respaldos.listar(instalacion)[0]["nombre"]
    respuesta = app.test_client().post("/recuperacion/restaurar", data={"nombre": nombre, "confirmacion": "RESTAURAR"},
                                       environ_base={"REMOTE_ADDR": "192.0.2.5"})
    assert respuesta.status_code == 302 and app.config["BASE_DANADA"]


def test_sin_respaldos_sanos_lo_explica(tmp_path, monkeypatch):
    monkeypatch.setenv("SICE_DATA_DIR", str(tmp_path))
    create_app({"TESTING": True})
    _danar(tmp_path / "sice.db")
    app = create_app({"TESTING": True})
    html = app.test_client().get("/").get_data(as_text=True)
    assert "No hay respaldos sanos" in html


def test_respaldo_desde_el_reloj_con_base_danada(instalacion):
    from sice.escritorio import hacer_respaldo
    _danar(instalacion / "sice.db")
    app = create_app({"TESTING": True})
    with pytest.raises(RuntimeError, match="dañada"):
        hacer_respaldo(app)


def test_borradores_en_todas_las_paginas(admin):
    html = admin.get("/fallas/nueva").get_data(as_text=True)
    assert "js/borradores.js" in html and 'data-usuario="1"' in html
    assert admin.get("/static/js/borradores.js").status_code == 200
    # Sin sesión no se guarda nada (no hay data-usuario).
    assert "data-usuario" not in admin.application.test_client().get("/login").get_data(as_text=True)
