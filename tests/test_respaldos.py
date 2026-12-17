import sqlite3
from datetime import datetime, timedelta

import pytest

from conftest import enviar
from sice import configuracion, create_app, respaldos
from sice.db import conectar
from sice.red import direcciones_locales, puerto_ocupado
from test_inventario import crear_bien, crear_ubicacion


def nombres(app):
    return [r["nombre"] for r in respaldos.listar(app.config["DATA_DIR"])]


def contar_bienes(app):
    con = conectar(app.config["DATABASE"])
    try:
        return con.execute("SELECT COUNT(*) FROM bienes").fetchone()[0]
    finally:
        con.close()


def test_configuracion_con_valores_por_omision_y_guardado(tmp_path):
    assert configuracion.leer(tmp_path) == {"red": False, "puerto": 8090, "copia_en": "", "copia_nube": "", "conservar": 30}
    configuracion.guardar(tmp_path, red=True, conservar=10)
    assert configuracion.leer(tmp_path)["red"] is True
    assert configuracion.leer(tmp_path)["conservar"] == 10
    (tmp_path / "sice.ini").write_text("[servidor]\npuerto = abc\n[[roto", encoding="utf-8")
    assert configuracion.leer(tmp_path)["puerto"] == 8090  # un archivo dañado no impide arrancar


def test_red():
    assert all(not ip.startswith("127.") for ip in direcciones_locales())
    assert puerto_ocupado(1) is False


def test_salud_sin_sesion(client):
    datos = client.get("/salud").get_json()
    assert datos["sistema"] == "SICE"


def test_respaldo_manual_descarga_y_auditoria(admin, app, consultar):
    respuesta = enviar(admin, "/respaldos/crear", {}, ruta_formulario="/respaldos/")
    assert respuesta.status_code == 302
    [nombre] = nombres(app)
    assert nombre.startswith("sice-") and nombre.endswith("-manual.db")
    descarga = admin.get(f"/respaldos/descargar/{nombre}")
    assert descarga.status_code == 200 and descarga.data[:15] == b"SQLite format 3"
    assert admin.get("/respaldos/descargar/..%2Fsice.db").status_code == 404
    assert admin.get("/respaldos/descargar/sice.db").status_code == 404
    assert consultar("SELECT accion FROM auditoria WHERE accion = 'respaldo.crear'")
    assert nombre in admin.get("/respaldos/").get_data(as_text=True)


def test_copia_adicional_y_aviso_si_no_esta(admin, app, tmp_path):
    usb = tmp_path / "usb"
    usb.mkdir()
    enviar(admin, "/respaldos/configuracion", {"copia_en": str(usb), "conservar": "30"}, ruta_formulario="/respaldos/")
    enviar(admin, "/respaldos/crear", {}, ruta_formulario="/respaldos/")
    assert len(list(usb.glob("*.db"))) == 1
    usb.rename(tmp_path / "usb-desconectada")
    html = enviar(admin, "/respaldos/crear", {}, ruta_formulario="/respaldos/", follow_redirects=True).get_data(as_text=True)
    assert "No se pudo copiar" in html and len(nombres(app)) == 2


def test_configuracion_valida_carpeta(admin, app):
    html = enviar(admin, "/respaldos/configuracion", {"copia_en": "/no/existe", "conservar": "30"},
                  ruta_formulario="/respaldos/", follow_redirects=True).get_data(as_text=True)
    assert "no existe" in html
    assert configuracion.leer(app.config["DATA_DIR"])["copia_en"] == ""


def test_restaurar(admin, app, consultar):
    crear_ubicacion(admin)
    crear_bien(admin)
    enviar(admin, "/respaldos/crear", {}, ruta_formulario="/respaldos/")
    [respaldo] = nombres(app)
    crear_bien(admin)
    assert contar_bienes(app) == 2
    # Sin confirmar no pasa nada.
    enviar(admin, "/respaldos/restaurar", {"nombre": respaldo, "confirmacion": "si"}, ruta_formulario="/respaldos/")
    assert contar_bienes(app) == 2
    respuesta = enviar(admin, "/respaldos/restaurar", {"nombre": respaldo, "confirmacion": "RESTAURAR"},
                       ruta_formulario="/respaldos/")
    assert respuesta.status_code == 302 and "/login" in respuesta.headers["Location"]
    assert contar_bienes(app) == 1
    assert any(n.endswith("-antes-de-restaurar.db") for n in nombres(app))
    assert consultar("SELECT accion FROM auditoria ORDER BY id DESC LIMIT 1")[0][0] == "respaldo.restaurar"
    # La sesión se cerró.
    assert admin.get("/").status_code == 302


def test_no_restaura_archivos_ajenos(admin, app):
    carpeta = respaldos.carpeta(app.config["DATA_DIR"])
    (carpeta / "otro.db").write_bytes(b"esto no es una base")
    con = sqlite3.connect(carpeta / "vacia.db")
    con.execute("CREATE TABLE x (a)")
    con.close()
    for nombre in ("otro.db", "vacia.db", "noexiste.db", "../sice.db"):
        with pytest.raises(ValueError):
            respaldos.restaurar(app.config["DATABASE"], app.config["DATA_DIR"], nombre)


