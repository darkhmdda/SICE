"""Reportes: estadísticas, exportaciones y etiquetas con código QR (fase 5).

* Estadísticas (problemas 17 y 21): fallas por tipo, causa y ubicación, equipos
  con más fallas, tiempo de atención, equipos fuera de servicio y antigüedad.
* Equipos que no cumplen una RAM o un disco mínimos (problema 19).
* Exportaciones: accesos directos a los reportes en Excel/PDF que viven en cada
  módulo (inventario, fallas, préstamos, mantenimiento), con los mismos filtros
  que sus listas.
* Etiquetas (problema 6): hoja imprimible con el folio y un código QR por equipo.
  El QR lleva la dirección corta /e/EQ-00042 del SICE en la red local: al
  escanearlo con el celular (conectado a la red del plantel) se abre la ficha.
"""

from __future__ import annotations

import re
from datetime import date

from flask import Blueprint, abort, current_app, g, render_template, request
from markupsafe import Markup

from .acceso import permiso_requerido
from .catalogos import CAUSAS_FALLA, ESTADOS_PENDIENTES, TIPOS_BIEN, TIPOS_FALLA, folio, id_desde_folio
from .db import get_db
from .permisos import tiene_permiso
from .red import direcciones_locales
from .utiles import entero

bp = Blueprint("reportes", __name__, url_prefix="/reportes")

MAX_ETIQUETAS = 300
TAMANOS_ETIQUETA = {"mediana": "Mediana (7 × 3.5 cm, 3 por renglón)", "chica": "Chica (5 × 2.5 cm, 4 por renglón)"}

# Rangos de antigüedad (años desde la fecha de adquisición).
RANGOS_ANTIGUEDAD = [(0, 3, "Menos de 3 años"), (3, 5, "De 3 a 5 años"), (5, 8, "De 5 a 8 años"),
                     (8, 200, "8 años o más")]


# ---------------------------------------------------------------------------
# Estadísticas
# ---------------------------------------------------------------------------

def _con_porcentaje(filas, total: int) -> list[dict]:
    return [{**dict(f), "porcentaje": round(100 * f["total"] / total) if total else 0} for f in filas]


def estadisticas_fallas(anio: int | None) -> dict:
    db = get_db()
    condicion, parametros = ("WHERE f.anio = ?", [anio]) if anio else ("", [])
    total = db.execute(f"SELECT COUNT(*) FROM fallas f {condicion}", parametros).fetchone()[0]
    por_tipo = db.execute(
        f"SELECT f.tipo AS clave, COUNT(*) AS total FROM fallas f {condicion} GROUP BY f.tipo ORDER BY total DESC",
        parametros).fetchall()
    # La causa es obligatoria al resolver; en las pendientes es la probable (si se capturó).
    por_causa = db.execute(
        f"""SELECT COALESCE(f.causa, '') AS clave, COUNT(*) AS total FROM fallas f {condicion}
            GROUP BY COALESCE(f.causa, '') ORDER BY clave = '', total DESC""",
        parametros).fetchall()
    por_ubicacion = db.execute(
        f"""SELECT u.id, u.nombre AS clave, COUNT(*) AS total,
                   SUM(f.estado IN {ESTADOS_PENDIENTES}) AS pendientes
            FROM fallas f JOIN bienes b ON b.id = f.bien_id JOIN ubicaciones u ON u.id = b.ubicacion_id
            {condicion} GROUP BY u.id ORDER BY total DESC""",
        parametros).fetchall()
    mas_fallas = db.execute(
        f"""SELECT b.id, b.tipo, b.marca, b.modelo, b.estado, u.nombre AS ubicacion, COUNT(*) AS total,
                   MAX(f.fecha_reporte) AS ultima
            FROM fallas f JOIN bienes b ON b.id = f.bien_id JOIN ubicaciones u ON u.id = b.ubicacion_id
            {condicion} GROUP BY b.id HAVING COUNT(*) > 1 ORDER BY total DESC, ultima DESC LIMIT 10""",
        parametros).fetchall()
    # Días promedio entre el reporte y el cierre de las fallas resueltas, por prioridad.
    atencion = db.execute(
        f"""SELECT f.prioridad AS clave, COUNT(*) AS total,
                   ROUND(AVG(julianday(substr(f.fecha_cierre, 1, 10)) - julianday(substr(f.fecha_reporte, 1, 10))), 1)
                       AS dias
            FROM fallas f {condicion}{' AND' if condicion else 'WHERE'} f.estado = 'resuelta'
            GROUP BY f.prioridad
            ORDER BY CASE f.prioridad WHEN 'alta' THEN 0 WHEN 'media' THEN 1 ELSE 2 END""",
        parametros).fetchall()
    return {
        "total": total,
        "por_tipo": _con_porcentaje(por_tipo, total),
        "por_causa": _con_porcentaje(por_causa, total),
        "por_ubicacion": _con_porcentaje(por_ubicacion, total),
        "mas_fallas": mas_fallas,
        "atencion": atencion,
    }


