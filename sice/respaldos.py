"""Respaldos de la base de datos: automáticos, manuales, antes de migrar y restauración.

* Se guardan en «<carpeta de datos>/respaldos/» con nombre
  sice-AAAAMMDD-HHMMSS-<motivo>.db (motivo: automatico, manual,
  antes-de-migrar-0004, antes-de-restaurar…).
* Se hacen con la API de respaldo de SQLite (sqlite3.backup): copia consistente
  aunque el sistema esté en uso. Nunca se copia el archivo a mano.
* Respaldo automático: uno al día, al primer uso del sistema después de 24 h.
  Se conservan los N automáticos más recientes (sice.ini); los demás motivos no
  se borran solos.
* Si en sice.ini hay una carpeta «copia_en» (USB u otro disco) y está
  disponible, cada respaldo también se copia ahí.
* Respaldo a la nube (fase 6): «copia_nube» es una carpeta que un programa de
  sincronización (OneDrive, Google Drive) sube a internet cuando hay conexión.
  El SICE solo copia el archivo; no necesita internet ni guarda contraseñas de
  ningún servicio. Ahí también se conservan solo los N automáticos más recientes.
* Restaurar: primero se respalda el estado actual («antes-de-restaurar») y luego
  se copia el respaldo sobre la base en uso, también con sqlite3.backup.

Ver docs/modulos/respaldos-y-red.md y la decisión 0011.
"""

from __future__ import annotations

import re
import shutil
import sqlite3
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path

from flask import (Blueprint, abort, current_app, flash, g, redirect, render_template, request, send_file,
                   session, url_for)

from . import configuracion
from .acceso import permiso_requerido
from .auditoria import diferencias, registrar
from .db import get_db, migraciones_disponibles, migrar
from .recuperacion import es_local
from .red import direcciones_locales
from .utiles import SUFIJO_PARCIAL, entero, reemplazar_seguro

bp = Blueprint("respaldos", __name__, url_prefix="/respaldos")

CARPETA = "respaldos"
_PATRON = re.compile(r"^sice-(\d{8})-(\d{6})-([a-z0-9-]+)\.db$")
_NOMBRE_SEGURO = re.compile(r"^[\w.-]+\.db$")
HORAS_ENTRE_AUTOMATICOS = 24
# Cada cuánto se revisa (como máximo) si toca un respaldo automático.
_REVISAR_CADA_SEGUNDOS = 600
_ultima_revision: dict[str, float] = {}

MOTIVOS = {
    "automatico": "Automático",
    "manual": "Manual",
    "antes-de-restaurar": "Antes de restaurar",
}


# ---------------------------------------------------------------------------
# Funciones (no dependen de una petición: las usan también db.migrar y el ícono del reloj)
# ---------------------------------------------------------------------------

def carpeta(directorio_datos: str | Path) -> Path:
    ruta = Path(directorio_datos) / CARPETA
    ruta.mkdir(parents=True, exist_ok=True)
    return ruta


def describir_motivo(motivo: str) -> str:
    if motivo.startswith("antes-de-migrar-"):
        return f"Antes de actualizar (migración {motivo.rsplit('-', 1)[-1]})"
    return MOTIVOS.get(motivo, motivo)


