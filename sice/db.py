"""Acceso a la base de datos SQLite y sistema de migraciones.

Reglas importantes (ver docs/decisiones/0002 y 0003):

* Solo el proceso del servidor SICE abre el archivo sice.db. Las demás PCs
  entran por el navegador; nunca se comparte el archivo por carpeta de red.
* No se usa un ORM: las consultas son SQL directo con parámetros («?»), nunca
  con texto concatenado, para evitar inyección SQL.
* La estructura de la base se cambia SOLO con archivos nuevos en
  sice/migraciones/ (0001_..., 0002_...). Una migración ya publicada no se edita.
"""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path

from flask import Flask, current_app, g

CARPETA_MIGRACIONES = Path(__file__).parent / "migraciones"
_PATRON_MIGRACION = re.compile(r"^(\d{4})_[\w-]+\.sql$")


def conectar(ruta: str) -> sqlite3.Connection:
    """Abre una conexión con la configuración que usa todo el sistema."""
    con = sqlite3.connect(ruta, timeout=10)
    con.row_factory = sqlite3.Row
    # SQLite no revisa las llaves foráneas si no se le pide en cada conexión.
    con.execute("PRAGMA foreign_keys = ON")
    # Si otra petición está escribiendo, espera hasta 5 s en lugar de fallar.
    con.execute("PRAGMA busy_timeout = 5000")
    # Cada guardado se escribe en el disco antes de responder: si se va la luz después de
    # «Guardado», el cambio ya está a salvo (con WAL, NORMAL podría perder lo último; decisión 0015).
    con.execute("PRAGMA synchronous = FULL")
    return con


def get_db() -> sqlite3.Connection:
    """Conexión de la petición actual (se abre una vez y se reutiliza)."""
    if "db" not in g:
        g.db = conectar(current_app.config["DATABASE"])
    return g.db


def cerrar_db(_error=None) -> None:
    con = g.pop("db", None)
    if con is not None:
        con.close()


def init_app(app: Flask) -> None:
    app.teardown_appcontext(cerrar_db)


def migraciones_disponibles() -> list[tuple[int, Path]]:
    """Lista ordenada de (número, archivo) de las migraciones del proyecto."""
    lista = []
    for archivo in CARPETA_MIGRACIONES.glob("*.sql"):
        coincidencia = _PATRON_MIGRACION.match(archivo.name)
        if coincidencia:
            lista.append((int(coincidencia.group(1)), archivo))
    lista.sort()
    numeros = [n for n, _ in lista]
    if numeros != list(range(1, len(numeros) + 1)):
        raise RuntimeError(f"Las migraciones deben ser consecutivas desde 0001: {numeros}")
    return lista


def version_actual(con: sqlite3.Connection) -> int:
    """Número de la última migración aplicada (se guarda en PRAGMA user_version)."""
    return con.execute("PRAGMA user_version").fetchone()[0]


def migrar() -> list[int]:
    """Aplica las migraciones pendientes. Devuelve los números aplicados.

    Cada migración se aplica completa o no se aplica (transacción). Se ejecuta
    al arrancar la aplicación, así que una instalación nueva crea la base de
    datos y una instalación vieja se actualiza sola.
    """
    con = conectar(current_app.config["DATABASE"])
    try:
        # WAL permite leer mientras otra petición escribe; queda guardado en el archivo.
        con.execute("PRAGMA journal_mode = WAL")
        actual = version_actual(con)
        pendientes = [n for n, _ in migraciones_disponibles() if n > actual]
        if actual > 0 and pendientes:
            # Antes de cambiar la estructura de una base con datos, se respalda (fase 4).
            from .respaldos import crear  # import aquí: respaldos usa este módulo
            respaldo = crear(current_app.config["DATABASE"], current_app.config["DATA_DIR"],
                             f"antes-de-migrar-{pendientes[0]:04d}")
            current_app.logger.info("Respaldo antes de actualizar la base: %s", respaldo["ruta"])
        aplicadas = []
        for numero, archivo in migraciones_disponibles():
            if numero <= actual:
                continue
            sql = archivo.read_text(encoding="utf-8")
            try:
                con.executescript(f"BEGIN;\n{sql}\nPRAGMA user_version = {numero};\nCOMMIT;")
            except sqlite3.Error as error:
                con.rollback()
                raise RuntimeError(f"Falló la migración {archivo.name}: {error}") from error
            aplicadas.append(numero)
        if aplicadas:
            current_app.logger.info("Migraciones aplicadas: %s", aplicadas)
        return aplicadas
    finally:
        con.close()
