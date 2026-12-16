"""Laboratorios: reservaciones y bitácora de uso (problemas 11, 13 y 20).

Reglas (docs/modulos/laboratorio.md):

* Reservar aparta un laboratorio (o cualquier ubicación) por fecha y horario,
  para un grupo y un docente responsable. Dos reservaciones activas del mismo
  lugar no pueden encimarse. Se puede repetir cada semana (horario del semestre).
* Las reservaciones no se borran: se cancelan con motivo. Cada quien cancela
  las suyas; con «laboratorio.administrar» se cancela cualquiera.
* La bitácora registra quién usó el laboratorio, con qué grupo, de qué hora a
  qué hora, qué hicieron y si hubo incidencias. Se puede llenar a partir de una
  reservación. Se corrige editando (queda en la auditoría), nunca se borra.
* Para saber qué grupo estaba cuando se descompuso un equipo (problema 13), la
  falla muestra la bitácora de ese lugar a esa hora, y el registro de la
  bitácora muestra las fallas reportadas ese día en ese lugar.
"""

from __future__ import annotations

import re
from datetime import date, datetime, timedelta

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from .acceso import permiso_requerido
from .auditoria import diferencias, registrar
from .catalogos import HORA_APERTURA, HORA_CIERRE
from .db import get_db
from .permisos import tiene_permiso
from .utiles import ahora, entero, fecha_valida, paginar, texto_o_nulo

bp = Blueprint("laboratorio", __name__, url_prefix="/laboratorio")

POR_PAGINA = 50
DIAS_SEMANA = ("Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado")
# Máximo de semanas al repetir una reservación (un semestre, con holgura).
MAX_SEMANAS = 26

_HORA = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


# ---------------------------------------------------------------------------
# Ayudas
# ---------------------------------------------------------------------------

def ubicaciones_reservables():
    """Laboratorios activos; si no hay ninguno registrado como laboratorio, todas las ubicaciones activas."""
    db = get_db()
    filas = db.execute(
        "SELECT * FROM ubicaciones WHERE activo = 1 AND tipo = 'laboratorio' ORDER BY nombre COLLATE NOCASE"
    ).fetchall()
    return filas or db.execute("SELECT * FROM ubicaciones WHERE activo = 1 ORDER BY nombre COLLATE NOCASE").fetchall()


def hora_valida(valor: str | None) -> bool:
    return bool(valor and _HORA.match(valor))


def puede_administrar() -> bool:
    return tiene_permiso(g.usuario["rol"], "laboratorio.administrar")


def es_propio(registro) -> bool:
    return registro["usuario_id"] == g.usuario["id"] or puede_administrar()


def lunes_de(dia: date) -> date:
    return dia - timedelta(days=dia.weekday())


def choques(ubicacion_id: int, fecha: str, inicio: str, fin: str, excluir: int | None = None) -> list:
    """Reservaciones activas que se enciman con el horario pedido."""
    return get_db().execute(
        """SELECT * FROM reservaciones WHERE ubicacion_id = ? AND fecha = ? AND estado = 'activa'
           AND hora_inicio < ? AND hora_fin > ? AND id != ? ORDER BY hora_inicio""",
        (ubicacion_id, fecha, fin, inicio, excluir or 0),
    ).fetchall()


def obtener_reservacion(reservacion_id: int):
    fila = get_db().execute(
        """SELECT r.*, u.nombre AS ubicacion_nombre, us.nombre AS usuario_nombre,
                  (SELECT b.id FROM bitacora_uso b WHERE b.reservacion_id = r.id ORDER BY b.id LIMIT 1) AS bitacora_id
           FROM reservaciones r JOIN ubicaciones u ON u.id = r.ubicacion_id
           LEFT JOIN usuarios us ON us.id = r.usuario_id WHERE r.id = ?""",
        (reservacion_id,),
    ).fetchone()
    if fila is None:
        abort(404)
    return fila


def obtener_registro(registro_id: int):
    fila = get_db().execute(
        """SELECT b.*, u.nombre AS ubicacion_nombre, us.nombre AS usuario_nombre FROM bitacora_uso b
           JOIN ubicaciones u ON u.id = b.ubicacion_id
           LEFT JOIN usuarios us ON us.id = b.usuario_id WHERE b.id = ?""",
        (registro_id,),
    ).fetchone()
    if fila is None:
        abort(404)
    return fila


