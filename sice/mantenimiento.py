"""Mantenimiento: registro de servicios hechos a los equipos.

* Se puede registrar un servicio para un equipo, o para varios equipos de una
  ubicación a la vez (por ejemplo, «limpieza de todo el Laboratorio 1»).
* Al resolver una falla se puede registrar automáticamente su mantenimiento.
* Un mantenimiento registrado no se modifica ni se borra (trigger). Si se
  capturó mal, se registra otro con la corrección en la descripción.
"""

from __future__ import annotations

from datetime import date

from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from .acceso import permiso_requerido
from .auditoria import registrar
from .catalogos import TIPOS_BIEN, TIPOS_CON_ESPECIFICACIONES, TIPOS_MANTENIMIENTO, folio, folio_falla, id_desde_folio
from .db import get_db
from .ubicaciones import ubicaciones_activas
from .utiles import ahora, entero, fecha_valida, formato_fecha, paginar, texto_o_nulo

bp = Blueprint("mantenimiento", __name__, url_prefix="/mantenimiento")

POR_PAGINA = 50


def validar_fecha_servicio(fecha: str | None) -> str | None:
    """Devuelve el mensaje de error, o None si la fecha del servicio es válida."""
    if not fecha or not fecha_valida(fecha):
        return "La fecha del servicio no es válida."
    if fecha > date.today().isoformat():
        return "La fecha del servicio no puede ser futura."
    return None


