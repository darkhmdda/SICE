"""Revisión de la base al arrancar y modo de recuperación (decisión 0015).

Un corte de luz casi nunca daña la base: SQLite con WAL y «synchronous = FULL»
termina o deshace cada guardado. Pero un disco que falla o un apagón en mal
momento pueden dañarla. Por eso, al arrancar:

1. Se revisa la base con «PRAGMA quick_check».
2. Si está dañada:
   * se guarda una copia de los archivos dañados en «datos/danadas/» (nunca se borran);
   * no se aplican migraciones ni se hacen respaldos automáticos (así no se
     reemplazan los respaldos buenos por copias dañadas);
   * todas las páginas muestran el modo de recuperación, que permite restaurar el
     respaldo sano más reciente. Solo desde la PC donde está instalado el SICE:
     sin base no hay usuarios para iniciar sesión, y estar frente a esa PC es el permiso.
"""

from __future__ import annotations

import shutil
import sqlite3
from datetime import datetime
from pathlib import Path

from flask import Blueprint, current_app, flash, g, redirect, render_template, request, session, url_for

from .utiles import SUFIJO_PARCIAL, reemplazar_seguro

bp = Blueprint("recuperacion", __name__, url_prefix="/recuperacion")

CARPETA_DANADAS = "danadas"
_DIRECCIONES_LOCALES = {"127.0.0.1", "::1"}
# Las páginas que funcionan aunque la base esté dañada.
_PERMITIDAS = {"static", "favicon", "inicio.salud", "recuperacion.restaurar"}


def revisar_base(ruta_db: str | Path) -> str | None:
    """Revisa la base en uso. Devuelve el problema, o None si está sana (o si todavía no existe)."""
    if not Path(ruta_db).exists():
        return None
    try:
        con = sqlite3.connect(str(ruta_db), timeout=10)
        try:
            filas = [fila[0] for fila in con.execute("PRAGMA quick_check").fetchmany(3)]
        finally:
            con.close()
    except sqlite3.Error as error:
        return str(error)
    return None if filas == ["ok"] else "; ".join(filas)


def apartar_danada(ruta_db: str | Path, directorio_datos: str | Path) -> Path:
    """Copia la base dañada (y su WAL) a «danadas/AAAAMMDD-HHMMSS/». Se conserva para revisarla."""
    ruta_db = Path(ruta_db)
    destino = Path(directorio_datos) / CARPETA_DANADAS / f"{datetime.now():%Y%m%d-%H%M%S}"
    destino.mkdir(parents=True, exist_ok=True)
    for extra in ("", "-wal", "-shm"):
        archivo = ruta_db.with_name(ruta_db.name + extra)
        if archivo.exists():
            shutil.copy2(archivo, destino / archivo.name)
    return destino


def respaldos_sanos(directorio_datos: str | Path, maximo: int = 8) -> list[dict]:
    """Los respaldos más recientes que pasan la revisión, para ofrecerlos al restaurar."""
    from .respaldos import carpeta, listar, validar
    sanos = []
    for respaldo in listar(directorio_datos):
        if validar(carpeta(directorio_datos) / respaldo["nombre"]) is None:
            sanos.append(respaldo)
            if len(sanos) == maximo:
                break
    return sanos


def restaurar_sobre_danada(ruta_db: str | Path, directorio_datos: str | Path, nombre: str) -> None:
    """Pone el respaldo «nombre» en lugar de la base dañada (que ya se copió a «danadas/»).

    No se usa respaldos.restaurar: ese primero respalda la base actual y la copia
    con la API de SQLite, y las dos cosas fallan con una base dañada.
    """
    from .respaldos import ruta_segura, validar
    origen = ruta_segura(directorio_datos, nombre)
    problema = validar(origen)
    if problema:
        raise ValueError(problema)
    ruta_db = Path(ruta_db)
    temporal = ruta_db.with_name(ruta_db.name + SUFIJO_PARCIAL)
    shutil.copyfile(origen, temporal)
    # El WAL de la base dañada no corresponde al respaldo: se quita (ya está en «danadas/»).
    for extra in ("-wal", "-shm"):
        ruta_db.with_name(ruta_db.name + extra).unlink(missing_ok=True)
    reemplazar_seguro(temporal, ruta_db)


def es_local() -> bool:
    return request.remote_addr in _DIRECCIONES_LOCALES


def init_app(app) -> None:
    """Revisa la base y, si está dañada, desvía todas las páginas al modo de recuperación.

    Devuelve True si la base está sana (entonces create_app aplica las migraciones)."""
    problema = revisar_base(app.config["DATABASE"])
    app.config["REVISION_BASE"] = {"momento": datetime.now(), "problema": problema}
    app.config["BASE_DANADA"] = problema
    if problema:
        app.config["COPIA_DANADA"] = str(apartar_danada(app.config["DATABASE"], app.config["DATA_DIR"]))
        app.logger.error("La base de datos está dañada (%s). Copia en %s. Modo de recuperación.",
                         problema, app.config["COPIA_DANADA"])

    @app.before_request
    def _modo_recuperacion():
        if not app.config.get("BASE_DANADA") or request.endpoint in _PERMITIDAS:
            return None
        g.usuario = None
        return render_template(
            "recuperacion.html", problema=app.config["BASE_DANADA"], copia=app.config.get("COPIA_DANADA"),
            respaldos=respaldos_sanos(app.config["DATA_DIR"]), local=es_local(),
        ), 503

    app.register_blueprint(bp)
    return not problema


@bp.route("/restaurar", methods=["POST"])
def restaurar():
    if not current_app.config.get("BASE_DANADA"):
        return redirect(url_for("inicio.tablero"))
    if not es_local():
        flash("La restauración solo se puede hacer desde la PC donde está instalado el SICE.", "danger")
        return redirect("/")
    nombre = request.form.get("nombre", "")
    if request.form.get("confirmacion", "").strip().upper() != "RESTAURAR":
        flash("Para restaurar escribe RESTAURAR en el cuadro de confirmación.", "danger")
        return redirect("/")
    try:
        restaurar_sobre_danada(current_app.config["DATABASE"], current_app.config["DATA_DIR"], nombre)
    except ValueError as error:
        flash(f"No se restauró: {error}", "danger")
        return redirect("/")
    except OSError as error:
        flash(f"No se pudo restaurar: {error}", "danger")
        return redirect("/")
    problema = revisar_base(current_app.config["DATABASE"])
    if problema:
        current_app.config["BASE_DANADA"] = problema
        flash(f"El archivo restaurado tampoco pasó la revisión: {problema}", "danger")
        return redirect("/")

    from .auditoria import registrar
    from .db import get_db, migrar
    current_app.config["BASE_DANADA"] = None
    current_app.config["REVISION_BASE"] = {"momento": datetime.now(), "problema": None}
    migrar()  # si el respaldo es de una versión anterior, se actualiza su estructura
    g.usuario = None
    registrar("respaldo.recuperar", "respaldos", None,
              {"archivo": nombre, "copia_danada": current_app.config.get("COPIA_DANADA")},
              usuario_nombre="PC del servidor (modo de recuperación)")
    get_db().commit()
    session.clear()
    flash(f"Se restauró {nombre}. Lo capturado después de ese respaldo se perdió: revisa lo de ese día. "
          "Inicia sesión.", "success")
    return redirect(url_for("auth.login"))
