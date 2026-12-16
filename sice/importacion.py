"""Importación inicial del inventario desde Excel (.xlsx).

Flujo en tres pasos:
  1. Descargar la plantilla (o usar un Excel propio con encabezados parecidos).
  2. Subir el archivo: se revisa fila por fila y se muestra una vista previa
     con los errores. Todavía no se guarda nada.
  3. Confirmar: se importan TODAS las filas o ninguna (una sola transacción).

Mientras no tengamos el formato real del plantel, se reconocen encabezados
con distintos nombres («No. de inventario», «Serie», «Área»…) y se busca la
fila de encabezados en las primeras 10 filas, porque los formatos suelen tener
títulos arriba. Ver docs/modulos/inventario.md § Importación.
"""

from __future__ import annotations

import io
import re
import secrets
import unicodedata
import zipfile
from datetime import date, datetime
from pathlib import Path

from flask import (
    Blueprint,
    current_app,
    flash,
    g,
    redirect,
    render_template,
    request,
    send_file,
    url_for,
)
from openpyxl import Workbook, load_workbook
from openpyxl.comments import Comment
from openpyxl.styles import Font, PatternFill
from openpyxl.utils.exceptions import InvalidFileException
from openpyxl.worksheet.datavalidation import DataValidation

from .acceso import permiso_requerido
from .auditoria import registrar
from .catalogos import (ESTADOS, ESTADOS_OPERATIVOS, TIPOS_BIEN, TIPOS_CON_PERIFERICOS, TIPOS_UBICACION, folio,
                        id_desde_folio)
from .db import get_db
from .fallas import crear_falla
from .inventario import insertar_bien, normalizar, validar
from .ubicaciones import crear_ubicacion

bp = Blueprint("importacion", __name__, url_prefix="/inventario/importar")

MAX_FILAS = 5000

# (campo, encabezado en la plantilla, obligatorio, ayuda)
COLUMNAS = [
    ("tipo", "Tipo", True, "Uno de la lista (hoja «Catálogos»)"),
    ("ubicacion", "Ubicación", True, "Laboratorio u oficina. Si no existe, se crea"),
    ("numero_inventario_oficial", "No. inventario oficial", False, "Como aparece en el resguardo; no se puede repetir"),
    ("marca", "Marca", False, ""),
    ("modelo", "Modelo", False, ""),
    ("numero_serie", "No. de serie", False, ""),
    ("descripcion", "Descripción", False, "Ej. «PC lugar 5», «Proyector Epson aula 3»"),
    ("responsable_resguardo", "Responsable del resguardo", False, "Persona que firma el resguardo"),
    ("estado", "Estado", False, "Funciona / Con falla / Fuera de servicio. Vacío = Funciona"),
    ("fecha_adquisicion", "Fecha de adquisición", False, "dd/mm/aaaa, o solo el año"),
    ("procesador", "Procesador", False, "Solo computadoras"),
    ("ram_gb", "RAM (GB)", False, "Solo computadoras. Número: 4, 8, 16"),
    ("disco_gb", "Disco (GB)", False, "Solo computadoras. Número: 256, 500, 1000"),
    ("sistema_operativo", "Sistema operativo", False, "Solo computadoras"),
    ("pertenece_a", "Pertenece a (computadora)", False,
     "Solo periféricos (monitor, teclado, mouse…): No. inventario oficial, No. de serie o descripción de su "
     "computadora en este archivo, o su folio EQ-00042 si ya está en el SICE. Toma la ubicación de esa computadora"),
    ("observaciones", "Observaciones", False, ""),
]

