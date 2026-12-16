import io
import re
from datetime import datetime

import pytest
from openpyxl import Workbook, load_workbook

from conftest import token
from sice.importacion import leer_fecha, normalizar_texto, tipo_ubicacion_probable


def excel(filas, titulo=None):
    libro = Workbook()
    hoja = libro.active
    if titulo:
        hoja.append([titulo])
        hoja.append([])
    for fila in filas:
        hoja.append(fila)
    salida = io.BytesIO()
    libro.save(salida)
    salida.seek(0)
    return salida


def subir(cliente, archivo, nombre="inventario.xlsx"):
    return cliente.post("/inventario/importar/", data={
        "archivo": (archivo, nombre), "csrf_token": token(cliente, "/inventario/importar/"),
    }, content_type="multipart/form-data")


def confirmar(cliente, html):
    valor = re.search(r'name="token" value="([0-9a-f]+)"', html).group(1)
    return cliente.post("/inventario/importar/confirmar", data={
        "token": valor, "nombre_archivo": "inventario.xlsx", "csrf_token": token(cliente, "/inventario/importar/"),
    })


ENCABEZADOS = ["Tipo", "Ubicación", "No. inventario oficial", "Marca", "Modelo", "Estado", "Fecha de adquisición",
               "RAM (GB)"]


def test_utilidades():
    assert normalizar_texto("No. de Inventario") == "nodeinventario"
    assert tipo_ubicacion_probable("Laboratorio de Cómputo 2") == "laboratorio"
    assert tipo_ubicacion_probable("Dirección") == "oficina"
    assert tipo_ubicacion_probable("Cancha") == "otro"
    assert leer_fecha(datetime(2019, 8, 1)) == ("2019-08-01", True)
    assert leer_fecha("15/08/2015") == ("2015-08-15", True)
    assert leer_fecha("2017") == ("2017-01-01", True)
    assert leer_fecha("ayer") == (None, False)


def test_plantilla_se_descarga_y_se_puede_reimportar(admin):
    respuesta = admin.get("/inventario/importar/plantilla")
    assert respuesta.status_code == 200
    libro = load_workbook(io.BytesIO(respuesta.data))
    assert libro.sheetnames == ["Inventario", "Ejemplo", "Catálogos"]
    assert libro["Inventario"].max_row == 1  # solo encabezados: el ejemplo va aparte
    # Llenar la plantilla y subirla
    hoja = libro["Inventario"]
    hoja.append(["Computadora de escritorio", "Laboratorio 1", "CEC-1", "Dell", "OptiPlex"])
    salida = io.BytesIO()
    libro.save(salida)
    salida.seek(0)
    html = subir(admin, salida).get_data(as_text=True)
    assert "Importar 1 bienes" in html


def test_importacion_completa(admin, consultar):
    archivo = excel([
        ENCABEZADOS,
        ["Computadora", "Laboratorio 1", "CEC-1", "Dell", "OptiPlex", "Funciona", datetime(2016, 3, 1), 8],
        ["Monitor", "Laboratorio 1", "CEC-2", "Dell", "E1916H", "con falla", "2016", None],
        [None, None, None, None, None, None, None, None],  # fila vacía: se ignora
        ["Proyector", "Dirección", 12345.0, "Epson", "X41", "", None, None],
    ], titulo="INVENTARIO CECYTEM SENGUIO")  # título arriba: los encabezados se buscan
    html = subir(admin, archivo).get_data(as_text=True)
    assert "Laboratorio 1" in html and "Se crearán estas ubicaciones" in html
    assert consultar("SELECT COUNT(*) FROM bienes")[0][0] == 0  # la vista previa no guarda nada
    respuesta = confirmar(admin, html)
    assert respuesta.status_code == 302
    filas = consultar("SELECT tipo, numero_inventario_oficial, estado, fecha_adquisicion, ram_gb FROM bienes ORDER BY id")
    assert [tuple(f) for f in filas] == [
        ("pc", "CEC-1", "funciona", "2016-03-01", 8.0),
        ("monitor", "CEC-2", "con_falla", "2016-01-01", None),
        ("proyector", "12345", "funciona", None, None),
    ]
    ubicaciones = {r["nombre"]: r["tipo"] for r in consultar("SELECT nombre, tipo FROM ubicaciones")}
    assert ubicaciones == {"Laboratorio 1": "laboratorio", "Dirección": "oficina"}
    assert consultar("SELECT COUNT(*) FROM movimientos WHERE tipo = 'alta' AND observaciones LIKE '%Excel%'")[0][0] == 3
    assert consultar("SELECT COUNT(*) FROM auditoria WHERE accion = 'inventario.importar'")[0][0] == 1
    # El monitor llegó «con falla»: se abre su reporte para que aparezca en Fallas.
    fallas = consultar("SELECT bien_id, estado, prioridad FROM fallas")
    assert [tuple(f) for f in fallas] == [(2, "abierta", "media")]
    assert consultar("SELECT estado FROM bienes WHERE id = 2")[0][0] == "con_falla"


