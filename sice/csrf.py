"""Protección CSRF (falsificación de peticiones entre sitios).

Cada sesión tiene un token aleatorio. Todos los formularios que envían datos
(POST) deben incluirlo con {{ campo_csrf() }}; si falta o no coincide, la
petición se rechaza con error 400. Así otra página web no puede enviar
formularios al SICE usando la sesión abierta del usuario.
"""

from __future__ import annotations

import hmac
import secrets

from flask import Flask, abort, current_app, request, session
from markupsafe import Markup, escape


def token_csrf() -> str:
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(32)
    return session["csrf"]


def campo_csrf() -> Markup:
    return Markup(f'<input type="hidden" name="csrf_token" value="{escape(token_csrf())}">')


def _verificar() -> None:
    if not current_app.config.get("CSRF_HABILITADO", True):
        return
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return
    esperado = session.get("csrf")
    recibido = request.form.get("csrf_token", "")
    if not esperado or not hmac.compare_digest(esperado, recibido):
        abort(400)


def init_app(app: Flask) -> None:
    app.before_request(_verificar)
    app.jinja_env.globals["campo_csrf"] = campo_csrf
