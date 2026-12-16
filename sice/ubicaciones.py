"""Catálogo de ubicaciones: laboratorios, oficinas, aulas, bodega.

Las ubicaciones no se borran: se desactivan. Una ubicación con bienes vigentes
no se puede desactivar (primero hay que trasladarlos).
"""

from __future__ import annotations

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from .acceso import permiso_requerido
from .auditoria import diferencias, registrar
from .catalogos import TIPOS_UBICACION
from .db import get_db
from .utiles import ahora, texto_o_nulo

bp = Blueprint("ubicaciones", __name__, url_prefix="/ubicaciones")

CAMPOS = ("nombre", "tipo", "descripcion", "activo")


def ubicaciones_activas():
    """Lista para los <select> de los formularios."""
    return get_db().execute(
        "SELECT id, nombre, tipo FROM ubicaciones WHERE activo = 1 ORDER BY nombre COLLATE NOCASE"
    ).fetchall()


def crear_ubicacion(nombre: str, tipo: str, descripcion: str | None = None) -> int:
    """Inserta una ubicación y la registra en la auditoría. No hace commit."""
    momento = ahora()
    cursor = get_db().execute(
        "INSERT INTO ubicaciones (nombre, tipo, descripcion, creado_en, actualizado_en) VALUES (?, ?, ?, ?, ?)",
        (nombre, tipo, descripcion, momento, momento),
    )
    registrar("ubicacion.crear", "ubicaciones", cursor.lastrowid,
              diferencias({}, {"nombre": nombre, "tipo": tipo, "descripcion": descripcion}))
    return cursor.lastrowid


def _leer_formulario() -> dict:
    return {
        "nombre": (request.form.get("nombre") or "").strip(),
        "tipo": request.form.get("tipo", ""),
        "descripcion": texto_o_nulo(request.form.get("descripcion")),
        "activo": 1 if request.form.get("activo") else 0,
    }


def _validar(datos: dict, ubicacion_id: int | None = None) -> str | None:
    if not datos["nombre"]:
        return "Escribe el nombre de la ubicación."
    if datos["tipo"] not in TIPOS_UBICACION:
        return "Elige un tipo de ubicación válido."
    repetida = get_db().execute(
        "SELECT 1 FROM ubicaciones WHERE nombre = ? AND id != ?", (datos["nombre"], ubicacion_id or 0)
    ).fetchone()
    if repetida:
        return "Ya existe una ubicación con ese nombre."
    return None


@bp.route("/")
@permiso_requerido("ubicaciones.gestionar")
def lista():
    ubicaciones = get_db().execute(
        """SELECT u.*,
                  (SELECT COUNT(*) FROM bienes b WHERE b.ubicacion_id = u.id AND b.estado != 'dado_de_baja') AS bienes
           FROM ubicaciones u
           ORDER BY u.activo DESC, u.nombre COLLATE NOCASE"""
    ).fetchall()
    return render_template("ubicaciones/lista.html", ubicaciones=ubicaciones, tipos=TIPOS_UBICACION)


@bp.route("/nueva", methods=["GET", "POST"])
@permiso_requerido("ubicaciones.gestionar")
def nueva():
    datos = {"nombre": "", "tipo": "laboratorio", "descripcion": None, "activo": 1}
    if request.method == "POST":
        datos = _leer_formulario()
        error = _validar(datos)
        if error:
            flash(error, "danger")
        else:
            crear_ubicacion(datos["nombre"], datos["tipo"], datos["descripcion"])
            get_db().commit()
            flash(f"Ubicación «{datos['nombre']}» creada.", "success")
            return redirect(url_for("ubicaciones.lista"))
    return render_template("ubicaciones/formulario.html", datos=datos, nueva=True, tipos=TIPOS_UBICACION)


@bp.route("/<int:ubicacion_id>/editar", methods=["GET", "POST"])
@permiso_requerido("ubicaciones.gestionar")
def editar(ubicacion_id: int):
    db = get_db()
    fila = db.execute("SELECT * FROM ubicaciones WHERE id = ?", (ubicacion_id,)).fetchone()
    if fila is None:
        abort(404)
    antes = {c: fila[c] for c in CAMPOS}
    datos = dict(antes)
    if request.method == "POST":
        datos = _leer_formulario()
        error = _validar(datos, ubicacion_id)
        if not error and antes["activo"] and not datos["activo"]:
            vigentes = db.execute(
                "SELECT COUNT(*) FROM bienes WHERE ubicacion_id = ? AND estado != 'dado_de_baja'", (ubicacion_id,)
            ).fetchone()[0]
            if vigentes:
                error = f"No se puede desactivar: tiene {vigentes} bien(es). Trasládalos primero."
        if error:
            flash(error, "danger")
        else:
            cambios = diferencias(antes, datos)
            if cambios:
                db.execute(
                    "UPDATE ubicaciones SET nombre = ?, tipo = ?, descripcion = ?, activo = ?, actualizado_en = ? WHERE id = ?",
                    (datos["nombre"], datos["tipo"], datos["descripcion"], datos["activo"], ahora(), ubicacion_id),
                )
                registrar("ubicacion.editar", "ubicaciones", ubicacion_id, cambios)
                db.commit()
                flash("Ubicación actualizada.", "success")
            else:
                flash("No hubo cambios.", "info")
            return redirect(url_for("ubicaciones.lista"))
    return render_template("ubicaciones/formulario.html", datos=datos, nueva=False, tipos=TIPOS_UBICACION)
