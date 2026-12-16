"""Inventario de equipos: alta, edición, búsqueda, ficha, traslados, estados y bajas.

Reglas del módulo (docs/modulos/inventario.md):

* La ubicación y el estado NO se cambian en «Editar»: tienen sus propias acciones
  (Trasladar, Cambiar estado, Dar de baja) para que siempre quede movimiento.
* Un periférico asignado a una PC vive en la misma ubicación que la PC. Si la PC
  se traslada, sus periféricos se trasladan con ella.
* La baja es definitiva y no borra nada. Los periféricos de una PC dada de baja
  quedan sin asignar.
* Cada cambio genera un registro en «movimientos» (historial del bien) y en
  «auditoria» (quién lo capturó), en la misma transacción.
"""

from __future__ import annotations

import re
from datetime import date

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from .acceso import permiso_requerido
from .auditoria import diferencias, registrar
from .catalogos import (
    ESTADOS,
    ESTADOS_OPERATIVOS,
    MOTIVOS_BAJA,
    TIPOS_BIEN,
    TIPOS_CON_ESPECIFICACIONES,
    TIPOS_CON_PERIFERICOS,
    TIPOS_MOVIMIENTO,
    folio,
    id_desde_folio,
)
from .db import get_db
from .ubicaciones import ubicaciones_activas
from .utiles import ahora, entero, fecha_valida, formato_fecha, paginar, texto_o_nulo

bp = Blueprint("inventario", __name__, url_prefix="/inventario")

POR_PAGINA = 50

# Campos que se modifican con «Editar» (ni ubicación ni estado: tienen su propia acción).
CAMPOS_EDITABLES = (
    "tipo",
    "numero_inventario_oficial",
    "marca",
    "modelo",
    "numero_serie",
    "descripcion",
    "responsable_resguardo",
    "fecha_adquisicion",
    "procesador",
    "ram_gb",
    "disco_gb",
    "sistema_operativo",
    "observaciones",
    "asignado_a_id",
)

# Campos de texto libre (se guardan sin espacios sobrantes, o NULL si están vacíos).
_CAMPOS_TEXTO = (
    "numero_inventario_oficial",
    "marca",
    "modelo",
    "numero_serie",
    "descripcion",
    "responsable_resguardo",
    "procesador",
    "sistema_operativo",
    "observaciones",
)

_NUMERO = re.compile(r"^\s*(\d+(?:[.,]\d+)?)\s*(?:gb|g)?\s*$", re.IGNORECASE)


# ---------------------------------------------------------------------------
# Validación y operaciones (las usan las vistas y la importación desde Excel)
# ---------------------------------------------------------------------------

# ¿El bien está ahora en un préstamo sin devolver? (fase 3)
_SQL_PRESTADO = "EXISTS (SELECT 1 FROM prestamo_bienes pb WHERE pb.bien_id = b.id AND pb.pendiente = 1)"

def leer_numero(valor) -> tuple[float | None, bool]:
    """«8», «8 GB», «0,5» -> (8.0, True). Vacío -> (None, True). Inválido -> (None, False)."""
    if valor is None or str(valor).strip() == "":
        return None, True
    if isinstance(valor, (int, float)):
        return (float(valor), True) if valor > 0 else (None, False)
    coincidencia = _NUMERO.match(str(valor))
    if not coincidencia:
        return None, False
    numero = float(coincidencia.group(1).replace(",", "."))
    return (numero, True) if numero > 0 else (None, False)


def obtener_bien(bien_id: int):
    bien = get_db().execute(
        """SELECT b.*, u.nombre AS ubicacion_nombre
           FROM bienes b JOIN ubicaciones u ON u.id = b.ubicacion_id
           WHERE b.id = ?""",
        (bien_id,),
    ).fetchone()
    if bien is None:
        abort(404)
    return bien


def equipos_para_asignar(excluir: int | None = None):
    """PCs y laptops vigentes a las que se puede asignar un periférico."""
    marcadores = ",".join("?" * len(TIPOS_CON_PERIFERICOS))
    return get_db().execute(
        f"""SELECT b.id, b.tipo, b.marca, b.modelo, b.numero_inventario_oficial, u.nombre AS ubicacion_nombre
            FROM bienes b JOIN ubicaciones u ON u.id = b.ubicacion_id
            WHERE b.tipo IN ({marcadores}) AND b.estado != 'dado_de_baja' AND b.id != ?
            ORDER BY u.nombre COLLATE NOCASE, b.id""",
        (*TIPOS_CON_PERIFERICOS, excluir or 0),
    ).fetchall()


