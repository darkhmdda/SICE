"""Pantalla de inicio: tablero de pendientes.

Reúne lo que necesita atención hoy (fase 3):
* fallas pendientes (y las atrasadas),
* préstamos vencidos o que vencen hoy,
* equipos fuera de servicio,
* mantenimiento preventivo que ya toca o toca pronto (fase 5),
* laboratorios reservados hoy, consumibles por agotarse y licencias por vencer (fase 6),
* y el resumen del inventario por estado y por ubicación.
Cada bloque aparece solo si el usuario tiene permiso de verlo.
"""

from __future__ import annotations

from flask import Blueprint, g, redirect, render_template, url_for

from .acceso import login_requerido, permiso_requerido
from .db import get_db
from .fallas import resumen_pendientes as resumen_fallas
from .permisos import tiene_permiso
from .prestamos import resumen_pendientes as resumen_prestamos
from .preventivo import resumen_pendientes as resumen_preventivo
from .consumibles import resumen_bajos as resumen_consumibles
from .laboratorio import reservaciones_de_hoy

bp = Blueprint("inicio", __name__)

def resumen_inventario() -> dict | None:
    if not tiene_permiso(g.usuario["rol"], "inventario.ver"):
        return None
    db = get_db()
    por_estado = {fila["estado"]: fila["total"] for fila in db.execute(
        "SELECT estado, COUNT(*) AS total FROM bienes GROUP BY estado"
    )}
    return {
        "por_estado": por_estado,
        "vigentes": sum(v for k, v in por_estado.items() if k != "dado_de_baja"),
        "por_ubicacion": db.execute(
            """SELECT u.id, u.nombre, COUNT(b.id) AS total,
                      SUM(b.estado IN ('con_falla', 'fuera_de_servicio')) AS con_problema
               FROM ubicaciones u
               LEFT JOIN bienes b ON b.ubicacion_id = u.id AND b.estado != 'dado_de_baja'
               WHERE u.activo = 1
               GROUP BY u.id
               ORDER BY u.nombre COLLATE NOCASE"""
        ).fetchall(),
        # Equipos fuera de servicio, con su falla pendiente más reciente (si tienen).
        "fuera_de_servicio": db.execute(
            """SELECT b.id, b.tipo, b.marca, b.modelo, u.nombre AS ubicacion, b.actualizado_en,
                      (SELECT f.id FROM fallas f WHERE f.bien_id = b.id AND f.estado IN ('abierta', 'en_proceso')
                       ORDER BY f.id DESC LIMIT 1) AS falla_id
               FROM bienes b JOIN ubicaciones u ON u.id = b.ubicacion_id
               WHERE b.estado = 'fuera_de_servicio'
               ORDER BY b.actualizado_en
               LIMIT 10"""
        ).fetchall(),
    }


@bp.route("/")
@login_requerido
def tablero():
    return render_template(
        "inicio.html", resumen=resumen_inventario(), fallas=resumen_fallas(),
        prestamos=resumen_prestamos(), preventivo=resumen_preventivo(),
        reservaciones=reservaciones_de_hoy(), consumibles=resumen_consumibles(), licencias=_avisos_licencias(),
    )


def _avisos_licencias():
    if not tiene_permiso(g.usuario["rol"], "inventario.ver"):
        return None
    from .software import avisos_licencias
    return avisos_licencias()


@bp.route("/e/<texto>")
@permiso_requerido("inventario.ver")
def etiqueta(texto: str):
    """Dirección corta que lleva el código QR de las etiquetas: /e/EQ-00042 -> ficha del bien."""
    from .reportes import ficha_desde_qr  # import aquí para evitar import circular
    return redirect(url_for("inventario.ficha", bien_id=ficha_desde_qr(texto)))


@bp.route("/salud")
def salud():
    """Responde sin iniciar sesión: el ícono del reloj y el instalador lo usan para saber si el SICE está corriendo."""
    from . import __version__
    return {"sistema": "SICE", "version": __version__}