def insertar_mantenimiento(bien_id: int, fecha: str, tipo: str, descripcion: str | None,
                           realizado_por: str | None, falla_id: int | None = None) -> int:
    """Registra un servicio con su auditoría. No hace commit."""
    cursor = get_db().execute(
        """INSERT INTO mantenimientos (bien_id, falla_id, fecha, tipo, descripcion, realizado_por, usuario_id, creado_en)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (bien_id, falla_id, fecha, tipo, descripcion, realizado_por,
         g.usuario["id"] if g.get("usuario") else None, ahora()),
    )
    registrar("mantenimiento.registrar", "mantenimientos", cursor.lastrowid, {
        "equipo": folio(bien_id), "tipo": tipo, "fecha": fecha,
        **({"falla_id": falla_id} if falla_id else {}),
    })
    return cursor.lastrowid


def filtros_de_lista(args) -> tuple[dict, str, list]:
    """Filtros del historial -> (filtros, WHERE, parámetros). Los usa también la exportación."""
    filtros = {
        "tipo": args.get("tipo", ""),
        "ubicacion": args.get("ubicacion", type=entero),
        "desde": args.get("desde", "").strip(),
        "hasta": args.get("hasta", "").strip(),
        "q": args.get("q", "").strip(),
    }
    condiciones, parametros = [], []
    if filtros["tipo"] in TIPOS_MANTENIMIENTO:
        condiciones.append("m.tipo = ?")
        parametros.append(filtros["tipo"])
    if filtros["ubicacion"]:
        condiciones.append("b.ubicacion_id = ?")
        parametros.append(filtros["ubicacion"])
    if filtros["desde"]:
        condiciones.append("m.fecha >= ?")
        parametros.append(filtros["desde"])
    if filtros["hasta"]:
        condiciones.append("m.fecha <= ?")
        parametros.append(filtros["hasta"])
    if filtros["q"]:
        texto = "m.descripcion LIKE ? OR m.realizado_por LIKE ? OR b.descripcion LIKE ?"
        parametros += [f"%{filtros['q']}%"] * 3
        bien_id = id_desde_folio(filtros["q"])
        if bien_id:
            texto += " OR m.bien_id = ?"
            parametros.append(bien_id)
        condiciones.append(f"({texto})")
    where = ("WHERE " + " AND ".join(condiciones)) if condiciones else ""
    return filtros, where, parametros


_SQL_LISTA = """SELECT m.*, b.tipo AS bien_tipo, b.marca, b.modelo, b.descripcion AS bien_descripcion,
       u.nombre AS ubicacion_nombre, f.anio AS falla_anio, f.numero AS falla_numero
FROM mantenimientos m
JOIN bienes b ON b.id = m.bien_id
JOIN ubicaciones u ON u.id = b.ubicacion_id
LEFT JOIN fallas f ON f.id = m.falla_id"""


@bp.route("/")
@permiso_requerido("inventario.ver")
def lista():
    filtros, where, parametros = filtros_de_lista(request.args)
    db = get_db()
    total = db.execute(f"SELECT COUNT(*) FROM mantenimientos m JOIN bienes b ON b.id = m.bien_id {where}",
                       parametros).fetchone()[0]
    pagina, paginas, desplazamiento = paginar(total, request.args.get("pagina", 1, type=entero), POR_PAGINA)
    registros = db.execute(f"{_SQL_LISTA} {where} ORDER BY m.fecha DESC, m.id DESC LIMIT ? OFFSET ?",
                           [*parametros, POR_PAGINA, desplazamiento]).fetchall()
    ubicaciones = db.execute("SELECT id, nombre FROM ubicaciones ORDER BY activo DESC, nombre COLLATE NOCASE").fetchall()
    return render_template("mantenimiento/lista.html", registros=registros, filtros=filtros,
                           ubicaciones=ubicaciones, pagina=pagina, paginas=paginas, total=total)


@bp.route("/exportar/<formato>")
@permiso_requerido("inventario.ver")
def exportar(formato: str):
    """El historial con los mismos filtros, en Excel o PDF (fase 5)."""
    from . import exportar as exp  # import aquí: el módulo de exportación solo se carga al usarlo

    filtros, where, parametros = filtros_de_lista(request.args)
    registros = get_db().execute(f"{_SQL_LISTA} {where} ORDER BY m.fecha DESC, m.id DESC", parametros).fetchall()
    columnas = [
        exp.Columna("Fecha", lambda m: formato_fecha(m["fecha"]), 10),
        exp.Columna("Equipo", lambda m: folio(m["bien_id"]), 10),
        exp.Columna("Descripción del equipo", lambda m: m["bien_descripcion"] or " ".join(
            x for x in (TIPOS_BIEN.get(m["bien_tipo"], m["bien_tipo"]), m["marca"], m["modelo"]) if x), 24),
        exp.Columna("Ubicación", lambda m: m["ubicacion_nombre"], 16),
        exp.Columna("Servicio", lambda m: TIPOS_MANTENIMIENTO.get(m["tipo"], m["tipo"]), 20),
        exp.Columna("Descripción", lambda m: m["descripcion"], 34),
        exp.Columna("Realizó", lambda m: m["realizado_por"], 16),
        exp.Columna("Falla", lambda m: folio_falla(m["falla_anio"], m["falla_numero"]) if m["falla_id"] else "", 12,
                    pdf=False),
    ]
    partes = []
    if filtros["tipo"] in TIPOS_MANTENIMIENTO:
        partes.append(TIPOS_MANTENIMIENTO[filtros["tipo"]])
    if filtros["ubicacion"]:
        fila = get_db().execute("SELECT nombre FROM ubicaciones WHERE id = ?", (filtros["ubicacion"],)).fetchone()
        partes.append(fila["nombre"] if fila else "")
    if filtros["desde"] or filtros["hasta"]:
        partes.append(f"Del {formato_fecha(filtros['desde']) or 'inicio'} al {formato_fecha(filtros['hasta']) or 'día de hoy'}")
    if filtros["q"]:
        partes.append(f"Búsqueda: «{filtros['q']}»")
    return exp.respuesta(formato, "mantenimiento", "Servicios de mantenimiento", columnas, registros,
                         detalle=" · ".join(p for p in partes if p))


@bp.route("/nuevo", methods=["GET", "POST"])
@permiso_requerido("mantenimiento.registrar")
def nuevo():
    """Un equipo (?bien=ID o campo «Equipo») o varios de una ubicación (?ubicacion=ID)."""
    from .fallas import bien_desde_texto, opciones_bienes  # import aquí para evitar import circular

    db = get_db()
    ubicacion_id = request.values.get("ubicacion", type=entero)
    tipo_sugerido = request.args.get("tipo", "")
    datos = {
        "fecha": date.today().isoformat(), "tipo": tipo_sugerido if tipo_sugerido in TIPOS_MANTENIMIENTO else "",
        "descripcion": "",
        "realizado_por": g.usuario["nombre"], "bien": "",
    }
    preseleccion = request.args.get("bien", type=entero)
    if preseleccion:
        fila = db.execute("SELECT id, marca, modelo FROM bienes WHERE id = ?", (preseleccion,)).fetchone()
        if fila:
            datos["bien"] = f"{folio(fila['id'])} · {fila['marca'] or ''} {fila['modelo'] or ''}".strip()

    # Modo «varios equipos»: bienes vigentes de la ubicación; las computadoras van marcadas.
    bienes_ubicacion = []
    if ubicacion_id:
        bienes_ubicacion = db.execute(
            """SELECT id, tipo, marca, modelo, descripcion, numero_inventario_oficial FROM bienes
               WHERE ubicacion_id = ? AND estado != 'dado_de_baja'
               ORDER BY tipo NOT IN ('pc', 'laptop'), id""",  # computadoras primero: son las que vienen marcadas
            (ubicacion_id,),
        ).fetchall()
    plan_id = request.args.get("plan", type=entero)
    if ubicacion_id and plan_id:
        # Desde el calendario preventivo: vienen marcados los equipos a los que les toca ese servicio.
        from .preventivo import pendientes_en_ubicacion  # import aquí para evitar import circular
        seleccionados = pendientes_en_ubicacion(plan_id, ubicacion_id)
    else:
        seleccionados = {b["id"] for b in bienes_ubicacion if b["tipo"] in TIPOS_CON_ESPECIFICACIONES}

    if request.method == "POST":
        datos.update({c: (request.form.get(c) or "").strip() for c in ("fecha", "tipo", "descripcion",
                                                                       "realizado_por", "bien")})
        errores = []
        if ubicacion_id:
            validos = {b["id"] for b in bienes_ubicacion}
            seleccionados = {int(v) for v in request.form.getlist("bien_ids") if v.isdigit()} & validos
            ids = sorted(seleccionados)
            if not ids:
                errores.append("Marca al menos un equipo.")
        else:
            bien = bien_desde_texto(datos["bien"])
            ids = [bien["id"]] if bien else []
            if not ids:
                errores.append("Elige el equipo de la lista (escribe su folio, por ejemplo EQ-00012).")
        if datos["tipo"] not in TIPOS_MANTENIMIENTO:
            errores.append("Elige el tipo de servicio.")
        error_fecha = validar_fecha_servicio(datos["fecha"])
        if error_fecha:
            errores.append(error_fecha)
        if errores:
            for error in errores:
                flash(error, "danger")
        else:
            for bien_id in ids:
                insertar_mantenimiento(bien_id, datos["fecha"], datos["tipo"], texto_o_nulo(datos["descripcion"]),
                                       texto_o_nulo(datos["realizado_por"]))
            db.commit()
            if len(ids) == 1:
                flash(f"Mantenimiento registrado en {folio(ids[0])}.", "success")
                return redirect(url_for("inventario.ficha", bien_id=ids[0]))
            flash(f"Mantenimiento registrado en {len(ids)} equipos.", "success")
            return redirect(url_for("mantenimiento.lista", ubicacion=ubicacion_id))

    return render_template(
        "mantenimiento/nuevo.html", datos=datos, ubicaciones=ubicaciones_activas(), ubicacion_id=ubicacion_id,
        bienes_ubicacion=bienes_ubicacion, seleccionados=seleccionados, plan_id=plan_id,
        bienes=[] if ubicacion_id else opciones_bienes(),
    )