def normalizar(datos: dict) -> tuple[dict, list[str]]:
    """Limpia los datos capturados y devuelve (datos limpios, errores de formato)."""
    errores = []
    limpio = dict(datos)
    for campo in _CAMPOS_TEXTO:
        if campo in limpio:
            limpio[campo] = texto_o_nulo(limpio[campo])
    limpio["tipo"] = (limpio.get("tipo") or "").strip()
    limpio["fecha_adquisicion"] = texto_o_nulo(limpio.get("fecha_adquisicion"))
    for campo, nombre in (("ram_gb", "La RAM"), ("disco_gb", "El disco")):
        valor, valido = leer_numero(limpio.get(campo))
        limpio[campo] = valor
        if not valido:
            errores.append(f"{nombre} debe ser un número mayor que cero (en GB).")
    asignado = limpio.get("asignado_a_id")
    try:
        limpio["asignado_a_id"] = entero(asignado) if asignado not in (None, "") else None
    except (TypeError, ValueError):
        limpio["asignado_a_id"] = None
        errores.append("El equipo asignado no es válido.")
    return limpio, errores


def validar(datos: dict, bien_id: int | None = None) -> list[str]:
    """Reglas del negocio sobre datos ya normalizados. Devuelve la lista de errores."""
    errores = []
    db = get_db()
    if datos["tipo"] not in TIPOS_BIEN:
        errores.append("Elige un tipo de bien válido.")
    if not fecha_valida(datos.get("fecha_adquisicion")):
        errores.append("La fecha de adquisición no es válida (usa AAAA-MM-DD).")
    elif datos.get("fecha_adquisicion") and datos["fecha_adquisicion"] > date.today().isoformat():
        errores.append("La fecha de adquisición no puede ser futura.")
    if datos.get("numero_inventario_oficial"):
        repetido = db.execute(
            "SELECT id FROM bienes WHERE numero_inventario_oficial = ? AND id != ?",
            (datos["numero_inventario_oficial"], bien_id or 0),
        ).fetchone()
        if repetido:
            errores.append(
                f"El número de inventario oficial «{datos['numero_inventario_oficial']}» "
                f"ya lo tiene {folio(repetido['id'])}."
            )
    if not any(datos.get(c) for c in ("marca", "modelo", "descripcion", "numero_inventario_oficial", "numero_serie")):
        errores.append("Captura al menos marca, modelo, descripción, número de serie o número oficial.")
    asignado = datos.get("asignado_a_id")
    if asignado is not None:
        if datos["tipo"] in TIPOS_CON_PERIFERICOS:
            errores.append("Una computadora no se puede asignar a otra computadora.")
        elif asignado == bien_id:
            errores.append("Un bien no se puede asignar a sí mismo.")
        else:
            destino = db.execute("SELECT tipo, estado FROM bienes WHERE id = ?", (asignado,)).fetchone()
            if destino is None or destino["tipo"] not in TIPOS_CON_PERIFERICOS or destino["estado"] == "dado_de_baja":
                errores.append("Solo se puede asignar a una computadora o laptop vigente.")
    return errores


def _movimiento(bien_id: int, tipo: str, **campos) -> None:
    """Agrega una entrada al historial del bien. No hace commit."""
    columnas = ["bien_id", "fecha", "tipo", "usuario_id", *campos.keys()]
    valores = [bien_id, ahora(), tipo, g.usuario["id"] if g.get("usuario") else None, *campos.values()]
    get_db().execute(
        f"INSERT INTO movimientos ({', '.join(columnas)}) VALUES ({', '.join('?' * len(valores))})",
        valores,
    )