def uso_a_la_hora(ubicacion_id: int, momento: str) -> list:
    """Registros de la bitácora de un lugar que abarcan una fecha y hora («AAAA-MM-DD HH:MM:SS»).

    Si el registro no tiene hora de salida, se toma como abierto hasta el final del día.
    """
    fecha, hora = momento[:10], momento[11:16]
    return get_db().execute(
        """SELECT * FROM bitacora_uso WHERE ubicacion_id = ? AND fecha = ?
           AND hora_inicio <= ? AND IFNULL(hora_fin, '23:59') >= ? ORDER BY hora_inicio""",
        (ubicacion_id, fecha, hora, hora),
    ).fetchall()


def reservaciones_de_hoy() -> list | None:
    """Para el tablero de inicio (None si el usuario no usa los laboratorios)."""
    if not tiene_permiso(g.usuario["rol"], "laboratorio.usar"):
        return None
    return get_db().execute(
        """SELECT r.*, u.nombre AS ubicacion_nombre,
                  EXISTS (SELECT 1 FROM bitacora_uso b WHERE b.reservacion_id = r.id) AS con_bitacora
           FROM reservaciones r JOIN ubicaciones u ON u.id = r.ubicacion_id
           WHERE r.fecha = ? AND r.estado = 'activa' ORDER BY r.hora_inicio, u.nombre COLLATE NOCASE""",
        (date.today().isoformat(),),
    ).fetchall()


# ---------------------------------------------------------------------------
# Reservaciones
# ---------------------------------------------------------------------------

@bp.route("/")
@permiso_requerido("laboratorio.usar")
def semana():
    """Horario semanal de un laboratorio (lunes a sábado)."""
    lugares = ubicaciones_reservables()
    ubicacion_id = request.args.get("ubicacion", type=entero)
    if lugares and ubicacion_id not in {u["id"] for u in lugares}:
        ubicacion_id = lugares[0]["id"]
    texto = request.args.get("semana") or ""
    try:
        dia = date.fromisoformat(texto)
    except ValueError:
        dia = date.today()
    if not 2000 <= dia.year <= 2100:  # fuera de rango, la semana anterior o siguiente no existe
        dia = date.today()
    lunes = lunes_de(dia)
    dias = [lunes + timedelta(days=i) for i in range(len(DIAS_SEMANA))]
    filas = get_db().execute(
        """SELECT r.*, (SELECT b.id FROM bitacora_uso b WHERE b.reservacion_id = r.id LIMIT 1) AS bitacora_id
           FROM reservaciones r WHERE r.ubicacion_id = ? AND r.fecha BETWEEN ? AND ? AND r.estado = 'activa'
           ORDER BY r.hora_inicio""",
        (ubicacion_id or 0, dias[0].isoformat(), dias[-1].isoformat()),
    ).fetchall()
    # Cuadrícula por hora: cada reservación aparece en la hora en que empieza.
    apertura, cierre = int(HORA_APERTURA[:2]), int(HORA_CIERRE[:2])
    horas = list(range(min([apertura, *(int(r["hora_inicio"][:2]) for r in filas)]),
                       max([cierre, *(int(r["hora_inicio"][:2]) + 1 for r in filas)])))
    celdas: dict[tuple[str, int], list] = {}
    for r in filas:
        celdas.setdefault((r["fecha"], int(r["hora_inicio"][:2])), []).append(r)
    return render_template(
        "laboratorio/semana.html", lugares=lugares, ubicacion_id=ubicacion_id, dias=dias, horas=horas,
        celdas=celdas, nombres_dias=DIAS_SEMANA, hoy=date.today(), total=len(filas),
        anterior=(lunes - timedelta(days=7)).isoformat(), siguiente=(lunes + timedelta(days=7)).isoformat(),
    )


