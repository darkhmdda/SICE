"""Inicio de sesión, configuración inicial y cambio de contraseña propia."""

from __future__ import annotations

from datetime import datetime, timedelta

from flask import (
    Blueprint,
    current_app,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from .acceso import login_requerido
from .auditoria import registrar
from .db import get_db
from .utiles import FORMATO_BD, ahora

bp = Blueprint("auth", __name__)

LONGITUD_MINIMA_PASSWORD = 8

# Después de INTENTOS_MAXIMOS contraseñas equivocadas para el mismo usuario desde la
# misma PC, se espera MINUTOS_BLOQUEO minutos. Se cuenta por PC para que alguien en otra
# máquina no pueda dejar fuera al encargado en la suya.
INTENTOS_MAXIMOS = 5
MINUTOS_BLOQUEO = 15

# Hash de relleno: si el usuario no existe se compara contra este hash, para que
# la respuesta tarde lo mismo y no se pueda adivinar qué usuarios existen.
_HASH_RELLENO = generate_password_hash("contraseña-de-relleno")

# Páginas a las que se puede entrar sin sesión.
_VISTAS_PUBLICAS = {"auth.login", "auth.configuracion_inicial", "static"}


def validar_password(password: str, confirmacion: str) -> str | None:
    """Devuelve un mensaje de error, o None si la contraseña es aceptable."""
    if len(password) < LONGITUD_MINIMA_PASSWORD:
        return f"La contraseña debe tener al menos {LONGITUD_MINIMA_PASSWORD} caracteres."
    if password != confirmacion:
        return "Las contraseñas no coinciden."
    return None


def demasiados_intentos(nombre_usuario: str) -> bool:
    desde = (datetime.now() - timedelta(minutes=MINUTOS_BLOQUEO)).strftime(FORMATO_BD)
    fallidos = get_db().execute(
        """SELECT COUNT(*) FROM auditoria WHERE accion = 'sesion.fallida' AND lower(usuario_nombre) = lower(?)
           AND origen IS ? AND fecha >= ?""",
        (nombre_usuario[:50], request.remote_addr, desde),
    ).fetchone()[0]
    return fallidos >= INTENTOS_MAXIMOS


def hay_usuarios() -> bool:
    return get_db().execute("SELECT 1 FROM usuarios LIMIT 1").fetchone() is not None


def _destino_seguro(destino: str | None) -> str:
    """Evita redirigir a otro sitio con ?siguiente=https://... (redirección abierta)."""
    if destino and destino.startswith("/") and not destino.startswith("//"):
        return destino
    return url_for("inicio.tablero")


@bp.before_app_request
def cargar_usuario():
    """Carga el usuario de la sesión y aplica las redirecciones obligatorias."""
    g.usuario = None
    # Archivos estáticos, el ícono y la comprobación «¿está corriendo?» no necesitan sesión.
    # Con la base dañada no hay usuarios que cargar: lo atiende el modo de recuperación.
    if request.endpoint in ("static", "favicon", "inicio.salud") or current_app.config.get("BASE_DANADA"):
        return None

    usuario_id = session.get("usuario_id")
    if usuario_id is not None:
        usuario = get_db().execute(
            "SELECT * FROM usuarios WHERE id = ? AND activo = 1", (usuario_id,)
        ).fetchone()
        if usuario is None:
            # El usuario fue desactivado mientras tenía la sesión abierta.
            session.clear()
        else:
            g.usuario = usuario

    # Primera vez que se abre el sistema: hay que crear al administrador.
    if request.endpoint != "auth.configuracion_inicial" and not hay_usuarios():
        return redirect(url_for("auth.configuracion_inicial"))

    # Contraseña temporal: no se puede usar el sistema hasta cambiarla.
    if (
        g.usuario is not None
        and g.usuario["debe_cambiar_password"]
        and request.endpoint not in {"auth.cambiar_password", "auth.logout"}
    ):
        return redirect(url_for("auth.cambiar_password"))
    return None


@bp.route("/configuracion-inicial", methods=["GET", "POST"])
def configuracion_inicial():
    """Crea el primer administrador. Solo funciona si no hay ningún usuario."""
    if hay_usuarios():
        return redirect(url_for("auth.login"))

    datos = {"nombre": "", "usuario": ""}
    if request.method == "POST":
        datos = {
            "nombre": request.form.get("nombre", "").strip(),
            "usuario": request.form.get("usuario", "").strip(),
        }
        password = request.form.get("password", "")
        error = None
        if not datos["nombre"] or not datos["usuario"]:
            error = "Escribe el nombre y el usuario."
        else:
            error = validar_password(password, request.form.get("confirmacion", ""))
        if error:
            flash(error, "danger")
        else:
            db = get_db()
            momento = ahora()
            cursor = db.execute(
                """INSERT INTO usuarios (usuario, nombre, password_hash, rol, creado_en, actualizado_en)
                   VALUES (?, ?, ?, 'admin', ?, ?)""",
                (datos["usuario"], datos["nombre"], generate_password_hash(password), momento, momento),
            )
            registrar(
                "sistema.configuracion_inicial",
                "usuarios",
                cursor.lastrowid,
                {"usuario": [None, datos["usuario"]], "rol": [None, "admin"]},
                usuario_id=cursor.lastrowid,
                usuario_nombre=datos["usuario"],
            )
            db.commit()
            flash("Administrador creado. Ya puedes iniciar sesión.", "success")
            return redirect(url_for("auth.login"))
    return render_template("auth/configuracion_inicial.html", datos=datos)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if g.usuario is not None:
        return redirect(url_for("inicio.tablero"))

    nombre_usuario = ""
    if request.method == "POST":
        nombre_usuario = request.form.get("usuario", "").strip()
        password = request.form.get("password", "")
        db = get_db()
        if demasiados_intentos(nombre_usuario):
            flash(f"Demasiados intentos fallidos. Espera {MINUTOS_BLOQUEO} minutos e inténtalo de nuevo, "
                  "o pide al administrador que restablezca tu contraseña.", "danger")
            return render_template("auth/login.html", nombre_usuario=nombre_usuario), 429
        usuario = db.execute(
            "SELECT * FROM usuarios WHERE usuario = ?", (nombre_usuario,)
        ).fetchone()

        hash_a_revisar = usuario["password_hash"] if usuario else _HASH_RELLENO
        password_correcta = check_password_hash(hash_a_revisar, password)

        if usuario is None or not password_correcta or not usuario["activo"]:
            registrar(
                "sesion.fallida",
                "usuarios",
                usuario["id"] if usuario else None,
                {"motivo": "usuario inactivo" if usuario and password_correcta else "datos incorrectos"},
                usuario_id=usuario["id"] if usuario else None,
                usuario_nombre=nombre_usuario[:50],
            )
            db.commit()
            # Mismo mensaje en todos los casos para no revelar qué usuarios existen.
            flash("Usuario o contraseña incorrectos, o el usuario está desactivado.", "danger")
        else:
            session.clear()
            session["usuario_id"] = usuario["id"]
            session.permanent = True
            g.usuario = usuario
            db.execute("UPDATE usuarios SET ultimo_acceso = ? WHERE id = ?", (ahora(), usuario["id"]))
            registrar("sesion.inicio", "usuarios", usuario["id"])
            db.commit()
            return redirect(_destino_seguro(request.args.get("siguiente")))

    return render_template("auth/login.html", nombre_usuario=nombre_usuario)


@bp.route("/logout", methods=["POST"])
@login_requerido
def logout():
    registrar("sesion.cierre", "usuarios", g.usuario["id"])
    get_db().commit()
    session.clear()
    flash("Sesión cerrada.", "info")
    return redirect(url_for("auth.login"))


@bp.route("/mi-cuenta/contrasena", methods=["GET", "POST"])
@login_requerido
def cambiar_password():
    """El usuario cambia su propia contraseña (obligatorio si es temporal)."""
    if request.method == "POST":
        actual = request.form.get("actual", "")
        nueva = request.form.get("nueva", "")
        error = None
        if not check_password_hash(g.usuario["password_hash"], actual):
            error = "La contraseña actual no es correcta."
        elif nueva == actual:
            error = "La nueva contraseña debe ser distinta de la actual."
        else:
            error = validar_password(nueva, request.form.get("confirmacion", ""))
        if error:
            flash(error, "danger")
        else:
            db = get_db()
            db.execute(
                """UPDATE usuarios SET password_hash = ?, debe_cambiar_password = 0, actualizado_en = ?
                   WHERE id = ?""",
                (generate_password_hash(nueva), ahora(), g.usuario["id"]),
            )
            registrar("usuario.cambiar_password", "usuarios", g.usuario["id"])
            db.commit()
            flash("Contraseña actualizada.", "success")
            return redirect(url_for("inicio.tablero"))
    return render_template("auth/cambiar_password.html")
