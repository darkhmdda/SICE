"""Catálogos fijos del inventario: tipos de bien, estados y tipos de ubicación.

Las claves se guardan en la base de datos; los textos son los que se muestran.
Para agregar un tipo de bien basta con añadirlo a TIPOS_BIEN (no requiere
migración). Los estados sí están fijos en la base (CHECK).
"""

from __future__ import annotations

import re

TIPOS_BIEN = {
    "pc": "Computadora de escritorio",
    "laptop": "Laptop",
    "monitor": "Monitor",
    "teclado": "Teclado",
    "mouse": "Mouse",
    "proyector": "Proyector",
    "pantalla": "Pantalla / TV",
    "impresora": "Impresora / multifuncional",
    "no_break": "No-break / regulador",
    "red": "Equipo de red (switch, router, access point)",
    "bocinas": "Bocinas / audio",
    "camara": "Cámara / webcam",
    "cable": "Cable / adaptador",
    "mueble": "Mueble",
    "otro": "Otro",
}

# Tipos que pueden tener periféricos asignados («la PC del lugar 5»).
TIPOS_CON_PERIFERICOS = ("pc", "laptop")

# Tipos para los que tiene sentido capturar procesador, RAM, disco y sistema operativo.
TIPOS_CON_ESPECIFICACIONES = ("pc", "laptop")

ESTADOS = {
    "funciona": "Funciona",
    "con_falla": "Con falla",
    "fuera_de_servicio": "Fuera de servicio",
    "dado_de_baja": "Dado de baja",
}

# Estados que se pueden elegir con «Cambiar estado». La baja tiene su propio flujo.
ESTADOS_OPERATIVOS = ("funciona", "con_falla", "fuera_de_servicio")

# Color de Bootstrap para cada estado.
COLOR_ESTADO = {
    "funciona": "success",
    "con_falla": "warning",
    "fuera_de_servicio": "danger",
    "dado_de_baja": "secondary",
}

TIPOS_UBICACION = {
    "laboratorio": "Laboratorio",
    "oficina": "Oficina",
    "aula": "Aula",
    "bodega": "Bodega",
    "otro": "Otro",
}

TIPOS_MOVIMIENTO = {
    "alta": "Alta",
    "traslado": "Traslado",
    "cambio_estado": "Cambio de estado",
    "asignacion": "Asignación a equipo",
    "baja": "Baja",
}

MOTIVOS_BAJA = {
    "obsoleto": "Obsoleto",
    "descompuesto": "Descompuesto sin reparación",
    "robado": "Robado / extraviado",
    "chatarra": "Chatarra / desecho",
    "donado": "Donado / transferido",
    "otro": "Otro",
}

_PATRON_FOLIO = re.compile(r"^\s*EQ-?0*(\d+)\s*$", re.IGNORECASE)


def folio(bien_id: int) -> str:
    """Folio interno del SICE para un bien: EQ-00042. Se deriva del id."""
    return f"EQ-{bien_id:05d}"


def id_desde_folio(texto: str) -> int | None:
    """«EQ-00042», «eq42» o «EQ-42» -> 42. Devuelve None si no es un folio."""
    coincidencia = _PATRON_FOLIO.match(texto or "")
    return int(coincidencia.group(1)) if coincidencia else None