# Nombres alternativos de encabezados (ya normalizados: minúsculas, sin acentos ni símbolos).
ALIAS = {
    "tipo": ["tipo", "tipodebien", "tipodeequipo", "categoria", "clase"],
    "ubicacion": ["ubicacion", "area", "lugar", "laboratorio", "departamento", "espacio"],
    "numero_inventario_oficial": [
        "noinventariooficial", "numeroinventariooficial", "noinventario", "numinventario", "nodeinventario",
        "numdeinventario", "nodeinv", "noinventariooficial", "numerodeinventariooficial", "nodeinventariooficial",
        "numerodeinventario", "inventario", "noinv", "folioinventario", "clavedeinventario", "numeroinventario",
    ],
    "marca": ["marca", "fabricante"],
    "modelo": ["modelo"],
    "numero_serie": ["nodeserie", "numerodeserie", "noserie", "serie", "numserie", "numdeserie", "ns", "sn", "serial"],
    "descripcion": ["descripcion", "nombre", "articulo", "bien", "equipo", "concepto"],
    "responsable_resguardo": ["responsabledelresguardo", "responsable", "resguardo", "resguardante", "usuarioresguardante"],
    "estado": ["estado", "condicion", "estadofisico", "situacion"],
    "fecha_adquisicion": ["fechadeadquisicion", "fechaadquisicion", "adquisicion", "fechadecompra", "fechacompra", "fecha", "ano", "anodeadquisicion"],
    "procesador": ["procesador", "cpu"],
    "ram_gb": ["ramgb", "ram", "memoria", "memoriaram"],
    "disco_gb": ["discogb", "disco", "discoduro", "almacenamiento", "hdd", "ssd"],
    "sistema_operativo": ["sistemaoperativo", "so", "os"],
    # «Computadora» sola no: en muchos formatos es el nombre del propio equipo.
    "pertenece_a": ["perteneceacomputadora", "pertenecea", "perteneceala", "pertenece", "asignadoa", "asignadoala",
                    "asignadoacomputadora", "computadoraasignada", "pcasignada", "conectadoa", "equipoalquepertenece"],
    "observaciones": ["observaciones", "notas", "comentarios", "obs"],
}


def normalizar_texto(texto) -> str:
    """«No. de Inventario» -> «nodeinventario»."""
    texto = unicodedata.normalize("NFKD", str(texto or "")).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", texto.lower())


_ALIAS_INVERSO = {alias: campo for campo, lista in ALIAS.items() for alias in lista}
_TIPOS_POR_TEXTO = {normalizar_texto(k): k for k in TIPOS_BIEN} | {normalizar_texto(v): k for k, v in TIPOS_BIEN.items()}
_TIPOS_POR_TEXTO |= {"computadora": "pc", "cpu": "pc", "pcdeescritorio": "pc", "computadoradeescritorio": "pc",
                     "nobreak": "no_break", "regulador": "no_break", "ups": "no_break", "switch": "red",
                     "router": "red", "impresora": "impresora", "multifuncional": "impresora", "tv": "pantalla",
                     "television": "pantalla", "bocina": "bocinas", "webcam": "camara", "portatil": "laptop"}
_ESTADOS_POR_TEXTO = {normalizar_texto(k): k for k in ESTADOS_OPERATIVOS} | {
    normalizar_texto(ESTADOS[k]): k for k in ESTADOS_OPERATIVOS
} | {"bueno": "funciona", "bien": "funciona", "ok": "funciona", "regular": "con_falla", "malo": "fuera_de_servicio",
     "danado": "fuera_de_servicio", "descompuesto": "fuera_de_servicio", "confallas": "con_falla"}


def tipo_ubicacion_probable(nombre: str) -> str:
    """Adivina el tipo de una ubicación nueva por su nombre."""
    texto = normalizar_texto(nombre)
    for pista, tipo in (("lab", "laboratorio"), ("centrodecomputo", "laboratorio"), ("oficina", "oficina"),
                        ("direccion", "oficina"), ("subdireccion", "oficina"), ("control", "oficina"),
                        ("bodega", "bodega"), ("almacen", "bodega"), ("aula", "aula"), ("salon", "aula")):
        if pista in texto:
            return tipo
    return "otro"


