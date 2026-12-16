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
