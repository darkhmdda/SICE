"""Configuración común de las pruebas.

Cada prueba usa una carpeta de datos temporal y una base de datos nueva, así
las pruebas nunca tocan los datos reales.
"""

import re

import pytest

from sice import create_app
from sice.db import conectar

ADMIN = {"nombre": "Encargado de Prueba", "usuario": "admin", "password": "clave-segura-1"}


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setenv("SICE_DATA_DIR", str(tmp_path))
    return create_app({"TESTING": True})


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def consultar(app):
    """Ejecuta una consulta directa a la base de datos de prueba."""

    def _consultar(sql, parametros=()):
        con = conectar(app.config["DATABASE"])
        try:
            return con.execute(sql, parametros).fetchall()
        finally:
            con.close()

    return _consultar


def token(client, ruta="/login"):
    """Obtiene el token CSRF de un formulario, como lo haría el navegador."""
    html = client.get(ruta).get_data(as_text=True)
    coincidencia = re.search(r'name="csrf_token" value="([^"]+)"', html)
    assert coincidencia, f"No se encontró el token CSRF en {ruta}"
    return coincidencia.group(1)


def enviar(client, ruta, datos, ruta_formulario=None, **kwargs):
    """Envía un formulario con su token CSRF."""
    datos = {**datos, "csrf_token": token(client, ruta_formulario or ruta)}
    return client.post(ruta, data=datos, **kwargs)


def crear_admin(client):
    return enviar(
        client,
        "/configuracion-inicial",
        {"nombre": ADMIN["nombre"], "usuario": ADMIN["usuario"],
         "password": ADMIN["password"], "confirmacion": ADMIN["password"]},
    )


def iniciar_sesion(client, usuario=ADMIN["usuario"], password=ADMIN["password"]):
    return enviar(client, "/login", {"usuario": usuario, "password": password})


@pytest.fixture
def admin(client):
    """Cliente con el administrador creado y la sesión iniciada."""
    crear_admin(client)
    iniciar_sesion(client)
    return client