def leer_fecha(valor) -> tuple[str | None, bool]:
    """Celda de Excel -> («AAAA-MM-DD», válida). Acepta fecha de Excel, dd/mm/aaaa, aaaa-mm-dd o solo el año."""
    if valor is None or str(valor).strip() == "":
        return None, True
    if isinstance(valor, datetime):
        return valor.date().isoformat(), True
    if isinstance(valor, date):
        return valor.isoformat(), True
    texto = str(valor).strip()
    if re.fullmatch(r"(19|20)\d{2}(\.0)?", texto):
        return f"{texto[:4]}-01-01", True
    for formato in ("%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d", "%d/%m/%y"):
        try:
            return datetime.strptime(texto, formato).date().isoformat(), True
        except ValueError:
            continue
    return None, False


def _texto_celda(valor) -> str | None:
    if valor is None:
        return None
    if isinstance(valor, float) and valor.is_integer():
        valor = int(valor)  # «12345.0» -> «12345» (números de inventario o serie)
    texto = str(valor).strip()
    return texto or None


def analizar(ruta: Path) -> dict:
    """Lee el Excel y devuelve el resultado de la revisión, sin guardar nada.

    {"filas": [...], "errores_generales": [...], "ubicaciones_nuevas": [...], "columnas": {...}}
    """
    resultado = {"filas": [], "errores_generales": [], "ubicaciones_nuevas": [], "columnas": {}, "ignoradas": []}
    try:
        libro = load_workbook(ruta, read_only=True, data_only=True)
    except (InvalidFileException, zipfile.BadZipFile, OSError, KeyError, ValueError):
        resultado["errores_generales"].append("No se pudo leer el archivo. Debe ser un Excel .xlsx (no .xls ni .csv).")
        return resultado
    try:
        hoja = libro.worksheets[0]
        filas = list(hoja.iter_rows(values_only=True, max_row=MAX_FILAS + 11))
    finally:
        libro.close()

    # Buscar la fila de encabezados en las primeras 10 filas.
    fila_encabezado, columnas = None, {}
    for indice, fila in enumerate(filas[:10]):
        encontradas = {}
        for posicion, celda in enumerate(fila or ()):
            campo = _ALIAS_INVERSO.get(normalizar_texto(celda))
            if campo and campo not in encontradas.values():
                encontradas[posicion] = campo
        if len(encontradas) >= 2 and len(encontradas) > len(columnas):
            fila_encabezado, columnas = indice, encontradas
    if fila_encabezado is None:
        resultado["errores_generales"].append(
            "No se encontraron los encabezados. Usa la plantilla o pon en una de las primeras 10 filas "
            "títulos como «Tipo», «Ubicación», «Marca», «Modelo»…"
        )
        return resultado
    resultado["columnas"] = {COLUMNAS[[c[0] for c in COLUMNAS].index(campo)][1]: campo for campo in columnas.values()}
    faltantes = [nombre for campo, nombre, obligatorio, _ in COLUMNAS if obligatorio and campo not in columnas.values()]
    if faltantes:
        resultado["errores_generales"].append("Faltan columnas obligatorias: " + ", ".join(faltantes) + ".")
        return resultado
    resultado["ignoradas"] = [
        str(celda) for posicion, celda in enumerate(filas[fila_encabezado] or ())
        if celda not in (None, "") and posicion not in columnas
    ]

    db = get_db()
    ubicaciones = {normalizar_texto(u["nombre"]): u for u in db.execute("SELECT id, nombre, activo FROM ubicaciones")}
    nuevas: dict[str, str] = {}
    oficiales_en_archivo: dict[str, int] = {}

    datos_filas = filas[fila_encabezado + 1:]
    if len(datos_filas) > MAX_FILAS:
        resultado["errores_generales"].append(f"El archivo tiene más de {MAX_FILAS} filas. Divídelo en varios.")
        return resultado

    for desplazamiento, fila in enumerate(datos_filas):
        numero_fila = fila_encabezado + 2 + desplazamiento  # número de fila como lo ve Excel
        crudo = {campo: (fila[pos] if fila and pos < len(fila) else None) for pos, campo in columnas.items()}
        if all(v is None or str(v).strip() == "" for v in crudo.values()):
            continue
        errores = []

        tipo_texto = _texto_celda(crudo.get("tipo"))
        tipo = _TIPOS_POR_TEXTO.get(normalizar_texto(tipo_texto))
        if not tipo:
            errores.append(f"Tipo «{tipo_texto or ''}» no reconocido.")

        estado_texto = _texto_celda(crudo.get("estado"))
        estado = _ESTADOS_POR_TEXTO.get(normalizar_texto(estado_texto)) if estado_texto else "funciona"
        if not estado:
            errores.append(f"Estado «{estado_texto}» no reconocido (Funciona, Con falla o Fuera de servicio).")

        fecha, fecha_ok = leer_fecha(crudo.get("fecha_adquisicion"))
        if not fecha_ok:
            errores.append(f"Fecha «{crudo.get('fecha_adquisicion')}» no reconocida (usa dd/mm/aaaa).")

        ubicacion_texto = _texto_celda(crudo.get("ubicacion"))
        ubicacion_id = None
        if not ubicacion_texto:
            errores.append("Falta la ubicación.")
        else:
            existente = ubicaciones.get(normalizar_texto(ubicacion_texto))
            if existente is not None:
                if not existente["activo"]:
                    errores.append(f"La ubicación «{existente['nombre']}» está desactivada.")
                ubicacion_id = existente["id"]
            else:
                nuevas.setdefault(normalizar_texto(ubicacion_texto), ubicacion_texto)

        datos_texto = {c: _texto_celda(crudo.get(c)) for c in
                       ("numero_inventario_oficial", "marca", "modelo", "numero_serie", "descripcion",
                        "responsable_resguardo", "procesador", "sistema_operativo", "observaciones")}
        datos, errores_formato = normalizar({
            **datos_texto, "tipo": tipo or "", "fecha_adquisicion": fecha,
            "ram_gb": crudo.get("ram_gb"), "disco_gb": crudo.get("disco_gb"), "asignado_a_id": None,
        })
        errores += errores_formato
        if tipo:
            errores += [e for e in validar(datos) if "fecha de adquisición no es válida" not in e]

        oficial = datos.get("numero_inventario_oficial")
        if oficial:
            clave = oficial.lower()
            if clave in oficiales_en_archivo:
                errores.append(f"El número oficial «{oficial}» se repite en la fila {oficiales_en_archivo[clave]}.")
            else:
                oficiales_en_archivo[clave] = numero_fila

        datos.update(estado=estado, ubicacion_id=ubicacion_id, ubicacion_texto=ubicacion_texto)
        resultado["filas"].append({"numero": numero_fila, "datos": datos, "errores": errores,
                                   "pertenece_texto": _texto_celda(crudo.get("pertenece_a")), "pertenece": None})

    _resolver_perifericos(resultado["filas"])

    if not resultado["filas"] and not resultado["errores_generales"]:
        resultado["errores_generales"].append("El archivo no tiene filas con datos debajo de los encabezados.")
    resultado["ubicaciones_nuevas"] = [
        {"nombre": nombre, "tipo": tipo_ubicacion_probable(nombre)} for nombre in nuevas.values()
    ]
    return resultado


