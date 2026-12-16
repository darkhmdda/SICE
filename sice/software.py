"""Software y licencias: qué programas tiene cada equipo (problema 8).

Reglas (docs/modulos/software.md):

* El catálogo guarda cada programa con su versión y su licencia: tipo, cuántas
  licencias se tienen (vacío = sin límite), cuándo vence y el número de
  licencia o contrato.
* Instalar registra qué programa tiene un equipo y desde cuándo. Se puede
  instalar en un equipo o en varios de un laboratorio a la vez.
* Desinstalar no borra: cierra el registro con la fecha (queda el historial).
* Las licencias en uso son las instalaciones vigentes en equipos que no están
  dados de baja. Si pasan del número comprado, se avisa.
* Se avisa también cuando una licencia vence en 30 días o menos, o ya venció.
* Los programas no se borran: se desactivan.
"""

from __future__ import annotations

from datetime import date

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from .acceso import permiso_requerido
from .auditoria import diferencias, registrar
from .catalogos import DIAS_AVISO_LICENCIA, TIPOS_CON_ESPECIFICACIONES, TIPOS_LICENCIA, folio
from .db import get_db
from .permisos import tiene_permiso
from .ubicaciones import ubicaciones_activas
from .utiles import ahora, entero, fecha_valida, texto_o_nulo

bp = Blueprint("software", __name__, url_prefix="/software")

# Instalaciones vigentes (sin desinstalar) en equipos que no están dados de baja.
_SQL_EN_USO = """SELECT COUNT(*) FROM software_instalado si JOIN bienes b ON b.id = si.bien_id
                 WHERE si.software_id = s.id AND si.fecha_desinstalacion IS NULL AND b.estado != 'dado_de_baja'"""


# ---------------------------------------------------------------------------
# Cálculos
# ---------------------------------------------------------------------------

def estado_licencia(programa: dict, hoy: date | None = None) -> dict:
    """Avisos de un programa: licencias excedidas y vencimiento."""
    hoy = hoy or date.today()
    avisos = {"excedidas": 0, "vencida": False, "por_vencer": False, "dias_para_vencer": None}
    if programa["licencias"] and programa["en_uso"] > programa["licencias"]:
        avisos["excedidas"] = programa["en_uso"] - programa["licencias"]
    if programa["vence"]:
        try:
            vence = date.fromisoformat(programa["vence"])
        except ValueError:
            vence = None
        if vence:
            dias = (vence - hoy).days
            avisos["dias_para_vencer"] = dias
            avisos["vencida"] = dias < 0
            avisos["por_vencer"] = 0 <= dias <= DIAS_AVISO_LICENCIA
    avisos["hay_aviso"] = bool(avisos["excedidas"] or avisos["vencida"] or avisos["por_vencer"])
    return avisos


def programas(solo_activos: bool = True, busqueda: str | None = None) -> list[dict]:
    condiciones, parametros = [], []
    if solo_activos:
        condiciones.append("s.activo = 1")
    if busqueda:
        condiciones.append("(s.nombre LIKE ? OR s.version LIKE ? OR s.clave_o_contrato LIKE ?)")
        parametros += [f"%{busqueda}%"] * 3
    donde = f"WHERE {' AND '.join(condiciones)}" if condiciones else ""
    filas = get_db().execute(
        f"""SELECT s.*, ({_SQL_EN_USO}) AS en_uso FROM software s {donde}
            ORDER BY s.activo DESC, s.nombre COLLATE NOCASE, s.version""",
        parametros,
    ).fetchall()
    hoy = date.today()
    return [{**dict(f), **estado_licencia(f, hoy)} for f in filas]


def obtener_programa(software_id: int) -> dict:
    fila = get_db().execute(
        f"SELECT s.*, ({_SQL_EN_USO}) AS en_uso FROM software s WHERE s.id = ?", (software_id,)
    ).fetchone()
    if fila is None:
        abort(404)
    return {**dict(fila), **estado_licencia(fila)}


