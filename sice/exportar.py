"""Exportar listas a Excel (openpyxl) y PDF (fpdf2), sin internet.

Cada módulo describe sus columnas y entrega las filas; aquí se arma el archivo:

    columnas = [Columna("Folio", lambda b: folio(b["id"]), 12), ...]
    return exportar.respuesta("xlsx", "inventario", "Inventario", columnas, filas, detalle="Laboratorio 1")

* Excel: encabezado fijo, filtros, anchos de columna y los datos tal cual
  (números como números) para que se puedan seguir trabajando.
* PDF: tamaño carta, horizontal si hay muchas columnas; cada página repite el
  encabezado de la tabla y lleva el número de página y la fecha de impresión.
  Solo van las columnas marcadas con pdf=True (las más útiles impresas).
"""

from __future__ import annotations

import io
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from flask import abort, send_file

FORMATOS = ("xlsx", "pdf")
VERDE = (31, 111, 67)  # #1f6f43, el verde del SICE
_LOGO = Path(__file__).parent / "static" / "img" / "sice-64.png"
ESCUELA = "CECyTEM plantel Senguio"


@dataclass
class Columna:
    titulo: str
    valor: Callable[[Any], Any]
    ancho: float = 12          # ancho relativo (en Excel, caracteres aproximados)
    pdf: bool = True           # ¿aparece en el PDF?


def respuesta(formato: str, nombre: str, titulo: str, columnas: list[Columna], filas: list,
              detalle: str = "", firmas: list[str] | None = None):
    """Archivo para descargar. «nombre» es el inicio del nombre del archivo (sin acentos)."""
    if formato not in FORMATOS:
        abort(404)
    momento = datetime.now()
    archivo = f"{nombre}-{momento:%Y%m%d-%H%M}.{formato}"
    if formato == "xlsx":
        contenido = excel(titulo, columnas, filas, detalle, momento)
        tipo = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    else:
        contenido = pdf(titulo, columnas, filas, detalle, momento, firmas)
        tipo = "application/pdf"
    return send_file(io.BytesIO(contenido), mimetype=tipo, as_attachment=True, download_name=archivo)


# ---------------------------------------------------------------------------
# Excel
# ---------------------------------------------------------------------------

def excel(titulo: str, columnas: list[Columna], filas: list, detalle: str, momento: datetime) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    libro = Workbook()
    hoja = libro.active
    hoja.title = titulo[:31]
    hoja["A1"] = f"{titulo} · {ESCUELA}"
    hoja["A1"].font = Font(bold=True, size=13)
    hoja["A2"] = " · ".join(x for x in (detalle, f"Generado el {momento:%d/%m/%Y %H:%M}", f"{len(filas)} registros") if x)
    hoja["A2"].font = Font(italic=True, color="666666")

    encabezado = 4
    relleno = PatternFill("solid", fgColor="1F6F43")
    for numero, columna in enumerate(columnas, start=1):
        celda = hoja.cell(row=encabezado, column=numero, value=columna.titulo)
        celda.font = Font(bold=True, color="FFFFFF")
        celda.fill = relleno
        celda.alignment = Alignment(vertical="center", wrap_text=True)
        hoja.column_dimensions[get_column_letter(numero)].width = max(8, columna.ancho)
    for indice, fila in enumerate(filas, start=encabezado + 1):
        for numero, columna in enumerate(columnas, start=1):
            valor = _valor_excel(columna.valor(fila))
            celda = hoja.cell(row=indice, column=numero, value=valor)
            if isinstance(valor, str) and valor.startswith("="):
                celda.data_type = "s"  # texto, nunca fórmula
    hoja.freeze_panes = hoja.cell(row=encabezado + 1, column=1)
    if filas:
        hoja.auto_filter.ref = f"A{encabezado}:{get_column_letter(len(columnas))}{encabezado + len(filas)}"
    salida = io.BytesIO()
    libro.save(salida)
    return salida.getvalue()