def _resolver_perifericos(filas: list[dict]) -> None:
    """Liga cada periférico con su computadora («Pertenece a»). Escribe fila["pertenece"]:
    {"fila": n} si la computadora viene en el mismo archivo, o {"bien_id": id} si ya está en el SICE."""
    con_pertenece = [f for f in filas if f["pertenece_texto"]]
    if not con_pertenece:
        return
    # Computadoras del archivo: por número oficial, serie y descripción (normalizados).
    en_archivo: dict[str, list[dict]] = {}
    for fila in filas:
        if fila["datos"].get("tipo") in TIPOS_CON_PERIFERICOS:
            for campo in ("numero_inventario_oficial", "numero_serie", "descripcion"):
                clave = normalizar_texto(fila["datos"].get(campo))
                if clave and fila not in en_archivo.setdefault(clave, []):
                    en_archivo[clave].append(fila)
    marcadores = ",".join("?" * len(TIPOS_CON_PERIFERICOS))
    en_sice: dict[str, set[int]] = {}
    computadoras = {}
    for bien in get_db().execute(
        f"SELECT id, tipo, estado, numero_inventario_oficial, numero_serie FROM bienes WHERE tipo IN ({marcadores})",
        TIPOS_CON_PERIFERICOS,
    ):
        computadoras[bien["id"]] = bien
        if bien["estado"] != "dado_de_baja":
            for campo in ("numero_inventario_oficial", "numero_serie"):
                clave = normalizar_texto(bien[campo])
                if clave:
                    en_sice.setdefault(clave, set()).add(bien["id"])

    for fila in con_pertenece:
        texto = fila["pertenece_texto"]
        if fila["datos"].get("tipo") in TIPOS_CON_PERIFERICOS:
            fila["errores"].append("Una computadora no pertenece a otra: deja vacía «Pertenece a».")
            continue
        bien_id = id_desde_folio(texto)
        if bien_id is not None:
            bien = computadoras.get(bien_id)
            if bien is None or bien["estado"] == "dado_de_baja":
                fila["errores"].append(f"«{texto}» no es una computadora o laptop vigente del SICE.")
            else:
                fila["pertenece"] = {"bien_id": bien_id, "texto": folio(bien_id)}
            continue
        clave = normalizar_texto(texto)
        candidatas = en_archivo.get(clave, [])
        if len(candidatas) > 1:
            # «PC lugar 5» puede haber en cada laboratorio: se prefiere la del mismo lugar.
            lugar = normalizar_texto(fila["datos"].get("ubicacion_texto"))
            candidatas = [c for c in candidatas if normalizar_texto(c["datos"].get("ubicacion_texto")) == lugar] or candidatas
        if len(candidatas) == 1:
            fila["pertenece"] = {"fila": candidatas[0]["numero"], "texto": f"fila {candidatas[0]['numero']}"}
        elif candidatas:
            fila["errores"].append(f"«{texto}» coincide con varias computadoras (filas "
                                   + ", ".join(str(c["numero"]) for c in candidatas) + "). Usa su número oficial o de serie.")
        elif len(en_sice.get(clave, ())) == 1:
            bien_id = next(iter(en_sice[clave]))
            fila["pertenece"] = {"bien_id": bien_id, "texto": folio(bien_id)}
        elif en_sice.get(clave):
            fila["errores"].append(f"«{texto}» coincide con varias computadoras del SICE. Usa su folio (EQ-…).")
        else:
            fila["errores"].append(f"No se encontró la computadora «{texto}» ni en el archivo ni en el SICE.")


