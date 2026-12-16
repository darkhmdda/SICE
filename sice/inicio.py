"""Pantalla de inicio (tablero).

En la fase 0 muestra los módulos planeados y su fase. Conforme se construyan,
aquí aparecerán los pendientes: fallas abiertas, préstamos vencidos, etc.
"""

from __future__ import annotations

from flask import Blueprint, render_template

from .acceso import login_requerido

bp = Blueprint("inicio", __name__)

MODULOS = [
    {"nombre": "Inventario de equipos", "icono": "pc-display", "fase": 1,
     "descripcion": "PCs, periféricos, proyectores; ubicación, estado, traslados y bajas."},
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
    return render_template("inicio.html", modulos=MODULOS)