def estadisticas_equipos() -> dict:
    db = get_db()
    vigentes = "b.estado != 'dado_de_baja'"
    fuera = db.execute(
        """SELECT b.id, b.tipo, b.marca, b.modelo, u.nombre AS ubicacion, b.actualizado_en
            FROM bienes b JOIN ubicaciones u ON u.id = b.ubicacion_id
            WHERE b.estado = 'fuera_de_servicio' ORDER BY b.actualizado_en"""
    ).fetchall()
    con_fecha = db.execute(
        f"""SELECT b.id, b.tipo, b.marca, b.modelo, b.estado, b.fecha_adquisicion, u.nombre AS ubicacion
            FROM bienes b JOIN ubicaciones u ON u.id = b.ubicacion_id
            WHERE {vigentes} AND b.fecha_adquisicion IS NOT NULL
            ORDER BY b.fecha_adquisicion, b.id"""
    ).fetchall()
    sin_fecha = db.execute(f"SELECT COUNT(*) FROM bienes b WHERE {vigentes} AND b.fecha_adquisicion IS NULL").fetchone()[0]
    hoy = date.today()
    equipos = []
    for fila in con_fecha:
        adquirido = date.fromisoformat(fila["fecha_adquisicion"][:10])
        anios = hoy.year - adquirido.year - ((hoy.month, hoy.day) < (adquirido.month, adquirido.day))
        equipos.append({**dict(fila), "anios": anios})
    rangos = []
    for minimo, maximo, texto in RANGOS_ANTIGUEDAD:
        rangos.append({"clave": texto, "total": sum(1 for e in equipos if minimo <= e["anios"] < maximo)})
    rangos.append({"clave": "Sin fecha de adquisición", "total": sin_fecha})
    total = len(equipos) + sin_fecha
    return {
        "fuera_de_servicio": fuera,
        "mas_viejos": equipos[:15],
        "antiguedad": _con_porcentaje(rangos, total),
        "vigentes": total,
    }


def equipos_que_no_cumplen(ram_min: float | None, disco_min: float | None) -> list[dict]:
    """Computadoras vigentes por debajo de la RAM o el disco mínimos (problema 19).

    Las que no tienen el dato capturado también aparecen: no se sabe si cumplen.
    """
    if not ram_min and not disco_min:
        return []
    filas = get_db().execute(
        """SELECT b.id, b.tipo, b.marca, b.modelo, b.procesador, b.ram_gb, b.disco_gb, b.sistema_operativo,
                  b.estado, u.nombre AS ubicacion
           FROM bienes b JOIN ubicaciones u ON u.id = b.ubicacion_id
           WHERE b.tipo IN ('pc', 'laptop') AND b.estado != 'dado_de_baja'
           ORDER BY u.nombre COLLATE NOCASE, b.id"""
    ).fetchall()
    resultado = []
    for fila in filas:
        motivos = []
        for campo, minimo, nombre in (("ram_gb", ram_min, "RAM"), ("disco_gb", disco_min, "disco")):
            if not minimo:
                continue
            if fila[campo] is None:
                motivos.append(f"{nombre} sin capturar")
            elif fila[campo] < minimo:
                motivos.append(f"{nombre} de {fila[campo]:g} GB")
        if motivos:
            resultado.append({**dict(fila), "motivos": motivos})
    return resultado


def anios_con_fallas() -> list[int]:
    return [f[0] for f in get_db().execute("SELECT DISTINCT anio FROM fallas ORDER BY anio DESC")]


@bp.route("/")
@permiso_requerido("inventario.ver")
def tablero():
    anios = anios_con_fallas()
    anio_texto = request.args.get("anio", "")
    if anio_texto == "todos":
        anio = None
    elif anio_texto.isdigit() and len(anio_texto) == 4:
        anio = int(anio_texto)
    else:
        anio = date.today().year if date.today().year in anios or not anios else anios[0]
    ve_fallas = tiene_permiso(g.usuario["rol"], "fallas.ver")
    requisitos = {"ram": request.args.get("ram", type=float), "disco": request.args.get("disco", type=float)}
    ubicaciones = get_db().execute(
        "SELECT id, nombre FROM ubicaciones WHERE activo = 1 ORDER BY nombre COLLATE NOCASE").fetchall()
    return render_template(
        "reportes/tablero.html",
        fallas=estadisticas_fallas(anio) if ve_fallas else None,
        equipos=estadisticas_equipos(), anios=anios, anio=anio, ubicaciones=ubicaciones, requisitos=requisitos,
        no_cumplen=equipos_que_no_cumplen(requisitos["ram"], requisitos["disco"]),
        CAUSAS_FALLA=CAUSAS_FALLA, TIPOS_FALLA=TIPOS_FALLA,
    )


# ---------------------------------------------------------------------------
# Etiquetas con código QR
# ---------------------------------------------------------------------------

