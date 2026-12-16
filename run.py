"""Arranca el servidor del SICE desde el código fuente (desarrollo y pruebas).

Uso:
    python run.py                 # servidor normal (waitress) en http://127.0.0.1:8090
    python run.py --red           # además acepta conexiones de otras PCs de la red local
    python run.py --debug         # modo desarrollo: recarga al guardar y muestra errores
    python run.py --port 8095     # otro puerto

En el plantel no se usa este archivo: se usa SICE.exe (ícono junto al reloj),
que instala el instalador de Windows. Ver docs/empaquetado.md.
"""

from __future__ import annotations

import argparse

from sice import configuracion, create_app
from sice.red import direcciones_locales


def main() -> None:
    parser = argparse.ArgumentParser(description="Servidor del SICE")
    parser.add_argument("--host", default=None, help="Dirección donde escucha (por omisión 127.0.0.1)")
    parser.add_argument("--red", action="store_true", help="Aceptar conexiones de otras PCs (escucha en 0.0.0.0)")
    parser.add_argument("--port", type=int, default=None,
                        help=f"Puerto (por omisión el de sice.ini, {configuracion.PUERTO_PREDETERMINADO})")
    parser.add_argument("--debug", action="store_true", help="Modo desarrollo (no usar en el plantel)")
    args = parser.parse_args()

    app = create_app()
    ajustes = configuracion.leer(app.config["DATA_DIR"])
    puerto = args.port or ajustes["puerto"]
    host = args.host or ("0.0.0.0" if args.red else "127.0.0.1")
    print(f"SICE listo en http://127.0.0.1:{puerto}  (datos en {app.config['DATA_DIR']})")
    if host == "0.0.0.0":
        for ip in direcciones_locales():
            print(f"  Desde otras PCs de la red: http://{ip}:{puerto}")
    if args.debug:
        app.run(host=host, port=puerto, debug=True)
    else:
        from waitress import serve

        serve(app, host=host, port=puerto, threads=8)


if __name__ == "__main__":
    main()