def _carpeta_temporal() -> Path:
    carpeta = Path(current_app.config["DATA_DIR"]) / "importaciones"
    carpeta.mkdir(exist_ok=True)
    return carpeta


def _ruta_por_token(token: str) -> Path | None:
    if not re.fullmatch(r"[0-9a-f]{32}", token or ""):
        return None
    ruta = _carpeta_temporal() / f"{token}.xlsx"
    return ruta if ruta.exists() else None


def _limpiar_temporales() -> None:
    """Borra archivos subidos hace más de un día que nunca se confirmaron."""
    limite = datetime.now().timestamp() - 86400
    for archivo in _carpeta_temporal().glob("*.xlsx"):
        if archivo.stat().st_mtime < limite:
            archivo.unlink(missing_ok=True)


@bp.route("/", methods=["GET", "POST"])
@permiso_requerido("inventario.importar")
def subir():
    if request.method == "GET":
        return render_template("inventario/importar.html", columnas=COLUMNAS)

    archivo = request.files.get("archivo")
    if archivo is None or not archivo.filename:
        flash("Elige un archivo de Excel.", "danger")
        return redirect(url_for("importacion.subir"))
    if not archivo.filename.lower().endswith(".xlsx"):
        flash("El archivo debe ser .xlsx. Si es .xls, ábrelo en Excel y usa «Guardar como» → Libro de Excel (.xlsx).",
              "danger")
        return redirect(url_for("importacion.subir"))

    _limpiar_temporales()
    token = secrets.token_hex(16)
    ruta = _carpeta_temporal() / f"{token}.xlsx"
    archivo.save(ruta)
    resultado = analizar(ruta)
    hay_errores = bool(resultado["errores_generales"]) or any(f["errores"] for f in resultado["filas"])
    if hay_errores:
        ruta.unlink(missing_ok=True)
    return render_template(
        "inventario/importar_vista_previa.html", resultado=resultado, token=None if hay_errores else token,
        nombre_archivo=archivo.filename, hay_errores=hay_errores, tipos_ubicacion=TIPOS_UBICACION,
        filas_con_error=sum(1 for f in resultado["filas"] if f["errores"]),
    )


