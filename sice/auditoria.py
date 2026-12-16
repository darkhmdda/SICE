"""Registro de auditoría: quién hizo qué, cuándo y desde qué PC.

Uso desde cualquier módulo, dentro de la misma transacción del cambio:

    db = get_db()
    db.execute("UPDATE ...")
    registrar("usuario.editar", "usuarios", id, cambios=diferencias(antes, despues))
    db.commit()   # el cambio y su registro se guardan juntos, o ninguno

La tabla de auditoría no se puede modificar ni borrar (triggers de la base).
"""

from __future__ import annotations

import json
from flask import Blueprint, g, has_request_context, render_template, request

from .acceso import permiso_requerido
from .db import get_db
from .utiles import ahora, paginar

bp = Blueprint("auditoria", __name__, url_prefix="/auditoria")

# Descripción legible de cada acción, para mostrarla en pantalla.
ACCIONES = {
    "sistema.configuracion_inicial": "Configuración inicial del sistema",
    "sesion.inicio": "Inicio de sesión",
    "sesion.fallida": "Intento de inicio de sesión fallido",
    "sesion.cierre": "Cierre de sesión",
    "usuario.crear": "Alta de usuario",
    "usuario.editar": "Edición de usuario",
    "usuario.restablecer_password": "Contraseña restablecida por el administrador",
    "usuario.cambiar_password": "Cambio de contraseña propia",
    "ubicacion.crear": "Alta de ubicación",
    "ubicacion.editar": "Edición de ubicación",
    "bien.crear": "Alta de bien",
    "bien.editar": "Edición de bien",
    "bien.trasladar": "Traslado de bien",
    "bien.cambiar_estado": "Cambio de estado de bien",
    "bien.baja": "Baja de bien",
    "inventario.importar": "Importación desde Excel",
    "falla.reportar": "Reporte de falla",
    "falla.atender": "Falla en atención",
    "falla.nota": "Nota en una falla",
    "falla.prioridad": "Cambio de prioridad de falla",
    "falla.resolver": "Falla resuelta",
    "falla.cancelar": "Falla cancelada",
    "falla.reabrir": "Falla reabierta",
    "mantenimiento.registrar": "Mantenimiento registrado",
    "prestamo.crear": "Préstamo de equipo",
    "prestamo.devolver": "Devolución de préstamo",
    "prestamo.prorroga": "Cambio de fecha de devolución",
    "prestamo.cancelar": "Préstamo cancelado",
    "respaldo.crear": "Respaldo manual",
    "respaldo.restaurar": "Restauración de un respaldo",
    "respaldo.configurar": "Configuración de respaldos",
}

POR_PAGINA = 50


def diferencias(antes: dict, despues: dict) -> dict:
    """Devuelve solo los campos que cambiaron: {campo: [antes, después]}."""
    return {
        campo: [antes.get(campo), valor]
        for campo, valor in despues.items()
        if antes.get(campo) != valor
    }


def registrar(
    accion: str,
    entidad: str | None = None,
    entidad_id: int | None = None,
    cambios: dict | None = None,
    *,
    usuario_id: int | None = None,
    usuario_nombre: str | None = None,
) -> None:
    """Agrega un registro de auditoría. NO hace commit: lo hace quien llama."""
    if accion not in ACCIONES:
        raise ValueError(f"Acción de auditoría desconocida: {accion}")
    usuario = g.get("usuario") if has_request_context() else None
    if usuario_id is None and usuario is not None:
        usuario_id = usuario["id"]
    if usuario_nombre is None and usuario is not None:
        usuario_nombre = usuario["usuario"]
    origen = request.remote_addr if has_request_context() else "sistema"
    get_db().execute(
        """INSERT INTO auditoria
               (fecha, usuario_id, usuario_nombre, accion, entidad, entidad_id, detalle, origen)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            ahora(),
            usuario_id,
            usuario_nombre,
            accion,
            entidad,
            entidad_id,
            json.dumps(cambios, ensure_ascii=False) if cambios else None,
            origen,
        ),
    )


@bp.route("/")
@permiso_requerido("auditoria.ver")
def lista():
    """Consulta del registro de cambios con filtros y páginas."""
    filtros = {
        "usuario": request.args.get("usuario", "").strip(),
        "accion": request.args.get("accion", "").strip(),
        "desde": request.args.get("desde", "").strip(),
        "hasta": request.args.get("hasta", "").strip(),
        "entidad": request.args.get("entidad", "").strip(),
        "entidad_id": request.args.get("entidad_id", type=int),
    }
    condiciones, parametros = [], []
    if filtros["usuario"]:
        condiciones.append("usuario_nombre LIKE ?")
        parametros.append(f"%{filtros['usuario']}%")
    if filtros["accion"] in ACCIONES:
        condiciones.append("accion = ?")
        parametros.append(filtros["accion"])
    if filtros["desde"]:
        condiciones.append("fecha >= ?")
        parametros.append(filtros["desde"] + " 00:00:00")
    if filtros["hasta"]:
        condiciones.append("fecha <= ?")
        parametros.append(filtros["hasta"] + " 23:59:59")
    if filtros["entidad"]:
        # Historial técnico de un registro concreto (p. ej. desde la ficha de un bien).
        condiciones.append("entidad = ?")
        parametros.append(filtros["entidad"])
        if filtros["entidad_id"]:
            condiciones.append("entidad_id = ?")
            parametros.append(filtros["entidad_id"])
    where = ("WHERE " + " AND ".join(condiciones)) if condiciones else ""

    db = get_db()
    total = db.execute(f"SELECT COUNT(*) FROM auditoria {where}", parametros).fetchone()[0]
    pagina, paginas, desplazamiento = paginar(total, request.args.get("pagina", 1, type=int), POR_PAGINA)
    registros = db.execute(
        f"SELECT * FROM auditoria {where} ORDER BY id DESC LIMIT ? OFFSET ?",
        [*parametros, POR_PAGINA, desplazamiento],
    ).fetchall()

    filas = []
    for r in registros:
        detalle = json.loads(r["detalle"]) if r["detalle"] else {}
        filas.append({**dict(r), "detalle": detalle, "accion_texto": ACCIONES.get(r["accion"], r["accion"])})

    return render_template(
        "auditoria/lista.html",
        filas=filas,
        filtros=filtros,
        acciones=ACCIONES,
        pagina=pagina,
        paginas=paginas,
        total=total,
    )
