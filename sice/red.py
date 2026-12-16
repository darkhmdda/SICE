"""Utilidades de red: direcciones de esta PC y comprobar si el SICE ya está corriendo."""

from __future__ import annotations

import json
import socket
import urllib.request


def direcciones_locales() -> list[str]:
    """Direcciones IPv4 de esta PC en la red local (sin 127.x), la principal primero.

    No necesita internet: «conectar» un socket UDP no envía nada, solo hace que
    el sistema elija la interfaz que usaría para salir a la red.
    """
    direcciones: list[str] = []
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as prueba:
            prueba.connect(("10.255.255.255", 1))
            direcciones.append(prueba.getsockname()[0])
    except OSError:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            direcciones.append(info[4][0])
    except OSError:
        pass
    vistas: list[str] = []
    for direccion in direcciones:
        if not direccion.startswith("127.") and not direccion.startswith("169.254.") and direccion not in vistas:
            vistas.append(direccion)
    return vistas


def puerto_ocupado(puerto: int, host: str = "127.0.0.1") -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as prueba:
        prueba.settimeout(0.5)
        return prueba.connect_ex((host, puerto)) == 0


def sice_corriendo(puerto: int) -> bool:
    """True si en ese puerto responde un SICE (y no otro programa)."""
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{puerto}/salud", timeout=2) as respuesta:
            return json.loads(respuesta.read().decode("utf-8")).get("sistema") == "SICE"
    except (OSError, ValueError):
        return False