@bp.route("/reservar", methods=["GET", "POST"])
@permiso_requerido("laboratorio.usar")
def reservar():
    lugares = ubicaciones_reservables()
    datos = {
        "ubicacion_id": request.args.get("ubicacion", type=entero),
        "fecha": request.args.get("fecha") or date.today().isoformat(),
        "hora_inicio": request.args.get("hora") or "", "hora_fin": "", "grupo": "",
        "responsable": g.usuario["nombre"], "motivo": "", "repetir_hasta": "",
    }
    if request.method == "POST":
        datos = {
            "ubicacion_id": request.form.get("ubicacion_id", type=entero),
            "fecha": (request.form.get("fecha") or "").strip(),
            "hora_inicio": (request.form.get("hora_inicio") or "").strip(),
            "hora_fin": (request.form.get("hora_fin") or "").strip(),
            "grupo": (request.form.get("grupo") or "").strip(),
            "responsable": (request.form.get("responsable") or "").strip(),
            "motivo": texto_o_nulo(request.form.get("motivo")),
            "repetir_hasta": (request.form.get("repetir_hasta") or "").strip(),
        }
        db = get_db()
        # Se aparta la escritura antes de revisar los choques: si dos PCs reservan el mismo horario
        # al mismo tiempo, la segunda espera y ve la primera (decisión 0014).
        if not db.in_transaction:
            db.execute("BEGIN IMMEDIATE")
        errores, fechas = _validar_reservacion(datos, lugares)
        if errores:
            db.rollback()
            for error in errores:
                flash(error, "danger")
        else:
            momento = ahora()
            for fecha in fechas:
                cursor = db.execute(
                    """INSERT INTO reservaciones (ubicacion_id, fecha, hora_inicio, hora_fin, grupo, responsable, motivo,
                                                  usuario_id, creado_en, actualizado_en)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (datos["ubicacion_id"], fecha, datos["hora_inicio"], datos["hora_fin"], datos["grupo"],
                     datos["responsable"], datos["motivo"], g.usuario["id"], momento, momento),
                )
                registrar("reservacion.crear", "reservaciones", cursor.lastrowid, {
                    "ubicacion_id": datos["ubicacion_id"], "fecha": fecha,
                    "horario": f"{datos['hora_inicio']}-{datos['hora_fin']}", "grupo": datos["grupo"],
                    "responsable": datos["responsable"]})
            db.commit()
            flash("Laboratorio reservado." if len(fechas) == 1
                  else f"Laboratorio reservado {len(fechas)} semanas seguidas.", "success")
            return redirect(url_for("laboratorio.semana", ubicacion=datos["ubicacion_id"], semana=fechas[0]))
    return render_template("laboratorio/reservar.html", datos=datos, lugares=lugares, hoy=date.today().isoformat(),
                           HORA_APERTURA=HORA_APERTURA, HORA_CIERRE=HORA_CIERRE, MAX_SEMANAS=MAX_SEMANAS)


def _validar_reservacion(datos: dict, lugares) -> tuple[list[str], list[str]]:
    errores: list[str] = []
    if datos["ubicacion_id"] not in {u["id"] for u in lugares}:
        errores.append("Elige el laboratorio.")
    if not datos["fecha"] or not fecha_valida(datos["fecha"]):
        errores.append("La fecha no es válida.")
    elif datos["fecha"] < date.today().isoformat():
        errores.append("No se puede reservar en una fecha que ya pasó.")
    elif date.fromisoformat(datos["fecha"]).weekday() == 6:
        errores.append("El domingo no hay clases; elige otro día.")
    if not hora_valida(datos["hora_inicio"]) or not hora_valida(datos["hora_fin"]):
        errores.append("Escribe la hora de inicio y de fin (HH:MM).")
    elif datos["hora_fin"] <= datos["hora_inicio"]:
        errores.append("La hora de fin debe ser después de la de inicio.")
    elif datos["hora_inicio"] < HORA_APERTURA or datos["hora_fin"] > HORA_CIERRE:
        errores.append(f"El horario debe estar entre {HORA_APERTURA} y {HORA_CIERRE}.")
    if not datos["grupo"]:
        errores.append("Escribe el grupo.")
    if not datos["responsable"]:
        errores.append("Escribe el docente responsable.")
    if errores:
        return errores, []
    fechas = [datos["fecha"]]
    if datos["repetir_hasta"]:
        if not fecha_valida(datos["repetir_hasta"]) or datos["repetir_hasta"] < datos["fecha"]:
            return ["«Repetir hasta» debe ser una fecha posterior a la primera."], []
        inicio, fin = date.fromisoformat(datos["fecha"]), date.fromisoformat(datos["repetir_hasta"])
        semanas = (fin - inicio).days // 7 + 1
        if semanas > MAX_SEMANAS:
            return [f"Se puede repetir como máximo {MAX_SEMANAS} semanas."], []
        fechas = [(inicio + timedelta(weeks=n)).isoformat() for n in range(semanas)]
    for fecha in fechas:
        for r in choques(datos["ubicacion_id"], fecha, datos["hora_inicio"], datos["hora_fin"]):
            errores.append(f"El {datetime.strptime(fecha, '%Y-%m-%d').strftime('%d/%m/%Y')} ya está apartado de "
                           f"{r['hora_inicio']} a {r['hora_fin']} ({r['grupo']}, {r['responsable']}).")
    return errores, fechas


@bp.route("/reservaciones/<int:reservacion_id>")
@permiso_requerido("laboratorio.usar")
def reservacion(reservacion_id: int):
    r = obtener_reservacion(reservacion_id)
    return render_template("laboratorio/reservacion.html", r=r, puede_cancelar=es_propio(r) and r["estado"] == "activa",
                           hoy=date.today().isoformat())


@bp.route("/reservaciones/<int:reservacion_id>/cancelar", methods=["POST"])
@permiso_requerido("laboratorio.usar")
def cancelar(reservacion_id: int):
    r = obtener_reservacion(reservacion_id)
    if not es_propio(r):
        abort(403)
    motivo = texto_o_nulo(request.form.get("motivo_cancelacion"))
    if r["estado"] != "activa":
        flash("La reservación ya estaba cancelada.", "warning")
    elif not motivo:
        flash("Escribe por qué se cancela.", "danger")
    else:
        db = get_db()
        db.execute("UPDATE reservaciones SET estado = 'cancelada', motivo_cancelacion = ?, actualizado_en = ? WHERE id = ?",
                   (motivo, ahora(), reservacion_id))
        registrar("reservacion.cancelar", "reservaciones", reservacion_id, {"motivo": motivo})
        db.commit()
        flash("Reservación cancelada: el horario quedó libre.", "success")
        return redirect(url_for("laboratorio.semana", ubicacion=r["ubicacion_id"], semana=r["fecha"]))
    return redirect(url_for("laboratorio.reservacion", reservacion_id=reservacion_id))


# ---------------------------------------------------------------------------
# Bitácora de uso
# ---------------------------------------------------------------------------

def filtros_de_lista(args) -> tuple[dict, str, list]:
    filtros = {
        "q": (args.get("q") or "").strip(),
        "ubicacion": args.get("ubicacion", type=entero),
        "desde": args.get("desde") or "",
        "hasta": args.get("hasta") or "",
        "incidencias": args.get("incidencias") == "1",
    }
    condiciones, parametros = [], []
    if filtros["q"]:
        condiciones.append("(b.grupo LIKE ? OR b.responsable LIKE ? OR b.actividad LIKE ? OR b.incidencias LIKE ?)")
        parametros += [f"%{filtros['q']}%"] * 4
    if filtros["ubicacion"]:
        condiciones.append("b.ubicacion_id = ?")
        parametros.append(filtros["ubicacion"])
    if filtros["desde"] and fecha_valida(filtros["desde"]):
        condiciones.append("b.fecha >= ?")
        parametros.append(filtros["desde"])
    if filtros["hasta"] and fecha_valida(filtros["hasta"]):
        condiciones.append("b.fecha <= ?")
        parametros.append(filtros["hasta"])
    if filtros["incidencias"]:
        condiciones.append("b.incidencias IS NOT NULL")
    return filtros, (f"WHERE {' AND '.join(condiciones)}" if condiciones else ""), parametros


_SQL_BITACORA = """SELECT b.*, u.nombre AS ubicacion_nombre FROM bitacora_uso b
                   JOIN ubicaciones u ON u.id = b.ubicacion_id {donde}
                   ORDER BY b.fecha DESC, b.hora_inicio DESC, b.id DESC"""


@bp.route("/bitacora")
@permiso_requerido("laboratorio.usar")
def bitacora():
    filtros, donde, parametros = filtros_de_lista(request.args)
    db = get_db()
    total = db.execute(f"SELECT COUNT(*) FROM bitacora_uso b {donde}", parametros).fetchone()[0]
    pagina, paginas, desplazamiento = paginar(total, request.args.get("pagina", 1, type=entero), POR_PAGINA)
    registros = db.execute(_SQL_BITACORA.format(donde=donde) + " LIMIT ? OFFSET ?",
                           [*parametros, POR_PAGINA, desplazamiento]).fetchall()
    return render_template("laboratorio/bitacora.html", registros=registros, filtros=filtros, total=total,
                           pagina=pagina, paginas=paginas, lugares=ubicaciones_reservables())


@bp.route("/bitacora/exportar/<formato>")
@permiso_requerido("laboratorio.usar")
def exportar_bitacora(formato: str):
    from . import exportar as exp
    from .utiles import formato_fecha

    filtros, donde, parametros = filtros_de_lista(request.args)
    filas = get_db().execute(_SQL_BITACORA.format(donde=donde), parametros).fetchall()
    columnas = [
        exp.Columna("Fecha", lambda b: formato_fecha(b["fecha"]), 10),
        exp.Columna("Horario", lambda b: f"{b['hora_inicio']}–{b['hora_fin'] or '¿?'}", 11),
        exp.Columna("Laboratorio", lambda b: b["ubicacion_nombre"], 16),
        exp.Columna("Grupo", lambda b: b["grupo"], 10),
        exp.Columna("Responsable", lambda b: b["responsable"], 18),
        exp.Columna("Actividad", lambda b: b["actividad"] or "", 22),
        exp.Columna("Alumnos", lambda b: b["alumnos"] if b["alumnos"] is not None else "", 8),
        exp.Columna("Incidencias", lambda b: b["incidencias"] or "", 28),
    ]
    detalle = []
    if filtros["ubicacion"]:
        lugar = next((u["nombre"] for u in ubicaciones_reservables() if u["id"] == filtros["ubicacion"]), None)
        if lugar:
            detalle.append(lugar)
    if filtros["desde"] or filtros["hasta"]:
        detalle.append(f"Del {formato_fecha(filtros['desde']) or 'inicio'} al {formato_fecha(filtros['hasta']) or 'hoy'}")
    if filtros["incidencias"]:
        detalle.append("Solo con incidencias")
    return exp.respuesta(formato, "bitacora-laboratorio", "Bitácora de uso de laboratorios", columnas, filas,
                         detalle=" · ".join(detalle) or None)


def _leer_registro() -> tuple[dict, list[str]]:
    datos = {
        "ubicacion_id": request.form.get("ubicacion_id", type=entero),
        "fecha": (request.form.get("fecha") or "").strip(),
        "hora_inicio": (request.form.get("hora_inicio") or "").strip(),
        "hora_fin": texto_o_nulo(request.form.get("hora_fin")),
        "grupo": (request.form.get("grupo") or "").strip(),
        "responsable": (request.form.get("responsable") or "").strip(),
        "actividad": texto_o_nulo(request.form.get("actividad")),
        "alumnos": (request.form.get("alumnos") or "").strip(),
        "incidencias": texto_o_nulo(request.form.get("incidencias")),
    }
    errores = []
    if not get_db().execute("SELECT 1 FROM ubicaciones WHERE id = ?", (datos["ubicacion_id"],)).fetchone():
        errores.append("Elige el laboratorio.")
    if not datos["fecha"] or not fecha_valida(datos["fecha"]):
        errores.append("La fecha no es válida.")
    elif datos["fecha"] > date.today().isoformat():
        errores.append("La bitácora es de lo que ya pasó: la fecha no puede ser futura.")
    if not hora_valida(datos["hora_inicio"]):
        errores.append("Escribe la hora de entrada (HH:MM).")
    elif datos["hora_fin"] and (not hora_valida(datos["hora_fin"]) or datos["hora_fin"] <= datos["hora_inicio"]):
        errores.append("La hora de salida debe ser después de la de entrada.")
    if not datos["grupo"]:
        errores.append("Escribe el grupo.")
    if not datos["responsable"]:
        errores.append("Escribe el responsable.")
    if datos["alumnos"]:
        try:
            datos["alumnos"] = int(datos["alumnos"])
            if not 0 <= datos["alumnos"] <= 500:
                raise ValueError
        except ValueError:
            errores.append("El número de alumnos debe ser un entero.")
    else:
        datos["alumnos"] = None
    return datos, errores


@bp.route("/bitacora/nueva", methods=["GET", "POST"])
@permiso_requerido("laboratorio.usar")
def nueva_bitacora():
    reservacion_id = request.values.get("reservacion", type=entero)
    r = obtener_reservacion(reservacion_id) if reservacion_id else None
    if r is not None and r["bitacora_id"]:
        flash("Esa reservación ya tiene su registro en la bitácora.", "info")
        return redirect(url_for("laboratorio.ver_bitacora", registro_id=r["bitacora_id"]))
    if r is not None and r["estado"] != "activa":
        flash("La reservación está cancelada.", "warning")
        r = None
    if r is not None:
        datos = {k: r[k] for k in ("ubicacion_id", "fecha", "hora_inicio", "hora_fin", "grupo", "responsable")}
        datos.update(actividad=r["motivo"], alumnos="", incidencias="")
    else:
        datos = {"ubicacion_id": request.args.get("ubicacion", type=entero), "fecha": date.today().isoformat(),
                 "hora_inicio": datetime.now().strftime("%H:%M"), "hora_fin": "", "grupo": "",
                 "responsable": g.usuario["nombre"], "actividad": "", "alumnos": "", "incidencias": ""}
    if request.method == "POST":
        datos, errores = _leer_registro()
        if errores:
            for error in errores:
                flash(error, "danger")
        else:
            momento = ahora()
            db = get_db()
            cursor = db.execute(
                """INSERT INTO bitacora_uso (ubicacion_id, fecha, hora_inicio, hora_fin, grupo, responsable, actividad,
                                             alumnos, incidencias, reservacion_id, usuario_id, creado_en, actualizado_en)
                   VALUES (:ubicacion_id, :fecha, :hora_inicio, :hora_fin, :grupo, :responsable, :actividad, :alumnos,
                           :incidencias, :reservacion_id, :usuario_id, :momento, :momento)""",
                {**datos, "reservacion_id": r["id"] if r else None, "usuario_id": g.usuario["id"], "momento": momento},
            )
            registrar("bitacora.registrar", "bitacora_uso", cursor.lastrowid, diferencias({}, datos))
            db.commit()
            flash("Uso del laboratorio registrado.", "success")
            return redirect(url_for("laboratorio.ver_bitacora", registro_id=cursor.lastrowid))
    return render_template("laboratorio/bitacora_formulario.html", datos=datos, registro=None, reservacion=r,
                           lugares=ubicaciones_reservables(), hoy=date.today().isoformat())


@bp.route("/bitacora/<int:registro_id>")
@permiso_requerido("laboratorio.usar")
def ver_bitacora(registro_id: int):
    registro = obtener_registro(registro_id)
    # Fallas reportadas ese día en equipos de ese lugar (problema 13).
    fallas = get_db().execute(
        """SELECT f.*, b.tipo AS bien_tipo FROM fallas f JOIN bienes b ON b.id = f.bien_id
           WHERE b.ubicacion_id = ? AND substr(f.fecha_reporte, 1, 10) = ? ORDER BY f.fecha_reporte""",
        (registro["ubicacion_id"], registro["fecha"]),
    ).fetchall()
    return render_template("laboratorio/bitacora_detalle.html", registro=registro, fallas=fallas,
                           puede_editar=es_propio(registro))


@bp.route("/bitacora/<int:registro_id>/editar", methods=["GET", "POST"])
@permiso_requerido("laboratorio.usar")
def editar_bitacora(registro_id: int):
    registro = obtener_registro(registro_id)
    if not es_propio(registro):
        abort(403)
    datos = dict(registro)
    if request.method == "POST":
        datos, errores = _leer_registro()
        if errores:
            for error in errores:
                flash(error, "danger")
        else:
            cambios = diferencias({c: registro[c] for c in datos}, datos)
            db = get_db()
            db.execute(
                """UPDATE bitacora_uso SET ubicacion_id = :ubicacion_id, fecha = :fecha, hora_inicio = :hora_inicio,
                          hora_fin = :hora_fin, grupo = :grupo, responsable = :responsable, actividad = :actividad,
                          alumnos = :alumnos, incidencias = :incidencias, actualizado_en = :momento WHERE id = :id""",
                {**datos, "momento": ahora(), "id": registro_id},
            )
            registrar("bitacora.editar", "bitacora_uso", registro_id, cambios)
            db.commit()
            flash("Registro corregido (el cambio queda en el registro de cambios).", "success")
            return redirect(url_for("laboratorio.ver_bitacora", registro_id=registro_id))
    return render_template("laboratorio/bitacora_formulario.html", datos=datos, registro=registro, reservacion=None,
                           lugares=ubicaciones_reservables(), hoy=date.today().isoformat())
