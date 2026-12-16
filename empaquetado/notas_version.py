"""Escribe las notas de una publicación (GitHub Releases) a partir del CHANGELOG.

Uso:  python empaquetado/notas_version.py 0.5.0 [--firmado] > notas.md
Lo usa .github/workflows/windows.yml al publicar una etiqueta vX.Y.Z.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def seccion(version: str) -> str:
    texto = (RAIZ / "CHANGELOG.md").read_text(encoding="utf-8")
    coincidencia = re.search(rf"^## \[{re.escape(version)}\].*?$(.*?)(?=^## \[|\Z)", texto, re.M | re.S)
    if not coincidencia:
        raise SystemExit(f"El CHANGELOG no tiene la versión {version}.")
    return coincidencia.group(1).strip()


def main() -> None:
    version = sys.argv[1]
    if "--firmado" in sys.argv[2:]:
        firma = ("- **`SICE-certificado.cer`** y **`confiar-en-sice.bat`**: el programa está firmado. En cada PC del plantel, "
                 "pon los dos en la misma carpeta y ejecuta el `.bat` una vez como administrador: Windows mostrará el "
                 "editor verificado «SICE».\n\n"
                 "En una PC que no lo ejecutó, Windows SmartScreen puede avisar «Windows protegió su PC»: elegir "
                 "«Más información → Ejecutar de todas formas».")
    else:
        firma = ("Si Windows SmartScreen avisa «Windows protegió su PC», elegir «Más información → Ejecutar de todas "
                 "formas»: esta versión no está firmada.")
    base = f"https://github.com/{os.environ.get('GITHUB_REPOSITORY', 'darkhmdda/SICE')}/blob/v{version}"
    print(f"""## Descargar

- **`SICE-instalador-{version}.exe`**: instalador para Windows 8.1, 10 u 11 (64 bits). Recomendado.
- **`SICE-portable-{version}.zip`**: el programa sin instalar. Se descomprime y se ejecuta `SICE.exe`; los datos van a `C:\\ProgramData\\SICE`, o a una carpeta `datos` junto al `.exe` si se crea.
- **`SICE-documentacion-{version}.docx`**: toda la documentación en Word: manual de usuario, documentación técnica, historial de versiones y licencia. Al abrirlo, acepta actualizar los campos para que se llene el índice.
{firma}
Instrucciones completas: [docs/empaquetado.md]({base}/docs/empaquetado.md).

## Cambios

{seccion(version)}

Historial completo en el [CHANGELOG]({base}/CHANGELOG.md).""")


if __name__ == "__main__":
    main()
