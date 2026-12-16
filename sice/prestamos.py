"""Préstamos de equipo: quién se lleva qué, para cuándo lo regresa y en qué estado vuelve.

Ciclo de vida (docs/modulos/prestamos.md):

    activo ──► devuelto        (cuando se devuelven todos sus equipos)
       │
       └─────► cancelado       (captura por error; solo si no se devolvió nada)

Reglas:
* Folio anual P-2027-0001, calculado dentro del mismo INSERT (como las fallas).
* Un préstamo puede llevar varios equipos (proyector + cable + extensión) y cada
  uno se devuelve por separado.
* Un bien no puede estar en dos préstamos pendientes (índice único en la base).
* No se prestan bienes fuera de servicio ni dados de baja.
* Si un equipo regresa con falla, se genera el reporte de falla automáticamente.
* Vencido = sigue prestado y ya pasó la fecha comprometida.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from .acceso import permiso_requerido
from .auditoria import diferencias, registrar
from .catalogos import (
    CONDICIONES_DEVOLUCION,
    ESTADOS_NO_PRESTABLES,
    ESTADOS_PRESTAMO,
    HORA_DEVOLUCION,
    folio,
    folio_prestamo,
    id_desde_folio,
    partes_folio_prestamo,
)
from .db import get_db
from .permisos import tiene_permiso
from .utiles import FORMATO_BD, ahora, entero, formato_fecha, paginar, texto_o_nulo

bp = Blueprint("prestamos", __name__, url_prefix="/prestamos")

POR_PAGINA = 50
MAX_EQUIPOS = 20

FILTROS_ESTADO = {
    "pendientes": "Prestados (sin devolver)",
    "vencidos": "Vencidos",
    "devuelto": "Devueltos",
    "cancelado": "Cancelados",
    "todos": "Todos",
}


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------

def con_calculos(fila) -> dict:
    """Agrega folio y si está vencido (para las plantillas)."""
    prestamo = dict(fila)
    prestamo["folio"] = folio_prestamo(prestamo["anio"], prestamo["numero"])
    prestamo["vencido"] = prestamo["estado"] == "activo" and prestamo["fecha_compromiso"] < ahora()
    prestamo["vence_hoy"] = (prestamo["estado"] == "activo" and not prestamo["vencido"]
                             and prestamo["fecha_compromiso"][:10] == date.today().isoformat())
    return prestamo


def obtener_prestamo(prestamo_id: int) -> dict:
    fila = get_db().execute(
        """SELECT p.*, u.nombre AS entregado_por_nombre
           FROM prestamos p LEFT JOIN usuarios u ON u.id = p.entregado_por_id
           WHERE p.id = ?""",
        (prestamo_id,),
    ).fetchone()
    if fila is None:
        abort(404)
    return con_calculos(fila)


def equipos_del_prestamo(prestamo_id: int):
    return get_db().execute(
        """SELECT pb.*, b.tipo, b.marca, b.modelo, b.descripcion, b.numero_inventario_oficial, b.numero_serie, b.estado AS bien_estado,
                  ur.nombre AS recibido_por_nombre, f.anio AS falla_anio, f.numero AS falla_numero
           FROM prestamo_bienes pb
           JOIN bienes b ON b.id = pb.bien_id
           LEFT JOIN usuarios ur ON ur.id = pb.recibido_por_id
           LEFT JOIN fallas f ON f.id = pb.falla_id
           WHERE pb.prestamo_id = ?
           ORDER BY pb.id""",
        (prestamo_id,),
    ).fetchall()


def prestamo_pendiente_de_bien(bien_id: int):
    """Préstamo en el que está el bien ahora mismo (o None)."""
    fila = get_db().execute(
        """SELECT p.* FROM prestamo_bienes pb JOIN prestamos p ON p.id = pb.prestamo_id
           WHERE pb.bien_id = ? AND pb.pendiente = 1""",
        (bien_id,),
    ).fetchone()
    return con_calculos(fila) if fila else None


def opciones_prestables():
    """Bienes que se pueden prestar ahora (para la lista con búsqueda)."""
    return get_db().execute(
        f"""SELECT b.id, b.tipo, b.marca, b.modelo, b.descripcion, b.numero_inventario_oficial, b.estado,
                   u.nombre AS ubicacion
            FROM bienes b JOIN ubicaciones u ON u.id = b.ubicacion_id
            WHERE b.estado NOT IN {ESTADOS_NO_PRESTABLES}
              AND NOT EXISTS (SELECT 1 FROM prestamo_bienes pb WHERE pb.bien_id = b.id AND pb.pendiente = 1)
            ORDER BY b.tipo = 'pc', b.tipo, u.nombre COLLATE NOCASE, b.id"""
    ).fetchall()


def solicitantes_anteriores() -> list[str]:
    """Nombres ya usados, para sugerirlos y escribirlos siempre igual."""
    return [fila[0] for fila in get_db().execute(
        """SELECT solicitante FROM prestamos GROUP BY solicitante COLLATE NOCASE
           ORDER BY MAX(id) DESC LIMIT 300"""
    )]


def leer_fecha_hora(texto: str | None) -> str | None:
    """«2027-01-15T15:00» (campo datetime-local) -> «2027-01-15 15:00:00», o None si no es válida."""
    texto = (texto or "").strip().replace("T", " ")
    for formato in ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(texto, formato).strftime(FORMATO_BD)
        except ValueError:
            continue
    return None


def compromiso_sugerido() -> str:
    """Hoy a la hora de devolución habitual; si ya pasó, mañana a esa hora (formato del campo)."""
    hora, minuto = (int(x) for x in HORA_DEVOLUCION.split(":"))
    sugerido = datetime.now().replace(hour=hora, minute=minuto, second=0, microsecond=0)
    if sugerido <= datetime.now() + timedelta(minutes=30):
        sugerido += timedelta(days=1)
    return sugerido.strftime("%Y-%m-%dT%H:%M")


def _cerrar_si_ya_no_hay_pendientes(prestamo_id: int) -> bool:
    db = get_db()
    pendientes = db.execute(
        "SELECT COUNT(*) FROM prestamo_bienes WHERE prestamo_id = ? AND pendiente = 1", (prestamo_id,)
    ).fetchone()[0]
    if pendientes:
        return False
    momento = ahora()
    db.execute(
        "UPDATE prestamos SET estado = 'devuelto', fecha_cierre = ?, actualizado_en = ? WHERE id = ?",
        (momento, momento, prestamo_id),
    )
    return True


def contar_vencidos() -> int:
    return get_db().execute(
        "SELECT COUNT(*) FROM prestamos WHERE estado = 'activo' AND fecha_compromiso < ?", (ahora(),)
    ).fetchone()[0]


def resumen_pendientes() -> dict | None:
    """Datos para el tablero de inicio (None si el usuario no puede ver préstamos)."""
    if not tiene_permiso(g.usuario["rol"], "prestamos.ver"):
        return None
    filas = get_db().execute(
        """SELECT p.*, (SELECT COUNT(*) FROM prestamo_bienes pb WHERE pb.prestamo_id = p.id AND pb.pendiente = 1) AS equipos,
                  (SELECT GROUP_CONCAT(pb.bien_id) FROM prestamo_bienes pb WHERE pb.prestamo_id = p.id AND pb.pendiente = 1) AS bienes
           FROM prestamos p WHERE p.estado = 'activo' ORDER BY p.fecha_compromiso"""
    ).fetchall()
    activos = [con_calculos(f) for f in filas]
    for p in activos:
        p["folios_bienes"] = [folio(int(x)) for x in (p["bienes"] or "").split(",") if x]
    return {
        "activos": len(activos),
        "equipos": sum(p["equipos"] for p in activos),
        "vencidos": sum(1 for p in activos if p["vencido"]),
        "urgentes": [p for p in activos if p["vencido"] or p["vence_hoy"]][:8],
    }


# ---------------------------------------------------------------------------
# Vistas
# ---------------------------------------------------------------------------

def filtros_de_lista(args) -> tuple[dict, str, list, str]:
    """Filtros de la lista -> (filtros, WHERE, parámetros, ORDER BY). Los usa también la exportación."""
    filtros = {
        "estado": args.get("estado", "pendientes"),
        "q": args.get("q", "").strip(),
    }
    if filtros["estado"] not in FILTROS_ESTADO:
        filtros["estado"] = "pendientes"
    condiciones, parametros = [], []
    if filtros["estado"] == "pendientes":
        condiciones.append("p.estado = 'activo'")
    elif filtros["estado"] == "vencidos":
        condiciones.append("p.estado = 'activo' AND p.fecha_compromiso < ?")
        parametros.append(ahora())
    elif filtros["estado"] in ESTADOS_PRESTAMO:
        condiciones.append("p.estado = ?")
        parametros.append(filtros["estado"])
    if filtros["q"]:
        texto = "p.solicitante LIKE ? OR p.area LIKE ? OR p.motivo LIKE ?"
        parametros += [f"%{filtros['q']}%"] * 3
        partes = partes_folio_prestamo(filtros["q"])
        if partes:
            texto += " OR (p.anio = ? AND p.numero = ?)"
            parametros += list(partes)
        bien_id = id_desde_folio(filtros["q"])
        if bien_id is not None:
            texto += " OR EXISTS (SELECT 1 FROM prestamo_bienes pb WHERE pb.prestamo_id = p.id AND pb.bien_id = ?)"
            parametros.append(bien_id)
        condiciones.append(f"({texto})")
    where = ("WHERE " + " AND ".join(condiciones)) if condiciones else ""
    orden = ("p.fecha_compromiso, p.id" if filtros["estado"] in ("pendientes", "vencidos")
             else "p.fecha_salida DESC, p.id DESC")
    return filtros, where, parametros, orden


_SQL_LISTA = """SELECT p.*,
       (SELECT GROUP_CONCAT(pb.bien_id) FROM prestamo_bienes pb WHERE pb.prestamo_id = p.id) AS bienes,
       (SELECT COUNT(*) FROM prestamo_bienes pb WHERE pb.prestamo_id = p.id AND pb.pendiente = 1) AS pendientes
