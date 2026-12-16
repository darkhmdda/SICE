import sqlite3

import pytest

from sice.db import conectar, migraciones_disponibles, version_actual


def test_migraciones_aplicadas_al_crear_la_app(app):
    con = conectar(app.config["DATABASE"])
    assert version_actual(con) == len(migraciones_disponibles())
    tablas = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"usuarios", "auditoria"} <= tablas
    assert con.execute("PRAGMA journal_mode").fetchone()[0] == "wal"


def test_crear_la_app_dos_veces_no_repite_migraciones(app, tmp_path, monkeypatch):
    from sice import create_app

    monkeypatch.setenv("SICE_DATA_DIR", str(tmp_path))
    create_app({"TESTING": True})  # no debe fallar con «tabla ya existe»


def test_clave_secreta_se_genera_y_se_conserva(tmp_path, monkeypatch):
    from sice import create_app

    monkeypatch.setenv("SICE_DATA_DIR", str(tmp_path))
    primera = create_app().config["SECRET_KEY"]
    segunda = create_app().config["SECRET_KEY"]
    assert primera == segunda and len(primera) == 64


def test_auditoria_no_se_puede_modificar_ni_borrar(admin, app):
    con = conectar(app.config["DATABASE"])
    with pytest.raises(sqlite3.IntegrityError):
        con.execute("UPDATE auditoria SET accion = 'x'")
    with pytest.raises(sqlite3.IntegrityError):
        con.execute("DELETE FROM auditoria")


def test_usuarios_no_se_pueden_borrar(admin, app):
    con = conectar(app.config["DATABASE"])
    with pytest.raises(sqlite3.IntegrityError):
        con.execute("DELETE FROM usuarios")