def insertar_bien(datos: dict, origen: str = "captura") -> int:
    """Da de alta un bien (datos ya validados). Registra movimiento y auditoría. No hace commit.

    Si el bien está asignado a una PC, toma la ubicación de esa PC.
    """
    db = get_db()
    if datos.get("asignado_a_id"):
        datos["ubicacion_id"] = db.execute(
            "SELECT ubicacion_id FROM bienes WHERE id = ?", (datos["asignado_a_id"],)
        ).fetchone()[0]
    momento = ahora()
    columnas = [*CAMPOS_EDITABLES, "ubicacion_id", "estado", "creado_en", "actualizado_en"]
    valores = [datos.get(c) for c in CAMPOS_EDITABLES] + [datos["ubicacion_id"], datos["estado"], momento, momento]
    cursor = db.execute(
        f"INSERT INTO bienes ({', '.join(columnas)}) VALUES ({', '.join('?' * len(valores))})", valores
    )
    bien_id = cursor.lastrowid
    _movimiento(
        bien_id, "alta",
        ubicacion_destino_id=datos["ubicacion_id"],
        estado_nuevo=datos["estado"],
        asignado_nuevo_id=datos.get("asignado_a_id"),
        observaciones="Importado desde Excel" if origen == "excel" else None,
    )
    registrar("bien.crear", "bienes", bien_id,
              diferencias({}, {c: datos.get(c) for c in columnas if c not in ("creado_en", "actualizado_en")}))
    return bien_id


def trasladar(bien, destino_id: int, responsable: str | None, observaciones: str | None,
              con_perifericos: bool = True, conservar_asignacion: bool = False) -> int:
    """Mueve un bien a otra ubicación. Devuelve cuántos bienes se movieron. No hace commit.

    * Si es una PC, sus periféricos vigentes se mueven con ella.
    * Si es un periférico asignado, queda sin asignar (la PC se queda donde estaba).
    """
    db = get_db()
    momento = ahora()
    movidos = [bien]
    if con_perifericos and bien["tipo"] in TIPOS_CON_PERIFERICOS:
        movidos += db.execute(
            "SELECT * FROM bienes WHERE asignado_a_id = ? AND estado != 'dado_de_baja' AND ubicacion_id != ?",
            (bien["id"], destino_id),
        ).fetchall()
    for movido in movidos:
        nota = observaciones
        if movido["id"] != bien["id"]:
            nota = f"Se trasladó junto con {folio(bien['id'])}" + (f". {observaciones}" if observaciones else "")
        db.execute("UPDATE bienes SET ubicacion_id = ?, actualizado_en = ? WHERE id = ?",
                   (destino_id, momento, movido["id"]))
        _movimiento(movido["id"], "traslado", ubicacion_origen_id=movido["ubicacion_id"],
                    ubicacion_destino_id=destino_id, responsable=responsable, observaciones=nota)
        registrar("bien.trasladar", "bienes", movido["id"],
                  {"ubicacion_id": [movido["ubicacion_id"], destino_id]})
    if bien["asignado_a_id"] and not conservar_asignacion:
        _desasignar(bien, "Se trasladó a otra ubicación que su equipo")
    return len(movidos)


def cambiar_estado_bien(bien, nuevo_estado: str, observaciones: str | None) -> bool:
    """Cambia el estado operativo de un bien con su movimiento y auditoría. No hace commit.

    Devuelve False (sin hacer nada) si el estado es el mismo o si el bien está dado de baja.
    La usan la ficha («Cambiar estado») y los reportes de falla.
    """
    if bien["estado"] in (nuevo_estado, "dado_de_baja") or nuevo_estado not in ESTADOS_OPERATIVOS:
        return False
    get_db().execute("UPDATE bienes SET estado = ?, actualizado_en = ? WHERE id = ?",
                     (nuevo_estado, ahora(), bien["id"]))
    _movimiento(bien["id"], "cambio_estado", estado_anterior=bien["estado"], estado_nuevo=nuevo_estado,
                observaciones=observaciones)
    registrar("bien.cambiar_estado", "bienes", bien["id"], {"estado": [bien["estado"], nuevo_estado]})
    return True


def _desasignar(bien, motivo: str) -> None:
    get_db().execute("UPDATE bienes SET asignado_a_id = NULL, actualizado_en = ? WHERE id = ?", (ahora(), bien["id"]))
    _movimiento(bien["id"], "asignacion", asignado_anterior_id=bien["asignado_a_id"], observaciones=motivo)
    registrar("bien.editar", "bienes", bien["id"], {"asignado_a_id": [bien["asignado_a_id"], None]})


# ---------------------------------------------------------------------------
# Vistas
# ---------------------------------------------------------------------------

