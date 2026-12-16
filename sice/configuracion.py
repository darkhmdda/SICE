"""Configuración de la instalación: archivo «sice.ini» en la carpeta de datos.

Guarda lo que depende de la PC y no de los datos del plantel, por eso no va en
la base de datos (y sobrevive a una restauración de respaldo):

    [servidor]
    red = 0          ; 1 = aceptar conexiones de otras PCs de la red local
    puerto = 8090

    [respaldos]
    copia_en =       ; carpeta adicional (USB, otro disco) donde también se copia cada respaldo
    copia_nube =     ; carpeta sincronizada con la nube (OneDrive, Google Drive…), fase 6
    conservar = 30   ; respaldos automáticos que se conservan

El instalador crea este archivo (decisión 0011). Si no existe, se usan los valores por omisión.
"""

from __future__ import annotations

import configparser
import io
from pathlib import Path

from .utiles import escribir_seguro

PUERTO_PREDETERMINADO = 8090
CONSERVAR_PREDETERMINADO = 30

_VALORES = {
    "servidor": {"red": "0", "puerto": str(PUERTO_PREDETERMINADO)},
    "respaldos": {"copia_en": "", "copia_nube": "", "conservar": str(CONSERVAR_PREDETERMINADO)},
}


def archivo(directorio: str | Path) -> Path:
    return Path(directorio) / "sice.ini"


def leer(directorio: str | Path) -> dict:
    """Devuelve la configuración ya interpretada, con valores por omisión si falta algo."""
    ini = configparser.ConfigParser()
    ini.read_dict(_VALORES)
    try:
        ini.read(archivo(directorio), encoding="utf-8")
    except (configparser.Error, UnicodeDecodeError):
        pass  # un archivo dañado no debe impedir que el sistema arranque
    return {
        "red": ini.get("servidor", "red").strip() in ("1", "si", "sí", "true"),
        "puerto": _entero(ini.get("servidor", "puerto"), PUERTO_PREDETERMINADO, 1024, 65535),
        "copia_en": ini.get("respaldos", "copia_en").strip(),
        "copia_nube": ini.get("respaldos", "copia_nube").strip(),
        "conservar": _entero(ini.get("respaldos", "conservar"), CONSERVAR_PREDETERMINADO, 3, 365),
    }


def guardar(directorio: str | Path, **cambios) -> dict:
    """Actualiza solo las claves indicadas (red, puerto, copia_en, copia_nube, conservar)."""
    actual = leer(directorio)
    actual.update({k: v for k, v in cambios.items() if k in actual})
    ini = configparser.ConfigParser()
    ini["servidor"] = {"red": "1" if actual["red"] else "0", "puerto": str(actual["puerto"])}
    ini["respaldos"] = {"copia_en": actual["copia_en"], "copia_nube": actual["copia_nube"],
                        "conservar": str(actual["conservar"])}
    texto = io.StringIO()
    texto.write("; Configuración del SICE en esta PC. Ver docs/modulos/respaldos-y-red.md\n")
    ini.write(texto)
    # A prueba de cortes de luz: nunca queda un sice.ini a medias (decisión 0015).
    escribir_seguro(archivo(directorio), texto.getvalue())
    return actual


def _entero(texto: str, defecto: int, minimo: int, maximo: int) -> int:
    try:
        valor = int(str(texto).strip())
    except ValueError:
        return defecto
    return valor if minimo <= valor <= maximo else defecto
