"""SICE: Sistema de Inventario y Control de Equipos del CECyTEM Senguio.

Este módulo contiene la «fábrica» de la aplicación (create_app). Todo lo que
la aplicación necesita para arrancar se configura aquí: carpeta de datos,
clave secreta, base de datos, protección CSRF y los módulos (blueprints).
"""

from __future__ import annotations

import os
import secrets
import sys
from datetime import timedelta
from pathlib import Path

from flask import Flask, render_template

from . import auditoria, auth, csrf, db, fallas, importacion, inicio, inventario, mantenimiento, ubicaciones, usuarios
from . import catalogos
from .catalogos import folio
from .permisos import NOMBRES_ROLES, tiene_permiso
from .utiles import formato_fecha, formato_numero

__version__ = "0.3.0"


def _directorio_datos(app: Flask) -> Path:
    """Carpeta donde viven la base de datos, la clave secreta y los respaldos.

    Orden de prioridad:
      1. Variable de entorno SICE_DATA_DIR (pruebas; instalador en la fase 4).
      2. Si corre como ejecutable (.exe): carpeta «datos/» junto al ejecutable.
      3. En desarrollo: carpeta «instance/» del proyecto (excluida del repositorio).
    """
    if os.environ.get("SICE_DATA_DIR"):
        return Path(os.environ["SICE_DATA_DIR"])
    if getattr(sys, "frozen", False):
        # Ejecutable de PyInstaller: los datos van junto al .exe, en «datos/».
        # Provisional para la prueba temprana; en la fase 4 el instalador fijará
        # SICE_DATA_DIR (C:\ProgramData\SICE).
        return Path(sys.executable).parent / "datos"
    return Path(app.instance_path)


def _clave_secreta(directorio: Path) -> str:
    """Lee la clave secreta de la sesión; si no existe, la genera una sola vez.

    La clave se guarda en un archivo de la carpeta de datos para que las
    sesiones sigan siendo válidas al reiniciar el programa, y para que cada
    instalación tenga su propia clave (nunca va en el código).
    """
    archivo = directorio / "secret_key"
    if archivo.exists():
        return archivo.read_text(encoding="utf-8").strip()
    clave = secrets.token_hex(32)
    archivo.write_text(clave, encoding="utf-8")
    return clave


def create_app(config_prueba: dict | None = None) -> Flask:
    """Crea y configura la aplicación Flask."""
    app = Flask(__name__)

    directorio = _directorio_datos(app)
    directorio.mkdir(parents=True, exist_ok=True)

    app.config.update(
        DATA_DIR=str(directorio),
        DATABASE=str(directorio / "sice.db"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        # La sesión dura una jornada; después hay que volver a iniciar sesión.
        PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
        CSRF_HABILITADO=True,
        # Tamaño máximo de un archivo subido (importación de Excel).
        MAX_CONTENT_LENGTH=5 * 1024 * 1024,
        VERSION=__version__,
    )
    if config_prueba:
        app.config.update(config_prueba)
    if not app.config.get("SECRET_KEY"):
        app.config["SECRET_KEY"] = _clave_secreta(directorio)

    # Base de datos: conexión por petición y migraciones al arrancar.
    db.init_app(app)
    with app.app_context():
        db.migrar()

    csrf.init_app(app)

    app.register_blueprint(auth.bp)
    app.register_blueprint(inicio.bp)
    app.register_blueprint(usuarios.bp)
    app.register_blueprint(auditoria.bp)
    app.register_blueprint(ubicaciones.bp)
    app.register_blueprint(inventario.bp)
    app.register_blueprint(importacion.bp)
    app.register_blueprint(fallas.bp)
    app.register_blueprint(mantenimiento.bp)

    # Utilidades disponibles en todas las plantillas.
    app.jinja_env.filters["fecha"] = formato_fecha
    app.jinja_env.filters["folio"] = folio
    app.jinja_env.filters["numero"] = formato_numero
    app.jinja_env.globals.update(
        tiene_permiso=tiene_permiso,
        NOMBRES_ROLES=NOMBRES_ROLES,
        # Catálogos como variables globales: así también los ven las macros de _macros.html
        # (las macros importadas no reciben las variables de contexto).
        **{nombre: getattr(catalogos, nombre) for nombre in (
            "ESTADOS", "COLOR_ESTADO", "TIPOS_FALLA", "CAUSAS_FALLA", "PRIORIDADES", "COLOR_PRIORIDAD",
            "ESTADOS_FALLA", "COLOR_ESTADO_FALLA", "TIPOS_SEGUIMIENTO", "TIPOS_MANTENIMIENTO", "DIAS_ATRASO",
        )},
        version=__version__,
    )

    _registrar_errores(app)
    return app


def _registrar_errores(app: Flask) -> None:
    """Páginas de error en español."""
    mensajes = {
        400: ("Solicitud no válida", "La solicitud no se pudo procesar. Si enviaste un formulario, vuelve a cargar la página e inténtalo de nuevo."),
        403: ("Sin permiso", "Tu usuario no tiene permiso para ver esta página."),
        404: ("No encontrado", "La página que buscas no existe."),
        413: ("Archivo muy grande", "El archivo pesa más de 5 MB. Divídelo en varios archivos."),
        500: ("Error interno", "Ocurrió un error inesperado. El problema quedó registrado; avisa al administrador."),
    }

    def manejador(error):
        codigo = getattr(error, "code", 500) or 500
        titulo, texto = mensajes.get(codigo, mensajes[500])
        return render_template("errores/error.html", codigo=codigo, titulo=titulo, texto=texto), codigo

    for codigo in mensajes:
        app.register_error_handler(codigo, manejador)