def filtros_de_lista(args) -> tuple[dict, str, list]:
    """Filtros de la lista del inventario -> (filtros, WHERE, parámetros). Los usa también la exportación."""
    filtros = {
        "q": args.get("q", "").strip(),
        "tipo": args.get("tipo", ""),
        "estado": args.get("estado", ""),
        "ubicacion": args.get("ubicacion", type=entero),
    }
    condiciones, parametros = [], []
    if filtros["q"]:
        patron = f"%{filtros['q']}%"
        texto = " OR ".join(
            f"b.{c} LIKE ?" for c in
            ("numero_inventario_oficial", "numero_serie", "marca", "modelo", "descripcion",
             "responsable_resguardo", "procesador", "observaciones")
        )
        parametros += [patron] * 8
        id_folio = id_desde_folio(filtros["q"])
        if id_folio is not None:
            texto += " OR b.id = ?"
            parametros.append(id_folio)
        condiciones.append(f"({texto})")
    if filtros["tipo"] in TIPOS_BIEN:
        condiciones.append("b.tipo = ?")
        parametros.append(filtros["tipo"])
    if filtros["estado"] in ESTADOS:
        condiciones.append("b.estado = ?")
        parametros.append(filtros["estado"])
    elif filtros["estado"] == "prestados":
        condiciones.append(_SQL_PRESTADO)
    elif filtros["estado"] != "todos":
        # Por defecto no se muestran las bajas.
        condiciones.append("b.estado != 'dado_de_baja'")
    if filtros["ubicacion"]:
        condiciones.append("b.ubicacion_id = ?")
        parametros.append(filtros["ubicacion"])
    where = ("WHERE " + " AND ".join(condiciones)) if condiciones else ""
    return filtros, where, parametros


_SQL_LISTA = f"""SELECT b.*, u.nombre AS ubicacion_nombre, {_SQL_PRESTADO} AS prestado
                 FROM bienes b JOIN ubicaciones u ON u.id = b.ubicacion_id"""
_ORDEN_LISTA = "ORDER BY u.nombre COLLATE NOCASE, b.tipo, b.id"


@bp.route("/")
@permiso_requerido("inventario.ver")
def lista():
    filtros, where, parametros = filtros_de_lista(request.args)
    db = get_db()
    total = db.execute(f"SELECT COUNT(*) FROM bienes b {where}", parametros).fetchone()[0]
    pagina, paginas, desplazamiento = paginar(total, request.args.get("pagina", 1, type=entero), POR_PAGINA)
    bienes = db.execute(f"{_SQL_LISTA} {where} {_ORDEN_LISTA} LIMIT ? OFFSET ?",
                        [*parametros, POR_PAGINA, desplazamiento]).fetchall()
    todas_ubicaciones = db.execute(
        "SELECT id, nombre FROM ubicaciones ORDER BY activo DESC, nombre COLLATE NOCASE"
    ).fetchall()
    return render_template(
        "inventario/lista.html", bienes=bienes, filtros=filtros, ubicaciones=todas_ubicaciones,
        pagina=pagina, paginas=paginas, total=total,
    )


