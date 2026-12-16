"""Administración de usuarios (solo administrador).

Los usuarios no se borran: se desactivan (problema 9: la información no debe
depender de una sola persona, y el historial de quién hizo qué debe quedar).
"""

from __future__ import annotations

import secrets

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for
from werkzeug.security import generate_password_hash

from .acceso import permiso_requerido
from .auditoria import diferencias, registrar
from .auth import validar_password
from .db import get_db
from .permisos import ROLES_ASIGNABLES
from .utiles import ahora

bp = Blueprint("usuarios", __name__, url_prefix="/usuarios")

# Caracteres para contraseñas temporales: sin 0/O ni 1/l/I, que se confunden al dictarlas.
_ALFABETO_TEMPORAL = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKMNPQRSTUVWXYZ23456789"


def _obtener(usuario_id: int):
    usuario = get_db().execute("SELECT * FROM usuarios WHERE id = ?", (usuario_id,)).fetchone()
    if usuario is None:
        abort(404)
    return usuario


def _admins_activos(excepto: int | None = None) -> int:
    return get_db().execute(
        "SELECT COUNT(*) FROM usuarios WHERE rol = 'admin' AND activo = 1 AND id != ?",
        (excepto or 0,),
    ).fetchone()[0]


def password_temporal() -> str:
    return "".join(secrets.choice(_ALFABETO_TEMPORAL) for _ in range(10))


def _leer_formulario() -> dict:
    return {
        "nombre": request.form.get("nombre", "").strip(),
        "usuario": request.form.get("usuario", "").strip(),
        "rol": request.form.get("rol", ""),
        "activo": 1 if request.form.get("activo") else 0,
    }


def _validar(datos: dict, usuario_id: int | None = None) -> str | None:
    if not datos["nombre"] or not datos["usuario"]:
        return "Escribe el nombre y el usuario."
    if len(datos["usuario"]) > 50 or " " in datos["usuario"]:
        return "El usuario no debe tener espacios ni más de 50 caracteres."
    if datos["rol"] not in ROLES_ASIGNABLES:
        return "Elige un rol válido."
    repetido = get_db().execute(
        "SELECT 1 FROM usuarios WHERE usuario = ? AND id != ?", (datos["usuario"], usuario_id or 0)
    ).fetchone()
    if repetido:
        return "Ya existe un usuario con ese nombre de usuario."
    return None


@bp.route("/")
@permiso_requerido("usuarios.gestionar")
def lista():
    usuarios = get_db().execute(
        "SELECT * FROM usuarios ORDER BY activo DESC, nombre COLLATE NOCASE"
    ).fetchall()
    return render_template("usuarios/lista.html", usuarios=usuarios)


@bp.route("/nuevo", methods=["GET", "POST"])
@permiso_requerido("usuarios.gestionar")
def nuevo():
    datos = {"nombre": "", "usuario": "", "rol": "oficina", "activo": 1}
    if request.method == "POST":
        datos = _leer_formulario()
        datos["activo"] = 1
        password = request.form.get("password", "")
        error = _validar(datos) or validar_password(password, request.form.get("confirmacion", ""))
        if error:
            flash(error, "danger")
        else:
            db = get_db()
            momento = ahora()
            cursor = db.execute(
                """INSERT INTO usuarios
                       (usuario, nombre, password_hash, rol, debe_cambiar_password, creado_en, actualizado_en)
                   VALUES (?, ?, ?, ?, 1, ?, ?)""",
                (datos["usuario"], datos["nombre"], generate_password_hash(password), datos["rol"], momento, momento),
            )
            registrar("usuario.crear", "usuarios", cursor.lastrowid, diferencias({}, datos))
            db.commit()
            flash(
                f"Usuario «{datos['usuario']}» creado. Deberá cambiar su contraseña la primera vez que entre.",
                "success",
            )
            return redirect(url_for("usuarios.lista"))
    return render_template("usuarios/formulario.html", datos=datos, nuevo=True, roles=ROLES_ASIGNABLES)


@bp.route("/<int:usuario_id>/editar", methods=["GET", "POST"])
@permiso_requerido("usuarios.gestionar")
def editar(usuario_id: int):
    usuario = _obtener(usuario_id)
    campos = ("nombre", "usuario", "rol", "activo")
    antes = {c: usuario[c] for c in campos}
    datos = dict(antes)
    roles = ROLES_ASIGNABLES if usuario["rol"] in ROLES_ASIGNABLES else (*ROLES_ASIGNABLES, usuario["rol"])

    if request.method == "POST":
        datos = _leer_formulario()
        error = _validar(datos, usuario_id)
        if datos["rol"] not in roles:
            error = "Elige un rol válido."
        quita_admin = antes["rol"] == "admin" and antes["activo"] and (datos["rol"] != "admin" or not datos["activo"])
        if not error and usuario_id == g.usuario["id"] and (not datos["activo"] or datos["rol"] != antes["rol"]):
            error = "No puedes desactivarte ni cambiar tu propio rol."
        if not error and quita_admin and _admins_activos(excepto=usuario_id) == 0:
            error = "Debe quedar al menos un administrador activo."
        if error:
            flash(error, "danger")
        else:
            cambios = diferencias(antes, datos)
            if cambios:
                db = get_db()
                db.execute(
                    """UPDATE usuarios SET nombre = ?, usuario = ?, rol = ?, activo = ?, actualizado_en = ?
                       WHERE id = ?""",
                    (datos["nombre"], datos["usuario"], datos["rol"], datos["activo"], ahora(), usuario_id),
                )
                registrar("usuario.editar", "usuarios", usuario_id, cambios)
                db.commit()
                flash("Usuario actualizado.", "success")
            else:
                flash("No hubo cambios.", "info")
            return redirect(url_for("usuarios.lista"))
    return render_template(
        "usuarios/formulario.html", datos=datos, nuevo=False, usuario=usuario, roles=roles
    )


@bp.route("/<int:usuario_id>/restablecer", methods=["POST"])
@permiso_requerido("usuarios.gestionar")
def restablecer(usuario_id: int):
    """Genera una contraseña temporal que el usuario debe cambiar al entrar."""
    usuario = _obtener(usuario_id)
    if usuario_id == g.usuario["id"]:
        flash("Para tu propia cuenta usa «Cambiar contraseña».", "warning")
        return redirect(url_for("usuarios.lista"))
    temporal = password_temporal()
    db = get_db()
    db.execute(
        "UPDATE usuarios SET password_hash = ?, debe_cambiar_password = 1, actualizado_en = ? WHERE id = ?",
        (generate_password_hash(temporal), ahora(), usuario_id),
    )
    registrar("usuario.restablecer_password", "usuarios", usuario_id)
    db.commit()
    return render_template("usuarios/temporal.html", usuario=usuario, temporal=temporal)