def crear(ruta_db: str | Path, directorio_datos: str | Path, motivo: str) -> dict:
    """Hace un respaldo. Devuelve {"ruta", "copia" (ruta o None), "aviso" (texto o None)}."""
    destino_dir = carpeta(directorio_datos)
    momento = datetime.now()
    nombre = f"sice-{momento:%Y%m%d-%H%M%S}-{motivo}.db"
    destino = destino_dir / nombre
    contador = 1
    while destino.exists():  # dos respaldos en el mismo segundo
        contador += 1
        destino = destino_dir / f"sice-{momento:%Y%m%d-%H%M%S}-{motivo}-{contador}.db"
    # A prueba de cortes de luz (decisión 0015): se escribe en «.parcial», se revisa y solo
    # entonces recibe su nombre. Un apagón a la mitad deja un «.parcial» que no cuenta como respaldo.
    temporal = destino.with_name(destino.name + SUFIJO_PARCIAL)
    origen = sqlite3.connect(str(ruta_db), timeout=10)
    copia_sqlite = sqlite3.connect(str(temporal))
    try:
        origen.backup(copia_sqlite)
    finally:
        copia_sqlite.close()
        origen.close()
    problema = _revisar_copia(temporal)
    if problema:
        temporal.unlink(missing_ok=True)
        raise sqlite3.DatabaseError(f"el respaldo salió dañado ({problema}); la base en uso puede estar dañada")
    reemplazar_seguro(temporal, destino)

    resultado = {"ruta": destino, "copia": None, "copias": [], "aviso": None}
    ajustes = configuracion.leer(directorio_datos)
    avisos = []
    for clave in ("copia_en", "copia_nube"):
        if not ajustes[clave]:
            continue
        externa = Path(ajustes[clave])
        try:
            if not es_carpeta(externa):
                raise OSError("la carpeta no existe o no está conectada")
            copia_temporal = externa / (destino.name + SUFIJO_PARCIAL)
            shutil.copy2(destino, copia_temporal)
            reemplazar_seguro(copia_temporal, externa / destino.name)
            resultado["copias"].append(externa / destino.name)
            if motivo == "automatico":
                _depurar_carpeta(externa, ajustes["conservar"])
        except OSError as error:
            avisos.append(f"No se pudo copiar a «{externa}»: {error}")
    resultado["copia"] = resultado["copias"][0] if resultado["copias"] else None
    resultado["aviso"] = " ".join(avisos) or None
    if motivo == "automatico":
        depurar(directorio_datos, ajustes["conservar"])
    return resultado


def _revisar_copia(ruta: Path) -> str | None:
    """Revisión rápida de que una copia recién hecha esté sana. Devuelve el problema o None."""
    try:
        con = sqlite3.connect(f"file:{ruta.as_posix()}?mode=ro", uri=True)
        try:
            resultado = con.execute("PRAGMA quick_check").fetchone()[0]
        finally:
            con.close()
    except sqlite3.Error as error:
        return str(error)
    return None if resultado == "ok" else resultado


def limpiar_parciales(*carpetas) -> int:
    """Borra los «.parcial» que dejó un corte de luz a la mitad de un respaldo o de una copia."""
    borrados = 0
    for carpeta_ in carpetas:
        if not es_carpeta(carpeta_):
            continue
        for archivo in Path(carpeta_).glob(f"sice-*{SUFIJO_PARCIAL}"):
            try:
                archivo.unlink()
                borrados += 1
            except OSError:
                pass
    return borrados


def es_carpeta(ruta) -> bool:
    """True si la ruta es una carpeta que existe. Una ruta inválida (demasiado larga, con
    caracteres prohibidos, una unidad que no existe) cuenta como «no existe», sin error."""
    if not ruta:
        return False
    try:
        return Path(ruta).is_dir()
    except (OSError, ValueError):
        return False


def _depurar_carpeta(externa: Path, conservar: int) -> None:
    """En la USB o la carpeta de la nube, deja solo los «conservar» automáticos más recientes."""
    automaticos = sorted(externa.glob("sice-*-automatico*.db"), reverse=True)
    for archivo in automaticos[conservar:]:
        try:
            archivo.unlink()
        except OSError:
            pass


