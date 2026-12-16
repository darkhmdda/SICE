"""Documentación en Word: la estructura que arma empaquetado/documentacion.py (el .docx lo hace Node.js)."""

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "empaquetado"))

import documentacion  # noqa: E402


def _tramos(bloques):
    for b in bloques:
        yield from b.get("tramos", [])
        if b["tipo"] == "tabla":
            for fila in [b["encabezado"], *b["filas"]]:
                for celda in fila:
                    yield from celda
        for hijos in b.get("elementos", []):
            yield from _tramos(hijos)
        yield from _tramos(b.get("bloques", []))


def test_estructura_completa_y_enlaces_resueltos():
    datos = documentacion.estructura()
    partes = datos["partes"]
    assert [p["titulo"] for p in partes][0] == "Manual de usuario"
    rutas = [d["ruta"] for p in partes for d in p["documentos"]]
    # Todo el manual, todos los módulos y todas las decisiones están en el Word.
    for carpeta in ("docs/manual", "docs/modulos", "docs/decisiones", "docs/fases"):
        for archivo in (RAIZ / carpeta).glob("*.md"):
            assert f"{carpeta}/{archivo.name}" in rutas, archivo
    assert "LICENSE" in rutas and "CHANGELOG.md" in rutas
    marcadores = {d["marcador"] for p in partes for d in p["documentos"]}
    internos = 0
    for p in partes:
        for d in p["documentos"]:
            for t in _tramos(d["bloques"]):
                assert t.get("enlace") is None, f"{d['ruta']}: enlace sin resolver"
                if t.get("interno"):
                    internos += 1
                    assert t["interno"].split("_")[0] in marcadores
    assert internos > 100
    # Las capturas del manual van con su tamaño.
    figuras = [b for d in partes[0]["documentos"] for b in d["bloques"] if b["tipo"] == "imagen"]
    assert figuras and all(f["archivo"] and f["archivo"]["ancho"] > 0 for f in figuras)
    changelog = next(d for p in partes for d in p["documentos"] if d["ruta"] == "CHANGELOG.md")
    assert not any(b["tipo"] == "titulo" and "Sin publicar" in str(b["tramos"]) for b in changelog["bloques"])
