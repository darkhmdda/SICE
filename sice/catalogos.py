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
    if not coincidencia or len(coincidencia.group(1)) > 9:  # más dígitos: no es un folio real
        return None
    return int(coincidencia.group(1))


# --- Fallas (fase 2) -------------------------------------------------------

TIPOS_FALLA = {
    "no_enciende": "No enciende",
    "lento": "Lento / se traba",
    "virus": "Virus o programas extraños",
    "software": "Falta un programa o no abre",
    "hardware": "Pieza dañada (disco, fuente, memoria…)",
    "periferico": "Monitor, teclado, mouse u otro periférico",
    "red": "Red / internet",
    "imagen_audio": "Imagen o audio (proyector, bocinas)",
    "configuracion": "Configuración cambiada",
    "otro": "Otro",
}

# Causa de la falla: probable al reportarla, obligatoria al resolverla.
# Sirve para las estadísticas de la fase 5 (problemas 13, 14, 17 y 21).
CAUSAS_FALLA = {
    "desgaste": "Desgaste / antigüedad",
    "electrica": "Problema eléctrico (voltaje, apagón)",
    "mal_uso": "Mal uso",
    "virus": "Virus (USB u otro medio)",
    "software": "Falla de software o actualización",
    "defecto": "Defecto de fábrica",
    "desconocida": "Desconocida",
    "otra": "Otra",
}

PRIORIDADES = {"alta": "Alta", "media": "Media", "baja": "Baja"}
COLOR_PRIORIDAD = {"alta": "danger", "media": "warning", "baja": "secondary"}
# Orden para la lista de pendientes (alta primero).
ORDEN_PRIORIDAD = {"alta": 0, "media": 1, "baja": 2}

ESTADOS_FALLA = {
    "abierta": "Abierta",
    "en_proceso": "En proceso",
    "resuelta": "Resuelta",
    "cancelada": "Cancelada",
}
COLOR_ESTADO_FALLA = {"abierta": "danger", "en_proceso": "primary", "resuelta": "success", "cancelada": "secondary"}
ESTADOS_PENDIENTES = ("abierta", "en_proceso")

TIPOS_SEGUIMIENTO = {
    "reporte": "Reporte",
    "atencion": "En atención",
    "nota": "Nota",
    "prioridad": "Cambio de prioridad",
    "resolucion": "Resuelta",
    "cancelacion": "Cancelada",
    "reapertura": "Reabierta",
}

# Días sin cerrar a partir de los cuales una falla se marca como atrasada.
DIAS_ATRASO = {"alta": 2, "media": 7, "baja": 15}

# Gravedad de los estados de un bien: un reporte nunca «mejora» el estado.
GRAVEDAD_ESTADO = {"funciona": 0, "con_falla": 1, "fuera_de_servicio": 2}


# --- Mantenimiento (fase 2) ------------------------------------------------

TIPOS_MANTENIMIENTO = {
    "limpieza": "Limpieza (física)",
    "formateo": "Formateo / reinstalación del sistema",
    "instalacion_software": "Instalación de programas",
    "antivirus": "Actualización de antivirus",
    "reparacion": "Reparación",
    "cambio_pieza": "Cambio de pieza",
    "configuracion": "Configuración / optimización",
    "revision": "Revisión general",
    "otro": "Otro",
}


def folio_falla(anio: int, numero: int) -> str:
    """Folio de una falla: F-2027-0001."""
    return f"F-{anio}-{numero:04d}"


_PATRON_FOLIO_FALLA = re.compile(r"^\s*F-?(\d{4})-?0*(\d+)\s*$", re.IGNORECASE)


def partes_folio_falla(texto: str) -> tuple[int, int] | None:
    """«F-2027-0003» o «f2027-3» -> (2027, 3)."""
    coincidencia = _PATRON_FOLIO_FALLA.match(texto or "")
    if not coincidencia or len(coincidencia.group(2)) > 9:  # más dígitos: no es un folio real
        return None
    return int(coincidencia.group(1)), int(coincidencia.group(2))


# ---------------------------------------------------------------------------
# Préstamos (fase 3)
# ---------------------------------------------------------------------------

ESTADOS_PRESTAMO = {
    "activo": "Prestado",
    "devuelto": "Devuelto",
    "cancelado": "Cancelado",
}

COLOR_ESTADO_PRESTAMO = {"activo": "primary", "devuelto": "success", "cancelado": "secondary"}

CONDICIONES_DEVOLUCION = {
    "bien": "Regresó bien",
    "con_detalles": "Regresó con detalles menores",
    "con_falla": "Regresó con falla (se reporta)",
}

# Hora en que normalmente se espera la devolución si no se indica otra (fin del turno).
# Supuesto: ver docs/pendientes-validacion.md.
HORA_DEVOLUCION = "15:00"

# Estados en los que un bien no se puede prestar.
ESTADOS_NO_PRESTABLES = ("fuera_de_servicio", "dado_de_baja")


def folio_prestamo(anio: int, numero: int) -> str:
    """Folio de un préstamo: P-2027-0001."""
    return f"P-{anio}-{numero:04d}"


_PATRON_FOLIO_PRESTAMO = re.compile(r"^\s*P-?(\d{4})-?0*(\d+)\s*$", re.IGNORECASE)


def partes_folio_prestamo(texto: str) -> tuple[int, int] | None:
    """«P-2027-0003» o «p2027-3» -> (2027, 3)."""
    coincidencia = _PATRON_FOLIO_PRESTAMO.match(texto or "")
    if not coincidencia or len(coincidencia.group(2)) > 9:  # más dígitos: no es un folio real
        return None
    return int(coincidencia.group(1)), int(coincidencia.group(2))


# ---------------------------------------------------------------------------
# Mantenimiento preventivo (fase 5)
# ---------------------------------------------------------------------------

# Días antes de la fecha en que un servicio aparece como «próximo».
DIAS_AVISO_PREVENTIVO = 7

ESTADOS_PREVENTIVO = {
    "vencido": "Toca ya",
    "proximo": "Próximo",
    "al_dia": "Al día",
}
COLOR_ESTADO_PREVENTIVO = {"vencido": "danger", "proximo": "warning", "al_dia": "success"}

# Solo reciben servicio preventivo los equipos en uso (no los fuera de servicio ni las bajas).
ESTADOS_CON_PREVENTIVO = ("funciona", "con_falla")


# ---------------------------------------------------------------------------
# Extras (fase 6)
# ---------------------------------------------------------------------------

TIPOS_LICENCIA = {
    "libre": "Software libre",
    "gratuita": "Gratuita",
    "educativa": "Licencia educativa",
    "comercial": "Comercial (de pago)",
}

# Días antes del vencimiento de una licencia en que se avisa.
DIAS_AVISO_LICENCIA = 30

ESTADOS_RESERVACION = {"activa": "Activa", "cancelada": "Cancelada"}

# Horario del plantel para la vista semanal de reservaciones (supuesto: pendientes-validacion).
HORA_APERTURA = "07:00"
HORA_CIERRE = "21:00"

TIPOS_MOVIMIENTO_CONSUMIBLE = {
    "entrada": "Entrada (compra o donación)",
    "salida": "Salida (se entregó o se usó)",
    "ajuste": "Ajuste (conteo físico)",
}

# Sugerencias para la unidad de un consumible (se puede escribir otra).
UNIDADES_CONSUMIBLE = ("pieza", "caja", "paquete", "cartucho", "rollo", "litro", "metro", "juego")
