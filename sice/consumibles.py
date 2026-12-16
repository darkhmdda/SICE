"""Consumibles: tóner, tinta, cables, mouse de repuesto… con existencias y mínimo (problema 16).

Reglas (docs/modulos/consumibles.md):

* Cada consumible tiene unidad, existencia y un mínimo. Cuando la existencia
  llega al mínimo (o a cero), se avisa en el inicio y en el menú.
* La existencia solo cambia con un movimiento:
  - entrada: llegó material (compra, donación); suma.
  - salida: se entregó o se usó; resta y no puede dejarla negativa.
  - ajuste: conteo físico; la existencia pasa a ser la cantidad contada.
* Los movimientos no se modifican ni se borran (la base lo impide). Un error
  se corrige con otro movimiento (un ajuste).
* Los consumibles no se borran: se desactivan.
"""

from __future__ import annotations

import math
from datetime import date

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from .acceso import permiso_requerido
from .auditoria import diferencias, registrar
from .catalogos import TIPOS_MOVIMIENTO_CONSUMIBLE, UNIDADES_CONSUMIBLE
from .db import get_db
from .permisos import tiene_permiso
from .utiles import ahora, fecha_valida, formato_numero, texto_o_nulo

bp = Blueprint("consumibles", __name__, url_prefix="/consumibles")

# Un consumible está «bajo» cuando su existencia llegó al mínimo (con mínimo 0: cuando se agotó).
_BAJO = "existencia <= minimo"


def leer_cantidad(valor) -> float | None:
    """«3», «2.5», «1,5» -> número; None si no es un número válido o es negativo."""
    try:
        numero = float(str(valor).strip().replace(",", "."))
    except (TypeError, ValueError):
        return None
    if not math.isfinite(numero) or numero < 0:
        return None
    return round(numero, 3)


def consumibles(solo_activos: bool = True, busqueda: str | None = None, solo_bajos: bool = False):
    condiciones, parametros = [], []
    if solo_activos:
        condiciones.append("activo = 1")
    if busqueda:
        condiciones.append("(nombre LIKE ? OR para_que LIKE ?)")
        parametros += [f"%{busqueda}%"] * 2
    if solo_bajos:
        condiciones.append(_BAJO)
    donde = f"WHERE {' AND '.join(condiciones)}" if condiciones else ""
    return get_db().execute(
        f"""SELECT *, {_BAJO} AS bajo FROM consumibles {donde}
            ORDER BY activo DESC, {_BAJO} DESC, nombre COLLATE NOCASE""",
        parametros,
    ).fetchall()


def obtener(consumible_id: int):
    fila = get_db().execute(f"SELECT *, {_BAJO} AS bajo FROM consumibles WHERE id = ?", (consumible_id,)).fetchone()
    if fila is None:
        abort(404)
    return fila


def contar_bajos() -> int:
    return get_db().execute(f"SELECT COUNT(*) FROM consumibles WHERE activo = 1 AND {_BAJO}").fetchone()[0]


def resumen_bajos() -> list | None:
    """Para el tablero de inicio (None si el usuario no puede verlos)."""
    if not tiene_permiso(g.usuario["rol"], "consumibles.ver"):
        return None
    return consumibles(solo_bajos=True)


