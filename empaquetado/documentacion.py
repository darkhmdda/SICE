"""Genera la documentación completa del proyecto en Word: dist/SICE-documentacion-X.Y.Z.docx.

Uso (desde la raíz del proyecto):

    python empaquetado/documentacion.py               # dist/SICE-documentacion-X.Y.Z.docx
    python empaquetado/documentacion.py --json a.json # solo la estructura (para revisar)

Junta, en este orden, el manual de usuario, la visión general, la documentación técnica,
los módulos, las decisiones, la bitácora de cada fase, el historial de versiones y la
licencia. Lee el Markdown con el mismo lector del manual dentro del programa
(sice/marcado.py) y arma el .docx con documentacion_word.js (Node.js y el paquete «docx»).
La revisión automática lo genera y lo publica junto al instalador (decisión 0017).
"""

from __future__ import annotations

import argparse
import json
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from sice import __version__, marcado  # noqa: E402

GITHUB = "https://github.com/darkhmdda/SICE/blob/main/"

MODULOS = ["inventario", "fallas", "mantenimiento", "prestamos", "reportes", "software", "laboratorio",
           "consumibles", "respaldos-y-red", "usuarios-y-roles", "auditoria", "manual"]

# (título de la parte, introducción, archivos)
PARTES = [
    ("Manual de usuario",
     "Cómo usar el SICE, paso a paso. Es el mismo texto que aparece en el programa, en el botón «Ayuda».",
     ["docs/manual/README.md", *[f"docs/manual/{p.name}" for p in sorted((RAIZ / "docs/manual").glob("[0-9][0-9]-*.md"))]]),
    ("Visión general del proyecto",
     "Qué problemas resuelve el SICE, cómo se dividió el trabajo y qué falta confirmar con el plantel.",
     ["docs/requerimientos.md", "docs/plan-de-fases.md", "docs/pendientes-validacion.md"]),
    ("Documentación técnica",
     "Cómo está construido el SICE: componentes, base de datos, convenciones, instalador y componentes de terceros.",
     ["docs/arquitectura.md", "docs/base-de-datos.md", "docs/guia-desarrollo.md", "docs/empaquetado.md",
      "docs/licencias-de-terceros.md"]),
    ("Módulos",
     "Detalle técnico de cada módulo: qué resuelve, reglas, pantallas, permisos, auditoría y pruebas.",
     [f"docs/modulos/{m}.md" for m in MODULOS]),
    ("Decisiones técnicas",
     "Registro de cada decisión importante del proyecto y su porqué. Son reglas: para cambiarlas se escribe una nueva.",
     ["docs/decisiones/README.md", *[f"docs/decisiones/{p.name}" for p in sorted((RAIZ / "docs/decisiones").glob("[0-9][0-9][0-9][0-9]-*.md"))]]),
    ("Bitácora por fase",
     "Lo que se hizo en cada fase de desarrollo, con sus pruebas y pendientes.",
     [f"docs/fases/{p.name}" for p in sorted((RAIZ / "docs/fases").glob("fase-*.md"))]),
    ("Anexos",
     "Historial de versiones y licencia de uso.",
     ["CHANGELOG.md", "LICENSE"]),
]

TITULOS_FIJOS = {"docs/decisiones/README.md": "Índice de decisiones", "CHANGELOG.md": "Historial de versiones",
                 "LICENSE": "Licencia de uso", "docs/manual/README.md": "Presentación del manual"}


def _leer_licencia(texto: str) -> list[dict]:
    """El LICENSE es texto simple: párrafos separados por renglones vacíos, incisos «a)», títulos en mayúsculas."""
    bloques = []
    for parrafo in re.split(r"\n\s*\n", texto.strip()):
        renglones = parrafo.split("\n")
        actual: list[str] = []
        sangria = False

        def cerrar():
            if actual:
                bloques.append({"tipo": "parrafo", "tramos": marcado.en_linea(" ".join(actual)), "sangria": sangria})

        for r in renglones:
            if re.match(r"^\s+[a-z]\)\s", r):
                cerrar()
                actual, sangria = [r.strip()], True
            else:
                actual.append(r.strip())
        cerrar()
    for b in bloques:  # «1. TITULARIDAD» y la primera línea van como títulos
        texto_b = marcado.texto_plano(b["tramos"])
        if re.match(r"^\d+\.\s+[A-ZÁÉÍÓÚÑ ,]+$", texto_b):
            b.update(tipo="titulo", nivel=2, id=marcado.ancla(texto_b))
    return bloques