def test_respaldo_automatico_una_vez_al_dia_y_depuracion(tmp_path, monkeypatch, client):
    monkeypatch.setenv("SICE_DATA_DIR", str(tmp_path))
    app = create_app({"TESTING": True, "RESPALDO_AUTOMATICO": True})
    cliente = app.test_client()
    cliente.get("/login")
    assert nombres(app) == []  # base sin usuarios: nada que respaldar
    from conftest import crear_admin
    crear_admin(cliente)
    respaldos._ultima_revision.clear()
    cliente.get("/login")
    assert len(nombres(app)) == 1
    respaldos._ultima_revision.clear()
    cliente.get("/login")
    assert len(nombres(app)) == 1  # ya hay uno de hoy
    # Simula 35 respaldos automáticos viejos y comprueba que se conservan solo 30.
    carpeta = respaldos.carpeta(tmp_path)
    for dias in range(2, 37):
        fecha = datetime.now() - timedelta(days=dias)
        (carpeta / f"sice-{fecha:%Y%m%d-%H%M%S}-automatico.db").write_bytes(b"")
    (carpeta / "sice-20200101-000000-manual.db").write_bytes(b"")
    respaldos.depurar(tmp_path, 30)
    restantes = respaldos.listar(tmp_path)
    assert sum(1 for r in restantes if r["motivo"] == "automatico") == 30
    assert any(r["motivo"] == "manual" for r in restantes)  # los manuales no se borran solos


def test_respaldo_antes_de_migrar(tmp_path, monkeypatch):
    monkeypatch.setenv("SICE_DATA_DIR", str(tmp_path))
    app = create_app({"TESTING": True})
    con = conectar(app.config["DATABASE"])
    # Simula una base de la versión anterior (sin la migración 0006).
    con.executescript(
        "DROP TABLE consumibles_movimientos; DROP TABLE consumibles; DROP TABLE bitacora_uso;"
        " DROP TABLE reservaciones; DROP TABLE software_instalado; DROP TABLE software;"
        " PRAGMA user_version = 5;"
    )
    con.close()
    app = create_app({"TESTING": True})
    assert [r["motivo"] for r in respaldos.listar(tmp_path)] == ["antes-de-migrar-0006"]
    con = conectar(app.config["DATABASE"])
    assert con.execute("PRAGMA user_version").fetchone()[0] >= 6
    con.close()
    # Arrancar otra vez no vuelve a respaldar.
    create_app({"TESTING": True})
    assert len(respaldos.listar(tmp_path)) == 1


def test_menu_resalta_la_seccion_y_tiene_icono(admin):
    crear_ubicacion(admin)
    html = admin.get("/inventario/").get_data(as_text=True)
    assert 'class="nav-link active" aria-current="page" href="/inventario/"' in html
    assert 'rel="icon"' in html and "img/sice-32.png" in html and "sticky-top" in html
    importar = admin.get("/inventario/importar/").get_data(as_text=True)
    assert 'class="nav-link active" aria-current="page" href="/inventario/"' in importar
    usuarios = admin.get("/usuarios/").get_data(as_text=True)
    assert "nav-link dropdown-toggle active" in usuarios
    assert admin.get("/static/favicon.ico").status_code == 200
    assert admin.get("/favicon.ico").status_code == 200


def test_boton_detener_el_sice(admin, app, consultar):
    """«Detener el SICE» dentro del programa: solo en SICE.exe y desde la PC del servidor."""
    import threading
    # Sin SICE.exe (run.py) no hay botón.
    assert "Detener el SICE" not in admin.get("/respaldos/").get_data(as_text=True)
    assert admin.get("/respaldos/detener").status_code == 302

    apagado = threading.Event()
    app.config["APAGAR"] = apagado.set
    assert "Detener el SICE" in admin.get("/respaldos/").get_data(as_text=True)
    assert "Detener el SICE" in admin.get("/").get_data(as_text=True)  # menú de tu nombre
    assert "¿Detener el SICE?" in admin.get("/respaldos/detener").get_data(as_text=True)

    # Desde otra PC de la red no se ofrece ni se puede.
    otra = {"REMOTE_ADDR": "192.168.1.20"}
    assert "Detener el SICE" not in admin.get("/respaldos/", environ_base=otra).get_data(as_text=True)
    assert admin.post("/respaldos/detener", environ_base=otra).status_code in (302, 400)
    assert not apagado.wait(1.5)

    respuesta = enviar(admin, "/respaldos/detener", {})
    assert "El SICE se detuvo" in respuesta.get_data(as_text=True)
    assert apagado.wait(5)
    assert consultar("SELECT COUNT(*) FROM auditoria WHERE accion = 'sistema.detener'")[0][0] == 1


def test_detener_pide_sesion(client, app):
    app.config["APAGAR"] = lambda: None
    assert client.get("/respaldos/detener").status_code == 302
    assert client.post("/respaldos/detener").status_code in (302, 400)