def codigo_qr_svg(texto: str) -> Markup:
    """El código QR como SVG en línea (sin imágenes ni internet)."""
    import qrcode
    import qrcode.image.svg

    imagen = qrcode.make(texto, image_factory=qrcode.image.svg.SvgPathImage, border=1,
                         error_correction=qrcode.constants.ERROR_CORRECT_M)
    svg = imagen.to_string(encoding="unicode")
    svg = re.sub(r"^<\?xml[^>]*\?>\s*", "", svg)
    return Markup(svg)


def leer_folios(texto: str) -> tuple[list[int], list[str]]:
    """«EQ-00001, EQ-2 eq3» -> ([1, 2, 3], []). Devuelve también lo que no se entendió."""
    ids, invalidos = [], []
    for parte in re.split(r"[\s,;]+", texto or ""):
        if not parte:
            continue
        bien_id = id_desde_folio(parte)
        if bien_id is None:
            invalidos.append(parte)
        elif bien_id not in ids:
            ids.append(bien_id)
    return ids, invalidos


def direcciones_para_qr() -> list[str]:
    """Direcciones con las que un celular de la red puede abrir el SICE (la de esta página primero)."""
    opciones = []
    if request.host.split(":")[0] not in ("127.0.0.1", "localhost"):
        opciones.append(request.host_url.rstrip("/"))
    puerto = request.host.split(":")[1] if ":" in request.host else "80"
    for ip in direcciones_locales():
        direccion = f"http://{ip}:{puerto}"
        if direccion not in opciones:
            opciones.append(direccion)
    return opciones


@bp.route("/etiquetas")
@permiso_requerido("inventario.etiquetas")
def etiquetas():
    from .configuracion import leer as leer_configuracion

    filtros = {
        "ubicacion": request.args.get("ubicacion", type=entero),
        "tipo": request.args.get("tipo", ""),
        "ids": request.args.get("ids", "").strip(),
        "tamano": request.args.get("tamano", "mediana"),
        "direccion": request.args.get("direccion"),
    }
    if filtros["tamano"] not in TAMANOS_ETIQUETA:
        filtros["tamano"] = "mediana"
    direcciones = direcciones_para_qr()
    if filtros["direccion"] is None:
        filtros["direccion"] = direcciones[0] if direcciones else ""
    elif filtros["direccion"] not in direcciones:
        filtros["direccion"] = ""  # solo el folio dentro del QR

    db = get_db()
    ids, invalidos = leer_folios(filtros["ids"])
    bienes = []
    if ids or filtros["ubicacion"]:
        condiciones, parametros = ["b.estado != 'dado_de_baja'"], []
        if ids:
            condiciones.append(f"b.id IN ({','.join('?' * len(ids))})")
            parametros += ids
        if filtros["ubicacion"]:
            condiciones.append("b.ubicacion_id = ?")
            parametros.append(filtros["ubicacion"])
        if filtros["tipo"] in TIPOS_BIEN:
            condiciones.append("b.tipo = ?")
            parametros.append(filtros["tipo"])
        bienes = db.execute(
            f"""SELECT b.*, u.nombre AS ubicacion_nombre FROM bienes b JOIN ubicaciones u ON u.id = b.ubicacion_id
                WHERE {' AND '.join(condiciones)}
                ORDER BY u.nombre COLLATE NOCASE, b.tipo NOT IN ('pc', 'laptop'), b.tipo, b.id
                LIMIT {MAX_ETIQUETAS + 1}""",
            parametros,
        ).fetchall()
    demasiadas = len(bienes) > MAX_ETIQUETAS
    bienes = bienes[:MAX_ETIQUETAS]
    etiquetas_hoja = []
    for bien in bienes:
        texto = f"{filtros['direccion']}/e/{folio(bien['id'])}" if filtros["direccion"] else folio(bien["id"])
        etiquetas_hoja.append({"bien": bien, "qr": codigo_qr_svg(texto), "texto": texto})

    red_activa = leer_configuracion(current_app.config["DATA_DIR"])["red"]
    ubicaciones = db.execute(
        "SELECT id, nombre FROM ubicaciones WHERE activo = 1 ORDER BY nombre COLLATE NOCASE").fetchall()
    return render_template(
        "reportes/etiquetas.html", filtros=filtros, etiquetas=etiquetas_hoja, invalidos=invalidos,
        demasiadas=demasiadas, direcciones=direcciones, ubicaciones=ubicaciones, red_activa=red_activa,
        TAMANOS_ETIQUETA=TAMANOS_ETIQUETA, MAX_ETIQUETAS=MAX_ETIQUETAS,
    )


def ficha_desde_qr(texto: str):
    """Para la ruta corta /e/EQ-00042 (ver inicio.py): id del bien o 404."""
    bien_id = id_desde_folio(texto)
    if bien_id is None or get_db().execute("SELECT 1 FROM bienes WHERE id = ?", (bien_id,)).fetchone() is None:
        abort(404)
    return bien_id
