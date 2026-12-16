"""Roles y permisos del sistema.

Cada rol tiene un conjunto de permisos. Las vistas piden un permiso concreto
(no un rol), así que cuando un módulo nuevo necesite permisos solo se agregan
aquí. La tabla completa está documentada en docs/modulos/usuarios-y-roles.md.
"""

from __future__ import annotations

NOMBRES_ROLES = {
    "admin": "Administrador (encargado)",
    "oficina": "Oficina",
    "docente": "Docente",
}

# Roles que se pueden asignar desde la pantalla de usuarios.
ROLES_ASIGNABLES = ("admin", "oficina", "docente")

# Permisos de cada rol. «*» significa «todos los permisos».
PERMISOS_POR_ROL: dict[str, set[str]] = {
    "admin": {"*"},
    "oficina": {"inventario.ver", "fallas.ver", "fallas.reportar", "prestamos.ver", "prestamos.gestionar",
                "laboratorio.usar", "consumibles.ver", "consumibles.gestionar"},
    "docente": {"inventario.ver", "fallas.ver", "fallas.reportar", "laboratorio.usar"},
}

# Catálogo de permisos existentes (sirve para documentar y validar).
PERMISOS = {
    "usuarios.gestionar": "Crear, editar, desactivar usuarios y restablecer contraseñas",
    "auditoria.ver": "Consultar el registro de cambios",
    "inventario.ver": "Consultar el inventario, la ficha y el historial de cada bien",
    "inventario.editar": "Dar de alta, editar, trasladar, cambiar estado y dar de baja bienes",
    "inventario.importar": "Importar bienes desde Excel",
    "ubicaciones.gestionar": "Crear, editar y desactivar ubicaciones",
    "fallas.ver": "Consultar los reportes de falla y su seguimiento",
    "fallas.reportar": "Reportar fallas y agregar notas de seguimiento",
    "fallas.atender": "Atender, resolver, cancelar, reabrir y cambiar la prioridad de fallas",
    "mantenimiento.registrar": "Registrar servicios de mantenimiento",
    "mantenimiento.planear": "Crear, editar y desactivar los planes de mantenimiento preventivo",
    "inventario.etiquetas": "Imprimir etiquetas con código QR",
    "prestamos.ver": "Consultar los préstamos y sus vales",
    "prestamos.gestionar": "Registrar préstamos, devoluciones, cambios de fecha y cancelaciones",
    "respaldos.gestionar": "Hacer, descargar y restaurar respaldos; configurar la red local",
    "software.gestionar": "Dar de alta programas y licencias, e instalarlos o desinstalarlos de los equipos",
    "laboratorio.usar": "Reservar un laboratorio y registrar su uso en la bitácora (y cancelar o corregir lo propio)",
    "laboratorio.administrar": "Cancelar o corregir reservaciones y registros de bitácora de cualquier persona",
    "consumibles.ver": "Consultar los consumibles y sus existencias",
    "consumibles.gestionar": "Dar de alta consumibles y registrar entradas, salidas y conteos",
}


def tiene_permiso(rol: str | None, permiso: str) -> bool:
    if permiso not in PERMISOS:
        raise ValueError(f"Permiso desconocido: {permiso}")
    permisos = PERMISOS_POR_ROL.get(rol or "", set())
    return "*" in permisos or permiso in permisos
