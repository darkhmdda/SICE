"""Arranca el servidor del SICE.

Uso:
    python run.py                 # servidor normal (waitress) en http://127.0.0.1:5000
    python run.py --debug         # modo desarrollo: recarga al guardar y muestra errores
    python run.py --port 8080     # otro puerto

Por defecto solo escucha en esta PC (127.0.0.1). El acceso desde otras PCs de
la red local (--host 0.0.0.0) se habilita y documenta en la fase 4.
"""

from __future__ import annotations

import argparse

from sice import create_app


def main() -> None:
    parser = argparse.ArgumentParser(description="Servidor del SICE")
    parser.add_argument("--host", default="127.0.0.1", help="Dirección donde escucha (por defecto 127.0.0.1)")
    parser.add_argument("--port", type=int, default=5000, help="Puerto (por defecto 5000)")
    parser.add_argument("--debug", action="store_true", help="Modo desarrollo (no usar en el plantel)")
    args = parser.parse_args()

    app = create_app()
    print(f"SICE listo en http://{args.host}:{args.port}  (datos en {app.config['DATA_DIR']})")
    if args.debug:
        app.run(host=args.host, port=args.port, debug=True)
    else:
        from waitress import serve

        serve(app, host=args.host, port=args.port, threads=8)


if __name__ == "__main__":
    main()