def _valor_excel(valor):
    if valor is None:
        return ""
    if isinstance(valor, (int, float, str)):
        return valor
    return str(valor)


# ---------------------------------------------------------------------------
# PDF
# ---------------------------------------------------------------------------

# Caracteres que la fuente básica del PDF (Latin-1) no tiene.
_REEMPLAZOS = str.maketrans({"—": "-", "–": "-", "→": "->", "…": "...", "“": '"', "”": '"', "‘": "'",
                             "’": "'", "•": "-", "≥": ">=", "≤": "<="})


def texto_pdf(valor) -> str:
    if valor is None:
        return ""
    texto = str(valor).translate(_REEMPLAZOS)
    return texto.encode("latin-1", "replace").decode("latin-1")


def pdf(titulo: str, columnas: list[Columna], filas: list, detalle: str, momento: datetime,
        firmas: list[str] | None = None) -> bytes:
    from fpdf import FPDF
    from fpdf.fonts import FontFace

    visibles = [c for c in columnas if c.pdf]
    horizontal = sum(c.ancho for c in visibles) > 110

    class Documento(FPDF):
        def header(self):
            if _LOGO.exists():
                self.image(str(_LOGO), x=self.l_margin, y=8, h=11)
            self.set_xy(self.l_margin + 14, 8)
            self.set_font("Helvetica", "B", 13)
            self.cell(0, 6, texto_pdf(titulo), new_x="LMARGIN", new_y="NEXT")
            self.set_x(self.l_margin + 14)
            self.set_font("Helvetica", "", 8.5)
            self.set_text_color(90)
            self.cell(0, 5, texto_pdf(" · ".join(x for x in (ESCUELA, detalle) if x)), new_x="LMARGIN", new_y="NEXT")
            self.set_text_color(0)
            self.ln(4)

        def footer(self):
            self.set_y(-12)
            self.set_font("Helvetica", "", 7.5)
            self.set_text_color(110)
            self.cell(0, 5, texto_pdf(f"SICE · Impreso el {momento:%d/%m/%Y %H:%M} · {len(filas)} registros"))
            self.cell(0, 5, f"Página {self.page_no()} de {{nb}}", align="R")

    documento = Documento(orientation="L" if horizontal else "P", unit="mm", format="Letter")
    documento.set_title(texto_pdf(titulo))
    documento.set_author("SICE")
    documento.set_auto_page_break(True, margin=16)
    documento.add_page()
    documento.set_font("Helvetica", "", 8)
    if not filas:
        documento.cell(0, 8, "No hay registros con esos filtros.")
    else:
        with documento.table(
            col_widths=[c.ancho for c in visibles],
            headings_style=FontFace(emphasis="BOLD", color=255, fill_color=VERDE),
            cell_fill_color=(242, 247, 244), cell_fill_mode="ROWS",
            line_height=4.2, text_align="LEFT", padding=1, repeat_headings=1,
        ) as tabla:
            encabezado = tabla.row()
            for columna in visibles:
                encabezado.cell(texto_pdf(columna.titulo))
            for fila in filas:
                renglon = tabla.row()
                for columna in visibles:
                    renglon.cell(texto_pdf(columna.valor(fila)))
    if firmas:
        _firmas(documento, firmas)
    return bytes(documento.output())


def _firmas(documento, firmas: list[str]) -> None:
    """Renglones para firmar al final (p. ej. el inventario de un laboratorio)."""
    if documento.get_y() > documento.h - 50:
        documento.add_page()
    documento.ln(22)
    ancho = (documento.epw - 10 * (len(firmas) - 1)) / len(firmas)
    y = documento.get_y()
    for numero, firma in enumerate(firmas):
        x = documento.l_margin + numero * (ancho + 10)
        documento.line(x + 8, y, x + ancho - 8, y)
        documento.set_xy(x, y + 1)
        documento.cell(ancho, 5, texto_pdf(firma), align="C")