def listar(directorio_datos: str | Path) -> list[dict]:
    """Respaldos de la carpeta, del más reciente al más antiguo."""
    respaldos = []
    for archivo in carpeta(directorio_datos).glob("*.db"):
        coincidencia = _PATRON.match(archivo.name)
        if coincidencia:
            fecha = datetime.strptime(coincidencia.group(1) + coincidencia.group(2), "%Y%m%d%H%M%S")
            motivo = re.sub(r"-\d+$", "", coincidencia.group(3)) if not coincidencia.group(3).startswith(
                "antes-de-migrar") else coincidencia.group(3)
        else:
            # Un .db copiado a mano (por ejemplo, desde otra PC).
            fecha = datetime.fromtimestamp(archivo.stat().st_mtime)
            motivo = "copiado"
        respaldos.append({
            "nombre": archivo.name, "fecha": fecha, "motivo": motivo,
            "motivo_texto": describir_motivo(motivo) if motivo != "copiado" else "Copiado a la carpeta",
            "tamano": archivo.stat().st_size,
        })
    respaldos.sort(key=lambda r: (r["fecha"], r["nombre"]), reverse=True)
    return respaldos


def depurar(directorio_datos: str | Path, conservar: int) -> int:
    """Borra los respaldos AUTOMÁTICOS más viejos y deja los «conservar» más recientes."""
    automaticos = [r for r in listar(directorio_datos) if r["motivo"] == "automatico"]
    borrados = 0
    for respaldo in automaticos[conservar:]:
        try:
            (carpeta(directorio_datos) / respaldo["nombre"]).unlink()
            borrados += 1
        except OSError:
            pass
    return borrados


def ruta_segura(directorio_datos: str | Path, nombre: str) -> Path:
    """Ruta de un respaldo de la carpeta; rechaza nombres raros (../, rutas absolutas)."""
    if not _NOMBRE_SEGURO.match(nombre or ""):
        raise ValueError("Nombre de respaldo no válido.")
    ruta = carpeta(directorio_datos) / nombre
    if not ruta.is_file():
        raise ValueError("Ese respaldo no existe.")
    return ruta


def validar(ruta: str | Path) -> str | None:
    """Revisa que el archivo sea una base del SICE sana. Devuelve el problema, o None si está bien."""
    try:
        con = sqlite3.connect(f"file:{Path(ruta).as_posix()}?mode=ro", uri=True)
    except sqlite3.Error:
        return "No se pudo abrir el archivo."
    try:
        if con.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            return "El archivo está dañado."
        tablas = {fila[0] for fila in con.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        if not {"usuarios", "auditoria", "bienes"} <= tablas:
            return "El archivo no es un respaldo del SICE."
        version = con.execute("PRAGMA user_version").fetchone()[0]
        if version > len(migraciones_disponibles()):
            return "El respaldo es de una versión más nueva del SICE. Actualiza el programa primero."
    except sqlite3.DatabaseError:
        return "El archivo no es una base de datos válida."
    finally:
        con.close()
    return None


def restaurar(ruta_db: str | Path, directorio_datos: str | Path, nombre: str) -> dict:
    """Respalda lo actual y reemplaza la base en uso con el respaldo «nombre»."""
    origen_ruta = ruta_segura(directorio_datos, nombre)
    problema = validar(origen_ruta)
    if problema:
        raise ValueError(problema)
    previo = crear(ruta_db, directorio_datos, "antes-de-restaurar")
    origen = sqlite3.connect(f"file:{origen_ruta.as_posix()}?mode=ro", uri=True)
    destino = sqlite3.connect(str(ruta_db), timeout=30)
    try:
        origen.backup(destino)
    finally:
        destino.close()
        origen.close()
    return previo


def automatico_si_toca(ruta_db: str | Path, directorio_datos: str | Path) -> dict | None:
    """Hace el respaldo automático si el último tiene más de 24 h (y la base ya tiene datos)."""
    clave = str(directorio_datos)
    if time.monotonic() - _ultima_revision.get(clave, -_REVISAR_CADA_SEGUNDOS) < _REVISAR_CADA_SEGUNDOS:
        return None
    _ultima_revision[clave] = time.monotonic()
    if not Path(ruta_db).exists():
        return None
    ultimo = next((r for r in listar(directorio_datos) if r["motivo"] == "automatico"), None)
    if ultimo and datetime.now() - ultimo["fecha"] < timedelta(hours=HORAS_ENTRE_AUTOMATICOS):
        return None
    con = sqlite3.connect(str(ruta_db), timeout=10)
    try:
        tiene_datos = con.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0] > 0
    except sqlite3.Error:
        tiene_datos = False
    finally:
        con.close()
    if not tiene_datos:
        return None
    return crear(ruta_db, directorio_datos, "automatico")