def _movimiento(consumible, tipo: str, cantidad: float, fecha: str, destino: str | None = None,
                bien_id: int | None = None, observaciones: str | None = None) -> float:
    """Registra el movimiento, actualiza la existencia y deja constancia. No hace commit."""
    anterior = consumible["existencia"]
    nueva = {"entrada": anterior + cantidad, "salida": anterior - cantidad, "ajuste": cantidad}[tipo]
    nueva = round(nueva, 3)
    db = get_db()
    cursor = db.execute(
        """INSERT INTO consumibles_movimientos (consumible_id, fecha, tipo, cantidad, existencia_anterior,
                                                existencia_nueva, destino, bien_id, observaciones, usuario_id)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (consumible["id"], fecha, tipo, cantidad, anterior, nueva, destino, bien_id, observaciones, g.usuario["id"]),
    )
    db.execute("UPDATE consumibles SET existencia = ?, actualizado_en = ? WHERE id = ?",
               (nueva, ahora(), consumible["id"]))
    registrar("consumible.movimiento", "consumibles", consumible["id"], {
        "tipo": tipo, "cantidad": cantidad, "existencia": [anterior, nueva], "movimiento_id": cursor.lastrowid})
    return nueva


# ---------------------------------------------------------------------------
# Vistas
# ---------------------------------------------------------------------------

@bp.route("/")
@permiso_requerido("consumibles.ver")
def lista():
    busqueda = (request.args.get("q") or "").strip()
    todos = request.args.get("inactivos") == "1"
    bajos = request.args.get("bajos") == "1"
    return render_template("consumibles/lista.html", consumibles=consumibles(not todos, busqueda, bajos),
                           busqueda=busqueda, todos=todos, bajos=bajos)


@bp.route("/exportar/<formato>")
@permiso_requerido("consumibles.ver")
def exportar(formato: str):
    from . import exportar as exp

    busqueda = (request.args.get("q") or "").strip()
    bajos = request.args.get("bajos") == "1"
    filas = consumibles(request.args.get("inactivos") != "1", busqueda, bajos)
    columnas = [
        exp.Columna("Consumible", lambda c: c["nombre"], 26),
        exp.Columna("Para qué", lambda c: c["para_que"] or "", 24),
        exp.Columna("Existencia", lambda c: c["existencia"], 10),
        exp.Columna("Unidad", lambda c: c["unidad"], 10),
        exp.Columna("Mínimo", lambda c: c["minimo"], 8),
        exp.Columna("Aviso", lambda c: ("Agotado" if c["existencia"] == 0 else "Por agotarse") if c["bajo"] else "", 12),
        exp.Columna("Conteo físico", lambda c: "", 14),
    ]
    detalle = " · ".join(x for x in (f"Búsqueda: «{busqueda}»" if busqueda else "",
                                     "Solo los que están en el mínimo" if bajos else "") if x)
    return exp.respuesta(formato, "consumibles", "Consumibles y existencias", columnas, filas, detalle=detalle or None)


@bp.route("/<int:consumible_id>")
@permiso_requerido("consumibles.ver")
def detalle(consumible_id: int):
    consumible = obtener(consumible_id)
    movimientos = get_db().execute(
        """SELECT m.*, u.nombre AS usuario_nombre FROM consumibles_movimientos m
           LEFT JOIN usuarios u ON u.id = m.usuario_id
           WHERE m.consumible_id = ? ORDER BY m.id DESC LIMIT 200""",
        (consumible_id,),
    ).fetchall()
    return render_template("consumibles/detalle.html", c=consumible, movimientos=movimientos,
                           hoy=date.today().isoformat())


def _leer_formulario(nuevo: bool) -> tuple[dict, list[str], float | None]:
    datos = {
        "nombre": (request.form.get("nombre") or "").strip(),
        "unidad": (request.form.get("unidad") or "").strip().lower(),
        "minimo": leer_cantidad(request.form.get("minimo") or "0"),
        "para_que": texto_o_nulo(request.form.get("para_que")),
    }
    errores = []
    if not datos["nombre"]:
        errores.append("Escribe el nombre del consumible.")
    if not datos["unidad"]:
        errores.append("Escribe la unidad (pieza, caja, cartucho…).")
    if datos["minimo"] is None:
        errores.append("El mínimo debe ser un número (0 o más).")
    inicial = None
    if nuevo:
        inicial = leer_cantidad(request.form.get("existencia") or "0")
        if inicial is None:
            errores.append("La existencia inicial debe ser un número (0 o más).")
    return datos, errores, inicial


def _formulario(consumible=None):
    datos = dict(consumible) if consumible else {"nombre": "", "unidad": "pieza", "minimo": 1, "para_que": "",
                                                 "existencia": 0}
    if request.method == "POST":
        datos, errores, inicial = _leer_formulario(consumible is None)
        if not errores and get_db().execute(
                "SELECT 1 FROM consumibles WHERE nombre = ? COLLATE NOCASE AND id != ?",
                (datos["nombre"], consumible["id"] if consumible else 0)).fetchone():
            errores.append("Ya hay un consumible con ese nombre.")
        if errores:
            for error in errores:
                flash(error, "danger")
            if consumible is None:
                datos["existencia"] = request.form.get("existencia", "")
        else:
            db = get_db()
            momento = ahora()
            if consumible is None:
                cursor = db.execute(
                    """INSERT INTO consumibles (nombre, unidad, minimo, para_que, creado_en, actualizado_en)
                       VALUES (:nombre, :unidad, :minimo, :para_que, :momento, :momento)""",
                    {**datos, "momento": momento},
                )
                consumible_id = cursor.lastrowid
                registrar("consumible.crear", "consumibles", consumible_id, diferencias({}, datos))
                if inicial:
                    _movimiento(obtener(consumible_id), "entrada", inicial, date.today().isoformat(),
                                observaciones="Existencia inicial")
                mensaje = "Consumible agregado."
            else:
                consumible_id = consumible["id"]
                cambios = diferencias({c: consumible[c] for c in datos}, datos)
                db.execute(
                    """UPDATE consumibles SET nombre = :nombre, unidad = :unidad, minimo = :minimo, para_que = :para_que,
                              actualizado_en = :momento WHERE id = :id""",
                    {**datos, "momento": momento, "id": consumible_id},
                )
                registrar("consumible.editar", "consumibles", consumible_id, cambios)
                mensaje = "Consumible actualizado."
            db.commit()
            flash(mensaje, "success")
            return redirect(url_for("consumibles.detalle", consumible_id=consumible_id))
    return render_template("consumibles/formulario.html", datos=datos, consumible=consumible,
                           UNIDADES=UNIDADES_CONSUMIBLE)


@bp.route("/nuevo", methods=["GET", "POST"])
@permiso_requerido("consumibles.gestionar")
def nuevo():
    return _formulario()


@bp.route("/<int:consumible_id>/editar", methods=["GET", "POST"])
@permiso_requerido("consumibles.gestionar")
def editar(consumible_id: int):
    return _formulario(obtener(consumible_id))


@bp.route("/<int:consumible_id>/activo", methods=["POST"])
@permiso_requerido("consumibles.gestionar")
def cambiar_activo(consumible_id: int):
    consumible = obtener(consumible_id)
    nuevo_valor = 0 if consumible["activo"] else 1
    db = get_db()
    db.execute("UPDATE consumibles SET activo = ?, actualizado_en = ? WHERE id = ?", (nuevo_valor, ahora(), consumible_id))
    registrar("consumible.editar", "consumibles", consumible_id, {"activo": [consumible["activo"], nuevo_valor]})
    db.commit()
    flash("Consumible reactivado." if nuevo_valor else "Consumible desactivado: ya no aparece en la lista ni en los avisos.",
          "success")
    return redirect(url_for("consumibles.detalle", consumible_id=consumible_id))


@bp.route("/<int:consumible_id>/movimiento", methods=["POST"])
@permiso_requerido("consumibles.gestionar")
def movimiento(consumible_id: int):
    consumible = obtener(consumible_id)
    destino_url = url_for("consumibles.detalle", consumible_id=consumible_id)
    tipo = request.form.get("tipo", "")
    cantidad = leer_cantidad(request.form.get("cantidad"))
    fecha = (request.form.get("fecha") or "").strip() or date.today().isoformat()
    destino = texto_o_nulo(request.form.get("destino"))
    observaciones = texto_o_nulo(request.form.get("observaciones"))
    bien_texto = texto_o_nulo(request.form.get("bien"))
    errores = []
    if not consumible["activo"]:
        errores.append("El consumible está desactivado; reactívalo para registrar movimientos.")
    if tipo not in TIPOS_MOVIMIENTO_CONSUMIBLE:
        errores.append("Elige el tipo de movimiento.")
    if cantidad is None or (tipo != "ajuste" and cantidad == 0):
        errores.append("Escribe una cantidad mayor que cero." if tipo != "ajuste"
                       else "Escribe la cantidad contada (0 o más).")
    elif tipo == "salida" and cantidad > consumible["existencia"]:
        errores.append(f"Solo hay {formato_numero(consumible['existencia'])} {consumible['unidad']}: "
                       "no puede salir más de lo que hay. Si el conteo no cuadra, registra un ajuste.")
    if not fecha_valida(fecha) or fecha > date.today().isoformat():
        errores.append("La fecha no es válida (no puede ser futura).")
    bien_id = None
    if bien_texto:
        from .fallas import bien_desde_texto
        bien = bien_desde_texto(bien_texto)
        if bien is None:
            errores.append(f"No se encontró el equipo «{bien_texto}».")
        else:
            bien_id = bien["id"]
    if tipo == "ajuste" and cantidad is not None and cantidad == consumible["existencia"]:
        errores.append("El conteo coincide con la existencia: no hace falta ajustar.")
    if errores:
        for error in errores:
            flash(error, "danger")
        return redirect(destino_url)
    nueva = _movimiento(consumible, tipo, cantidad, fecha, destino, bien_id, observaciones)
    get_db().commit()
    aviso = " Ya está en el mínimo: conviene pedir más." if nueva <= consumible["minimo"] else ""
    flash(f"Movimiento registrado. Existencia: {formato_numero(nueva)} {consumible['unidad']}.{aviso}",
          "warning" if aviso else "success")
    return redirect(destino_url)