def _sin_seccion(bloques: list[dict], titulo: str) -> list[dict]:
    """Quita una sección de nivel 2 (su título y todo lo que sigue hasta el siguiente título de nivel 2)."""
    salida, dentro = [], False
    for b in bloques:
        if b["tipo"] == "titulo" and b["nivel"] == 2:
            dentro = marcado.texto_plano(b["tramos"]) == titulo
        if not dentro:
            salida.append(b)
    return salida


def documentos() -> list[dict]:
    """Lee cada archivo; devuelve las partes con sus documentos y les da un marcador a cada título."""
    partes = []
    for k, (titulo, intro, archivos) in enumerate(PARTES, start=1):
        docs = []
        for ruta in archivos:
            texto = (RAIZ / ruta).read_text(encoding="utf-8")
            bloques = _leer_licencia(texto) if ruta == "LICENSE" else marcado.ids_unicos(marcado.analizar(texto))
            nombre = TITULOS_FIJOS.get(ruta)
            if bloques and bloques[0]["tipo"] == "titulo" and bloques[0]["nivel"] == 1:
                nombre = nombre or marcado.texto_plano(bloques[0]["tramos"])
                bloques = bloques[1:]
            if ruta == "LICENSE" and bloques:
                bloques = bloques[1:]  # la primera línea repite el nombre del programa
            if ruta == "CHANGELOG.md":
                bloques = _sin_seccion(bloques, "[Sin publicar]")
            docs.append({"ruta": ruta, "titulo": nombre or ruta, "bloques": bloques})
        partes.append({"numero": k, "titulo": titulo, "intro": intro, "documentos": docs})
    _marcadores(partes)
    return partes


def _marcadores(partes: list[dict]) -> None:
    """Cada documento y cada título reciben un marcador de Word; los enlaces entre archivos apuntan a ellos."""
    destinos: dict[tuple[str, str], str] = {}
    n = 0
    for parte in partes:
        for doc in parte["documentos"]:
            n += 1
            doc["marcador"] = f"d{n}"
            destinos[(doc["ruta"], "")] = doc["marcador"]
            for k, b in enumerate(_titulos(doc["bloques"]), start=1):
                b["marcador"] = f"d{n}_t{k}"
                destinos[(doc["ruta"], b["id"])] = b["marcador"]
    for parte in partes:
        for doc in parte["documentos"]:
            _resolver_enlaces(doc["bloques"], doc["ruta"], destinos)


def _titulos(bloques):
    for b in bloques:
        if b["tipo"] == "titulo":
            yield b
        for hijos in b.get("elementos", []):
            yield from _titulos(hijos)
        yield from _titulos(b.get("bloques", []))


def _resolver_enlaces(bloques, ruta, destinos) -> None:
    def tramos(lista):
        for t in lista:
            if "imagen" in t:
                t["archivo"] = _imagen(ruta, t["imagen"])
                continue
            url = t.get("enlace")
            if not url:
                continue
            t["enlace"] = None
            if url.startswith(("http://", "https://", "mailto:")):
                t["externo"] = url
                continue
            archivo, _, seccion = url.partition("#")
            destino = posixpath.normpath(posixpath.join(posixpath.dirname(ruta), archivo)) if archivo else ruta
            if (destino, seccion) in destinos:
                t["interno"] = destinos[(destino, seccion)]
            elif (destino, "") in destinos:
                t["interno"] = destinos[(destino, "")]
            elif (RAIZ / destino).exists():
                t["externo"] = GITHUB + destino  # código u otro archivo del repositorio

    for b in bloques:
        tramos(b.get("tramos", []))
        if b["tipo"] == "tabla":
            for fila in [b["encabezado"], *b["filas"]]:
                for celda in fila:
                    tramos(celda)
        if b["tipo"] == "imagen":
            b["archivo"] = _imagen(ruta, b["src"])
        for hijos in b.get("elementos", []):
            _resolver_enlaces(hijos, ruta, destinos)
        _resolver_enlaces(b.get("bloques", []), ruta, destinos)