def init_app(app) -> None:
    """Revisa en cada petición (como máximo cada 10 min) si toca el respaldo automático."""

    @app.before_request
    def _respaldo_automatico():
        # Con la base dañada no se respalda: una copia dañada podría desplazar a las buenas (decisión 0015).
        if (not app.config.get("RESPALDO_AUTOMATICO") or request.endpoint in (None, "static")
                or app.config.get("BASE_DANADA")):
            return
        try:
            automatico_si_toca(app.config["DATABASE"], app.config["DATA_DIR"])
        except (OSError, sqlite3.Error):
            app.logger.exception("No se pudo hacer el respaldo automático")


# ---------------------------------------------------------------------------
# Vistas
# ---------------------------------------------------------------------------

def _datos() -> str:
    return current_app.config["DATA_DIR"]


@bp.route("/")
@permiso_requerido("respaldos.gestionar")
def lista():
    ajustes = configuracion.leer(_datos())
    respaldos = listar(_datos())
    ultimo_automatico = next((r for r in respaldos if r["motivo"] == "automatico"), None)
    copia_disponible = es_carpeta(ajustes["copia_en"])
    nube_disponible = es_carpeta(ajustes["copia_nube"])
    return render_template(
        "respaldos/lista.html", respaldos=respaldos, ajustes=ajustes, ultimo_automatico=ultimo_automatico,
        copia_disponible=copia_disponible, nube_disponible=nube_disponible, carpeta_respaldos=str(carpeta(_datos())), carpeta_datos=_datos(),
        revision=current_app.config.get("REVISION_BASE"),
        direcciones=direcciones_locales(), puerto_actual=request.host.rsplit(":", 1)[-1] if ":" in request.host else "80",
    )


@bp.route("/crear", methods=["POST"])
@permiso_requerido("respaldos.gestionar")
def crear_manual():
    try:
        resultado = crear(current_app.config["DATABASE"], _datos(), "manual")
    except (OSError, sqlite3.Error) as error:
        flash(f"No se pudo hacer el respaldo: {error}", "danger")
        return redirect(url_for("respaldos.lista"))
    registrar("respaldo.crear", "respaldos", None, {
        "archivo": resultado["ruta"].name,
        **({"copia": ", ".join(str(c) for c in resultado["copias"])} if resultado["copias"] else {}),
    })
    get_db().commit()
    flash(f"Respaldo creado: {resultado['ruta'].name}"
          + (f" (también se copió a {', '.join(str(c.parent) for c in resultado['copias'])})."
             if resultado["copias"] else "."), "success")
    if resultado["aviso"]:
        flash(resultado["aviso"], "warning")
    return redirect(url_for("respaldos.lista"))


@bp.route("/descargar/<nombre>")
@permiso_requerido("respaldos.gestionar")
def descargar(nombre: str):
    try:
        ruta = ruta_segura(_datos(), nombre)
    except ValueError:
        abort(404)
    return send_file(ruta, as_attachment=True, download_name=ruta.name)


