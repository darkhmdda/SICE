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