def _imagen(ruta: str, src: str) -> dict | None:
    """Ruta absoluta y tamaño en píxeles de una imagen PNG o JPG (las SVG y WEBP se omiten)."""
    archivo = RAIZ / posixpath.normpath(posixpath.join(posixpath.dirname(ruta), src))
    if archivo.suffix.lower() not in (".png", ".jpg", ".jpeg") or not archivo.is_file():
        return None
    from PIL import Image
    with Image.open(archivo) as im:
        ancho, alto = im.size
    return {"ruta": str(archivo), "ancho": ancho, "alto": alto, "tipo": "jpg" if archivo.suffix.lower() != ".png" else "png"}


def _arreglar_docx(archivo: Path) -> None:
    """Corrige dos detalles del .docx que arma la librería de Node:

    - Todos los marcadores (w:id) y las imágenes (wp:docPr) salen con el mismo número, y Word exige que no se repitan.
    - El ZIP trae entradas de carpetas, que a veces impiden abrirlo desde servicios en la nube.
    """
    import zipfile
    with zipfile.ZipFile(archivo) as zin:
        contenido = {i.filename: zin.read(i.filename) for i in zin.infolist() if not i.filename.endswith("/")}
    xml = contenido["word/document.xml"].decode("utf-8")
    contador = 0

    def numerar(m: re.Match) -> str:
        nonlocal contador
        if m.group(1) == "Start":
            contador += 1
        return f'<w:bookmark{m.group(1)}{m.group(2)}w:id="{contador}"'

    # Los marcadores no se enciman: cada fin corresponde al último inicio.
    xml = re.sub(r'<w:bookmark(Start|End)([^>]*?)w:id="\d+"', numerar, xml)
    # Lo mismo con el número de cada imagen (wp:docPr).
    imagenes = iter(range(1, 100000))
    xml = re.sub(r'<wp:docPr id="\d+"', lambda m: f'<wp:docPr id="{next(imagenes)}"', xml)
    contenido["word/document.xml"] = xml.encode("utf-8")
    temporal = archivo.with_suffix(".tmp")
    with zipfile.ZipFile(temporal, "w", zipfile.ZIP_DEFLATED) as zout:
        for nombre in ["[Content_Types].xml", *[n for n in contenido if n != "[Content_Types].xml"]]:
            zout.writestr(nombre, contenido[nombre])
    temporal.replace(archivo)


def estructura() -> dict:
    return {
        "version": __version__,
        "fecha": date.today().strftime("%d/%m/%Y"),
        "logo": str(RAIZ / "sice" / "static" / "img" / "sice-192.png"),
        "partes": documentos(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Genera la documentación del SICE en Word")
    parser.add_argument("salida", nargs="?", help="Archivo .docx (por omisión, dist/SICE-documentacion-X.Y.Z.docx)")
    parser.add_argument("--json", help="Solo escribir la estructura en este archivo")
    args = parser.parse_args()
    datos = estructura()
    if args.json:
        Path(args.json).write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
        return
    salida = Path(args.salida or RAIZ / "dist" / f"SICE-documentacion-{__version__}.docx").resolve()
    salida.parent.mkdir(parents=True, exist_ok=True)
    node = shutil.which("node")
    if node is None:
        raise SystemExit("Hace falta Node.js (y «npm install docx» en empaquetado/) para generar el Word.")
    with tempfile.TemporaryDirectory() as tmp:
        estructura_json = Path(tmp) / "documentacion.json"
        estructura_json.write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
        subprocess.run([node, str(RAIZ / "empaquetado" / "documentacion_word.js"), str(estructura_json), str(salida)],
                       check=True)
    _arreglar_docx(salida)
    print(f"Listo: {salida}")


if __name__ == "__main__":
    main()