@bp.route("/confirmar", methods=["POST"])
@permiso_requerido("inventario.importar")
def confirmar():
    ruta = _ruta_por_token(request.form.get("token", ""))
    if ruta is None:
        flash("La importación ya no está disponible. Vuelve a subir el archivo.", "danger")
        return redirect(url_for("importacion.subir"))
    nombre_archivo = (request.form.get("nombre_archivo") or "archivo.xlsx")[:120]

    # Se vuelve a revisar: la base pudo cambiar desde la vista previa.
    resultado = analizar(ruta)
    if resultado["errores_generales"] or any(f["errores"] for f in resultado["filas"]):
        ruta.unlink(missing_ok=True)
        flash("El archivo ya no pasa la revisión (alguien cambió el inventario mientras tanto). Vuelve a subirlo.",
              "danger")
        return redirect(url_for("importacion.subir"))

    db = get_db()
    try:
        ids_nuevas = {}
        for ubicacion in resultado["ubicaciones_nuevas"]:
            ids_nuevas[normalizar_texto(ubicacion["nombre"])] = crear_ubicacion(ubicacion["nombre"], ubicacion["tipo"])
        ids_por_fila = {}
        fallas_creadas = perifericos = 0
        # Primero las computadoras y lo demás; después los periféricos, que necesitan el folio de su computadora.
        for fila in sorted(resultado["filas"], key=lambda f: f["pertenece"] is not None):
            datos = fila["datos"]
            if datos["ubicacion_id"] is None:
                datos["ubicacion_id"] = ids_nuevas[normalizar_texto(datos["ubicacion_texto"])]
            if fila["pertenece"]:
                datos["asignado_a_id"] = fila["pertenece"].get("bien_id") or ids_por_fila[fila["pertenece"]["fila"]]
                perifericos += 1
            bien_id = insertar_bien(datos, origen="excel")
            ids_por_fila[fila["numero"]] = bien_id
            if datos["estado"] in ("con_falla", "fuera_de_servicio"):
                # Un equipo que llega «con falla» necesita su reporte: si no, no aparece en Fallas.
                crear_falla(
                    {"id": bien_id}, reportado_por=g.usuario["nombre"], tipo="otro",
                    descripcion=datos.get("observaciones") or "Registrado con falla al importar el inventario desde Excel.",
                    prioridad="alta" if datos["estado"] == "fuera_de_servicio" else "media",
                    estado_equipo=datos["estado"],
                )
                fallas_creadas += 1
        registrar("inventario.importar", "bienes", None, {
            "archivo": nombre_archivo,
            "bienes": len(resultado["filas"]),
            # Textos (no listas): en la pantalla de auditoría una lista de 2 se leería como «antes → después».
            "ubicaciones_creadas": ", ".join(u["nombre"] for u in resultado["ubicaciones_nuevas"]) or "ninguna",
            "folios": f"{folio(min(ids_por_fila.values()))} a {folio(max(ids_por_fila.values()))}",
            "fallas_creadas": fallas_creadas,
            "perifericos_asignados": perifericos,
        })
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        ruta.unlink(missing_ok=True)

    flash(f"Se importaron {len(resultado['filas'])} bienes"
          + (f" y {len(resultado['ubicaciones_nuevas'])} ubicaciones nuevas" if resultado["ubicaciones_nuevas"] else "")
          + "." + (f" {perifericos} periféricos quedaron asignados a su computadora." if perifericos else "")
          + (f" Se abrió un reporte de falla para cada uno de los {fallas_creadas} equipos que venían con falla."
                   if fallas_creadas else ""), "success")
    return redirect(url_for("inventario.lista"))