@bp.route("/exportar/<formato>")
@permiso_requerido("inventario.ver")
def exportar(formato: str):
    """La lista con los mismos filtros, en Excel o PDF (fase 5)."""
    from . import exportar as exp  # import aquí: el módulo de exportación solo se carga al usarlo
    from .preventivo import ultimo_antivirus

    filtros, where, parametros = filtros_de_lista(request.args)
    db = get_db()
    bienes = db.execute(f"{_SQL_LISTA} {where} {_ORDEN_LISTA}", parametros).fetchall()
    antivirus = ultimo_antivirus()
    columnas = [
        exp.Columna("Folio", lambda b: folio(b["id"]), 10),
        exp.Columna("No. oficial", lambda b: b["numero_inventario_oficial"], 14),
        exp.Columna("Tipo", lambda b: TIPOS_BIEN.get(b["tipo"], b["tipo"]), 18),
        exp.Columna("Marca", lambda b: b["marca"], 12),
        exp.Columna("Modelo", lambda b: b["modelo"], 16),
        exp.Columna("No. de serie", lambda b: b["numero_serie"], 16),
        exp.Columna("Descripción", lambda b: b["descripcion"], 30, pdf=False),
        exp.Columna("Ubicación", lambda b: b["ubicacion_nombre"], 18, pdf=not filtros["ubicacion"]),
        exp.Columna("Pertenece a", lambda b: folio(b["asignado_a_id"]) if b["asignado_a_id"] else "", 11, pdf=False),
        exp.Columna("Responsable", lambda b: b["responsable_resguardo"], 18),
        exp.Columna("Estado", lambda b: ESTADOS[b["estado"]] + (" (prestado)" if b["prestado"] else ""), 13),
        exp.Columna("Adquisición", lambda b: formato_fecha(b["fecha_adquisicion"]), 11, pdf=False),
        exp.Columna("Procesador", lambda b: b["procesador"], 16, pdf=False),
        exp.Columna("RAM (GB)", lambda b: b["ram_gb"], 9, pdf=False),
        exp.Columna("Disco (GB)", lambda b: b["disco_gb"], 9, pdf=False),
        exp.Columna("Sistema operativo", lambda b: b["sistema_operativo"], 16, pdf=False),
        exp.Columna("Último antivirus", lambda b: formato_fecha(antivirus.get(b["id"])), 11, pdf=False),
        exp.Columna("Observaciones", lambda b: b["observaciones"], 30, pdf=False),
        exp.Columna("Fecha de baja", lambda b: formato_fecha(b["fecha_baja"]), 11, pdf=False),
        exp.Columna("Motivo de baja", lambda b: MOTIVOS_BAJA.get(b["motivo_baja"], b["motivo_baja"]), 16, pdf=False),
    ]
    detalle, firmas = _descripcion_filtros(filtros), None
    if filtros["ubicacion"]:
        # Inventario de un laboratorio impreso: lleva firmas de entrega y recepción.
        firmas = ["Entrega (encargado del inventario)", "Recibe (responsable de la ubicación)"]
    return exp.respuesta(formato, "inventario", "Inventario de equipos", columnas, bienes,
                         detalle=detalle, firmas=firmas)


def _descripcion_filtros(filtros: dict) -> str:
    partes = []
    if filtros["ubicacion"]:
        fila = get_db().execute("SELECT nombre FROM ubicaciones WHERE id = ?", (filtros["ubicacion"],)).fetchone()
        partes.append(fila["nombre"] if fila else "")
    if filtros["tipo"] in TIPOS_BIEN:
        partes.append(TIPOS_BIEN[filtros["tipo"]])
    if filtros["estado"] in ESTADOS:
        partes.append(ESTADOS[filtros["estado"]])
    elif filtros["estado"] == "prestados":
        partes.append("Prestados")
    elif filtros["estado"] == "todos":
        partes.append("Incluye bajas")
    else:
        partes.append("Vigentes (sin bajas)")
    if filtros["q"]:
        partes.append(f"Búsqueda: «{filtros['q']}»")
    return " · ".join(p for p in partes if p)


@bp.route("/nuevo", methods=["GET", "POST"])
@permiso_requerido("inventario.editar")
def nuevo():
    ubicaciones = ubicaciones_activas()
    datos = {c: None for c in CAMPOS_EDITABLES}
    datos.update(tipo="pc", estado="funciona", ubicacion_id=request.args.get("ubicacion", type=entero))

    copiar = request.args.get("copiar", type=entero)
    if request.method == "GET" and copiar:
        # «Guardar y capturar otro igual»: se copian los datos comunes, no los que identifican al bien.
        origen = obtener_bien(copiar)
        for campo in CAMPOS_EDITABLES:
            if campo not in ("numero_inventario_oficial", "numero_serie", "asignado_a_id", "observaciones"):
                datos[campo] = origen[campo]
        datos.update(ubicacion_id=origen["ubicacion_id"], estado=origen["estado"]
                     if origen["estado"] in ESTADOS_OPERATIVOS else "funciona")

    if request.method == "POST":
        crudos = {c: request.form.get(c) for c in CAMPOS_EDITABLES}
        datos, errores = normalizar(crudos)
        datos["ubicacion_id"] = request.form.get("ubicacion_id", type=entero)
        datos["estado"] = request.form.get("estado", "")
        errores += validar(datos)
        if datos["estado"] not in ESTADOS_OPERATIVOS:
            errores.append("Elige un estado válido.")
        if not datos.get("asignado_a_id") and datos["ubicacion_id"] not in {u["id"] for u in ubicaciones}:
            errores.append("Elige una ubicación.")
        if errores:
            for error in errores:
                flash(error, "danger")
        else:
            bien_id = insertar_bien(datos)
            get_db().commit()
            flash(f"Bien {folio(bien_id)} dado de alta.", "success")
            if request.form.get("otro"):
                return redirect(url_for("inventario.nuevo", copiar=bien_id))
            return redirect(url_for("inventario.ficha", bien_id=bien_id))

    return render_template(
        "inventario/formulario.html", datos=datos, nuevo=True, ubicaciones=ubicaciones,
        equipos=equipos_para_asignar(), copiando=copiar,
    )


