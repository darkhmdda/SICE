"""Manual de usuario: el lector de Markdown, las páginas y que el texto del manual esté completo."""

import re
from pathlib import Path

from conftest import enviar, iniciar_sesion
from sice import marcado

MANUAL = Path(__file__).resolve().parent.parent / "docs" / "manual"


# --- Lector de Markdown ---------------------------------------------------------------------

def test_lista_anidada_tabla_y_aviso():
    bloques = marcado.analizar(
        "1. uno\n   - a\n   - b\n2. dos\n\n"
        "> [!TIP]\n> Usa **Guardar**\n\n"
        "| Campo | Valor |\n|:-:|---|\n| `x\\|y` | [inventario](02-inventario.md#ubicaciones) |\n"
    )
    assert [b["tipo"] for b in bloques] == ["lista", "aviso", "tabla"]
    lista = bloques[0]
    assert lista["ordenada"] and len(lista["elementos"]) == 2
    assert lista["elementos"][0][1]["tipo"] == "lista"  # la sublista va dentro del primer elemento
    assert bloques[1]["clase"] == "tip"
    tabla = bloques[2]
    assert tabla["alineacion"] == ["centro", "izquierda"]
    assert tabla["filas"][0][0][0] == {"texto": "x|y", "codigo": True, "negrita": False, "cursiva": False,
                                       "enlace": None}
    html = marcado.a_html(bloques)
    assert "<ol><li><p>uno</p>\n<ul>" in html
    assert "alert-success" in html and "<strong>Guardar</strong>" in html
    assert '<a href="02-inventario.md#ubicaciones">inventario</a>' in html


def test_lista_con_tabla_dentro_y_parrafo_que_sigue():
    bloques = marcado.analizar("2. **Excel propio:** se acepta:\n\n   | a | b |\n   |---|---|\n   | 1 | 2 |\n"
                               "3. Sigue\n   en otro renglón\n")
    elementos = bloques[0]["elementos"]
    assert [b["tipo"] for b in elementos[0]] == ["parrafo", "tabla"]
    assert marcado.texto_plano(elementos[1][0]["tramos"]) == "Sigue en otro renglón"
    assert bloques[0]["inicio"] == 2


def test_el_html_escrito_se_muestra_como_texto():
    html = marcado.a_html(marcado.analizar('<script>alert(1)</script> y [x](javascript:alert(1)) "a"'))
    assert "<script>" not in html and "&lt;script&gt;" in html
    assert "&quot;a&quot;" in html


def test_anclas_como_github():
    assert marcado.ancla("Atender y resolver (administrador)") == "atender-y-resolver-administrador"
    assert marcado.ancla("Si alguien olvidó su contraseña") == "si-alguien-olvidó-su-contraseña"
    bloques = marcado.ids_unicos(marcado.analizar("## Uno\n## Uno\n## Uno"))
    assert [b["id"] for b in bloques] == ["uno", "uno-1", "uno-2"]


def test_toda_la_documentacion_se_puede_leer():
    raiz = MANUAL.parent.parent
    for archivo in [*raiz.glob("docs/**/*.md"), raiz / "CHANGELOG.md", raiz / "README.md"]:
        marcado.a_html(marcado.analizar(archivo.read_text(encoding="utf-8")))


# --- El texto del manual ----------------------------------------------------------------------

def _enlaces_e_imagenes(bloques):
    for b in bloques:
        for t in b.get("tramos", []):
            if "imagen" in t:
                yield "imagen", t["imagen"]
            elif t["enlace"]:
                yield "enlace", t["enlace"]
        if b["tipo"] == "imagen":
            yield "imagen", b["src"]
        for hijos in b.get("elementos", []):
            yield from _enlaces_e_imagenes(hijos)
        yield from _enlaces_e_imagenes(b.get("bloques", []))
        if b["tipo"] == "tabla":
            for fila in [b["encabezado"], *b["filas"]]:
                for celda in fila:
                    yield from _enlaces_e_imagenes([{"tipo": "celda", "tramos": celda}])


def _ids(archivo):
    def recorrer(bloques):
        for b in bloques:
            if b["tipo"] == "titulo":
                yield b["id"]
            for hijos in b.get("elementos", []):
                yield from recorrer(hijos)
            yield from recorrer(b.get("bloques", []))
    return set(recorrer(marcado.ids_unicos(marcado.analizar(archivo.read_text(encoding="utf-8")))))


