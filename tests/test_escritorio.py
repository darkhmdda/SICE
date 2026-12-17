"""Pruebas del programa del ícono junto al reloj (las partes que no necesitan Windows)."""

import socket
import time

import pytest

from sice import escritorio
from sice.red import sice_corriendo


def puerto_libre():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def sin_ventana(monkeypatch):
    """Evita abrir el navegador y los cuadros de mensaje (en Windows esperarían un clic)."""
    abiertas = []
    monkeypatch.setattr(escritorio, "abrir_ventana", abiertas.append)
    monkeypatch.setattr(escritorio, "mensaje", lambda texto, pregunta=False: escritorio.registro.info("Mensaje: %s", texto))
    return abiertas


def test_servidor_arranca_se_detiene_y_reinicia(app):
    puerto = puerto_libre()
    servidor = escritorio.Servidor(app, puerto)
    servidor.iniciar(red=False)
    try:
        assert any(sice_corriendo(puerto) or time.sleep(0.2) for _ in range(25))
        servidor.detener()
        assert not sice_corriendo(puerto)
        servidor.iniciar(red=False)
        assert any(sice_corriendo(puerto) or time.sleep(0.2) for _ in range(25))
    finally:
        servidor.detener()


def test_si_ya_corre_solo_abre_la_ventana(app, tmp_path, monkeypatch, sin_ventana):
    monkeypatch.setenv("SICE_DATA_DIR", str(tmp_path))
    puerto = puerto_libre()
    servidor = escritorio.Servidor(app, puerto)
    servidor.iniciar(red=False)
    try:
        assert any(sice_corriendo(puerto) or time.sleep(0.2) for _ in range(25))
        assert escritorio.main(["--puerto", str(puerto)]) == 0
        assert sin_ventana == [f"http://127.0.0.1:{puerto}/"]
        assert escritorio.main(["--segundo-plano", "--puerto", str(puerto)]) == 0
        assert len(sin_ventana) == 1
    finally:
        servidor.detener()


def test_puerto_ocupado_por_otro_programa(tmp_path, monkeypatch, sin_ventana):
    monkeypatch.setenv("SICE_DATA_DIR", str(tmp_path))
    with socket.socket() as otro:
        otro.bind(("127.0.0.1", 0))
        otro.listen()
        puerto = otro.getsockname()[1]
        assert escritorio.main(["--sin-bandeja", "--puerto", str(puerto)]) == 1
    assert "está ocupado" in (tmp_path / "sice.log").read_text(encoding="utf-8")


def test_respaldo_desde_el_icono(admin, app):
    texto = escritorio.hacer_respaldo(app)
    assert texto.startswith("Respaldo creado: sice-")


def test_detener_aunque_la_ventana_tenga_conexiones_abiertas(app):
    """La ventana del SICE deja conexiones abiertas (keep-alive); «Salir» debe detener todo igual."""
    import http.client
    import threading
    puerto = puerto_libre()
    servidor = escritorio.Servidor(app, puerto)
    servidor.iniciar(red=False)
    assert any(sice_corriendo(puerto) or time.sleep(0.2) for _ in range(25))
    conexion = http.client.HTTPConnection("127.0.0.1", puerto)
    conexion.request("GET", "/login")
    conexion.getresponse().read()  # la conexión queda abierta
    try:
        inicio = time.monotonic()
        servidor.detener()
        assert time.monotonic() - inicio < 3
        assert not [h for h in threading.enumerate() if h.name == "servidor-sice" or h.name.startswith("waitress")]
        assert not sice_corriendo(puerto)
    finally:
        conexion.close()
        servidor.detener()


def test_inicio_con_windows_crea_y_quita_el_acceso(tmp_path, monkeypatch):
    monkeypatch.setenv("PROGRAMDATA", str(tmp_path))
    monkeypatch.setenv("SICE_DATA_DIR", str(tmp_path / "datos"))
    acceso = escritorio.acceso_inicio()
    assert acceso.name == "SICE (segundo plano).lnk" and acceso.parent.name == "StartUp"
    acceso.parent.mkdir(parents=True)
    acceso.write_bytes(b"lnk")
    assert escritorio.inicio_con_windows()
    assert escritorio.main(["--inicio-windows", "no"]) == 0
    assert not escritorio.inicio_con_windows()
    assert escritorio.main(["--inicio-windows", "no"]) == 0  # quitarlo dos veces no es error


def test_salir_cierra_el_proceso_aunque_el_icono_se_atore(tmp_path):
    """«Salir» apaga en otro hilo: aunque el ciclo del ícono no termine y la ventana tenga una
    conexión abierta, el proceso se cierra (antes había que usar el Administrador de tareas)."""
    import subprocess
    import sys
    import textwrap
    from pathlib import Path
    puerto = puerto_libre()
    script = textwrap.dedent(f"""
        import http.client, threading, time
        from sice import create_app, escritorio
        servidor = escritorio.Servidor(create_app(), {puerto})
        servidor.iniciar(False)
        time.sleep(0.5)
        conexion = http.client.HTTPConnection("127.0.0.1", {puerto})
        conexion.request("GET", "/salud")
        conexion.getresponse().read()          # queda abierta, como la ventana del SICE
        threading.Thread(target=escritorio.terminar, args=(servidor,), daemon=True).start()
        threading.Event().wait()               # el «ícono» nunca termina
    """)
    raiz = Path(escritorio.__file__).resolve().parent.parent
    inicio = time.monotonic()
    proceso = subprocess.run([sys.executable, "-c", script], cwd=raiz, timeout=40, capture_output=True,
                             env={**__import__("os").environ, "SICE_DATA_DIR": str(tmp_path)})
    assert proceso.returncode == 0, proceso.stderr.decode()
    assert time.monotonic() - inicio < 15
    assert not sice_corriendo(puerto)


def test_detener_sin_sice_corriendo(tmp_path, monkeypatch):
    monkeypatch.setenv("SICE_DATA_DIR", str(tmp_path))
    assert escritorio.main(["--detener", "--puerto", str(puerto_libre())]) == 2
