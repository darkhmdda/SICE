"""Genera SICE.exe con PyInstaller y, si está Inno Setup, el instalador.

Uso (desde la raíz del proyecto, con el entorno virtual activado):

    python empaquetado/construir.py              # solo dist/SICE/SICE.exe
    python empaquetado/construir.py --instalador # además dist/SICE-instalador-X.Y.Z.exe (necesita Inno Setup 6)
    python empaquetado/construir.py --solo-instalador  # rehace el instalador con el dist/SICE que ya existe

Firma (decisión 0016): si existen las variables SICE_CERT_PFX (ruta del .pfx) y
SICE_CERT_CLAVE, firma SICE.exe, el instalador y el desinstalador con signtool
(Windows SDK). Sin ellas, todo sale sin firmar, como antes.

SICE.exe es el programa con el ícono junto al reloj (sice/escritorio.py), sin
ventana de consola. Ver docs/empaquetado.md.
"""

from __future__ import annotations

import argparse
import glob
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


# Sello de tiempo gratuito: la firma sigue siendo válida aunque el certificado venza después.
SELLO_DE_TIEMPO = "http://timestamp.digicert.com"


def buscar_signtool() -> str | None:
    candidatos = [shutil.which("signtool")]
    for base in (r"C:\Program Files (x86)\Windows Kits\10\bin", r"C:\Program Files\Windows Kits\10\bin"):
        # La versión más nueva del SDK primero.
        candidatos += sorted(glob.glob(os.path.join(base, "10.*", "x64", "signtool.exe")), reverse=True)
    return next((c for c in candidatos if c and Path(c).is_file()), None)


def comando_firma() -> list[str] | None:
    """El comando de signtool (sin el archivo) si hay certificado; None si se construye sin firmar."""
    pfx = os.environ.get("SICE_CERT_PFX")
    if not pfx:
        return None
    if not Path(pfx).is_file():
        raise SystemExit(f"SICE_CERT_PFX apunta a un archivo que no existe: {pfx}")
    signtool = buscar_signtool()
    if signtool is None:
        raise SystemExit("Para firmar hace falta signtool.exe (Windows SDK). Instálalo o quita SICE_CERT_PFX.")
    return [signtool, "sign", "/fd", "sha256", "/f", pfx, "/p", os.environ.get("SICE_CERT_CLAVE", ""),
            "/tr", SELLO_DE_TIEMPO, "/td", "sha256", "/d", "SICE"]


def firmar(archivo: Path) -> None:
    comando = comando_firma()
    if comando is None:
        return
    for intento in range(3):  # el servidor del sello de tiempo a veces falla un momento
        if subprocess.run([*comando, str(archivo)]).returncode == 0:
            print(f"Firmado: {archivo.name}")
            return
    raise SystemExit(f"No se pudo firmar {archivo}")


def construir_exe() -> Path:
    datos = [
        (RAIZ / "sice" / "templates", "sice/templates"),
        (RAIZ / "sice" / "static", "sice/static"),
        (RAIZ / "sice" / "migraciones", "sice/migraciones"),
        # Manual de usuario (botón «Ayuda»): sice/manual.py lo busca en docs/manual, junto a sice/.
        (RAIZ / "docs" / "manual", "docs/manual"),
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
    firmar(ejecutable)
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
    argumentos = [iscc, f"/DVersion={__version__}"]
    comando = comando_firma()
    if comando is not None:
        # Inno Setup firma el instalador y el desinstalador con este comando: $q es una comilla y $f el archivo.
        partes = [c.replace("$", "$$") for c in comando]
        partes = [f"$q{c}$q" if " " in c else c for c in partes]
        argumentos += ["/DFirmar", "/Ssice=" + " ".join(partes) + " $f"]
    subprocess.run([*argumentos, str(RAIZ / "empaquetado" / "sice.iss")], check=True)
    instalador = RAIZ / "dist" / f"SICE-instalador-{__version__}.exe"
    print(f"\nListo: {instalador}")
    return instalador


def main() -> None:
    parser = argparse.ArgumentParser(description="Construye SICE.exe y el instalador")
    parser.add_argument("--instalador", action="store_true", help="Generar también el instalador (Inno Setup)")
    parser.add_argument("--solo-instalador", action="store_true",
                        help="No rehacer SICE.exe: firmarlo (si hay certificado) y generar el instalador")
    args = parser.parse_args()
    if args.solo_instalador:
        firmar(RAIZ / "dist" / "SICE" / "SICE.exe")
    else:
        construir_exe()
    if args.instalador or args.solo_instalador:
        construir_instalador()


if __name__ == "__main__":
    main()
