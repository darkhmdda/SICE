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

# Roles que se pueden asignar desde la pantalla de usuarios. «docente» ya existe
# en la base de datos, pero se habilita en la fase 2, cuando pueda reportar fallas.
ROLES_ASIGNABLES = ("admin", "oficina")

# Permisos de cada rol. «*» significa «todos los permisos».
PERMISOS_POR_ROL: dict[str, set[str]] = {
    "admin": {"*"},
    "oficina": {"inventario.ver"},
    "docente": set(),
}

# Catálogo de permisos existentes (sirve para documentar y validar).
PERMISOS = {
    "usuarios.gestionar": "Crear, editar, desactivar usuarios y restablecer contraseñas",
    "auditoria.ver": "Consultar el registro de cambios",
    "inventario.ver": "Consultar el inventario, la ficha y el historial de cada bien",
    "inventario.editar": "Dar de alta, editar, trasladar, cambiar estado y dar de baja bienes",
    "inventario.importar": "Importar bienes desde Excel",
    "ubicaciones.gestionar": "Crear, editar y desactivar ubicaciones",
}


def tiene_permiso(rol: str | None, permiso: str) -> bool:
    if permiso not in PERMISOS:
        raise ValueError(f"Permiso desconocido: {permiso}")
    permisos = PERMISOS_POR_ROL.get(rol or "", set())
    return "*" in permisos or permiso in permisos
