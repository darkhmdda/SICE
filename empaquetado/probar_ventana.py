"""Revisa en Windows si la ventana del SICE quedó maximizada (la usa GitHub Actions).

Uso:  python empaquetado/probar_ventana.py
Imprime las ventanas de Edge/Chrome con su título y si están maximizadas. Termina con
código 0 si hay una ventana del SICE maximizada, 1 si existe pero no lo está y 2 si no hay.
"""

import ctypes
import sys
import time
from ctypes import wintypes


def ventanas():
    user32 = ctypes.windll.user32
    lista = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def revisar(hwnd, _):
        if user32.IsWindowVisible(hwnd):
            clase = ctypes.create_unicode_buffer(64)
            user32.GetClassNameW(hwnd, clase, 64)
            if clase.value == "Chrome_WidgetWin_1":
                titulo = ctypes.create_unicode_buffer(512)
                user32.GetWindowTextW(hwnd, titulo, 512)
                lista.append((titulo.value, bool(user32.IsZoomed(hwnd))))
        return True

    user32.EnumWindows(revisar, 0)
    return lista


def main() -> int:
    for _ in range(40):
        del_sice = [v for v in ventanas() if "SICE" in v[0]]
        if del_sice and any(m for _, m in del_sice):
            break
        time.sleep(0.5)
    for titulo, maximizada in ventanas():
        print(f"{'MAXIMIZADA' if maximizada else 'normal    '}  {titulo}")
    del_sice = [v for v in ventanas() if "SICE" in v[0]]
    if not del_sice:
        return 2
    return 0 if any(m for _, m in del_sice) else 1


if __name__ == "__main__":
    sys.exit(main())
