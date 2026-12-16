"""Funciones pequeñas que se usan en varios módulos."""

from __future__ import annotations

from datetime import datetime

FORMATO_BD = "%Y-%m-%d %H:%M:%S"


def ahora() -> str:
    """Fecha y hora local actual en el formato que se guarda en la base de datos.

    Se usa la hora local de la PC (la del plantel) y no UTC, porque el sistema
    funciona en un solo lugar y así las fechas se leen igual en la base de
    datos que en pantalla.
    """
    return datetime.now().strftime(FORMATO_BD)


def formato_fecha(valor: str | None, con_hora: bool = True) -> str:
    """Convierte «2027-01-15 09:30:00» en «15/01/2027 09:30» para mostrarlo."""
    if not valor:
        return ""
    try:
        fecha = datetime.strptime(valor, FORMATO_BD)
    except ValueError:
        return valor
    return fecha.strftime("%d/%m/%Y %H:%M" if con_hora else "%d/%m/%Y")
