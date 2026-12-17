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

from flask import Flask, g, render_template, request
from werkzeug.routing import IntegerConverter

from . import (auditoria, auth, consumibles, csrf, db, fallas, importacion, inicio, inventario, laboratorio, manual,
               mantenimiento, preventivo, prestamos, recuperacion, reportes, respaldos, software, ubicaciones,
               usuarios)
from . import catalogos
from .catalogos import folio
from .permisos import NOMBRES_ROLES, tiene_permiso
from .utiles import ENTERO_MAXIMO, escribir_seguro, formato_fecha, formato_numero

__version__ = "0.11.3"


class _EnteroDeLaBase(IntegerConverter):
    def __init__(self, mapa, *args, **kwargs):
        kwargs.setdefault("max", ENTERO_MAXIMO)
        super().__init__(mapa, *args, **kwargs)


def _directorio_datos(app: Flask) -> Path:
    """Carpeta donde viven la base de datos, la clave secreta, sice.ini y los respaldos.

    Orden de prioridad:
      1. Variable de entorno SICE_DATA_DIR (pruebas, o para usar otra carpeta).
      2. Ejecutable (.exe) con una carpeta «datos/» junto a él: modo portátil
         (así funcionaba la prueba de la fase 1; se respeta para no perder esos datos).
      3. Ejecutable instalado: C:\\ProgramData\\SICE (decisión 0011). El instalador
         le da permiso de escritura a todos los usuarios de la PC.
      4. En desarrollo: carpeta «instance/» del proyecto (excluida del repositorio).
    """
    return Path(directorio_datos_predeterminado() or app.instance_path)


def directorio_datos_predeterminado() -> str | None:
    """Igual que _directorio_datos, sin la app (lo usa también el ícono del reloj). None = desarrollo."""
    if os.environ.get("SICE_DATA_DIR"):
        return os.environ["SICE_DATA_DIR"]
    if getattr(sys, "frozen", False):
        portatil = Path(sys.executable).parent / "datos"
        if portatil.is_dir():
            return str(portatil)
        return str(Path(os.environ.get("PROGRAMDATA", r"C:\ProgramData")) / "SICE")
    return None


def _clave_secreta(directorio: Path) -> str:
    """Lee la clave secreta de la sesión; si no existe, la genera una sola vez.

    La clave se guarda en un archivo de la carpeta de datos para que las
    sesiones sigan siendo válidas al reiniciar el programa, y para que cada
    instalación tenga su propia clave (nunca va en el código).
    """
    archivo = directorio / "secret_key"
    if archivo.exists():
        clave = archivo.read_text(encoding="utf-8", errors="replace").strip()
        # Un apagón mientras se creaba podía dejarlo vacío (antes de la v0.8.0): se genera de nuevo.
        if len(clave) >= 32:
            return clave
    clave = secrets.token_hex(32)
    escribir_seguro(archivo, clave)
    return clave


