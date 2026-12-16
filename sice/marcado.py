"""Lector de Markdown propio, sin dependencias, para el manual de usuario (decisión 0017).

Entiende lo que usa la documentación del proyecto: títulos, párrafos, listas (también
anidadas), tablas, bloques de código, citas y avisos de GitHub (``> [!TIP]``), imágenes,
enlaces, negritas, cursivas y código en línea.

El resultado es una lista de **bloques** (diccionarios), que se convierten a HTML con
``a_html`` (el manual dentro del programa) o a Word (``empaquetado/documentacion``).
El texto se escapa siempre: el HTML escrito dentro del Markdown se muestra como texto.
"""

from __future__ import annotations

import re
import unicodedata
from html import escape
from typing import Callable

# Avisos de GitHub: > [!NOTE], > [!TIP], > [!IMPORTANT], > [!WARNING], > [!CAUTION]
AVISOS = {
    "note": "Nota",
    "tip": "Consejo",
    "important": "Importante",
    "warning": "Atención",
    "caution": "Cuidado",
}

_CERCO = re.compile(r"^ {0,3}(```|~~~)\s*([\w+-]*)\s*$")
_TITULO = re.compile(r"^ {0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
_LINEA = re.compile(r"^ {0,3}([-*_])(\s*\1){2,}\s*$")
_ELEMENTO = re.compile(r"^( *)([-*+]|\d{1,9}[.)])(\s+)(.*)$")
_SEPARADOR_TABLA = re.compile(r"^\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*$")
_IMAGEN_SOLA = re.compile(r"^\s*!\[([^\]]*)\]\(([^)\s]+)\)\s*$")
_AVISO = re.compile(r"^\s*\[!(\w+)\]\s*$")

_EN_LINEA = re.compile(
    r"(?P<codigo>`+)(?P<codigo_texto>.+?)(?P=codigo)"
    r"|!\[(?P<img_alt>[^\]]*)\]\((?P<img_src>[^)\s]+)\)"
    r"|\[(?P<enlace_texto>[^\]]+)\]\((?P<enlace_url>[^)\s]+)\)"
    r"|<(?P<auto>https?://[^>\s]+)>"
    r"|\*\*(?P<negrita>.+?)\*\*"
    r"|(?<![\w*])\*(?P<cursiva>[^\s*](?:.*?[^\s*])?)\*(?![\w*])"
    r"|(?<![\w_])_(?P<cursiva2>[^\s_](?:.*?[^\s_])?)_(?![\w_])"
    r"|\\(?P<escapado>[\\`*_{}\[\]()#+\-.!|>])"
)


# --- Texto en línea -------------------------------------------------------------------------

def en_linea(texto: str, **formato) -> list[dict]:
    """Divide un renglón en tramos: {texto, negrita, cursiva, codigo, enlace} o {imagen, alt}."""
    base = {"negrita": False, "cursiva": False, "codigo": False, "enlace": None, **formato}
    tramos: list[dict] = []

    def texto_simple(t: str) -> None:
        if t:
            tramos.append({**base, "texto": t})

    pos = 0
    for m in _EN_LINEA.finditer(texto):
        texto_simple(texto[pos:m.start()])
        pos = m.end()
        if m.group("codigo"):
            tramos.append({**base, "texto": m.group("codigo_texto").strip(), "codigo": True})
        elif m.group("img_src"):
            tramos.append({"imagen": m.group("img_src"), "alt": m.group("img_alt")})
        elif m.group("enlace_url"):
            tramos += en_linea(m.group("enlace_texto"), **{**formato, "enlace": m.group("enlace_url")})
        elif m.group("auto"):
            tramos.append({**base, "texto": m.group("auto"), "enlace": m.group("auto")})
        elif m.group("negrita") is not None:
            tramos += en_linea(m.group("negrita"), **{**formato, "negrita": True})
        elif m.group("cursiva") is not None or m.group("cursiva2") is not None:
            tramos += en_linea(m.group("cursiva") or m.group("cursiva2"), **{**formato, "cursiva": True})
        else:
            texto_simple(m.group("escapado"))
    texto_simple(texto[pos:])
    return tramos


def texto_plano(tramos: list[dict]) -> str:
    return "".join(t.get("texto", t.get("alt", "")) for t in tramos)


def ancla(titulo: str) -> str:
    """El mismo identificador que GitHub le da a un título: minúsculas, sin signos, guiones."""
    t = titulo.strip().lower()
    t = "".join(c for c in t if c.isalnum() or c in " -_")
    return t.replace(" ", "-")


def normalizar(texto: str) -> str:
    """Minúsculas y sin acentos: para buscar «diagnostico» y encontrar «Diagnóstico»."""
    sin_acentos = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in sin_acentos if not unicodedata.combining(c)).lower()


