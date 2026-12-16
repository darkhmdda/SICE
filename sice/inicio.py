"""Pantalla de inicio (tablero).

Muestra un resumen del inventario y los módulos que vienen. Conforme se
construyan, aquí aparecerán los pendientes: fallas abiertas, préstamos vencidos…
"""

from __future__ import annotations

from flask import Blueprint, g, render_template

from .acceso import login_requerido
from .db import get_db
from .permisos import tiene_permiso

bp = Blueprint("inicio", __name__)

MODULOS_PROXIMOS = [
    {"nombre": "Reportes de falla", "icono": "exclamation-triangle", "fase": 2,
     "descripcion": "Folio, prioridad, causa y estado de cada falla; lista de pendientes."},
    {"nombre": "Mantenimiento", "icono": "tools", "fase": 2,
     "descripcion": "Historial de servicios de cada equipo."},
    {"nombre": "Préstamos", "icono": "box-arrow-up-right", "fase": 3,
     "descripcion": "Quién se lleva qué y cuándo lo regresa; alertas de vencidos."},
    {"nombre": "Reportes y etiquetas QR", "icono": "file-earmark-bar-graph", "fase": 5,
     "descripcion": "Exportar a Excel/PDF, etiquetas con QR y estadísticas."},
]


@bp.route("/")
@login_requerido
def tablero():
    resumen = None
    if tiene_permiso(g.usuario["rol"], "inventario.ver"):
        db = get_db()
        por_estado = {fila["estado"]: fila["total"] for fila in db.execute(
            "SELECT estado, COUNT(*) AS total FROM bienes GROUP BY estado"
        )}
        resumen = {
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
        }
    return render_template("inicio.html", resumen=resumen, modulos=MODULOS_PROXIMOS)