FROM prestamos p"""


def _con_folios(filas) -> list[dict]:
    prestamos = []
    for fila in filas:
        prestamo = con_calculos(fila)
        prestamo["folios_bienes"] = [folio(int(x)) for x in (fila["bienes"] or "").split(",") if x]
        prestamos.append(prestamo)
    return prestamos


@bp.route("/")
@permiso_requerido("prestamos.ver")
def lista():
    filtros, where, parametros, orden = filtros_de_lista(request.args)
    db = get_db()
    total = db.execute(f"SELECT COUNT(*) FROM prestamos p {where}", parametros).fetchone()[0]
    pagina, paginas, desplazamiento = paginar(total, request.args.get("pagina", 1, type=entero), POR_PAGINA)
    filas = db.execute(f"{_SQL_LISTA} {where} ORDER BY {orden} LIMIT ? OFFSET ?",
                       [*parametros, POR_PAGINA, desplazamiento]).fetchall()
    return render_template(
        "prestamos/lista.html", prestamos=_con_folios(filas), filtros=filtros, total=total,
        pagina=pagina, paginas=paginas, FILTROS_ESTADO=FILTROS_ESTADO,
    )


@bp.route("/exportar/<formato>")
@permiso_requerido("prestamos.ver")
def exportar(formato: str):
    """La lista con los mismos filtros, en Excel o PDF (fase 5)."""
    from . import exportar as exp  # import aquí: el módulo de exportación solo se carga al usarlo

    filtros, where, parametros, orden = filtros_de_lista(request.args)
    prestamos = _con_folios(get_db().execute(f"{_SQL_LISTA} {where} ORDER BY {orden}", parametros).fetchall())

    def estado(p):
        if p["vencido"]:
            return "Vencido"
        return "Vence hoy" if p["vence_hoy"] else ESTADOS_PRESTAMO[p["estado"]]

    columnas = [
        exp.Columna("Folio", lambda p: p["folio"], 12),
        exp.Columna("Solicitante", lambda p: p["solicitante"], 20),
        exp.Columna("Área / grupo", lambda p: p["area"], 14),
        exp.Columna("Teléfono", lambda p: p["contacto"], 12, pdf=False),
        exp.Columna("Equipos", lambda p: ", ".join(p["folios_bienes"]), 22),
        exp.Columna("Sin devolver", lambda p: p["pendientes"], 8, pdf=False),
        exp.Columna("Salida", lambda p: formato_fecha(p["fecha_salida"]), 13),
        exp.Columna("Debe regresar", lambda p: formato_fecha(p["fecha_compromiso"]), 13),
        exp.Columna("Estado", estado, 10),
        exp.Columna("Cierre", lambda p: formato_fecha(p["fecha_cierre"]), 13, pdf=False),
        exp.Columna("Motivo", lambda p: p["motivo"], 24, pdf=False),
        exp.Columna("Observaciones", lambda p: p["observaciones"], 24, pdf=False),
    ]
    detalle = FILTROS_ESTADO[filtros["estado"]] + (f" · Búsqueda: «{filtros['q']}»" if filtros["q"] else "")
    return exp.respuesta(formato, "prestamos", "Préstamos de equipo", columnas, prestamos, detalle=detalle)


@bp.route("/nuevo", methods=["GET", "POST"])
@permiso_requerido("prestamos.gestionar")
def nuevo():
    datos = {"solicitante": "", "area": "", "contacto": "", "motivo": "", "observaciones": "",
             "fecha_compromiso": compromiso_sugerido()}
    equipos_texto: list[str] = []
    preseleccion = request.args.get("bien", type=entero)
    if request.method == "GET" and preseleccion:
        fila = get_db().execute("SELECT * FROM bienes WHERE id = ?", (preseleccion,)).fetchone()
        if fila:
            equipos_texto = [f"{folio(fila['id'])} · {fila['marca'] or ''} {fila['modelo'] or ''}".strip()]

    if request.method == "POST":
        datos = {campo: (request.form.get(campo) or "").strip() for campo in datos}
        equipos_texto = [t.strip() for t in request.form.getlist("bien") if t.strip()]
        errores = []
        if not datos["solicitante"]:
            errores.append("Escribe quién se lleva el equipo.")
        compromiso = leer_fecha_hora(datos["fecha_compromiso"])
        momento = ahora()
        if compromiso is None:
            errores.append("Indica cuándo debe regresar el equipo.")
        elif compromiso <= momento:
            errores.append("La fecha de devolución debe ser posterior a este momento.")
        if not equipos_texto:
            errores.append("Agrega al menos un equipo.")
        if len(equipos_texto) > MAX_EQUIPOS:
            errores.append(f"Un préstamo puede llevar hasta {MAX_EQUIPOS} equipos.")
        bienes = []
        db = get_db()
        for texto in equipos_texto[:MAX_EQUIPOS]:
            bien_id = id_desde_folio(texto.split("·")[0])
            bien = db.execute("SELECT * FROM bienes WHERE id = ?", (bien_id,)).fetchone() if bien_id else None
            if bien is None:
                errores.append(f"«{texto}» no es un equipo del inventario. Elígelo de la lista (por ejemplo EQ-00031).")
            elif bien["id"] in [b["id"] for b in bienes]:
                errores.append(f"{folio(bien['id'])} está repetido.")
            elif bien["estado"] in ESTADOS_NO_PRESTABLES:
                errores.append(f"{folio(bien['id'])} no se puede prestar: está «{bien['estado'].replace('_', ' ')}».")
            elif prestamo_pendiente_de_bien(bien["id"]):
                otro = prestamo_pendiente_de_bien(bien["id"])
                errores.append(f"{folio(bien['id'])} ya está prestado ({otro['folio']}, {otro['solicitante']}).")
            else:
                bienes.append(bien)
        if errores:
            for error in errores:
                flash(error, "danger")
        else:
            anio = date.today().year
            cursor = db.execute(
                """INSERT INTO prestamos (anio, numero, solicitante, area, contacto, motivo, fecha_salida,
                                          fecha_compromiso, observaciones, entregado_por_id, creado_en, actualizado_en)
                   SELECT ?, COALESCE(MAX(numero), 0) + 1, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                   FROM prestamos WHERE anio = ?""",
                (anio, datos["solicitante"], texto_o_nulo(datos["area"]), texto_o_nulo(datos["contacto"]),
                 texto_o_nulo(datos["motivo"]), momento, compromiso, texto_o_nulo(datos["observaciones"]),
                 g.usuario["id"], momento, momento, anio),
            )
            prestamo_id = cursor.lastrowid
            for bien in bienes:
                db.execute("INSERT INTO prestamo_bienes (prestamo_id, bien_id) VALUES (?, ?)", (prestamo_id, bien["id"]))
            prestamo = obtener_prestamo(prestamo_id)
            registrar("prestamo.crear", "prestamos", prestamo_id, {
                "folio": prestamo["folio"], "solicitante": datos["solicitante"],
                "equipos": ", ".join(folio(b["id"]) for b in bienes), "fecha_compromiso": compromiso,
            })
            db.commit()
            con_falla = [folio(b["id"]) for b in bienes if b["estado"] == "con_falla"]
            flash(f"Préstamo {prestamo['folio']} registrado. Imprime el vale para que lo firme quien se lleva el equipo.",
                  "success")
            if con_falla:
                flash(f"Aviso: {', '.join(con_falla)} tiene una falla reportada. Anótalo en el vale.", "warning")
            return redirect(url_for("prestamos.detalle", prestamo_id=prestamo_id))

    return render_template(
        "prestamos/nuevo.html", datos=datos, equipos_texto=equipos_texto or [""],
        bienes=opciones_prestables(), solicitantes=solicitantes_anteriores(), MAX_EQUIPOS=MAX_EQUIPOS,
    )


@bp.route("/<int:prestamo_id>")
@permiso_requerido("prestamos.ver")
def detalle(prestamo_id: int):
    prestamo = obtener_prestamo(prestamo_id)
    return render_template(
        "prestamos/detalle.html", prestamo=prestamo, equipos=equipos_del_prestamo(prestamo_id),
        CONDICIONES_DEVOLUCION=CONDICIONES_DEVOLUCION,
        fecha_compromiso_campo=prestamo["fecha_compromiso"][:16].replace(" ", "T"),
    )


@bp.route("/<int:prestamo_id>/vale")
@permiso_requerido("prestamos.ver")
def vale(prestamo_id: int):
    """Vale imprimible para que lo firmen quien entrega y quien se lleva el equipo."""
    prestamo = obtener_prestamo(prestamo_id)
    return render_template("prestamos/vale.html", prestamo=prestamo, equipos=equipos_del_prestamo(prestamo_id))


@bp.route("/<int:prestamo_id>/devolver", methods=["POST"])
@permiso_requerido("prestamos.gestionar")
def devolver(prestamo_id: int):
    prestamo = obtener_prestamo(prestamo_id)
    volver = redirect(url_for("prestamos.detalle", prestamo_id=prestamo_id))
    if prestamo["estado"] != "activo":
        flash("Este préstamo ya está cerrado.", "warning")
        return volver
    pendientes = {fila["id"]: fila for fila in equipos_del_prestamo(prestamo_id) if fila["pendiente"]}
    elegidos = [int(x) for x in request.form.getlist("equipo") if x.isdigit() and int(x) in pendientes]
    if not elegidos:
        flash("Marca los equipos que se están devolviendo.", "danger")
        return volver
    errores = []
    for item_id in elegidos:
        condicion = request.form.get(f"condicion_{item_id}", "")
        observacion = texto_o_nulo(request.form.get(f"observaciones_{item_id}"))
        if condicion not in CONDICIONES_DEVOLUCION:
            errores.append(f"Indica cómo regresó {folio(pendientes[item_id]['bien_id'])}.")
        elif condicion != "bien" and not observacion:
            errores.append(f"Describe qué tiene {folio(pendientes[item_id]['bien_id'])}.")
    if errores:
        for error in errores:
            flash(error, "danger")
        return volver

    from .fallas import crear_falla  # import aquí para evitar import circular (fallas → inventario)

    db = get_db()
    momento = ahora()
    devueltos, fallas_creadas = [], []
    for item_id in elegidos:
        item = pendientes[item_id]
        condicion = request.form[f"condicion_{item_id}"]
        observacion = texto_o_nulo(request.form.get(f"observaciones_{item_id}"))
        falla_id = None
        if condicion == "con_falla":
            bien = db.execute("SELECT * FROM bienes WHERE id = ?", (item["bien_id"],)).fetchone()
            falla = crear_falla(
                bien, reportado_por=g.usuario["nombre"], tipo="otro",
                descripcion=f"Regresó con falla del préstamo {prestamo['folio']} ({prestamo['solicitante']}): {observacion}",
                prioridad="media", estado_equipo="con_falla", grupo=prestamo["area"],
            )
            falla_id = falla["id"]
            fallas_creadas.append(falla["folio"])
        db.execute(
            """UPDATE prestamo_bienes SET pendiente = 0, fecha_devolucion = ?, condicion_devolucion = ?,
                      observaciones_devolucion = ?, recibido_por_id = ?, falla_id = ?
               WHERE id = ?""",
            (momento, condicion, observacion, g.usuario["id"], falla_id, item_id),
        )
        devueltos.append(f"{folio(item['bien_id'])}: {CONDICIONES_DEVOLUCION[condicion]}")
    cerrado = _cerrar_si_ya_no_hay_pendientes(prestamo_id)
    if not cerrado:
        db.execute("UPDATE prestamos SET actualizado_en = ? WHERE id = ?", (momento, prestamo_id))
    registrar("prestamo.devolver", "prestamos", prestamo_id, {
        "folio": prestamo["folio"], "devueltos": "; ".join(devueltos),
        **({"fallas": ", ".join(fallas_creadas)} if fallas_creadas else {}),
        **({"estado": ["activo", "devuelto"]} if cerrado else {}),
    })
    db.commit()
    mensaje = "Devolución registrada." + (" El préstamo quedó cerrado." if cerrado else " Aún hay equipos sin devolver.")
    if fallas_creadas:
        mensaje += f" Se reportó la falla {', '.join(fallas_creadas)}."
    flash(mensaje, "success")
    return volver


@bp.route("/<int:prestamo_id>/prorroga", methods=["POST"])
@permiso_requerido("prestamos.gestionar")
def prorroga(prestamo_id: int):
    """Cambia la fecha comprometida de devolución (con motivo)."""
    prestamo = obtener_prestamo(prestamo_id)
    volver = redirect(url_for("prestamos.detalle", prestamo_id=prestamo_id))
    nueva = leer_fecha_hora(request.form.get("fecha_compromiso"))
    motivo = texto_o_nulo(request.form.get("motivo"))
    if prestamo["estado"] != "activo":
        flash("Este préstamo ya está cerrado.", "warning")
    elif nueva is None or nueva <= ahora():
        flash("La nueva fecha de devolución debe ser posterior a este momento.", "danger")
    elif not motivo:
        flash("Escribe el motivo del cambio de fecha.", "danger")
    elif nueva == prestamo["fecha_compromiso"]:
        flash("La fecha es la misma.", "info")
    else:
        db = get_db()
        db.execute("UPDATE prestamos SET fecha_compromiso = ?, actualizado_en = ? WHERE id = ?",
                   (nueva, ahora(), prestamo_id))
        cambios = diferencias({"fecha_compromiso": prestamo["fecha_compromiso"]}, {"fecha_compromiso": nueva})
        registrar("prestamo.prorroga", "prestamos", prestamo_id, {**cambios, "motivo": motivo})
        db.commit()
        flash("Fecha de devolución actualizada.", "success")
    return volver


@bp.route("/<int:prestamo_id>/cancelar", methods=["POST"])
@permiso_requerido("prestamos.gestionar")
def cancelar(prestamo_id: int):
    """Cancela un préstamo capturado por error. Solo si no se ha devuelto ningún equipo."""
    prestamo = obtener_prestamo(prestamo_id)
    volver = redirect(url_for("prestamos.detalle", prestamo_id=prestamo_id))
    motivo = texto_o_nulo(request.form.get("motivo"))
    devueltos = sum(1 for e in equipos_del_prestamo(prestamo_id) if e["fecha_devolucion"])
    if prestamo["estado"] != "activo":
        flash("Este préstamo ya está cerrado.", "warning")
    elif devueltos:
        flash("Ya se devolvió algún equipo de este préstamo: registra la devolución de los demás en lugar de cancelarlo.",
              "danger")
    elif not motivo:
        flash("Escribe el motivo de la cancelación.", "danger")
    else:
        db = get_db()
        momento = ahora()
        db.execute("UPDATE prestamo_bienes SET pendiente = 0 WHERE prestamo_id = ?", (prestamo_id,))
        db.execute(
            """UPDATE prestamos SET estado = 'cancelado', motivo_cancelacion = ?, fecha_cierre = ?, actualizado_en = ?
               WHERE id = ?""",
            (motivo, momento, momento, prestamo_id),
        )
        registrar("prestamo.cancelar", "prestamos", prestamo_id,
                  {"folio": prestamo["folio"], "estado": ["activo", "cancelado"], "motivo": motivo})
        db.commit()
        flash(f"Préstamo {prestamo['folio']} cancelado.", "success")
    return volver