# --- Bloques --------------------------------------------------------------------------------

def _sangria(linea: str) -> int:
    return len(linea) - len(linea.lstrip(" "))


def _vacia(linea: str) -> bool:
    return not linea.strip()


def _es_tabla(lineas: list[str], i: int) -> bool:
    return ("|" in lineas[i] and i + 1 < len(lineas) and "-" in lineas[i + 1]
            and _SEPARADOR_TABLA.match(lineas[i + 1]) is not None)


def _empieza_bloque(lineas: list[str], i: int) -> bool:
    linea = lineas[i]
    return bool(_CERCO.match(linea) or _TITULO.match(linea) or _LINEA.match(linea)
                or _ELEMENTO.match(linea) or linea.lstrip().startswith(">") or _es_tabla(lineas, i))


def _celdas(linea: str) -> list[str]:
    linea = linea.strip()
    if linea.startswith("|"):
        linea = linea[1:]
    if linea.endswith("|") and not linea.endswith("\\|"):
        linea = linea[:-1]
    # Divide por «|» sin contar los escapados («\|»), que se quedan como «|».
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", linea)]


def analizar(texto: str) -> list[dict]:
    lineas = texto.replace("\r\n", "\n").replace("\t", "    ").split("\n")
    return _bloques(lineas)


def _bloques(lineas: list[str]) -> list[dict]:
    bloques: list[dict] = []
    i, n = 0, len(lineas)
    while i < n:
        linea = lineas[i]
        if _vacia(linea):
            i += 1
            continue

        if m := _CERCO.match(linea):
            cerco, lenguaje = m.group(1), m.group(2)
            codigo = []
            i += 1
            while i < n and not lineas[i].strip().startswith(cerco):
                codigo.append(lineas[i])
                i += 1
            bloques.append({"tipo": "codigo", "texto": "\n".join(codigo), "lenguaje": lenguaje})
            i += 1
            continue

        if m := _TITULO.match(linea):
            tramos = en_linea(m.group(2))
            bloques.append({"tipo": "titulo", "nivel": len(m.group(1)), "tramos": tramos,
                            "id": ancla(texto_plano(tramos))})
            i += 1
            continue

        if _LINEA.match(linea):
            bloques.append({"tipo": "linea"})
            i += 1
            continue

        if _es_tabla(lineas, i):
            encabezado = _celdas(linea)
            alineacion = []
            for celda in _celdas(lineas[i + 1]):
                if celda.startswith(":") and celda.endswith(":"):
                    alineacion.append("centro")
                elif celda.endswith(":"):
                    alineacion.append("derecha")
                else:
                    alineacion.append("izquierda")
            filas = []
            i += 2
            while i < n and "|" in lineas[i] and not _vacia(lineas[i]):
                celdas = _celdas(lineas[i])
                celdas = (celdas + [""] * len(encabezado))[:len(encabezado)]
                filas.append([en_linea(c) for c in celdas])
                i += 1
            bloques.append({"tipo": "tabla", "encabezado": [en_linea(c) for c in encabezado],
                            "alineacion": alineacion[:len(encabezado)], "filas": filas})
            continue

        if linea.lstrip().startswith(">"):
            citadas = []
            while i < n and lineas[i].lstrip().startswith(">"):
                citadas.append(re.sub(r"^\s*> ?", "", lineas[i]))
                i += 1
            clase = "cita"
            if citadas and (m := _AVISO.match(citadas[0])) and m.group(1).lower() in AVISOS:
                clase = m.group(1).lower()
                citadas = citadas[1:]
            bloques.append({"tipo": "aviso", "clase": clase, "bloques": _bloques(citadas)})
            continue

        if m := _ELEMENTO.match(linea):
            i = _lista(lineas, i, bloques)
            continue

        if m := _IMAGEN_SOLA.match(linea):
            bloques.append({"tipo": "imagen", "alt": m.group(1), "src": m.group(2)})
            i += 1
            continue

        parrafo = [linea.strip()]
        i += 1
        while i < n and not _vacia(lineas[i]) and not _empieza_bloque(lineas, i):
            parrafo.append(lineas[i].strip())
            i += 1
        bloques.append({"tipo": "parrafo", "tramos": en_linea(" ".join(parrafo))})
    return bloques


