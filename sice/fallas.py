"""Reportes de falla: reportar, dar seguimiento, atender, resolver, cancelar y reabrir.

Ciclo de vida (docs/modulos/fallas.md):

    abierta ──► en_proceso ──► resuelta
       │             │
       └─────────────┴──────► cancelada        resuelta / cancelada ──► abierta (reabrir)

Reglas:
* El folio es anual: F-2027-0001. Se calcula en el mismo INSERT (atómico).
* Reportar una falla empeora el estado del bien si hace falta (nunca lo mejora).
* Al resolver se pide la causa, la solución y cómo quedó el equipo; opcionalmente
  se registra el servicio como mantenimiento ligado a la falla.
* Cada paso queda en fallas_seguimiento (no se modifica ni se borra) y en la auditoría.
"""

from __future__ import annotations

from datetime import date, datetime

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from .acceso import permiso_requerido
from .auditoria import registrar
from .catalogos import (
    CAUSAS_FALLA,
    DIAS_ATRASO,
    ESTADOS,
    ESTADOS_FALLA,
    ESTADOS_OPERATIVOS,
    ESTADOS_PENDIENTES,
    GRAVEDAD_ESTADO,
    PRIORIDADES,
    TIPOS_BIEN,
    TIPOS_FALLA,
    TIPOS_MANTENIMIENTO,
    folio,
    folio_falla,
    id_desde_folio,
    partes_folio_falla,
)
from .db import get_db
from .inventario import cambiar_estado_bien, obtener_bien
from .mantenimiento import insertar_mantenimiento, validar_fecha_servicio
from .permisos import tiene_permiso
from .utiles import ahora, entero, formato_fecha, paginar, texto_o_nulo

bp = Blueprint("fallas", __name__, url_prefix="/fallas")

POR_PAGINA = 50

_SQL_FALLA = """
    SELECT f.*, b.tipo AS bien_tipo, b.marca, b.modelo, b.descripcion AS bien_descripcion,
           b.estado AS bien_estado, b.ubicacion_id, u.nombre AS ubicacion_nombre,
           ua.nombre AS atendida_por_nombre, uc.nombre AS cerrada_por_nombre
    FROM fallas f
    JOIN bienes b ON b.id = f.bien_id
    JOIN ubicaciones u ON u.id = b.ubicacion_id
    LEFT JOIN usuarios ua ON ua.id = f.atendida_por_id
    LEFT JOIN usuarios uc ON uc.id = f.cerrada_por_id
"""


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------

def dias_abierta(falla) -> int:
    """Días desde el reporte hasta el cierre (o hasta hoy si sigue pendiente)."""
    inicio = datetime.strptime(falla["fecha_reporte"][:10], "%Y-%m-%d").date()
    fin = datetime.strptime(falla["fecha_cierre"][:10], "%Y-%m-%d").date() if falla["fecha_cierre"] else date.today()
    return (fin - inicio).days


def esta_atrasada(falla) -> bool:
    return falla["estado"] in ESTADOS_PENDIENTES and dias_abierta(falla) >= DIAS_ATRASO[falla["prioridad"]]


def con_calculos(filas) -> list[dict]:
    """Agrega folio, días y si está atrasada a cada falla (para las plantillas)."""
    resultado = []
    for fila in filas:
        falla = dict(fila)
        falla["folio"] = folio_falla(falla["anio"], falla["numero"])
        falla["dias"] = dias_abierta(falla)
        falla["atrasada"] = esta_atrasada(falla)
        resultado.append(falla)
    return resultado


def obtener_falla(falla_id: int) -> dict:
    fila = get_db().execute(_SQL_FALLA + " WHERE f.id = ?", (falla_id,)).fetchone()
    if fila is None:
        abort(404)
    return con_calculos([fila])[0]


