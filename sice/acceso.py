"""Decoradores para proteger las vistas.

    @login_requerido              -> hay que haber iniciado sesión
    @permiso_requerido("x.y")     -> además, el rol debe tener ese permiso
"""

from __future__ import annotations

from functools import wraps

from flask import abort, g, redirect, request, url_for

from .permisos import tiene_permiso


def login_requerido(vista):
    @wraps(vista)
    def envoltura(*args, **kwargs):
        if g.get("usuario") is None:
            return redirect(url_for("auth.login", siguiente=request.full_path))
        return vista(*args, **kwargs)

    return envoltura


def permiso_requerido(permiso: str):
    def decorador(vista):
        @wraps(vista)
        @login_requerido
        def envoltura(*args, **kwargs):
            if not tiene_permiso(g.usuario["rol"], permiso):
                abort(403)
            return vista(*args, **kwargs)

        return envoltura

    return decorador