@bp.route("/<int:bien_id>")
@permiso_requerido("inventario.ver")
def ficha(bien_id: int):
    db = get_db()
    bien = obtener_bien(bien_id)
    perifericos = db.execute(
        "SELECT * FROM bienes WHERE asignado_a_id = ? AND estado != 'dado_de_baja' ORDER BY tipo, id", (bien_id,)
    ).fetchall()
    equipo = obtener_bien(bien["asignado_a_id"]) if bien["asignado_a_id"] else None
    movimientos = db.execute(
        """SELECT m.*, uo.nombre AS origen_nombre, ud.nombre AS destino_nombre, us.nombre AS usuario_nombre
           FROM movimientos m
           LEFT JOIN ubicaciones uo ON uo.id = m.ubicacion_origen_id
           LEFT JOIN ubicaciones ud ON ud.id = m.ubicacion_destino_id
           LEFT JOIN usuarios us ON us.id = m.usuario_id
           WHERE m.bien_id = ?
           ORDER BY m.id DESC""",
        (bien_id,),
    ).fetchall()
    fallas = db.execute(
        """SELECT * FROM fallas WHERE bien_id = ?
           ORDER BY estado IN ('resuelta', 'cancelada'), id DESC""",
        (bien_id,),
    ).fetchall()
    mantenimientos = db.execute(
        """SELECT m.*, f.anio AS falla_anio, f.numero AS falla_numero
           FROM mantenimientos m LEFT JOIN fallas f ON f.id = m.falla_id
           WHERE m.bien_id = ? ORDER BY m.fecha DESC, m.id DESC""",
        (bien_id,),
    ).fetchall()
    prestamos = db.execute(
        """SELECT p.*, pb.fecha_devolucion, pb.condicion_devolucion, pb.pendiente
           FROM prestamo_bienes pb JOIN prestamos p ON p.id = pb.prestamo_id
           WHERE pb.bien_id = ? ORDER BY p.id DESC""",
        (bien_id,),
    ).fetchall()
    from .prestamos import con_calculos as calculos_prestamo  # import aquí para evitar import circular
    prestamos = [calculos_prestamo(p) for p in prestamos]
    prestado = next((p for p in prestamos if p["pendiente"]), None)
    from .preventivo import preventivo_de_bien  # import aquí para evitar import circular
    from .software import software_de_bien
    return render_template(
        "inventario/ficha.html", bien=bien, perifericos=perifericos, equipo=equipo,
        movimientos=movimientos, ubicaciones=ubicaciones_activas(), fallas=fallas, mantenimientos=mantenimientos,
        prestamos=prestamos, prestado=prestado, preventivo=preventivo_de_bien(bien),
        software=software_de_bien(bien_id), es_computadora=bien["tipo"] in TIPOS_CON_ESPECIFICACIONES,
        # Marcado con falla pero sin reporte pendiente (p. ej. importado así desde Excel).
        falla_sin_reporte=bien["estado"] in ("con_falla", "fuera_de_servicio")
        and not any(f["estado"] in ("abierta", "en_proceso") for f in fallas),
    )


@bp.route("/<int:bien_id>/hoja")
@permiso_requerido("inventario.ver")
def hoja(bien_id: int):
    """Hoja del equipo para imprimir: datos, periféricos, fallas y mantenimiento, con firmas."""
    db = get_db()
    bien = obtener_bien(bien_id)
    return render_template(
        "inventario/hoja.html", bien=bien,
        equipo=obtener_bien(bien["asignado_a_id"]) if bien["asignado_a_id"] else None,
        perifericos=db.execute("SELECT * FROM bienes WHERE asignado_a_id = ? AND estado != 'dado_de_baja' ORDER BY tipo, id",
                               (bien_id,)).fetchall(),
        fallas=db.execute("SELECT * FROM fallas WHERE bien_id = ? ORDER BY id DESC", (bien_id,)).fetchall(),
        mantenimientos=db.execute("SELECT * FROM mantenimientos WHERE bien_id = ? ORDER BY fecha DESC, id DESC",
                                  (bien_id,)).fetchall(),
        es_computadora=bien["tipo"] in TIPOS_CON_ESPECIFICACIONES, impreso=ahora(),
    )


