"""Mantenimiento preventivo: planes que se repiten y el calendario de lo que toca.

Reglas (docs/modulos/mantenimiento.md):

* Un plan dice qué servicio se repite (antivirus, limpieza…), cada cuántos días
  y a qué equipos aplica (tipos de bien y, si se quiere, una sola ubicación).
* La fecha del último servicio de cada equipo se toma de «mantenimientos»: el
  último servicio del mismo tipo. No hay que capturar nada aparte; registrar el
  servicio como siempre (uno o todo un laboratorio) actualiza el calendario.
* Próxima fecha = último servicio + frecuencia. Si nunca se ha hecho, toca ya.
* Solo cuentan los equipos en uso (funciona / con falla).
* La «última actualización del antivirus» de un equipo (problema 14) es su
  último mantenimiento de tipo «antivirus».
* Los planes no se borran: se desactivan.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from .acceso import permiso_requerido
from .auditoria import diferencias, registrar
from .catalogos import (
    DIAS_AVISO_PREVENTIVO,
    ESTADOS_CON_PREVENTIVO,
    TIPOS_BIEN,
    TIPOS_CON_ESPECIFICACIONES,
    TIPOS_MANTENIMIENTO,
)
from .db import get_db
from .permisos import tiene_permiso
from .ubicaciones import ubicaciones_activas
from .utiles import ahora, entero, texto_o_nulo

bp = Blueprint("preventivo", __name__, url_prefix="/mantenimiento/preventivo")

# Días hacia adelante que muestra el calendario.
DIAS_CALENDARIO = 60


# ---------------------------------------------------------------------------
# Cálculos
# ---------------------------------------------------------------------------

def tipos_del_plan(plan) -> list[str]:
    return [t for t in (plan["tipos_bien"] or "").split(",") if t]


def obtener_plan(plan_id: int):
    plan = get_db().execute(
        """SELECT p.*, u.nombre AS ubicacion_nombre FROM planes_mantenimiento p
           LEFT JOIN ubicaciones u ON u.id = p.ubicacion_id WHERE p.id = ?""",
        (plan_id,),
    ).fetchone()
    if plan is None:
        abort(404)
    return plan


def planes(solo_activos: bool = True):
    condicion = "WHERE p.activo = 1" if solo_activos else ""
    return get_db().execute(
        f"""SELECT p.*, u.nombre AS ubicacion_nombre FROM planes_mantenimiento p
            LEFT JOIN ubicaciones u ON u.id = p.ubicacion_id
            {condicion}
            ORDER BY p.activo DESC, p.frecuencia_dias, p.nombre COLLATE NOCASE"""
    ).fetchall()


def _estado(proxima: date, hoy: date) -> str:
    if proxima <= hoy:
        return "vencido"
    if proxima <= hoy + timedelta(days=DIAS_AVISO_PREVENTIVO):
        return "proximo"
    return "al_dia"


def equipos_del_plan(plan, bien_id: int | None = None, ubicacion_id: int | None = None) -> list[dict]:
    """Equipos a los que aplica el plan, con su último servicio, la próxima fecha y el estado."""
    tipos = tipos_del_plan(plan)
    if not tipos:
        return []
    condiciones = [f"b.tipo IN ({','.join('?' * len(tipos))})",
                   f"b.estado IN ({','.join('?' * len(ESTADOS_CON_PREVENTIVO))})"]
    parametros: list = [plan["tipo_mantenimiento"], *tipos, *ESTADOS_CON_PREVENTIVO]
    if plan["ubicacion_id"]:
        condiciones.append("b.ubicacion_id = ?")
        parametros.append(plan["ubicacion_id"])
    if ubicacion_id:
        condiciones.append("b.ubicacion_id = ?")
        parametros.append(ubicacion_id)
    if bien_id:
        condiciones.append("b.id = ?")
        parametros.append(bien_id)
    filas = get_db().execute(
        f"""SELECT b.id, b.tipo, b.marca, b.modelo, b.descripcion, b.ubicacion_id, u.nombre AS ubicacion_nombre,
                   (SELECT MAX(m.fecha) FROM mantenimientos m WHERE m.bien_id = b.id AND m.tipo = ?) AS ultimo
            FROM bienes b JOIN ubicaciones u ON u.id = b.ubicacion_id
            WHERE {' AND '.join(condiciones)}
            ORDER BY u.nombre COLLATE NOCASE, b.id""",
        parametros,
    ).fetchall()
    hoy = date.today()
    equipos = []
    for fila in filas:
        equipo = dict(fila)
        ultimo = date.fromisoformat(fila["ultimo"][:10]) if fila["ultimo"] else None
        proxima = ultimo + timedelta(days=plan["frecuencia_dias"]) if ultimo else hoy
        equipo.update(
            ultimo=ultimo, proxima=proxima, estado=_estado(proxima, hoy),
            dias=(proxima - hoy).days,  # negativo = días de atraso
        )
        equipos.append(equipo)
    return equipos


def resumen_plan(plan) -> dict:
    """Totales del plan y su agrupación por ubicación (para la pantalla y el tablero)."""
    equipos = equipos_del_plan(plan)
    por_ubicacion: dict[int, dict] = {}
    for e in equipos:
        grupo = por_ubicacion.setdefault(e["ubicacion_id"], {
            "ubicacion_id": e["ubicacion_id"], "ubicacion_nombre": e["ubicacion_nombre"],
            "vencido": 0, "proximo": 0, "al_dia": 0, "nunca": 0, "proxima": None, "total": 0,
        })
        grupo[e["estado"]] += 1
        grupo["total"] += 1
        grupo["nunca"] += e["ultimo"] is None
        if grupo["proxima"] is None or e["proxima"] < grupo["proxima"]:
            grupo["proxima"] = e["proxima"]
    return {
        "plan": plan,
        "equipos": equipos,
        "vencido": sum(1 for e in equipos if e["estado"] == "vencido"),
        "proximo": sum(1 for e in equipos if e["estado"] == "proximo"),
        "al_dia": sum(1 for e in equipos if e["estado"] == "al_dia"),
        "por_ubicacion": sorted(por_ubicacion.values(),
                                key=lambda x: (-x["vencido"], -x["proximo"], x["ubicacion_nombre"].lower())),
    }


def calendario(resumenes: list[dict], dias: int = DIAS_CALENDARIO) -> list[dict]:
    """Lo que toca en los próximos días, agrupado por fecha, plan y ubicación."""
    hoy = date.today()
    limite = hoy + timedelta(days=dias)
    grupos: dict[tuple, dict] = {}
    for r in resumenes:
        for e in r["equipos"]:
            if e["estado"] == "vencido" or e["proxima"] > limite:
                continue
            clave = (e["proxima"], r["plan"]["id"], e["ubicacion_id"])
            grupo = grupos.setdefault(clave, {"fecha": e["proxima"], "plan": r["plan"],
                                              "ubicacion_id": e["ubicacion_id"],
                                              "ubicacion_nombre": e["ubicacion_nombre"], "equipos": 0})
            grupo["equipos"] += 1
    por_fecha: dict[date, list] = defaultdict(list)
    for clave in sorted(grupos, key=lambda c: (c[0], grupos[c]["plan"]["nombre"], grupos[c]["ubicacion_nombre"])):
        por_fecha[clave[0]].append(grupos[clave])
    return [{"fecha": fecha, "dias": (fecha - hoy).days, "tareas": tareas} for fecha, tareas in por_fecha.items()]


def contar_vencidos() -> int:
    """Equipos con al menos un servicio preventivo que ya toca (número rojo del menú)."""
    vencidos = set()
    for plan in planes():
        vencidos.update(e["id"] for e in equipos_del_plan(plan) if e["estado"] == "vencido")
    return len(vencidos)


def resumen_pendientes() -> dict | None:
    """Para el tablero de inicio (None si el usuario no puede ver el mantenimiento)."""
    if not tiene_permiso(g.usuario["rol"], "inventario.ver"):
        return None
    resumenes = [resumen_plan(p) for p in planes()]
    return {
        "planes": [r for r in resumenes if r["vencido"] or r["proximo"]],
        "vencidos": len({e["id"] for r in resumenes for e in r["equipos"] if e["estado"] == "vencido"}),
    }


def preventivo_de_bien(bien) -> list[dict]:
    """Planes que aplican a un equipo, con su último servicio y la próxima fecha (ficha del bien)."""
    resultado = []
    for plan in planes():
        equipos = equipos_del_plan(plan, bien_id=bien["id"])
        if equipos:
            resultado.append({"plan": plan, **equipos[0]})
    return resultado


def pendientes_en_ubicacion(plan_id: int, ubicacion_id: int) -> set[int]:
    """Equipos de la ubicación a los que ya les toca o les toca pronto el plan (para premarcarlos)."""
    plan = get_db().execute("SELECT * FROM planes_mantenimiento WHERE id = ? AND activo = 1", (plan_id,)).fetchone()
    if plan is None:
        return set()
    return {e["id"] for e in equipos_del_plan(plan, ubicacion_id=ubicacion_id) if e["estado"] != "al_dia"}


def ultimo_antivirus(bien_ids: list[int] | None = None) -> dict[int, str]:
    """{bien_id: fecha del último antivirus} (para las exportaciones del inventario)."""
    filas = get_db().execute(
        "SELECT bien_id, MAX(fecha) AS fecha FROM mantenimientos WHERE tipo = 'antivirus' GROUP BY bien_id"
    ).fetchall()
    return {f["bien_id"]: f["fecha"] for f in filas if bien_ids is None or f["bien_id"] in bien_ids}


# ---------------------------------------------------------------------------
# Vistas
# ---------------------------------------------------------------------------

@bp.route("/")
@permiso_requerido("inventario.ver")
def lista():
    resumenes = [resumen_plan(p) for p in planes()]
    inactivos = [p for p in planes(solo_activos=False) if not p["activo"]]
    return render_template(
        "preventivo/lista.html", resumenes=resumenes, inactivos=inactivos,
        calendario=calendario(resumenes), hoy=date.today(), DIAS_CALENDARIO=DIAS_CALENDARIO,
        DIAS_AVISO=DIAS_AVISO_PREVENTIVO,
    )


@bp.route("/exportar/<formato>")
@permiso_requerido("inventario.ver")
def exportar(formato: str):
    """Equipos a los que ya les toca o les toca pronto un servicio preventivo (para imprimir y salir a hacerlo)."""
    from . import exportar as exp  # import aquí: el módulo de exportación solo se carga al usarlo
    from .catalogos import ESTADOS_PREVENTIVO, folio

    filas = []
    for plan in planes():
        for e in equipos_del_plan(plan):
            if e["estado"] != "al_dia":
                filas.append({**e, "plan": plan["nombre"]})
    filas.sort(key=lambda e: (e["ubicacion_nombre"].lower(), e["proxima"], e["id"]))
    columnas = [
        exp.Columna("Ubicación", lambda e: e["ubicacion_nombre"], 18),
        exp.Columna("Equipo", lambda e: folio(e["id"]), 10),
        exp.Columna("Descripción", lambda e: e["descripcion"] or " ".join(
            x for x in (TIPOS_BIEN.get(e["tipo"], e["tipo"]), e["marca"], e["modelo"]) if x), 28),
        exp.Columna("Servicio", lambda e: e["plan"], 20),
        exp.Columna("Último", lambda e: e["ultimo"].strftime("%d/%m/%Y") if e["ultimo"] else "Nunca", 10),
        exp.Columna("Toca", lambda e: e["proxima"].strftime("%d/%m/%Y"), 10),
        exp.Columna("Estado", lambda e: ESTADOS_PREVENTIVO[e["estado"]], 9),
        exp.Columna("Hecho (fecha y firma)", lambda e: "", 20),
    ]
    return exp.respuesta(formato, "mantenimiento-preventivo", "Mantenimiento preventivo pendiente", columnas, filas,
                         detalle=f"Lo que ya toca y lo de los próximos {DIAS_AVISO_PREVENTIVO} días")


@bp.route("/<int:plan_id>")
@permiso_requerido("inventario.ver")
def detalle(plan_id: int):
    plan = obtener_plan(plan_id)
    resumen = resumen_plan(plan)
    resumen["equipos"].sort(key=lambda e: (e["proxima"], e["ubicacion_nombre"].lower(), e["id"]))
    return render_template("preventivo/detalle.html", resumen=resumen, plan=plan, hoy=date.today())


def _leer_formulario() -> tuple[dict, list[str]]:
    datos = {
        "nombre": (request.form.get("nombre") or "").strip(),
        "tipo_mantenimiento": request.form.get("tipo_mantenimiento", ""),
        "frecuencia_dias": (request.form.get("frecuencia_dias") or "").strip(),
        "tipos_bien": [t for t in request.form.getlist("tipos_bien") if t in TIPOS_BIEN],
        "ubicacion_id": request.form.get("ubicacion_id", type=entero),
        "instrucciones": texto_o_nulo(request.form.get("instrucciones")),
    }
    errores = []
    if not datos["nombre"]:
        errores.append("Escribe el nombre del plan.")
    if datos["tipo_mantenimiento"] not in TIPOS_MANTENIMIENTO:
        errores.append("Elige el servicio que se repite.")
    try:
        datos["frecuencia_dias"] = int(datos["frecuencia_dias"])
        if not 1 <= datos["frecuencia_dias"] <= 3650:
            raise ValueError
    except ValueError:
        errores.append("La frecuencia debe ser un número de días entre 1 y 3650.")
    if not datos["tipos_bien"]:
        errores.append("Marca al menos un tipo de equipo.")
    if datos["ubicacion_id"] and not get_db().execute(
            "SELECT 1 FROM ubicaciones WHERE id = ? AND activo = 1", (datos["ubicacion_id"],)).fetchone():
        errores.append("La ubicación no es válida.")
    return datos, errores


def _formulario(plan=None):
    if plan is not None:
        datos = dict(plan)
        datos["tipos_bien"] = tipos_del_plan(plan)
    else:
        datos = {"nombre": "", "tipo_mantenimiento": "", "frecuencia_dias": 30,
                 "tipos_bien": list(TIPOS_CON_ESPECIFICACIONES), "ubicacion_id": None, "instrucciones": ""}
    if request.method == "POST":
        datos, errores = _leer_formulario()
        if errores:
            for error in errores:
                flash(error, "danger")
        else:
            valores = {**datos, "tipos_bien": ",".join(datos["tipos_bien"])}
            db = get_db()
            momento = ahora()
            if plan is None:
                cursor = db.execute(
                    """INSERT INTO planes_mantenimiento (nombre, tipo_mantenimiento, frecuencia_dias, tipos_bien,
                                                         ubicacion_id, instrucciones, creado_en, actualizado_en)
                       VALUES (:nombre, :tipo_mantenimiento, :frecuencia_dias, :tipos_bien, :ubicacion_id,
                               :instrucciones, :momento, :momento)""",
                    {**valores, "momento": momento},
                )
                plan_id = cursor.lastrowid
                registrar("plan.crear", "planes_mantenimiento", plan_id, diferencias({}, valores))
                mensaje = "Plan creado."
            else:
                plan_id = plan["id"]
                cambios = diferencias({c: plan[c] for c in valores}, valores)
                db.execute(
                    """UPDATE planes_mantenimiento SET nombre = :nombre, tipo_mantenimiento = :tipo_mantenimiento,
                              frecuencia_dias = :frecuencia_dias, tipos_bien = :tipos_bien,
                              ubicacion_id = :ubicacion_id, instrucciones = :instrucciones, actualizado_en = :momento
                       WHERE id = :id""",
                    {**valores, "momento": momento, "id": plan_id},
                )
                registrar("plan.editar", "planes_mantenimiento", plan_id, cambios)
                mensaje = "Plan actualizado."
            db.commit()
            flash(mensaje, "success")
            return redirect(url_for("preventivo.detalle", plan_id=plan_id))
    return render_template("preventivo/formulario.html", datos=datos, plan=plan, ubicaciones=ubicaciones_activas())


@bp.route("/nuevo", methods=["GET", "POST"])
@permiso_requerido("mantenimiento.planear")
def nuevo():
    return _formulario()


@bp.route("/<int:plan_id>/editar", methods=["GET", "POST"])
@permiso_requerido("mantenimiento.planear")
def editar(plan_id: int):
    return _formulario(obtener_plan(plan_id))


@bp.route("/<int:plan_id>/activo", methods=["POST"])
@permiso_requerido("mantenimiento.planear")
def cambiar_activo(plan_id: int):
    plan = obtener_plan(plan_id)
    nuevo = 0 if plan["activo"] else 1
    db = get_db()
    db.execute("UPDATE planes_mantenimiento SET activo = ?, actualizado_en = ? WHERE id = ?", (nuevo, ahora(), plan_id))
    registrar("plan.activar" if nuevo else "plan.desactivar", "planes_mantenimiento", plan_id,
              {"activo": [plan["activo"], nuevo]})
    db.commit()
    flash("Plan reactivado." if nuevo else "Plan desactivado: ya no aparece en el calendario.", "success")
    return redirect(url_for("preventivo.lista"))