def avisos_licencias() -> list[dict]:
    """Programas activos con licencias excedidas, vencidas o por vencer (tablero de inicio)."""
    return [p for p in programas() if p["hay_aviso"]]


def software_de_bien(bien_id: int) -> list:
    """Programas instalados (vigentes) en un equipo, para su ficha."""
    return get_db().execute(
        """SELECT si.*, s.nombre, s.version, s.tipo_licencia FROM software_instalado si
           JOIN software s ON s.id = si.software_id
           WHERE si.bien_id = ? AND si.fecha_desinstalacion IS NULL
           ORDER BY s.nombre COLLATE NOCASE""",
        (bien_id,),
    ).fetchall()


def _equipos_de_ubicacion(ubicacion_id: int, software_id: int) -> list:
    """Computadoras de una ubicación, indicando cuáles ya tienen el programa."""
    tipos = ",".join("?" * len(TIPOS_CON_ESPECIFICACIONES))
    return get_db().execute(
        f"""SELECT b.id, b.tipo, b.marca, b.modelo, b.estado,
                   EXISTS (SELECT 1 FROM software_instalado si WHERE si.bien_id = b.id AND si.software_id = ?
                           AND si.fecha_desinstalacion IS NULL) AS ya_tiene
            FROM bienes b WHERE b.ubicacion_id = ? AND b.tipo IN ({tipos}) AND b.estado != 'dado_de_baja'
            ORDER BY b.id""",
        (software_id, ubicacion_id, *TIPOS_CON_ESPECIFICACIONES),
    ).fetchall()