def _lista(lineas: list[str], i: int, bloques: list[dict]) -> int:
    primero = _ELEMENTO.match(lineas[i])
    sangria = len(primero.group(1))
    ordenada = primero.group(2)[0].isdigit()
    inicio = int(primero.group(2)[:-1]) if ordenada else 1
    elementos = []
    n = len(lineas)
    while i < n:
        m = _ELEMENTO.match(lineas[i])
        if not m or len(m.group(1)) != sangria or m.group(2)[0].isdigit() != ordenada:
            break
        contenido = sangria + len(m.group(2)) + min(len(m.group(3)), 4)
        umbral = min(contenido, sangria + 2)  # anidado = al menos 2 espacios más que la viñeta
        propias = [m.group(4)]
        i += 1
        while i < n:
            linea = lineas[i]
            if _vacia(linea):
                j = i
                while j < n and _vacia(lineas[j]):
                    j += 1
                if j < n and _sangria(lineas[j]) >= umbral:
                    propias += [""] * (j - i)
                    i = j
                    continue
                break
            if _sangria(linea) >= umbral:
                propias.append(linea[min(_sangria(linea), contenido):])
                i += 1
                continue
            if not propias[-1] == "" and not _empieza_bloque(lineas, i):
                propias.append(linea.strip())  # el párrafo sigue en el renglón de abajo
                i += 1
                continue
            break
        elementos.append(_bloques(propias))
    bloques.append({"tipo": "lista", "ordenada": ordenada, "inicio": inicio, "elementos": elementos})
    return i


def secciones(bloques: list[dict], nivel: int = 2) -> list[dict]:
    """Títulos de un nivel, para el índice de un capítulo: [{titulo, id}]."""
    return [{"titulo": texto_plano(b["tramos"]), "id": b["id"]}
            for b in bloques if b["tipo"] == "titulo" and b["nivel"] == nivel]


def ids_unicos(bloques: list[dict]) -> list[dict]:
    """Como GitHub: si dos títulos dan el mismo id, el segundo lleva «-1», el tercero «-2»…"""
    vistos: dict[str, int] = {}

    def recorrer(lista: list[dict]) -> None:
        for b in lista:
            if b["tipo"] == "titulo":
                base = b["id"]
                if base in vistos:
                    vistos[base] += 1
                    b["id"] = f"{base}-{vistos[base]}"
                else:
                    vistos[base] = 0
            for hijos in b.get("elementos", []):
                recorrer(hijos)
            recorrer(b.get("bloques", []))

    recorrer(bloques)
    return bloques


# --- HTML -----------------------------------------------------------------------------------

Resolvedor = Callable[[str], str]


def _sin_cambio(url: str) -> str:
    return url


