"""Interfaz común: celular y botones de navegación (decisión 0019)."""

import re
from pathlib import Path

PLANTILLAS = Path(__file__).resolve().parent.parent / "sice" / "templates"


def test_botones_de_navegacion_y_script(admin):
    html = admin.get("/inventario/").get_data(as_text=True)
    for accion in ("atras", "adelante", "recargar"):
        assert f'data-navegar="{accion}"' in html
    assert "/static/js/sice.js" in html
    js = admin.get("/static/js/sice.js").get_data(as_text=True)
    assert "data-label" in js and "no-tarjetas" in js


def test_horario_semanal_no_se_convierte_en_tarjetas():
    assert "horario-semana no-tarjetas" in (PLANTILLAS / "laboratorio/semana.html").read_text(encoding="utf-8")


def test_filas_de_botones_bajan_de_renglon():
    """En el celular, una fila de botones sin flex-wrap se sale de la pantalla."""
    sin_wrap = []
    for plantilla in PLANTILLAS.rglob("*.html"):
        for numero, linea in enumerate(plantilla.read_text(encoding="utf-8").splitlines(), 1):
            if re.search(r'class="d-flex gap-2(?: align-items-center)?(?: fs-5)?"', linea) and "<form" not in linea:
                sin_wrap.append(f"{plantilla.relative_to(PLANTILLAS)}:{numero}")
    assert not sin_wrap, sin_wrap


def test_tablas_con_titulos_para_las_tarjetas():
    """Las tablas de las listas necesitan <thead> para que sice.js sepa el nombre de cada columna."""
    for nombre in ("inventario/lista.html", "fallas/lista.html", "prestamos/lista.html", "auditoria/lista.html",
                   "mantenimiento/lista.html", "software/lista.html", "consumibles/lista.html", "usuarios/lista.html"):
        assert "<thead" in (PLANTILLAS / nombre).read_text(encoding="utf-8"), nombre
