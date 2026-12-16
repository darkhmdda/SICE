"""Prueba rápida de un SICE.exe ya instalado y corriendo (la usa GitHub Actions).

Uso:  python empaquetado/probar_exe.py http://127.0.0.1:5066

Crea el administrador (la base debe estar vacía), una ubicación y un bien, y
descarga los reportes en PDF y Excel y las etiquetas con QR. Sirve para saber
que el .exe trae todo lo necesario (fpdf2, qrcode, plantillas y el manual). Solo usa la
biblioteca estándar de Python.
"""

from __future__ import annotations

import http.cookiejar
import re
import sys
import urllib.parse
import urllib.request

CLAVE = "clave-prueba-ci-1"


def main(base: str) -> None:
    cookies = http.cookiejar.CookieJar()
    navegador = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cookies))

    def token(ruta: str) -> str:
        html = navegador.open(base + ruta).read().decode("utf-8")
        return re.search(r'name="csrf_token" value="([^"]+)"', html).group(1)

    def enviar(ruta: str, datos: dict) -> None:
        cuerpo = urllib.parse.urlencode({**datos, "csrf_token": token(ruta)}).encode()
        navegador.open(base + ruta, cuerpo)

    enviar("/configuracion-inicial", {"nombre": "Prueba", "usuario": "prueba", "password": CLAVE, "confirmacion": CLAVE})
    enviar("/login", {"usuario": "prueba", "password": CLAVE})
    enviar("/ubicaciones/nueva", {"nombre": "Laboratorio de prueba", "tipo": "laboratorio", "activo": "1"})
    enviar("/inventario/nuevo", {"tipo": "pc", "marca": "Prueba", "ubicacion_id": "1", "estado": "funciona"})
    esperado = {
        "/inventario/exportar/pdf": b"%PDF",
        "/inventario/exportar/xlsx": b"PK",
        "/reportes/etiquetas?ubicacion=1&direccion=": b"<!doctype",
        "/reportes/": b"<!doctype",
        "/mantenimiento/preventivo/": b"<!doctype",
        "/manual/inventario": b"<!doctype",          # el manual viaja dentro del .exe (docs/manual)
        "/manual/img/ficha.png": b"\x89PNG",
    }
    for ruta, inicio in esperado.items():
        contenido = navegador.open(base + ruta).read()
        if not contenido.startswith(inicio):
            raise SystemExit(f"{ruta}: respuesta inesperada {contenido[:60]!r}")
        if ruta == "/manual/inventario" and b"Importar desde Excel" not in contenido:
            raise SystemExit("El manual dentro del .exe está vacío")
        print(f"OK {ruta} ({len(contenido)} bytes)")


if __name__ == "__main__":
    main(sys.argv[1].rstrip("/"))