@bp.route("/restaurar", methods=["POST"])
@permiso_requerido("respaldos.gestionar")
def restaurar_vista():
    nombre = request.form.get("nombre", "")
    if request.form.get("confirmacion", "").strip().upper() != "RESTAURAR":
        flash("Para restaurar escribe RESTAURAR en el cuadro de confirmación.", "danger")
        return redirect(url_for("respaldos.lista"))
    usuario = dict(g.usuario)
    # Se cierra la conexión de esta petición antes de reemplazar la base.
    from .db import cerrar_db
    cerrar_db()
    try:
        previo = restaurar(current_app.config["DATABASE"], _datos(), nombre)
    except ValueError as error:
        flash(f"No se restauró: {error}", "danger")
        return redirect(url_for("respaldos.lista"))
    except (OSError, sqlite3.Error) as error:
        flash(f"No se pudo restaurar: {error}. La base de datos no cambió.", "danger")
        return redirect(url_for("respaldos.lista"))
    # Si el respaldo es de una versión anterior, se actualiza su estructura.
    migrar()
    db = get_db()
    mismo = db.execute("SELECT id FROM usuarios WHERE id = ? AND usuario = ?",
                       (usuario["id"], usuario["usuario"])).fetchone()
    g.usuario = None  # la sesión anterior ya no vale: los usuarios pueden ser otros
    registrar("respaldo.restaurar", "respaldos", None,
              {"archivo": nombre, "respaldo_previo": previo["ruta"].name},
              usuario_id=mismo["id"] if mismo else None, usuario_nombre=usuario["usuario"])
    db.commit()
    session.clear()
    flash(f"Se restauró {nombre}. Lo que había antes quedó en {previo['ruta'].name}. Inicia sesión de nuevo.", "success")
    return redirect(url_for("auth.login"))


def puede_detener() -> bool:
    """El botón «Detener el SICE» solo existe en SICE.exe y en la PC del servidor (decisión 0018):
    desde otra PC nadie podría volver a encenderlo."""
    return bool(current_app.config.get("APAGAR")) and es_local()


@bp.route("/detener", methods=["GET", "POST"])
@permiso_requerido("respaldos.gestionar")
def detener():
    if not puede_detener():
        flash("El SICE solo se puede detener desde la PC donde está instalado.", "warning")
        return redirect(url_for("respaldos.lista"))
    if request.method == "GET":
        return render_template("respaldos/detener.html", detenido=False)
    registrar("sistema.detener", "sistema", None, {"desde": "botón del programa"})
    get_db().commit()
    # Un segundo de espera para que esta página alcance a llegar al navegador.
    temporizador = threading.Timer(1.0, current_app.config["APAGAR"])
    temporizador.daemon = True
    temporizador.start()
    return render_template("respaldos/detener.html", detenido=True)


@bp.route("/configuracion", methods=["POST"])
@permiso_requerido("respaldos.gestionar")
def configurar():
    antes = configuracion.leer(_datos())
    copia_en = (request.form.get("copia_en") or "").strip()
    copia_nube = (request.form.get("copia_nube") or "").strip()
    conservar = request.form.get("conservar", type=entero)
    red = request.form.get("red") == "1"
    if copia_en and not es_carpeta(copia_en):
        flash(f"La carpeta «{copia_en}» no existe o no está conectada. Conecta la USB y vuelve a intentarlo.", "danger")
        return redirect(url_for("respaldos.lista"))
    if copia_nube and not es_carpeta(copia_nube):
        flash(f"La carpeta «{copia_nube}» no existe. Instala y abre el programa de OneDrive o Google Drive "
              "en esta PC y elige una carpeta dentro de él.", "danger")
        return redirect(url_for("respaldos.lista"))
    if conservar is None or not 3 <= conservar <= 365:
        flash("Indica cuántos respaldos automáticos conservar (de 3 a 365).", "danger")
        return redirect(url_for("respaldos.lista"))
    despues = configuracion.guardar(_datos(), copia_en=copia_en, copia_nube=copia_nube, conservar=conservar, red=red)
    cambios = diferencias(antes, despues)
    if cambios:
        registrar("respaldo.configurar", "configuracion", None, cambios)
        get_db().commit()
        flash("Configuración guardada.", "success")
        if "red" in cambios:
            flash("El cambio de red se aplica al reiniciar el SICE (clic derecho en el ícono junto al reloj → "
                  "Reiniciar servidor).", "info")
    else:
        flash("No hubo cambios.", "info")
    return redirect(url_for("respaldos.lista"))