def test_con_errores_no_se_importa_nada(admin, consultar):
    archivo = excel([
        ENCABEZADOS,
        ["Computadora", "Lab 1", "CEC-1", "Dell", "OptiPlex", "Funciona", None, None],
        ["Nave espacial", "Lab 1", "CEC-2", "X", "Y", "Funciona", None, None],
        ["Monitor", "", "CEC-1", "Dell", "E19", "Explotó", "ayer", "mucha"],
    ])
    html = subir(admin, archivo).get_data(as_text=True)
    for mensaje in ("no reconocido", "Falta la ubicación", "se repite en la fila", "Estado «Explotó»",
                    "Fecha «ayer»", "La RAM", "No se importó nada"):
        assert mensaje in html, mensaje
    assert 'name="token"' not in html
    assert consultar("SELECT COUNT(*) FROM bienes")[0][0] == 0


def test_numero_oficial_que_ya_existe(admin, consultar):
    subir_y_confirmar = lambda filas: confirmar(admin, subir(admin, excel(filas)).get_data(as_text=True))
    subir_y_confirmar([ENCABEZADOS, ["Computadora", "Lab 1", "CEC-1", "Dell", "A", "", None, None]])
    html = subir(admin, excel([ENCABEZADOS, ["Monitor", "Lab 1", "CEC-1", "Dell", "B", "", None, None]])).get_data(as_text=True)
    assert "ya lo tiene EQ-00001" in html


def test_archivo_invalido_o_sin_encabezados(admin):
    html = subir(admin, io.BytesIO(b"esto no es excel")).get_data(as_text=True)
    assert "No se pudo leer el archivo" in html
    html = subir(admin, excel([["a", "b"], [1, 2]])).get_data(as_text=True)
    assert "No se encontraron los encabezados" in html
    html = subir(admin, excel([["Marca", "Modelo"], ["Dell", "X"]])).get_data(as_text=True)
    assert "Faltan columnas obligatorias: Tipo, Ubicación" in html
    respuesta = admin.post("/inventario/importar/", data={
        "archivo": (io.BytesIO(b"x"), "datos.xls"), "csrf_token": token(admin, "/inventario/importar/"),
    }, content_type="multipart/form-data", follow_redirects=True)
    assert "debe ser .xlsx" in respuesta.get_data(as_text=True)


def test_token_invalido_no_importa(admin):
    respuesta = admin.post("/inventario/importar/confirmar", data={
        "token": "../../etc/passwd", "csrf_token": token(admin, "/inventario/importar/"),
    }, follow_redirects=True)
    assert "ya no está disponible" in respuesta.get_data(as_text=True)


@pytest.mark.parametrize("encabezado,campo", [
    ("No. de Inventario", "numero_inventario_oficial"), ("Número de inventario", "numero_inventario_oficial"),
    ("No. inventario oficial", "numero_inventario_oficial"), ("Núm. de serie", "numero_serie"),
    ("Área", "ubicacion"), ("Resguardante", "responsable_resguardo"), ("Memoria RAM", "ram_gb"),
    ("S.O.", "sistema_operativo"), ("Año", "fecha_adquisicion"), ("Condición", "estado"),
])
def test_encabezados_alternativos(encabezado, campo):
    from sice.importacion import _ALIAS_INVERSO
    assert _ALIAS_INVERSO.get(normalizar_texto(encabezado)) == campo


# --- Periféricos asignados a su computadora (v0.9.0) ---

PERIFERICOS = ["Tipo", "Ubicación", "No. inventario oficial", "No. de serie", "Descripción", "Pertenece a"]