def test_enlaces_e_imagenes_del_manual_existen():
    archivos = sorted(MANUAL.glob("*.md"))
    assert len(archivos) >= 11
    for archivo in archivos:
        bloques = marcado.analizar(archivo.read_text(encoding="utf-8"))
        for clase, destino in _enlaces_e_imagenes(bloques):
            if destino.startswith(("http://", "https://")):
                continue
            if clase == "imagen":
                assert (MANUAL / destino).is_file(), f"{archivo.name}: falta la imagen {destino}"
                continue
            ruta, _, seccion = destino.partition("#")
            objetivo = MANUAL / ruta if ruta else archivo
            assert objetivo.is_file(), f"{archivo.name}: enlace roto {destino}"
            if seccion:
                assert seccion in _ids(objetivo), f"{archivo.name}: no existe la sección {destino}"


def test_cada_capitulo_esta_en_la_portada():
    portada = (MANUAL / "README.md").read_text(encoding="utf-8")
    for archivo in MANUAL.glob("[0-9][0-9]-*.md"):
        assert f"({archivo.name})" in portada, f"{archivo.name} no está en la portada del manual"


# --- Las páginas ----------------------------------------------------------------------------

def test_manual_pide_iniciar_sesion(client):
    from conftest import crear_admin
    crear_admin(client)
    respuesta = client.get("/manual/")
    assert respuesta.status_code == 302 and "/login" in respuesta.headers["Location"]


def test_portada_capitulos_e_imagenes(admin):
    portada = admin.get("/manual/").get_data(as_text=True)
    assert "Manual de usuario" in portada
    for archivo in sorted(MANUAL.glob("[0-9][0-9]-*.md")):
        nombre = re.sub(r"^\d\d-", "", archivo.stem)
        assert f'href="/manual/{nombre}"' in portada
        pagina = admin.get(f"/manual/{nombre}")
        assert pagina.status_code == 200, nombre
    inventario = admin.get("/manual/inventario").get_data(as_text=True)
    assert '<h2 id="importar-desde-excel">' in inventario
    assert 'href="/manual/fallas"' in inventario                     # enlaces entre capítulos
    assert 'src="/manual/img/ficha.png"' in inventario                # imágenes servidas por el SICE
    assert "En este capítulo" in inventario and "Preguntas frecuentes" in inventario
    imagen = admin.get("/manual/img/ficha.png")
    assert imagen.status_code == 200 and imagen.mimetype == "image/png"
    assert admin.get("/manual/no-existe").status_code == 404
    assert admin.get("/manual/img/../README.md").status_code == 404


def test_buscar_en_el_manual(admin):
    pagina = admin.get("/manual/buscar?q=CONTRASENA olvido").get_data(as_text=True)  # sin acentos ni mayúsculas
    assert "Si alguien olvidó su contraseña" in pagina
    assert 'href="/manual/administracion#si-alguien-olvidó-su-contraseña"' in pagina
    assert "No se encontró" in admin.get("/manual/buscar?q=zzzxxyy").get_data(as_text=True)
    assert admin.get("/manual/buscar").status_code == 200


def test_boton_ayuda_abre_el_capitulo_de_la_pantalla(admin):
    assert 'href="/manual/fallas"' in admin.get("/fallas/").get_data(as_text=True)
    assert 'href="/manual/inventario"' in admin.get("/ubicaciones/").get_data(as_text=True)
    assert 'href="/manual/primeros-pasos"' in admin.get("/").get_data(as_text=True)


def test_docente_lee_el_manual(app, admin):
    enviar(admin, "/usuarios/nuevo", {"nombre": "Prof. Luis", "usuario": "luis", "rol": "docente",
                                      "password": "inicial-123", "confirmacion": "inicial-123"})
    docente = app.test_client()
    iniciar_sesion(docente, "luis", "inicial-123")
    enviar(docente, "/mi-cuenta/contrasena", {"actual": "inicial-123", "nueva": "nueva-clave-1",
                                          "confirmacion": "nueva-clave-1"})
    assert docente.get("/manual/prestamos").status_code == 200