@bp.route("/plantilla")
@permiso_requerido("inventario.importar")
def plantilla():
    """Genera la plantilla de Excel para importar."""
    libro = Workbook()
    hoja = libro.active
    hoja.title = "Inventario"
    hoja.append([nombre for _, nombre, _, _ in COLUMNAS])
    verde = PatternFill("solid", fgColor="1F6F43")
    for celda, (_, nombre, obligatorio, ayuda) in zip(hoja[1], COLUMNAS):
        celda.font = Font(bold=True, color="FFFFFF")
        celda.fill = verde
        texto = ("OBLIGATORIO. " if obligatorio else "") + (ayuda or "Opcional")
        celda.comment = Comment(texto, "SICE")
        hoja.column_dimensions[celda.column_letter].width = max(14, len(nombre) + 4)
    hoja.freeze_panes = "A2"

    # La fila de ejemplo va en otra hoja para que no se importe por error.
    ejemplo = libro.create_sheet("Ejemplo")
    ejemplo.append([nombre for _, nombre, _, _ in COLUMNAS])
    ejemplo.append(["Computadora de escritorio", "Laboratorio 1", "CECYTEM-0001", "Dell", "OptiPlex 3020",
                    "ABC123", "PC lugar 1", "Juan Pérez", "Funciona", "15/08/2015", "Intel Core i3-4150", 4, 500,
                    "Windows 10", None, ""])
    ejemplo.append(["Monitor", "Laboratorio 1", "CECYTEM-0002", "Dell", "E1916H", "XYZ789", "Monitor lugar 1",
                    "Juan Pérez", "Con falla", "2015", None, None, None, None, "CECYTEM-0001", "Parpadea"])
    for celda in ejemplo[1]:
        celda.font = Font(bold=True)
    ejemplo.append([])
    ejemplo.append(["Solo se importa la primera hoja («Inventario»). Cada fila es un bien. "
                    "Pasa el cursor sobre los encabezados para ver la ayuda de cada columna."])

    catalogos = libro.create_sheet("Catálogos")
    catalogos.append(["Tipos de bien", "Estados"])
    tipos = list(TIPOS_BIEN.values())
    estados = [ESTADOS[e] for e in ESTADOS_OPERATIVOS]
    for i in range(max(len(tipos), len(estados))):
        catalogos.append([tipos[i] if i < len(tipos) else None, estados[i] if i < len(estados) else None])
    for celda in catalogos[1]:
        celda.font = Font(bold=True)
    catalogos.column_dimensions["A"].width = 45
    catalogos.column_dimensions["B"].width = 20

    lista_tipos = DataValidation(type="list", formula1=f"='Catálogos'!$A$2:$A${len(tipos) + 1}", allow_blank=True)
    lista_estados = DataValidation(type="list", formula1=f"='Catálogos'!$B$2:$B${len(estados) + 1}", allow_blank=True)
    hoja.add_data_validation(lista_tipos)
    hoja.add_data_validation(lista_estados)
    lista_tipos.add("A2:A5001")
    lista_estados.add("I2:I5001")

    salida = io.BytesIO()
    libro.save(salida)
    salida.seek(0)
    return send_file(
        salida, as_attachment=True, download_name="plantilla_inventario_SICE.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
