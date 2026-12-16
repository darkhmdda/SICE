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
        try:
            # Fechas sin hora (p. ej. fecha de adquisición): «2019-08-01» -> «01/08/2019»
            return datetime.strptime(valor, "%Y-%m-%d").strftime("%d/%m/%Y")
        except ValueError:
            return valor
    return fecha.strftime("%d/%m/%Y %H:%M" if con_hora else "%d/%m/%Y")


def paginar(total: int, pagina: int, por_pagina: int) -> tuple[int, int, int]:
    """Devuelve (página válida, número de páginas, desplazamiento para OFFSET)."""
    paginas = max(1, -(-total // por_pagina))
    pagina = min(max(pagina, 1), paginas)
    return pagina, paginas, (pagina - 1) * por_pagina


def texto_o_nulo(valor) -> str | None:
    """Quita espacios; una cadena vacía se guarda como NULL."""
    if valor is None:
        return None
    valor = str(valor).strip()
    return valor or None


def fecha_valida(valor: str | None) -> bool:
    """True si es una fecha AAAA-MM-DD real (o está vacía)."""
    if not valor:
        return True
    try:
        datetime.strptime(valor, "%Y-%m-%d")
    except ValueError:
        return False
    return True


# Lo más grande que cabe en un INTEGER de SQLite.
ENTERO_MAXIMO = 2**63 - 1


def entero(valor) -> int:
    """int() que no acepta números que SQLite no puede guardar.

    Se usa como `request.args.get("x", type=entero)`: con un valor inválido o
    gigante, Flask devuelve el valor por omisión (None) en lugar de fallar al consultar.
    """
    numero = int(str(valor).strip())
    if abs(numero) > ENTERO_MAXIMO:
        raise ValueError("número fuera de rango")
    return numero


def formato_numero(valor) -> str:
    """8.0 -> «8», 0.5 -> «0.5», None -> «»."""
    if valor is None or valor == "":
        return ""
    try:
        return f"{float(valor):g}"
    except (TypeError, ValueError):
        return str(valor)
