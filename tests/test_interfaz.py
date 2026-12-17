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


def test_titulos_de_pagina_sin_html(admin):
    """El título de la ventana no debe llevar código (en Reportes salía todo un bloque de HTML)."""
    for ruta in ("/", "/inventario/", "/fallas/", "/mantenimiento/", "/mantenimiento/preventivo/", "/prestamos/",
                 "/reportes/", "/reportes/etiquetas", "/laboratorio/", "/laboratorio/bitacora", "/software/",
                 "/consumibles/", "/ubicaciones/", "/usuarios/", "/auditoria/", "/respaldos/", "/manual/",
                 "/inventario/nuevo", "/fallas/nueva", "/prestamos/nuevo", "/mi-cuenta/contrasena"):
        html = admin.get(ruta).get_data(as_text=True)
        titulo = re.search(r"<title>(.*?)</title>", html, re.S).group(1)
        assert "<" not in titulo and "\n" not in titulo.strip(), (ruta, titulo[:80])
        assert titulo.endswith("· SICE CECyTEM Senguio"), (ruta, titulo)


def test_botones_de_navegacion_fuera_de_la_barra(admin):
    html = admin.get("/").get_data(as_text=True)
    barra = html[html.index("<nav class=\"navbar"):html.index("</nav>")]
    assert "data-navegar" not in barra
    # Justo debajo del logo: después de la barra y antes del contenido.
    assert html.index("</nav>") < html.index("data-navegar") < html.index("<main")
    assert 'class="container-fluid barra-navegacion' in html


def test_todas_las_paginas_usan_la_base():
    """Ninguna página arma su propio <html>: así todas tienen el menú, ← → ⟳ y sice.js,
    también las hojas para imprimir, el vale de préstamo y las etiquetas."""
    sueltas = [p.name for p in PLANTILLAS.rglob("*.html")
               if "<html" in p.read_text(encoding="utf-8") and p.name != "base.html"]
    assert sueltas == []
    base = (PLANTILLAS / "base.html").read_text(encoding="utf-8")
    assert '{% include "_navegacion.html" %}' in base
    assert "js/sice.js" in base and 'name="viewport"' in base


def test_menu_en_etiquetas(admin):
    html = admin.get("/reportes/etiquetas").get_data(as_text=True)
    assert "navbar-sice" in html and 'data-navegar="atras"' in html and "/static/js/sice.js" in html
    assert "<title>Etiquetas · SICE CECyTEM Senguio</title>" in html
