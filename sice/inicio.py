"""Pantalla de inicio: tablero de pendientes.

Reúne lo que necesita atención hoy (fase 3):
* fallas pendientes (y las atrasadas),
* préstamos vencidos o que vencen hoy,
* equipos fuera de servicio,
* y el resumen del inventario por estado y por ubicación.
Cada bloque aparece solo si el usuario tiene permiso de verlo.
"""

from __future__ import annotations

from flask import Blueprint, g, render_template

from .acceso import login_requerido
from .db import get_db
from .fallas import resumen_pendientes as resumen_fallas
from .permisos import tiene_permiso
from .prestamos import resumen_pendientes as resumen_prestamos

bp = Blueprint("inicio", __name__)

MODULOS_PROXIMOS = [
    {"nombre": "Reportes y etiquetas QR", "icono": "file-earmark-bar-graph", "fase": 5,
     "descripcion": "Exportar a Excel/PDF, etiquetas con QR, estadísticas y mantenimiento preventivo."},
]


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
        prestamos=resumen_prestamos(), modulos=MODULOS_PROXIMOS,
    )


@bp.route("/salud")
def salud():
    """Responde sin iniciar sesión: el ícono del reloj y el instalador lo usan para saber si el SICE está corriendo."""
    from . import __version__
    return {"sistema": "SICE", "version": __version__}
