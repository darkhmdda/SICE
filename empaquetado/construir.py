"""Genera el ejecutable del SICE con PyInstaller (prueba temprana, fase 1).

Uso (desde la raíz del proyecto, con el entorno virtual activado):

    python empaquetado/construir.py

Resultado: dist/SICE/SICE.exe en Windows (dist/SICE/SICE en Linux).
Al ejecutarlo, los datos se guardan en dist/SICE/datos/.
El instalador definitivo (Inno Setup, ícono junto al reloj, ventana propia)
es parte de la fase 4. Ver docs/empaquetado.md.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import PyInstaller.__main__

RAIZ = Path(__file__).resolve().parent.parent
SEP = os.pathsep  # «;» en Windows, «:» en Linux: separa origen y destino en --add-data


def main() -> None:
    datos = [
        (RAIZ / "sice" / "templates", "sice/templates"),
        (RAIZ / "sice" / "static", "sice/static"),
        (RAIZ / "sice" / "migraciones", "sice/migraciones"),
    ]
    argumentos = [
        str(RAIZ / "run.py"),
        "--name", "SICE",
        "--noconfirm",
        "--clean",
        "--onedir",            # carpeta con el .exe y sus archivos: arranca más rápido que --onefile
        "--console",           # por ahora con consola para ver errores; la fase 4 la oculta
        "--distpath", str(RAIZ / "dist"),
        "--workpath", str(RAIZ / "build"),
        "--specpath", str(RAIZ / "build"),
        "--hidden-import", "waitress",
    ]
    for origen, destino in datos:
        argumentos += ["--add-data", f"{origen}{SEP}{destino}"]
    PyInstaller.__main__.run(argumentos)
    ejecutable = RAIZ / "dist" / "SICE" / ("SICE.exe" if sys.platform == "win32" else "SICE")
    print(f"\nListo: {ejecutable}")


if __name__ == "__main__":
    main()
