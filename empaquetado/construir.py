"""Genera SICE.exe con PyInstaller y, si está Inno Setup, el instalador.

Uso (desde la raíz del proyecto, con el entorno virtual activado):

    python empaquetado/construir.py              # solo dist/SICE/SICE.exe
    python empaquetado/construir.py --instalador # además dist/SICE-instalador-X.Y.Z.exe (necesita Inno Setup 6)

SICE.exe es el programa con el ícono junto al reloj (sice/escritorio.py), sin
ventana de consola. Ver docs/empaquetado.md.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

import PyInstaller.__main__

RAIZ = Path(__file__).resolve().parent.parent
SEP = os.pathsep  # «;» en Windows, «:» en Linux: separa origen y destino en --add-data
sys.path.insert(0, str(RAIZ))

from sice import __version__  # noqa: E402


def construir_exe() -> Path:
    datos = [
        (RAIZ / "sice" / "templates", "sice/templates"),
        (RAIZ / "sice" / "static", "sice/static"),
        (RAIZ / "sice" / "migraciones", "sice/migraciones"),
    ]
    argumentos = [
        str(RAIZ / "empaquetado" / "sice_escritorio.py"),
        "--name", "SICE",
        "--noconfirm",
        "--clean",
        "--onedir",            # carpeta con el .exe y sus archivos: arranca más rápido que --onefile
        "--windowed",          # sin ventana de consola: el programa vive en el ícono junto al reloj
        "--icon", str(RAIZ / "sice" / "static" / "img" / "sice.ico"),
        "--distpath", str(RAIZ / "dist"),
        "--workpath", str(RAIZ / "build"),
        "--specpath", str(RAIZ / "build"),
        "--hidden-import", "waitress",
        "--hidden-import", "pystray._win32",
        # Reportes (fase 5): fpdf2 trae archivos de datos y qrcode carga su generador de SVG al usarse.
        "--collect-data", "fpdf",
        "--hidden-import", "qrcode.image.svg",
    ]
    for origen, destino in datos:
        argumentos += ["--add-data", f"{origen}{SEP}{destino}"]
    PyInstaller.__main__.run(argumentos)
    # La licencia va junto al programa (y en el .zip portátil). El instalador la muestra antes de instalar.
    # Con BOM y CRLF para que el Bloc de notas y el instalador muestren bien los acentos.
    licencia = (RAIZ / "LICENSE").read_text(encoding="utf-8").replace("\r\n", "\n").replace("\n", "\r\n")
    (RAIZ / "dist" / "SICE" / "LICENCIA.txt").write_bytes(licencia.encode("utf-8-sig"))
    ejecutable = RAIZ / "dist" / "SICE" / ("SICE.exe" if sys.platform == "win32" else "SICE")
    print(f"\nListo: {ejecutable}")
    return ejecutable


def buscar_iscc() -> str | None:
    for candidato in (shutil.which("iscc"),
                      r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
                      r"C:\Program Files\Inno Setup 6\ISCC.exe"):
        if candidato and Path(candidato).is_file():
            return candidato
    return None


def construir_instalador() -> Path:
    iscc = buscar_iscc()
    if iscc is None:
        raise SystemExit("No se encontró Inno Setup 6 (ISCC.exe). Instálalo desde jrsoftware.org o con "
                         "«winget install JRSoftware.InnoSetup».")
    subprocess.run([iscc, f"/DVersion={__version__}", str(RAIZ / "empaquetado" / "sice.iss")], check=True)
    instalador = RAIZ / "dist" / f"SICE-instalador-{__version__}.exe"
    print(f"\nListo: {instalador}")
    return instalador


def main() -> None:
    parser = argparse.ArgumentParser(description="Construye SICE.exe y el instalador")
    parser.add_argument("--instalador", action="store_true", help="Generar también el instalador (Inno Setup)")
    args = parser.parse_args()
    construir_exe()
    if args.instalador:
        construir_instalador()


if __name__ == "__main__":
    main()