@bp.route("/<int:bien_id>/editar", methods=["GET", "POST"])
@permiso_requerido("inventario.editar")
def editar(bien_id: int):
    bien = obtener_bien(bien_id)
    if bien["estado"] == "dado_de_baja":
        flash("Un bien dado de baja ya no se puede editar.", "warning")
        return redirect(url_for("inventario.ficha", bien_id=bien_id))
    antes = {c: bien[c] for c in CAMPOS_EDITABLES}
    datos = dict(antes)
    db = get_db()
    tiene_perifericos = db.execute(
        "SELECT 1 FROM bienes WHERE asignado_a_id = ? AND estado != 'dado_de_baja'", (bien_id,)
    ).fetchone() is not None

    if request.method == "POST":
        datos, errores = normalizar({c: request.form.get(c) for c in CAMPOS_EDITABLES})
        errores += validar(datos, bien_id)
        if tiene_perifericos and datos["tipo"] not in TIPOS_CON_PERIFERICOS:
            errores.append("Este equipo tiene periféricos asignados: no puede dejar de ser computadora.")
        if errores:
            for error in errores:
                flash(error, "danger")
        else:
            cambios = diferencias(antes, datos)
            if not cambios:
                flash("No hubo cambios.", "info")
                return redirect(url_for("inventario.ficha", bien_id=bien_id))
            asignacion = cambios.pop("asignado_a_id", None)
            if cambios:
                asignaciones = ", ".join(f"{c} = ?" for c in cambios)
                db.execute(f"UPDATE bienes SET {asignaciones}, actualizado_en = ? WHERE id = ?",
                           [datos[c] for c in cambios] + [ahora(), bien_id])
                registrar("bien.editar", "bienes", bien_id, cambios)
            if asignacion:
                nuevo_equipo = datos["asignado_a_id"]
                db.execute("UPDATE bienes SET asignado_a_id = ?, actualizado_en = ? WHERE id = ?",
                           (nuevo_equipo, ahora(), bien_id))
                _movimiento(bien_id, "asignacion", asignado_anterior_id=antes["asignado_a_id"],
                            asignado_nuevo_id=nuevo_equipo)
                registrar("bien.editar", "bienes", bien_id, {"asignado_a_id": asignacion})
                if nuevo_equipo:
                    # El periférico va donde está su equipo.
                    destino = db.execute("SELECT ubicacion_id FROM bienes WHERE id = ?", (nuevo_equipo,)).fetchone()[0]
                    if destino != bien["ubicacion_id"]:
                        trasladar(obtener_bien(bien_id), destino, None, f"Se asignó a {folio(nuevo_equipo)}",
                                  con_perifericos=False, conservar_asignacion=True)
            db.commit()
            flash("Cambios guardados.", "success")
            return redirect(url_for("inventario.ficha", bien_id=bien_id))

    return render_template(
        "inventario/formulario.html", datos=datos, nuevo=False, bien=bien,
        equipos=equipos_para_asignar(excluir=bien_id), ubicaciones=[], copiando=None,
    )


@bp.route("/<int:bien_id>/trasladar", methods=["POST"])
@permiso_requerido("inventario.editar")
def accion_trasladar(bien_id: int):
    bien = obtener_bien(bien_id)
    destino = request.form.get("ubicacion_id", type=entero)
    error = None
    if bien["estado"] == "dado_de_baja":
        error = "Un bien dado de baja no se puede trasladar."
    elif destino not in {u["id"] for u in ubicaciones_activas()}:
        error = "Elige una ubicación de destino."
    elif destino == bien["ubicacion_id"]:
        error = "El bien ya está en esa ubicación."
    if error:
        flash(error, "danger")
    else:
        movidos = trasladar(bien, destino, texto_o_nulo(request.form.get("responsable")),
                            texto_o_nulo(request.form.get("observaciones")))
        get_db().commit()
        extra = f" junto con {movidos - 1} periférico(s)" if movidos > 1 else ""
        flash(f"{folio(bien_id)} trasladado{extra}.", "success")
    return redirect(url_for("inventario.ficha", bien_id=bien_id))