def tramos_html(tramos: list[dict], enlace: Resolvedor = _sin_cambio, imagen: Resolvedor = _sin_cambio) -> str:
    partes = []
    for t in tramos:
        if "imagen" in t:
            partes.append(f'<img src="{escape(imagen(t["imagen"]))}" alt="{escape(t["alt"])}" class="img-fluid">')
            continue
        h = escape(t["texto"])
        if t["codigo"]:
            h = f"<code>{h}</code>"
        if t["cursiva"]:
            h = f"<em>{h}</em>"
        if t["negrita"]:
            h = f"<strong>{h}</strong>"
        if t["enlace"]:
            destino = enlace(t["enlace"])
            externo = destino.startswith(("http://", "https://"))
            extra = ' target="_blank" rel="noopener noreferrer"' if externo else ""
            h = f'<a href="{escape(destino)}"{extra}>{h}</a>'
        partes.append(h)
    return "".join(partes)


_ICONOS_AVISO = {"note": "info-circle", "tip": "lightbulb", "important": "exclamation-circle",
                 "warning": "exclamation-triangle", "caution": "x-octagon"}
_COLORES_AVISO = {"note": "info", "tip": "success", "important": "primary",
                  "warning": "warning", "caution": "danger"}


def a_html(bloques: list[dict], enlace: Resolvedor = _sin_cambio, imagen: Resolvedor = _sin_cambio) -> str:
    def tr(tramos):
        return tramos_html(tramos, enlace, imagen)

    salida = []
    for b in bloques:
        tipo = b["tipo"]
        if tipo == "titulo":
            nivel = b["nivel"]
            salida.append(f'<h{nivel} id="{escape(b["id"])}">{tr(b["tramos"])}</h{nivel}>')
        elif tipo == "parrafo":
            salida.append(f"<p>{tr(b['tramos'])}</p>")
        elif tipo == "linea":
            salida.append("<hr>")
        elif tipo == "codigo":
            salida.append(f'<pre class="manual-codigo"><code>{escape(b["texto"])}</code></pre>')
        elif tipo == "imagen":
            salida.append(f'<figure class="manual-figura"><img src="{escape(imagen(b["src"]))}" '
                          f'alt="{escape(b["alt"])}" class="img-fluid" loading="lazy">'
                          + (f"<figcaption>{escape(b['alt'])}</figcaption>" if b["alt"] else "")
                          + "</figure>")
        elif tipo == "lista":
            etiqueta = "ol" if b["ordenada"] else "ul"
            inicio = f' start="{b["inicio"]}"' if b["ordenada"] and b["inicio"] != 1 else ""
            elementos = "".join(f"<li>{a_html(e, enlace, imagen)}</li>" for e in b["elementos"])
            salida.append(f"<{etiqueta}{inicio}>{elementos}</{etiqueta}>")
        elif tipo == "tabla":
            alineacion = {"centro": ' class="text-center"', "derecha": ' class="text-end"', "izquierda": ""}
            al = b["alineacion"]
            cab = "".join(f"<th{alineacion[al[k]] if k < len(al) else ''}>{tr(c)}</th>"
                          for k, c in enumerate(b["encabezado"]))
            filas = "".join("<tr>" + "".join(f"<td{alineacion[al[k]] if k < len(al) else ''}>{tr(c)}</td>"
                                             for k, c in enumerate(fila)) + "</tr>" for fila in b["filas"])
            salida.append('<div class="table-responsive"><table class="table table-sm table-bordered manual-tabla">'
                          f"<thead><tr>{cab}</tr></thead><tbody>{filas}</tbody></table></div>")
        elif tipo == "aviso":
            interior = a_html(b["bloques"], enlace, imagen)
            if b["clase"] == "cita":
                salida.append(f'<blockquote class="manual-cita">{interior}</blockquote>')
            else:
                clase = b["clase"]
                salida.append(
                    f'<div class="alert alert-{_COLORES_AVISO[clase]} manual-aviso" role="note">'
                    f'<div class="manual-aviso-titulo"><i class="bi bi-{_ICONOS_AVISO[clase]}"></i> '
                    f"{AVISOS[clase]}</div>{interior}</div>")
    return "\n".join(salida)