def opciones_bienes():
    """Bienes vigentes para el campo «Equipo» (lista con búsqueda del navegador, sin JS externo)."""
    return get_db().execute(
        """SELECT b.id, b.tipo, b.marca, b.modelo, b.descripcion, b.numero_inventario_oficial, u.nombre AS ubicacion
           FROM bienes b JOIN ubicaciones u ON u.id = b.ubicacion_id
           WHERE b.estado != 'dado_de_baja'
           ORDER BY u.nombre COLLATE NOCASE, b.id"""
    ).fetchall()


def bien_desde_texto(texto: str | None):
    """«EQ-00012 · Computadora…» -> fila del bien vigente, o None."""
    bien_id = id_desde_folio((texto or "").split("·")[0])
    if bien_id is None:
        return None
    return get_db().execute(
        "SELECT * FROM bienes WHERE id = ? AND estado != 'dado_de_baja'", (bien_id,)
    ).fetchone()


def _seguimiento(falla_id: int, tipo: str, nota: str | None = None,
                 anterior: str | None = None, nuevo: str | None = None) -> None:
    get_db().execute(
        """INSERT INTO fallas_seguimiento (falla_id, fecha, usuario_id, tipo, estado_anterior, estado_nuevo, nota)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (falla_id, ahora(), g.usuario["id"] if g.get("usuario") else None, tipo, anterior, nuevo, nota),
    )


def _otras_pendientes(falla) -> int:
    return get_db().execute(
        f"SELECT COUNT(*) FROM fallas WHERE bien_id = ? AND id != ? AND estado IN {ESTADOS_PENDIENTES}",
        (falla["bien_id"], falla["id"]),
    ).fetchone()[0]


def _ajustar_estado_bien(bien_id: int, estado: str, nota: str, solo_empeorar: bool) -> None:
    """Cambia el estado del bien por una falla. Con solo_empeorar, nunca lo mejora."""
    if estado not in ESTADOS_OPERATIVOS:
        return
    bien = obtener_bien(bien_id)
    if bien["estado"] == "dado_de_baja":
        return
    if solo_empeorar and GRAVEDAD_ESTADO[estado] <= GRAVEDAD_ESTADO[bien["estado"]]:
        return
    cambiar_estado_bien(bien, estado, nota)


def _cerrar(falla: dict, estado: str, tipo_seguimiento: str, nota: str, **campos) -> None:
    """Pasa una falla a resuelta o cancelada. No hace commit."""
    momento = ahora()
    asignaciones = {"estado": estado, "fecha_cierre": momento, "cerrada_por_id": g.usuario["id"],
                    "actualizado_en": momento, **campos}
    get_db().execute(
        f"UPDATE fallas SET {', '.join(f'{c} = ?' for c in asignaciones)} WHERE id = ?",
        [*asignaciones.values(), falla["id"]],
    )
    _seguimiento(falla["id"], tipo_seguimiento, nota, falla["estado"], estado)


def cancelar_pendientes_por_baja(bien_id: int) -> int:
    """Cancela las fallas pendientes de un bien que se da de baja. No hace commit."""
    pendientes = get_db().execute(
        f"SELECT * FROM fallas WHERE bien_id = ? AND estado IN {ESTADOS_PENDIENTES}", (bien_id,)
    ).fetchall()
    for falla in pendientes:
        _cerrar(dict(falla), "cancelada", "cancelacion", "El equipo se dio de baja.")
        registrar("falla.cancelar", "fallas", falla["id"],
                  {"estado": [falla["estado"], "cancelada"], "motivo": "El equipo se dio de baja"})
    return len(pendientes)


def crear_falla(bien, reportado_por: str, tipo: str, descripcion: str, prioridad: str,
                estado_equipo: str, grupo: str | None = None, causa: str | None = None) -> dict:
    """Registra una falla (sin commit): folio, seguimiento, estado del bien y auditoría.

    La usan el formulario de reporte y la devolución de un préstamo con falla.
    """
    db = get_db()
    momento = ahora()
    anio = date.today().year
    # El consecutivo se calcula dentro del mismo INSERT: dos reportes simultáneos no se repiten.
    cursor = db.execute(
        """INSERT INTO fallas (anio, numero, bien_id, fecha_reporte, reportado_por, grupo, descripcion,
                               tipo, prioridad, causa, capturada_por_id, creado_en, actualizado_en)
           SELECT ?, COALESCE(MAX(numero), 0) + 1, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
           FROM fallas WHERE anio = ?""",
        (anio, bien["id"], momento, reportado_por, grupo, descripcion, tipo, prioridad, causa,
         g.usuario["id"], momento, momento, anio),
    )
    falla = obtener_falla(cursor.lastrowid)
    _seguimiento(falla["id"], "reporte", descripcion, None, "abierta")
    _ajustar_estado_bien(bien["id"], estado_equipo, f"Falla {falla['folio']}", solo_empeorar=True)
    registrar("falla.reportar", "fallas", falla["id"], {
        "folio": falla["folio"], "equipo": folio(bien["id"]), "tipo": tipo, "prioridad": prioridad,
    })
    return falla


# ---------------------------------------------------------------------------
# Vistas
# ---------------------------------------------------------------------------

def filtros_de_lista(args) -> tuple[dict, str, list, str]:
    """Filtros de la lista -> (filtros, WHERE, parámetros, ORDER BY). Los usa también la exportación."""
    filtros = {
        "estado": args.get("estado", "pendientes"),
        "prioridad": args.get("prioridad", ""),
        "tipo": args.get("tipo", ""),
        "ubicacion": args.get("ubicacion", type=entero),
        "q": args.get("q", "").strip(),
    }
    condiciones, parametros = [], []
    if filtros["estado"] == "pendientes":
        condiciones.append(f"f.estado IN {ESTADOS_PENDIENTES}")
    elif filtros["estado"] in ESTADOS_FALLA:
        condiciones.append("f.estado = ?")
        parametros.append(filtros["estado"])
    if filtros["prioridad"] in PRIORIDADES:
        condiciones.append("f.prioridad = ?")
        parametros.append(filtros["prioridad"])
    if filtros["tipo"] in TIPOS_FALLA:
        condiciones.append("f.tipo = ?")
        parametros.append(filtros["tipo"])
    if filtros["ubicacion"]:
        condiciones.append("b.ubicacion_id = ?")
        parametros.append(filtros["ubicacion"])
    if filtros["q"]:
        texto = "f.descripcion LIKE ? OR f.reportado_por LIKE ? OR f.grupo LIKE ? OR f.solucion LIKE ?"
        parametros += [f"%{filtros['q']}%"] * 4
        partes = partes_folio_falla(filtros["q"])
        if partes:
            texto += " OR (f.anio = ? AND f.numero = ?)"
            parametros += list(partes)
        bien_id = id_desde_folio(filtros["q"])
        if bien_id:
            texto += " OR f.bien_id = ?"
            parametros.append(bien_id)
        condiciones.append(f"({texto})")
    where = ("WHERE " + " AND ".join(condiciones)) if condiciones else ""
    # Pendientes: primero la prioridad más alta y, dentro de ella, la más antigua.
    orden = ("CASE f.prioridad WHEN 'alta' THEN 0 WHEN 'media' THEN 1 ELSE 2 END, f.fecha_reporte"
             if filtros["estado"] == "pendientes" else "f.id DESC")
    return filtros, where, parametros, orden


@bp.route("/")
@permiso_requerido("fallas.ver")
def lista():
    filtros, where, parametros, orden = filtros_de_lista(request.args)
    db = get_db()
    total = db.execute(
        f"SELECT COUNT(*) FROM fallas f JOIN bienes b ON b.id = f.bien_id {where}", parametros
    ).fetchone()[0]
    pagina, paginas, desplazamiento = paginar(total, request.args.get("pagina", 1, type=entero), POR_PAGINA)
    filas = db.execute(f"{_SQL_FALLA} {where} ORDER BY {orden} LIMIT ? OFFSET ?",
                       [*parametros, POR_PAGINA, desplazamiento]).fetchall()
    ubicaciones = db.execute("SELECT id, nombre FROM ubicaciones ORDER BY activo DESC, nombre COLLATE NOCASE").fetchall()
    return render_template("fallas/lista.html", fallas=con_calculos(filas), filtros=filtros,
                           ubicaciones=ubicaciones, pagina=pagina, paginas=paginas, total=total,
                           sin_reporte=equipos_con_falla_sin_reporte() if filtros["estado"] == "pendientes" else [])


def equipos_con_falla_sin_reporte():
    """Equipos marcados «con falla» o «fuera de servicio» que no tienen una falla pendiente.

    Pasa si se importaron así desde Excel (antes de la versión 0.6.0) o si alguien cambió el
    estado a mano. Se muestran en la lista de fallas para que no se pierdan.
    """
    return get_db().execute(
        f"""SELECT b.id, b.tipo, b.marca, b.modelo, b.estado, b.observaciones, u.nombre AS ubicacion_nombre
            FROM bienes b JOIN ubicaciones u ON u.id = b.ubicacion_id
            WHERE b.estado IN ('con_falla', 'fuera_de_servicio')
              AND NOT EXISTS (SELECT 1 FROM fallas f WHERE f.bien_id = b.id AND f.estado IN {ESTADOS_PENDIENTES})
            ORDER BY b.estado = 'con_falla', u.nombre COLLATE NOCASE, b.id"""
    ).fetchall()


@bp.route("/exportar/<formato>")
@permiso_requerido("fallas.ver")
def exportar(formato: str):
    """La lista con los mismos filtros, en Excel o PDF (fase 5)."""
    from . import exportar as exp  # import aquí: el módulo de exportación solo se carga al usarlo

    filtros, where, parametros, orden = filtros_de_lista(request.args)
    filas = con_calculos(get_db().execute(f"{_SQL_FALLA} {where} ORDER BY {orden}", parametros).fetchall())
    columnas = [
        exp.Columna("Folio", lambda f: f["folio"], 12),
        exp.Columna("Reporte", lambda f: formato_fecha(f["fecha_reporte"]), 13),
        exp.Columna("Equipo", lambda f: folio(f["bien_id"]), 10),
        exp.Columna("Descripción del equipo", lambda f: " ".join(
            x for x in (TIPOS_BIEN.get(f["bien_tipo"], f["bien_tipo"]), f["marca"], f["modelo"]) if x), 22, pdf=False),
        exp.Columna("Ubicación", lambda f: f["ubicacion_nombre"], 16),
        exp.Columna("Tipo de falla", lambda f: TIPOS_FALLA.get(f["tipo"], f["tipo"]), 18),
        exp.Columna("Prioridad", lambda f: PRIORIDADES[f["prioridad"]], 9),
        exp.Columna("Estado", lambda f: ESTADOS_FALLA[f["estado"]] + (" (atrasada)" if f["atrasada"] else ""), 13),
        exp.Columna("Días", lambda f: f["dias"], 6),
        exp.Columna("Reportó", lambda f: f["reportado_por"], 16),
        exp.Columna("Grupo", lambda f: f["grupo"], 8, pdf=False),
        exp.Columna("Descripción", lambda f: f["descripcion"], 34),
        exp.Columna("Causa", lambda f: CAUSAS_FALLA.get(f["causa"], f["causa"]), 16, pdf=False),
        exp.Columna("Solución", lambda f: f["solucion"], 30, pdf=False),
        exp.Columna("Atendió", lambda f: f["atendida_por_nombre"], 16, pdf=False),
        exp.Columna("Cierre", lambda f: formato_fecha(f["fecha_cierre"]), 13, pdf=False),
    ]
    partes = [{"pendientes": "Pendientes", "todas": "Todas"}.get(filtros["estado"])
              or ESTADOS_FALLA.get(filtros["estado"], "Todas")]
    if filtros["prioridad"] in PRIORIDADES:
        partes.append(f"Prioridad {PRIORIDADES[filtros['prioridad']].lower()}")
    if filtros["tipo"] in TIPOS_FALLA:
        partes.append(TIPOS_FALLA[filtros["tipo"]])
    if filtros["ubicacion"]:
        fila = get_db().execute("SELECT nombre FROM ubicaciones WHERE id = ?", (filtros["ubicacion"],)).fetchone()
        partes.append(fila["nombre"] if fila else "")
    if filtros["q"]:
        partes.append(f"Búsqueda: «{filtros['q']}»")
    return exp.respuesta(formato, "fallas", "Reportes de falla", columnas, filas,
                         detalle=" · ".join(p for p in partes if p))


@bp.route("/nueva", methods=["GET", "POST"])
@permiso_requerido("fallas.reportar")
def nueva():
    datos = {"bien": "", "reportado_por": g.usuario["nombre"], "grupo": "", "tipo": "", "descripcion": "",
             "prioridad": "media", "causa": "", "estado_equipo": "con_falla"}
    preseleccion = request.args.get("bien", type=entero)
    if request.method == "GET" and preseleccion:
        bien = obtener_bien(preseleccion)
        datos["bien"] = f"{folio(bien['id'])} · {bien['marca'] or ''} {bien['modelo'] or ''}".strip()
        if bien["estado"] in ("con_falla", "fuera_de_servicio"):
            # Ya estaba marcado con falla (p. ej. importado así): se aprovecha lo que se sabe.
            datos["estado_equipo"] = bien["estado"]
            datos["descripcion"] = bien["observaciones"] or ""

    if request.method == "POST":
        datos = {campo: (request.form.get(campo) or "").strip() for campo in datos}
        bien = bien_desde_texto(datos["bien"])
        errores = []
        if bien is None:
            errores.append("Elige el equipo de la lista (escribe su folio, por ejemplo EQ-00012).")
        if not datos["reportado_por"]:
            errores.append("Escribe quién vio la falla.")
        if datos["tipo"] not in TIPOS_FALLA:
            errores.append("Elige el tipo de falla.")
        if not datos["descripcion"]:
            errores.append("Describe la falla.")
        if datos["prioridad"] not in PRIORIDADES:
            errores.append("Elige la prioridad.")
        if datos["causa"] and datos["causa"] not in CAUSAS_FALLA:
            errores.append("Elige una causa válida.")
        if datos["estado_equipo"] not in ("con_falla", "fuera_de_servicio"):
            errores.append("Indica si el equipo se puede usar.")
        if errores:
            for error in errores:
                flash(error, "danger")
        else:
            falla = crear_falla(bien, datos["reportado_por"], datos["tipo"], datos["descripcion"],
                                datos["prioridad"], datos["estado_equipo"], texto_o_nulo(datos["grupo"]),
                                texto_o_nulo(datos["causa"]))
            get_db().commit()
            otras = _otras_pendientes(falla)
            flash(f"Falla {falla['folio']} reportada."
                  + (f" Este equipo ya tenía {otras} falla(s) pendiente(s)." if otras else ""), "success")
            return redirect(url_for("fallas.detalle", falla_id=falla["id"]))

    return render_template("fallas/nueva.html", datos=datos, bienes=opciones_bienes())


@bp.route("/<int:falla_id>")
@permiso_requerido("fallas.ver")
def detalle(falla_id: int):
    falla = obtener_falla(falla_id)
    db = get_db()
    seguimiento = db.execute(
        """SELECT s.*, u.nombre AS usuario_nombre FROM fallas_seguimiento s
           LEFT JOIN usuarios u ON u.id = s.usuario_id
           WHERE s.falla_id = ? ORDER BY s.id""",
        (falla_id,),
    ).fetchall()
    mantenimientos = db.execute(
        "SELECT * FROM mantenimientos WHERE falla_id = ? ORDER BY fecha, id", (falla_id,)
    ).fetchall()
    otras = _otras_pendientes(falla)
    # Quién usaba el laboratorio cuando se reportó (bitácora de uso, problema 13).
    from .laboratorio import uso_a_la_hora  # import aquí para evitar import circular
    ubicacion_id = db.execute("SELECT ubicacion_id FROM bienes WHERE id = ?", (falla["bien_id"],)).fetchone()[0]
    return render_template("fallas/detalle.html", falla=falla, seguimiento=seguimiento,
                           mantenimientos=mantenimientos, otras_pendientes=otras,
                           uso_laboratorio=uso_a_la_hora(ubicacion_id, falla["fecha_reporte"]),
                           hoy=date.today().isoformat())


@bp.route("/<int:falla_id>/hoja")
@permiso_requerido("fallas.ver")
def hoja(falla_id: int):
    """Hoja para imprimir (o guardar como PDF) con el reporte, la atención y renglones para firmar."""
    from .inventario import obtener_bien  # import aquí para evitar import circular
    from .laboratorio import uso_a_la_hora
    falla = obtener_falla(falla_id)
    db = get_db()
    seguimiento = db.execute(
        """SELECT s.*, u.nombre AS usuario_nombre FROM fallas_seguimiento s
           LEFT JOIN usuarios u ON u.id = s.usuario_id WHERE s.falla_id = ? ORDER BY s.id""",
        (falla_id,),
    ).fetchall()
    mantenimientos = db.execute("SELECT * FROM mantenimientos WHERE falla_id = ? ORDER BY fecha, id", (falla_id,)).fetchall()
    bien = obtener_bien(falla["bien_id"])
    return render_template("fallas/hoja.html", falla=falla, bien=bien, seguimiento=seguimiento,
                           mantenimientos=mantenimientos, uso_laboratorio=uso_a_la_hora(bien["ubicacion_id"], falla["fecha_reporte"]),
                           impreso=ahora())


def _accion(falla_id: int, estados_validos: tuple[str, ...], mensaje: str):
    """Obtiene la falla y comprueba que la acción se pueda hacer en su estado actual."""
    falla = obtener_falla(falla_id)
    if falla["estado"] not in estados_validos:
        flash(mensaje, "warning")
        return falla, False
    return falla, True


def _volver(falla_id: int):
    return redirect(url_for("fallas.detalle", falla_id=falla_id))


@bp.route("/<int:falla_id>/atender", methods=["POST"])
@permiso_requerido("fallas.atender")
def atender(falla_id: int):
    falla, valida = _accion(falla_id, ("abierta",), "Solo se puede atender una falla abierta.")
    if valida:
        momento = ahora()
        db = get_db()
        db.execute(
            """UPDATE fallas SET estado = 'en_proceso', atendida_por_id = ?, fecha_atencion = ?, actualizado_en = ?
               WHERE id = ?""",
            (g.usuario["id"], momento, momento, falla_id),
        )
        _seguimiento(falla_id, "atencion", texto_o_nulo(request.form.get("nota")), "abierta", "en_proceso")
        registrar("falla.atender", "fallas", falla_id, {"estado": ["abierta", "en_proceso"]})
        db.commit()
        flash(f"{falla['folio']} quedó en proceso, a tu cargo.", "success")
    return _volver(falla_id)


@bp.route("/<int:falla_id>/nota", methods=["POST"])
@permiso_requerido("fallas.reportar")
def nota(falla_id: int):
    falla = obtener_falla(falla_id)
    texto = texto_o_nulo(request.form.get("nota"))
    if not texto:
        flash("Escribe la nota.", "danger")
    else:
        db = get_db()
        _seguimiento(falla_id, "nota", texto)
        db.execute("UPDATE fallas SET actualizado_en = ? WHERE id = ?", (ahora(), falla_id))
        registrar("falla.nota", "fallas", falla_id, {"nota": texto[:200]})
        db.commit()
        flash("Nota agregada.", "success")
    return _volver(falla["id"])


@bp.route("/<int:falla_id>/prioridad", methods=["POST"])
@permiso_requerido("fallas.atender")
def prioridad(falla_id: int):
    falla, valida = _accion(falla_id, ESTADOS_PENDIENTES, "Solo se cambia la prioridad de una falla pendiente.")
    nueva = request.form.get("prioridad", "")
    if valida and nueva in PRIORIDADES and nueva != falla["prioridad"]:
        db = get_db()
        db.execute("UPDATE fallas SET prioridad = ?, actualizado_en = ? WHERE id = ?", (nueva, ahora(), falla_id))
        _seguimiento(falla_id, "prioridad",
                     f"{PRIORIDADES[falla['prioridad']]} → {PRIORIDADES[nueva]}"
                     + (f". {request.form.get('nota').strip()}" if (request.form.get("nota") or "").strip() else ""))
        registrar("falla.prioridad", "fallas", falla_id, {"prioridad": [falla["prioridad"], nueva]})
        db.commit()
        flash("Prioridad actualizada.", "success")
    return _volver(falla_id)


@bp.route("/<int:falla_id>/resolver", methods=["POST"])
@permiso_requerido("fallas.atender")
def resolver(falla_id: int):
    falla, valida = _accion(falla_id, ESTADOS_PENDIENTES, "Esta falla ya está cerrada.")
    if not valida:
        return _volver(falla_id)
    solucion = texto_o_nulo(request.form.get("solucion"))
    causa = request.form.get("causa", "")
    estado_equipo = request.form.get("estado_equipo", "")
    con_mantenimiento = bool(request.form.get("registrar_mantenimiento"))
    tipo_mant = request.form.get("tipo_mantenimiento", "")
    fecha_mant = texto_o_nulo(request.form.get("fecha_mantenimiento")) or date.today().isoformat()
    realizado_por = texto_o_nulo(request.form.get("realizado_por")) or g.usuario["nombre"]

    errores = []
    if not solucion:
        errores.append("Describe qué se hizo para resolverla.")
    if causa not in CAUSAS_FALLA:
        errores.append("Elige la causa de la falla.")
    if estado_equipo not in ESTADOS_OPERATIVOS:
        errores.append("Indica cómo quedó el equipo.")
    if con_mantenimiento:
        if tipo_mant not in TIPOS_MANTENIMIENTO:
            errores.append("Elige el tipo de servicio realizado.")
        error_fecha = validar_fecha_servicio(fecha_mant)
        if error_fecha:
            errores.append(error_fecha)
    if errores:
        for error in errores:
            flash(error, "danger")
        return _volver(falla_id)

    db = get_db()
    _cerrar(falla, "resuelta", "resolucion", f"Causa: {CAUSAS_FALLA[causa]}. {solucion}",
            solucion=solucion, causa=causa)
    if con_mantenimiento:
        insertar_mantenimiento(falla["bien_id"], fecha_mant, tipo_mant, solucion, realizado_por, falla_id=falla_id)
    _ajustar_estado_bien(falla["bien_id"], estado_equipo, f"Falla {falla['folio']} resuelta", solo_empeorar=False)
    registrar("falla.resolver", "fallas", falla_id, {
        "estado": [falla["estado"], "resuelta"], "causa": [falla["causa"], causa], "equipo_quedo": estado_equipo,
    })
    db.commit()
    flash(f"{falla['folio']} resuelta. El equipo quedó «{ESTADOS[estado_equipo]}».", "success")
    return _volver(falla_id)


@bp.route("/<int:falla_id>/cancelar", methods=["POST"])
@permiso_requerido("fallas.atender")
def cancelar(falla_id: int):
    falla, valida = _accion(falla_id, ESTADOS_PENDIENTES, "Esta falla ya está cerrada.")
    if not valida:
        return _volver(falla_id)
    motivo = texto_o_nulo(request.form.get("motivo"))
    estado_equipo = request.form.get("estado_equipo", "")
    if not motivo:
        flash("Explica por qué se cancela (por ejemplo: «reporte duplicado de F-2027-0003», «no era falla»).", "danger")
        return _volver(falla_id)
    db = get_db()
    _cerrar(falla, "cancelada", "cancelacion", motivo)
    if estado_equipo:
        _ajustar_estado_bien(falla["bien_id"], estado_equipo, f"Falla {falla['folio']} cancelada", solo_empeorar=False)
    registrar("falla.cancelar", "fallas", falla_id, {"estado": [falla["estado"], "cancelada"], "motivo": motivo})
    db.commit()
    flash(f"{falla['folio']} cancelada.", "success")
    return _volver(falla_id)


@bp.route("/<int:falla_id>/reabrir", methods=["POST"])
@permiso_requerido("fallas.atender")
def reabrir(falla_id: int):
    falla, valida = _accion(falla_id, ("resuelta", "cancelada"), "Solo se reabre una falla cerrada.")
    if not valida:
        return _volver(falla_id)
    motivo = texto_o_nulo(request.form.get("motivo"))
    if not motivo:
        flash("Explica por qué se reabre (por ejemplo: «volvió a fallar»).", "danger")
        return _volver(falla_id)
    if falla["bien_estado"] == "dado_de_baja":
        flash("El equipo está dado de baja: reporta la falla en otro equipo si hace falta.", "warning")
        return _volver(falla_id)
    db = get_db()
    db.execute(
        """UPDATE fallas SET estado = 'abierta', fecha_cierre = NULL, cerrada_por_id = NULL, solucion = NULL,
                  atendida_por_id = NULL, fecha_atencion = NULL, actualizado_en = ?
           WHERE id = ?""",
        (ahora(), falla_id),
    )
    _seguimiento(falla_id, "reapertura", motivo, falla["estado"], "abierta")
    _ajustar_estado_bien(falla["bien_id"], "con_falla", f"Falla {falla['folio']} reabierta", solo_empeorar=True)
    registrar("falla.reabrir", "fallas", falla_id, {"estado": [falla["estado"], "abierta"], "motivo": motivo})
    db.commit()
    flash(f"{falla['folio']} reabierta.", "success")
    return _volver(falla_id)


def contar_atrasadas() -> int:
    """Fallas pendientes que ya pasaron su plazo (para el número rojo del menú)."""
    filas = get_db().execute(
        f"SELECT * FROM fallas WHERE estado IN {ESTADOS_PENDIENTES}"
    ).fetchall()
    return sum(1 for f in filas if esta_atrasada(f))


def resumen_pendientes() -> dict | None:
    """Datos para el tablero de inicio (None si el usuario no puede ver fallas)."""
    if not tiene_permiso(g.usuario["rol"], "fallas.ver"):
        return None
    filas = get_db().execute(
        _SQL_FALLA + f""" WHERE f.estado IN {ESTADOS_PENDIENTES}
        ORDER BY CASE f.prioridad WHEN 'alta' THEN 0 WHEN 'media' THEN 1 ELSE 2 END, f.fecha_reporte"""
    ).fetchall()
    pendientes = con_calculos(filas)
    return {
        "total": len(pendientes),
        "por_prioridad": {p: sum(1 for f in pendientes if f["prioridad"] == p) for p in PRIORIDADES},
        "atrasadas": sum(1 for f in pendientes if f["atrasada"]),
        "primeras": pendientes[:8],
    }