@bp.route("/<int:bien_id>/estado", methods=["POST"])
@permiso_requerido("inventario.editar")
def cambiar_estado(bien_id: int):
    bien = obtener_bien(bien_id)
    nuevo_estado = request.form.get("estado", "")
    if bien["estado"] == "dado_de_baja":
        flash("Un bien dado de baja no puede cambiar de estado.", "danger")
    elif nuevo_estado not in ESTADOS_OPERATIVOS:
        flash("Elige un estado válido.", "danger")
    elif nuevo_estado == bien["estado"]:
        flash("El bien ya tiene ese estado.", "info")
    else:
        cambiar_estado_bien(bien, nuevo_estado, texto_o_nulo(request.form.get("observaciones")))
        get_db().commit()
        flash(f"Estado actualizado a «{ESTADOS[nuevo_estado]}».", "success")
    return redirect(url_for("inventario.ficha", bien_id=bien_id))


@bp.route("/<int:bien_id>/baja", methods=["POST"])
@permiso_requerido("inventario.editar")
def dar_de_baja(bien_id: int):
    bien = obtener_bien(bien_id)
    motivo = request.form.get("motivo", "")
    fecha_baja = texto_o_nulo(request.form.get("fecha_baja")) or date.today().isoformat()
    detalle = texto_o_nulo(request.form.get("observaciones"))
    error = None
    if bien["estado"] == "dado_de_baja":
        error = "El bien ya está dado de baja."
    elif motivo not in MOTIVOS_BAJA:
        error = "Elige el motivo de la baja."
    elif not fecha_valida(fecha_baja) or fecha_baja > date.today().isoformat():
        error = "La fecha de baja no es válida."
    elif motivo == "otro" and not detalle:
        error = "Si el motivo es «Otro», explica cuál en las observaciones."
    elif get_db().execute(f"SELECT {_SQL_PRESTADO} FROM bienes b WHERE b.id = ?", (bien_id,)).fetchone()[0]:
        error = "El bien está prestado: registra primero su devolución (o cancela el préstamo)."
    if error:
        flash(error, "danger")
        return redirect(url_for("inventario.ficha", bien_id=bien_id))

    db = get_db()
    texto_motivo = MOTIVOS_BAJA[motivo] + (f": {detalle}" if detalle else "")
    # Las fallas pendientes del bien se cancelan: ya no se van a atender.
    from .fallas import cancelar_pendientes_por_baja  # import aquí para evitar import circular
    canceladas = cancelar_pendientes_por_baja(bien_id)
    # Los periféricos de una PC dada de baja quedan libres.
    for periferico in db.execute(
        "SELECT * FROM bienes WHERE asignado_a_id = ? AND estado != 'dado_de_baja'", (bien_id,)
    ).fetchall():
        _desasignar(periferico, f"Su equipo {folio(bien_id)} se dio de baja")
    if bien["asignado_a_id"]:
        _desasignar(bien, "Se dio de baja")
    db.execute(
        "UPDATE bienes SET estado = 'dado_de_baja', motivo_baja = ?, fecha_baja = ?, actualizado_en = ? WHERE id = ?",
        (texto_motivo, fecha_baja, ahora(), bien_id),
    )
    _movimiento(bien_id, "baja", estado_anterior=bien["estado"], estado_nuevo="dado_de_baja",
                responsable=texto_o_nulo(request.form.get("responsable")), observaciones=texto_motivo)
    registrar("bien.baja", "bienes", bien_id,
              {"estado": [bien["estado"], "dado_de_baja"], "motivo_baja": [None, texto_motivo],
               "fecha_baja": [None, fecha_baja]})
    db.commit()
    flash(f"{folio(bien_id)} dado de baja. Su historial se conserva."
          + (f" Se cancelaron {canceladas} falla(s) pendiente(s)." if canceladas else ""), "success")
    return redirect(url_for("inventario.ficha", bien_id=bien_id))


@bp.app_context_processor
def _catalogos_en_plantillas():
    return {
        "TIPOS_BIEN": TIPOS_BIEN,
        "TIPOS_MOVIMIENTO": TIPOS_MOVIMIENTO,
        "TIPOS_CON_ESPECIFICACIONES": TIPOS_CON_ESPECIFICACIONES,
        "TIPOS_CON_PERIFERICOS": TIPOS_CON_PERIFERICOS,
        "ESTADOS_OPERATIVOS": ESTADOS_OPERATIVOS,
        "MOTIVOS_BAJA": MOTIVOS_BAJA,
    }