def create_app(config_prueba: dict | None = None) -> Flask:
    """Crea y configura la aplicación Flask."""
    app = Flask(__name__)
    # Las direcciones con un número que SQLite no puede guardar (/inventario/99999999999999999999)
    # dan «No encontrado» en lugar de un error interno.
    app.url_map.converters["int"] = _EnteroDeLaBase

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
    # Respaldo automático diario; en las pruebas se apaga salvo que la prueba lo pida.
    app.config.setdefault("RESPALDO_AUTOMATICO", not app.config.get("TESTING", False))
    if not app.config.get("SECRET_KEY"):
        app.config["SECRET_KEY"] = _clave_secreta(directorio)

    # Base de datos: conexión por petición, revisión al arrancar y migraciones.
    db.init_app(app)
    csrf.init_app(app)
    # Si un corte de luz (o el disco) dañó la base, todo se desvía al modo de recuperación
    # y no se migra ni se respalda nada (decisión 0015). Va antes de cargar el usuario.
    if recuperacion.init_app(app):
        with app.app_context():
            db.migrar()
    respaldos.limpiar_parciales(respaldos.carpeta(directorio))
    respaldos.init_app(app)

    app.register_blueprint(auth.bp)
    app.register_blueprint(inicio.bp)
    app.register_blueprint(usuarios.bp)
    app.register_blueprint(auditoria.bp)
    app.register_blueprint(ubicaciones.bp)
    app.register_blueprint(inventario.bp)
    app.register_blueprint(importacion.bp)
    app.register_blueprint(fallas.bp)
    app.register_blueprint(mantenimiento.bp)
    app.register_blueprint(preventivo.bp)
    app.register_blueprint(prestamos.bp)
    app.register_blueprint(reportes.bp)
    app.register_blueprint(software.bp)
    app.register_blueprint(laboratorio.bp)
    app.register_blueprint(consumibles.bp)
    app.register_blueprint(respaldos.bp)
    app.register_blueprint(manual.bp)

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
            "ESTADOS_PRESTAMO", "COLOR_ESTADO_PRESTAMO", "ESTADOS_PREVENTIVO", "COLOR_ESTADO_PREVENTIVO",
            "TIPOS_BIEN", "TIPOS_LICENCIA", "ESTADOS_RESERVACION", "TIPOS_MOVIMIENTO_CONSUMIBLE",
        )},
        avisos_del_menu=_avisos_del_menu,
        version=__version__,
    )

    # Los navegadores piden /favicon.ico aunque la página indique otro ícono.
    @app.route("/favicon.ico", endpoint="favicon")
    def _favicon():
        return app.send_static_file("favicon.ico")

    @app.context_processor
    def _seccion_actual():
        # Sección del menú que se resalta. La importación es parte del inventario.
        seccion = SECCION_DE_MODULO.get(request.blueprint, request.blueprint)
        # El botón «Ayuda» abre el capítulo del manual de esa sección.
        return {"seccion_actual": seccion, "capitulo_de_ayuda": manual.AYUDA_POR_SECCION.get(seccion),
                "puede_detener": respaldos.puede_detener}

    @app.after_request
    def _cabeceras_de_seguridad(respuesta):
        # Otra página no puede mostrar el SICE dentro de un marco (para engañar con clics),
        # el navegador no adivina tipos de archivo y no se envía la dirección a otros sitios.
        respuesta.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        respuesta.headers.setdefault("X-Content-Type-Options", "nosniff")
        respuesta.headers.setdefault("Referrer-Policy", "same-origin")
        return respuesta

    _registrar_errores(app)
    return app


# Módulo (blueprint) -> sección del menú, cuando no se llaman igual.
SECCION_DE_MODULO = {"importacion": "inventario", "preventivo": "mantenimiento"}


def _avisos_del_menu() -> dict:
    """Números del menú: fallas atrasadas, préstamos vencidos, equipos a los que ya les toca un
    servicio preventivo y consumibles por agotarse (solo si el usuario puede verlos o atenderlos)."""
    if "avisos_menu" not in g:
        avisos = {"fallas_atrasadas": 0, "prestamos_vencidos": 0, "preventivos_vencidos": 0,
                  "consumibles_bajos": 0}
        if g.get("usuario") is not None:
            rol = g.usuario["rol"]
            if tiene_permiso(rol, "fallas.ver"):
                avisos["fallas_atrasadas"] = fallas.contar_atrasadas()
            if tiene_permiso(rol, "prestamos.ver"):
                avisos["prestamos_vencidos"] = prestamos.contar_vencidos()
            if tiene_permiso(rol, "mantenimiento.registrar"):
                avisos["preventivos_vencidos"] = preventivo.contar_vencidos()
            if tiene_permiso(rol, "consumibles.gestionar"):
                avisos["consumibles_bajos"] = consumibles.contar_bajos()
        g.avisos_menu = avisos
    return g.avisos_menu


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