def test_importacion_asigna_perifericos(admin, consultar):
    archivo = excel([
        PERIFERICOS,
        # El monitor viene ANTES que su computadora: igual se liga.
        ["Monitor", "Laboratorio 1", "CEC-10", None, "Monitor lugar 1", "CEC-1"],
        ["Computadora", "Laboratorio 1", "CEC-1", "SN-AAA", "PC lugar 1", None],
        ["Teclado", "Laboratorio 1", None, None, "Teclado lugar 1", "sn-aaa"],         # por serie, sin importar mayúsculas
        ["Computadora", "Laboratorio 2", "CEC-2", None, "PC lugar 1", None],
        ["Mouse", "Laboratorio 2", None, None, "Mouse lugar 1", "PC lugar 1"],          # descripción repetida: la de su lugar
        ["Monitor", "Bodega", "CEC-11", None, "Monitor suelto", None],
    ])
    html = subir(admin, archivo).get_data(as_text=True)
    assert "Importar 6 bienes" in html and "fila 3" in html
    assert confirmar(admin, html).status_code == 302
    bienes = {r["numero_inventario_oficial"] or r["descripcion"]: r for r in consultar(
        "SELECT b.*, u.nombre AS lugar FROM bienes b JOIN ubicaciones u ON u.id = b.ubicacion_id")}
    pc1, pc2 = bienes["CEC-1"]["id"], bienes["CEC-2"]["id"]
    assert bienes["CEC-10"]["asignado_a_id"] == pc1
    assert bienes["Teclado lugar 1"]["asignado_a_id"] == pc1
    assert bienes["Mouse lugar 1"]["asignado_a_id"] == pc2 and bienes["Mouse lugar 1"]["lugar"] == "Laboratorio 2"
    assert bienes["CEC-11"]["asignado_a_id"] is None
    assert consultar("SELECT COUNT(*) FROM movimientos WHERE tipo = 'alta' AND asignado_nuevo_id IS NOT NULL")[0][0] == 3
    detalle = consultar("SELECT detalle FROM auditoria WHERE accion = 'inventario.importar'")[0][0]
    assert '"perifericos_asignados": 3' in detalle


def test_perifericos_de_computadoras_ya_registradas(admin, consultar):
    primero = excel([PERIFERICOS, ["Computadora", "Laboratorio 1", "CEC-1", None, "PC 1", None]])
    confirmar(admin, subir(admin, primero).get_data(as_text=True))
    archivo = excel([
        PERIFERICOS,
        ["Monitor", "Laboratorio 1", "CEC-20", None, "Monitor", "EQ-1"],       # por folio
        ["Mouse", "Bodega", "CEC-21", None, "Mouse", "cec-1"],                 # por número oficial; toma el lugar de la PC
    ])
    html = subir(admin, archivo).get_data(as_text=True)
    assert "EQ-00001" in html
    confirmar(admin, html)
    filas = consultar("SELECT numero_inventario_oficial, asignado_a_id, ubicacion_id FROM bienes WHERE asignado_a_id IS NOT NULL ORDER BY id")
    pc = consultar("SELECT ubicacion_id FROM bienes WHERE id = 1")[0][0]
    assert [tuple(f) for f in filas] == [("CEC-20", 1, pc), ("CEC-21", 1, pc)]


def test_errores_de_pertenece_a(admin, consultar):
    archivo = excel([
        PERIFERICOS,
        ["Computadora", "Laboratorio 1", "CEC-1", None, "PC lugar 1", "CEC-2"],
        ["Computadora", "Laboratorio 1", "CEC-2", None, "PC lugar 1", None],
        ["Monitor", "Laboratorio 3", None, None, "Monitor", "PC lugar 1"],     # dos «PC lugar 1» y ninguna en su lugar
        ["Mouse", "Laboratorio 1", None, None, "Mouse", "CEC-999"],
        ["Teclado", "Laboratorio 1", None, None, "Teclado", "EQ-00500"],
    ])
    html = subir(admin, archivo).get_data(as_text=True)
    assert "Una computadora no pertenece a otra" in html
    assert "coincide con varias computadoras" in html
    assert "No se encontró la computadora «CEC-999»" in html
    assert "«EQ-00500» no es una computadora" in html
    assert "No se importó nada" in html
    assert consultar("SELECT COUNT(*) FROM bienes")[0][0] == 0


def test_plantilla_trae_la_columna_pertenece_a(admin):
    libro = load_workbook(io.BytesIO(admin.get("/inventario/importar/plantilla").data))
    encabezados = [c.value for c in libro["Inventario"][1]]
    assert "Pertenece a (computadora)" in encabezados
    ejemplo = [c.value for c in libro["Ejemplo"][3]]
    assert ejemplo[encabezados.index("Pertenece a (computadora)")] == "CECYTEM-0001"
