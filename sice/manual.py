"""Manual de usuario dentro del programa (decisión 0017).

El manual se escribe una sola vez, en Markdown, en ``docs/manual/``: GitHub lo muestra en el
repositorio y estas páginas lo muestran en el SICE con el mismo texto. ``SICE.exe`` lleva
esa carpeta dentro (empaquetado/construir.py).

Capítulos: ``docs/manual/NN-nombre.md``. El número da el orden y no aparece en la dirección
(``/manual/inventario``). ``README.md`` es la portada. Las imágenes van en ``docs/manual/img/``.
"""

from __future__ import annotations

import re
from pathlib import Path

from flask import Blueprint, abort, current_app, render_template, request, send_from_directory, url_for

from . import marcado
from .acceso import login_requerido

bp = Blueprint("manual", __name__, url_prefix="/manual")

_CAPITULO = re.compile(r"^(\d{2})-([a-z0-9-]+)\.md$")
_ENLACE_INTERNO = re.compile(r"^(?:\./)?(?:(\d{2})-)?([a-z0-9-]+|README)\.md(#[\w-]+)?$", re.IGNORECASE)

# Capítulo que abre el botón «Ayuda» según la sección del menú en la que se está.
AYUDA_POR_SECCION = {
    "inicio": "primeros-pasos",
    "inventario": "inventario",
    "ubicaciones": "inventario",
    "fallas": "fallas",
    "mantenimiento": "mantenimiento",
    "prestamos": "prestamos",
    "laboratorio": "laboratorios",
    "software": "software-y-consumibles",
    "consumibles": "software-y-consumibles",
    "reportes": "reportes-y-etiquetas",
    "usuarios": "administracion",
    "auditoria": "administracion",
    "respaldos": "administracion",
}


def carpeta() -> Path:
    configurada = current_app.config.get("MANUAL_DIR")
    if configurada:
        return Path(configurada)
    # sice/ y docs/ son hermanas, en el proyecto y dentro de SICE.exe.
    return Path(current_app.root_path).parent / "docs" / "manual"


def capitulos() -> list[dict]:
    """[{nombre, numero, archivo, titulo}] en orden."""
    base = carpeta()
    if not base.is_dir():
        return []
    lista = []
    for archivo in sorted(base.glob("*.md")):
        m = _CAPITULO.match(archivo.name)
        if not m:
            continue
        lista.append({"nombre": m.group(2), "numero": int(m.group(1)), "archivo": archivo,
                      "titulo": _titulo(archivo)})
    return lista


def _titulo(archivo: Path) -> str:
    with archivo.open(encoding="utf-8") as f:
        for linea in f:
            if linea.startswith("# "):
                return marcado.texto_plano(marcado.en_linea(linea[2:].strip()))
    return archivo.stem


def _leer(archivo: Path) -> list[dict]:
    bloques = marcado.ids_unicos(marcado.analizar(archivo.read_text(encoding="utf-8")))
    # El título del capítulo lo pone la plantilla.
    if bloques and bloques[0]["tipo"] == "titulo" and bloques[0]["nivel"] == 1:
        bloques = bloques[1:]
    return bloques


def _enlace(url: str) -> str:
    """Los enlaces entre capítulos («02-inventario.md#ubicaciones») apuntan a las páginas del SICE."""
    if url.startswith(("http://", "https://", "#", "mailto:")):
        return url
    m = _ENLACE_INTERNO.match(url)
    if m:
        nombre, seccion = m.group(2), m.group(3) or ""
        if nombre.upper() == "README":
            return url_for("manual.indice") + seccion
        return url_for("manual.capitulo", nombre=nombre) + seccion
    # Documentación técnica fuera del manual: no está dentro del programa.
    return "#"


def _imagen(src: str) -> str:
    if src.startswith("img/"):
        return url_for("manual.imagen", archivo=src[4:])
    return src


def html(bloques: list[dict]) -> str:
    return marcado.a_html(bloques, enlace=_enlace, imagen=_imagen)