def _instalar(software_id: int, bien_id: int, fecha: str, observaciones: str | None) -> bool:
    """Registra la instalación; False si el equipo ya lo tiene. No hace commit."""
    db = get_db()
    if db.execute(
        "SELECT 1 FROM software_instalado WHERE software_id = ? AND bien_id = ? AND fecha_desinstalacion IS NULL",
        (software_id, bien_id),
    ).fetchone():
        return False
    cursor = db.execute(
        """INSERT INTO software_instalado (software_id, bien_id, fecha_instalacion, observaciones, usuario_id, creado_en)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (software_id, bien_id, fecha, observaciones, g.usuario["id"], ahora()),
    )
    registrar("software.instalar", "software_instalado", cursor.lastrowid,
              {"software_id": software_id, "bien": folio(bien_id), "fecha": fecha})
    return True


def _fecha_del_formulario() -> tuple[str, str | None]:
    """Fecha del formulario (hoy si viene vacía) y un error si no es válida o es futura."""
    fecha = (request.form.get("fecha") or "").strip() or date.today().isoformat()
    if not fecha_valida(fecha):
        return fecha, "La fecha no es válida."
    if fecha > date.today().isoformat():
        return fecha, "La fecha no puede ser futura."
    return fecha, None


# ---------------------------------------------------------------------------
# Vistas
# ---------------------------------------------------------------------------

@bp.route("/")
@permiso_requerido("inventario.ver")
def lista():
    busqueda = (request.args.get("q") or "").strip()
    todos = request.args.get("inactivos") == "1"
    return render_template("software/lista.html", programas=programas(not todos, busqueda), busqueda=busqueda,
                           todos=todos, DIAS_AVISO=DIAS_AVISO_LICENCIA)


@bp.route("/exportar/<formato>")
@permiso_requerido("inventario.ver")
def exportar(formato: str):
    """Catálogo de software con licencias en uso y en qué equipos está instalado cada programa."""
    from . import exportar as exp
    from .utiles import formato_fecha

    busqueda = (request.args.get("q") or "").strip()
    filas = programas(request.args.get("inactivos") != "1", busqueda)
    equipos: dict[int, list[str]] = {}
    for f in get_db().execute(
        """SELECT si.software_id, si.bien_id FROM software_instalado si JOIN bienes b ON b.id = si.bien_id
           WHERE si.fecha_desinstalacion IS NULL AND b.estado != 'dado_de_baja' ORDER BY si.bien_id"""
    ):
        equipos.setdefault(f["software_id"], []).append(folio(f["bien_id"]))

    def aviso(p):
        textos = []
        if p["excedidas"]:
            textos.append(f"{p['excedidas']} instalación(es) de más")
        if p["vencida"]:
            textos.append("Licencia vencida")
        elif p["por_vencer"]:
            textos.append(f"Vence en {p['dias_para_vencer']} días")
        if not p["activo"]:
            textos.append("Desactivado")
        return "; ".join(textos)

    columnas = [
        exp.Columna("Programa", lambda p: p["nombre"], 24),
        exp.Columna("Versión", lambda p: p["version"] or "", 10),
        exp.Columna("Licencia", lambda p: TIPOS_LICENCIA.get(p["tipo_licencia"], p["tipo_licencia"]), 16),
        exp.Columna("En uso", lambda p: p["en_uso"], 8),
        exp.Columna("Compradas", lambda p: p["licencias"] or "Sin límite", 10),
        exp.Columna("Vence", lambda p: formato_fecha(p["vence"]), 10),
        exp.Columna("No. de licencia o contrato", lambda p: p["clave_o_contrato"] or "", 20, pdf=False),
        exp.Columna("Aviso", aviso, 18),
        exp.Columna("Equipos", lambda p: ", ".join(equipos.get(p["id"], [])), 40, pdf=False),
    ]
    return exp.respuesta(formato, "software", "Software y licencias", columnas, filas,
                         detalle=f"Búsqueda: «{busqueda}»" if busqueda else None)


@bp.route("/<int:software_id>")
@permiso_requerido("inventario.ver")
def detalle(software_id: int):
    programa = obtener_programa(software_id)
    db = get_db()
    instalaciones = db.execute(
        """SELECT si.*, b.tipo, b.marca, b.modelo, b.estado, u.nombre AS ubicacion_nombre, us.nombre AS usuario_nombre
           FROM software_instalado si JOIN bienes b ON b.id = si.bien_id
           JOIN ubicaciones u ON u.id = b.ubicacion_id
           LEFT JOIN usuarios us ON us.id = si.usuario_id
           WHERE si.software_id = ?
           ORDER BY si.fecha_desinstalacion IS NOT NULL, u.nombre COLLATE NOCASE, si.bien_id, si.id DESC""",
        (software_id,),
    ).fetchall()
    ubicacion_id = request.args.get("ubicacion", type=entero)
    equipos = _equipos_de_ubicacion(ubicacion_id, software_id) if ubicacion_id else []
    return render_template(
        "software/detalle.html", programa=programa, ubicaciones=ubicaciones_activas(), ubicacion_id=ubicacion_id,
        vigentes=[i for i in instalaciones if i["fecha_desinstalacion"] is None],
        historial=[i for i in instalaciones if i["fecha_desinstalacion"] is not None],
        equipos=equipos, hoy=date.today().isoformat(),
    )


def _leer_formulario() -> tuple[dict, list[str]]:
    datos = {
        "nombre": (request.form.get("nombre") or "").strip(),
        "version": texto_o_nulo(request.form.get("version")),
        "tipo_licencia": request.form.get("tipo_licencia", ""),
        "licencias": (request.form.get("licencias") or "").strip(),
        "vence": texto_o_nulo(request.form.get("vence")),
        "clave_o_contrato": texto_o_nulo(request.form.get("clave_o_contrato")),
        "notas": texto_o_nulo(request.form.get("notas")),
    }
    errores = []
    if not datos["nombre"]:
        errores.append("Escribe el nombre del programa.")
    if datos["tipo_licencia"] not in TIPOS_LICENCIA:
        errores.append("Elige el tipo de licencia.")
    if datos["licencias"]:
        try:
            datos["licencias"] = int(datos["licencias"])
            if not 1 <= datos["licencias"] <= 1_000_000:
                raise ValueError
        except ValueError:
            errores.append("El número de licencias debe ser un entero mayor que cero (o vacío si no hay límite).")
    else:
        datos["licencias"] = None
    if not fecha_valida(datos["vence"]):
        errores.append("La fecha de vencimiento no es válida.")
    return datos, errores


def _duplicado(datos: dict, software_id: int | None) -> bool:
    return get_db().execute(
        "SELECT 1 FROM software WHERE nombre = ? COLLATE NOCASE AND IFNULL(version, '') = IFNULL(?, '') AND id != ?",
        (datos["nombre"], datos["version"], software_id or 0),
    ).fetchone() is not None


def _formulario(programa=None):
    datos = dict(programa) if programa else {"nombre": "", "version": "", "tipo_licencia": "", "licencias": "",
                                              "vence": "", "clave_o_contrato": "", "notas": ""}
    if request.method == "POST":
        datos, errores = _leer_formulario()
        if not errores and _duplicado(datos, programa["id"] if programa else None):
            errores.append("Ese programa con esa versión ya está en el catálogo.")
        if errores:
            for error in errores:
                flash(error, "danger")
        else:
            db = get_db()
            momento = ahora()
            if programa is None:
                cursor = db.execute(
                    """INSERT INTO software (nombre, version, tipo_licencia, licencias, vence, clave_o_contrato, notas,
                                             creado_en, actualizado_en)
                       VALUES (:nombre, :version, :tipo_licencia, :licencias, :vence, :clave_o_contrato, :notas,
                               :momento, :momento)""",
                    {**datos, "momento": momento},
                )
                software_id = cursor.lastrowid
                registrar("software.crear", "software", software_id, diferencias({}, datos))
                mensaje = "Programa agregado al catálogo."
            else:
                software_id = programa["id"]
                cambios = diferencias({c: programa[c] for c in datos}, datos)
                db.execute(
                    """UPDATE software SET nombre = :nombre, version = :version, tipo_licencia = :tipo_licencia,
                              licencias = :licencias, vence = :vence, clave_o_contrato = :clave_o_contrato,
                              notas = :notas, actualizado_en = :momento WHERE id = :id""",
                    {**datos, "momento": momento, "id": software_id},
                )
                registrar("software.editar", "software", software_id, cambios)
                mensaje = "Programa actualizado."
            db.commit()
            flash(mensaje, "success")
            return redirect(url_for("software.detalle", software_id=software_id))
    return render_template("software/formulario.html", datos=datos, programa=programa)


@bp.route("/nuevo", methods=["GET", "POST"])
@permiso_requerido("software.gestionar")
def nuevo():
    return _formulario()


@bp.route("/<int:software_id>/editar", methods=["GET", "POST"])
@permiso_requerido("software.gestionar")
def editar(software_id: int):
    return _formulario(obtener_programa(software_id))


@bp.route("/<int:software_id>/activo", methods=["POST"])
@permiso_requerido("software.gestionar")
def cambiar_activo(software_id: int):
    programa = obtener_programa(software_id)
    nuevo = 0 if programa["activo"] else 1
    db = get_db()
    db.execute("UPDATE software SET activo = ?, actualizado_en = ? WHERE id = ?", (nuevo, ahora(), software_id))
    registrar("software.editar", "software", software_id, {"activo": [programa["activo"], nuevo]})
    db.commit()
    flash("Programa reactivado." if nuevo else "Programa desactivado: ya no se ofrece para instalar.", "success")
    return redirect(url_for("software.detalle", software_id=software_id))


@bp.route("/<int:software_id>/instalar", methods=["POST"])
@permiso_requerido("software.gestionar")
def instalar(software_id: int):
    """Instala el programa en los equipos marcados de una ubicación."""
    programa = obtener_programa(software_id)
    ubicacion_id = request.form.get("ubicacion_id", type=entero)
    destino = url_for("software.detalle", software_id=software_id, ubicacion=ubicacion_id)
    if not programa["activo"]:
        flash("El programa está desactivado; reactívalo para instalarlo.", "danger")
        return redirect(destino)
    fecha, error = _fecha_del_formulario()
    validos = {e["id"] for e in _equipos_de_ubicacion(ubicacion_id, software_id)} if ubicacion_id else set()
    marcados = {int(b) for b in request.form.getlist("bienes") if b.isdigit()} & validos
    if error or not marcados:
        flash(error or "Marca al menos un equipo.", "danger")
        return redirect(destino)
    observaciones = texto_o_nulo(request.form.get("observaciones"))
    instalados = sum(_instalar(software_id, b, fecha, observaciones) for b in sorted(marcados))
    get_db().commit()
    flash(f"{programa['nombre']} quedó registrado en {instalados} equipo{'s' if instalados != 1 else ''}.", "success")
    return redirect(destino)


@bp.route("/en-equipo/<int:bien_id>", methods=["POST"])
@permiso_requerido("software.gestionar")
def instalar_en_equipo(bien_id: int):
    """Desde la ficha del equipo: registra un programa instalado."""
    from .inventario import obtener_bien

    bien = obtener_bien(bien_id)
    destino = url_for("inventario.ficha", bien_id=bien_id) + "#software"
    software_id = request.form.get("software_id", type=entero)
    programa = get_db().execute("SELECT * FROM software WHERE id = ? AND activo = 1", (software_id,)).fetchone()
    fecha, error = _fecha_del_formulario()
    if bien["estado"] == "dado_de_baja":
        error = "El equipo está dado de baja."
    elif programa is None:
        error = error or "Elige el programa."
    if error:
        flash(error, "danger")
        return redirect(destino)
    if _instalar(software_id, bien_id, fecha, texto_o_nulo(request.form.get("observaciones"))):
        get_db().commit()
        flash(f"{programa['nombre']} registrado en el equipo.", "success")
    else:
        flash("El equipo ya tiene ese programa.", "warning")
    return redirect(destino)


@bp.route("/instalacion/<int:instalacion_id>/desinstalar", methods=["POST"])
@permiso_requerido("software.gestionar")
def desinstalar(instalacion_id: int):
    db = get_db()
    instalacion = db.execute("SELECT * FROM software_instalado WHERE id = ?", (instalacion_id,)).fetchone()
    if instalacion is None:
        abort(404)
    volver = request.form.get("volver")
    destino = (url_for("inventario.ficha", bien_id=instalacion["bien_id"]) + "#software" if volver == "ficha"
               else url_for("software.detalle", software_id=instalacion["software_id"]))
    if instalacion["fecha_desinstalacion"]:
        flash("Ya estaba desinstalado.", "warning")
        return redirect(destino)
    fecha, error = _fecha_del_formulario()
    if not error and fecha < instalacion["fecha_instalacion"]:
        error = "La fecha de desinstalación no puede ser anterior a la de instalación."
    if error:
        flash(error, "danger")
        return redirect(destino)
    db.execute("UPDATE software_instalado SET fecha_desinstalacion = ? WHERE id = ?", (fecha, instalacion_id))
    registrar("software.desinstalar", "software_instalado", instalacion_id,
              {"software_id": instalacion["software_id"], "bien": folio(instalacion["bien_id"]), "fecha": fecha})
    db.commit()
    flash("Desinstalación registrada; queda en el historial.", "success")
    return redirect(destino)


def puede_gestionar() -> bool:
    return tiene_permiso(g.usuario["rol"], "software.gestionar")


@bp.app_context_processor
def _ayudas():
    return {"programas_para_instalar": lambda: programas() if g.get("usuario") and puede_gestionar() else []}

