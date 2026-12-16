# Licencias de terceros

El SICE es software propietario ([LICENSE](../LICENSE)). Usa estas bibliotecas de terceros, que **conservan sus propias licencias**. La licencia del SICE no limita los derechos que estas licencias dan sobre sus componentes.

## En la interfaz (`sice/static/vendor/`)

| Componente | Licencia | Aviso |
|---|---|---|
| Bootstrap 5.3 | MIT | `sice/static/vendor/bootstrap/LICENSE` |
| Bootstrap Icons | MIT | `sice/static/vendor/bootstrap-icons/LICENSE` |

## En el servidor y en el programa de Windows

Versiones de `requirements.txt`. El programa de Windows (`SICE.exe`) también incluye Python y lo que necesita PyInstaller para arrancar.

| Componente | Licencia |
|---|---|
| Python | PSF License |
| Flask, Werkzeug, Jinja2, MarkupSafe, itsdangerous, Click | BSD-3-Clause |
| Blinker | MIT |
| waitress | ZPL 2.1 |
| openpyxl, et-xmlfile | MIT |
| fpdf2 | LGPL-3.0 |
| fontTools (la usa fpdf2) | MIT |
| defusedxml (la usa fpdf2) | PSF License |
| qrcode | BSD |
| Pillow | MIT-CMU |
| pystray (solo Windows) | LGPL-3.0 |

**Sobre las LGPL (fpdf2 y pystray):** el programa de Windows las incluye sin cambios, como módulos de Python aparte dentro de la carpeta del programa. Quien tenga el programa puede reemplazarlas por otra versión compatible, como pide esa licencia. Su código está en sus sitios oficiales (PyPI).

## En el README

- El banner usa la tipografía **Inter** (SIL Open Font License 1.1), convertida a trazos.
- Los íconos de las insignias los genera el servicio shields.io a partir del texto.

## Al agregar una biblioteca

Revisar su licencia antes de usarla y agregarla a esta tabla. Evitar las licencias que obliguen a publicar el código del SICE (GPL, AGPL).