@bp.route("/")
@login_requerido
def indice():
    portada = carpeta() / "README.md"
    bloques = _leer(portada) if portada.is_file() else []
    return render_template("manual/capitulo.html", capitulos=capitulos(), actual=None,
                           titulo="Manual de usuario", contenido=html(bloques), secciones=[])


@bp.route("/buscar")
@login_requerido
def buscar():
    consulta = request.args.get("q", "").strip()[:100]
    palabras = marcado.normalizar(consulta).split()
    resultados = []
    if palabras:
        for cap in capitulos():
            for seccion in _secciones_con_texto(_leer(cap["archivo"])):
                texto = marcado.normalizar(seccion["texto"])
                titulo = marcado.normalizar(seccion["titulo"])
                if all(p in texto or p in titulo for p in palabras):
                    resultados.append({"capitulo": cap, "titulo": seccion["titulo"], "id": seccion["id"],
                                       "extracto": _extracto(seccion["texto"], palabras)})
    return render_template("manual/buscar.html", capitulos=capitulos(), consulta=consulta,
                           resultados=resultados[:40], total=len(resultados))


@bp.route("/img/<path:archivo>")
@login_requerido
def imagen(archivo: str):
    return send_from_directory(carpeta() / "img", archivo, max_age=3600)


@bp.route("/<nombre>")
@login_requerido
def capitulo(nombre: str):
    lista = capitulos()
    posicion = next((k for k, c in enumerate(lista) if c["nombre"] == nombre), None)
    if posicion is None:
        abort(404)
    actual = lista[posicion]
    bloques = _leer(actual["archivo"])
    return render_template(
        "manual/capitulo.html", capitulos=lista, actual=actual, titulo=actual["titulo"],
        contenido=html(bloques), secciones=marcado.secciones(bloques),
        anterior=lista[posicion - 1] if posicion > 0 else None,
        siguiente=lista[posicion + 1] if posicion + 1 < len(lista) else None)


# --- Búsqueda -------------------------------------------------------------------------------

def _texto_de(bloques: list[dict]) -> str:
    partes = []
    for b in bloques:
        if "tramos" in b:
            partes.append(marcado.texto_plano(b["tramos"]))
        elif b["tipo"] == "lista":
            partes += [_texto_de(e) for e in b["elementos"]]
        elif b["tipo"] == "aviso":
            partes.append(_texto_de(b["bloques"]))
        elif b["tipo"] == "tabla":
            for fila in [b["encabezado"], *b["filas"]]:
                partes.append(" · ".join(marcado.texto_plano(c) for c in fila))
        elif b["tipo"] == "codigo":
            partes.append(b["texto"])
    return " ".join(p for p in partes if p)


def _secciones_con_texto(bloques: list[dict]) -> list[dict]:
    """Divide un capítulo por sus títulos de nivel 2 y 3 (lo de antes del primero va como «Introducción»)."""
    secciones = [{"titulo": "Introducción", "id": "", "bloques": []}]
    for b in bloques:
        if b["tipo"] == "titulo" and b["nivel"] in (2, 3):
            secciones.append({"titulo": marcado.texto_plano(b["tramos"]), "id": b["id"], "bloques": []})
        else:
            secciones[-1]["bloques"].append(b)
    return [{"titulo": s["titulo"], "id": s["id"], "texto": _texto_de(s["bloques"])}
            for s in secciones if s["bloques"] or s["id"]]


def _extracto(texto: str, palabras: list[str], largo: int = 180) -> str:
    normal = marcado.normalizar(texto)  # misma longitud que el texto para casi todo el español
    posicion = min((normal.find(p) for p in palabras if p in normal), default=0)
    inicio = max(0, posicion - 60)
    extracto = texto[inicio:inicio + largo].strip()
    return ("…" if inicio > 0 else "") + extracto + ("…" if inicio + largo < len(texto) else "")
