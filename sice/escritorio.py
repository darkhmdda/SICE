"""Programa de escritorio para Windows: el servidor en segundo plano con un ícono junto al reloj.

Es lo que ejecuta SICE.exe (decisiones 0007 y 0011):

* Si el SICE ya está corriendo en esta PC, solo abre la ventana y termina.
* Si no, arranca el servidor (waitress) y pone el ícono junto al reloj con:
  Abrir SICE · Dirección para otras PCs · Permitir acceso desde otras PCs ·
  Configuración (iniciar junto con Windows, acceso desde otras PCs) ·
  Hacer respaldo ahora · Abrir carpeta de datos · Reiniciar servidor · Salir.
* La «ventana» es Microsoft Edge (o Chrome) en modo aplicación: sin pestañas ni
  barra de direcciones. Cerrarla NO detiene el servidor; si no hay Edge ni
  Chrome, se usa el navegador predeterminado.

Opciones:
    SICE.exe                    arranca (si hace falta) y abre la ventana
    SICE.exe --segundo-plano    solo arranca el servidor y el ícono (lo usa el inicio de Windows)
    SICE.exe --sin-bandeja      sin ícono (pruebas automáticas)
    SICE.exe --puerto 8095      otro puerto (por omisión, el de sice.ini: 8090)
    SICE.exe --detener          pide al SICE que está corriendo que se detenga (como «Salir»)
    SICE.exe --inicio-windows si|no   crea o quita el inicio junto con Windows (pide administrador;
                                      lo usa la opción del ícono)

Los errores se guardan en «sice.log», en la carpeta de datos.
"""

from __future__ import annotations

import argparse
import logging
import os
import subprocess
import sys
import threading
import webbrowser
from logging.handlers import RotatingFileHandler
from pathlib import Path

from . import configuracion
from .red import direcciones_locales, puerto_ocupado, sice_corriendo

NOMBRE_MUTEX = "SICE_CECyTEM_Senguio"  # el instalador lo usa para saber si el SICE está abierto
registro = logging.getLogger("sice.escritorio")
_MUTEX = None
# Con --sin-bandeja (pruebas automáticas) no se muestran cuadros de mensaje: nadie les daría clic.
_SIN_DIALOGOS = False


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------

def directorio_datos() -> Path:
    from . import directorio_datos_predeterminado
    return Path(directorio_datos_predeterminado() or Path(__file__).resolve().parent.parent / "instance")


def configurar_registro(directorio: Path) -> None:
    directorio.mkdir(parents=True, exist_ok=True)
    raiz = logging.getLogger()
    ruta = str((directorio / "sice.log").resolve())
    for anterior in [h for h in raiz.handlers if isinstance(h, RotatingFileHandler)]:
        if anterior.baseFilename == ruta:
            return
        raiz.removeHandler(anterior)
        anterior.close()
    manejador = RotatingFileHandler(ruta, maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    manejador.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    raiz.setLevel(logging.INFO)
    raiz.addHandler(manejador)


def mensaje(texto: str, pregunta: bool = False) -> bool:
    """Cuadro de mensaje de Windows. Con pregunta=True devuelve True si se elige «Sí»."""
    registro.info("Mensaje: %s", texto)
    if _SIN_DIALOGOS or sys.platform != "win32":
        print(texto)
        return False
    import ctypes
    estilo = 0x04 | 0x20 if pregunta else 0x40  # MB_YESNO | MB_ICONQUESTION  /  MB_ICONINFORMATION
    # 0x10000 al frente, 0x40000 siempre encima; 6 = Sí
    return ctypes.windll.user32.MessageBoxW(None, texto, "SICE", estilo | 0x10000 | 0x40000) == 6


def en_otro_hilo(funcion, nombre: str) -> None:
    """Las acciones del menú del ícono no deben bloquear su hilo: un cuadro de mensaje abierto
    ahí dejaba congelados el ícono y el propio cuadro («Sí» y «No» no respondían)."""
    threading.Thread(target=funcion, name=nombre, daemon=True).start()


def crear_mutex() -> object | None:
    if sys.platform != "win32":
        return None
    import ctypes
    from ctypes import wintypes
    kernel32 = ctypes.windll.kernel32
    kernel32.CreateMutexW.restype = wintypes.HANDLE
    return kernel32.CreateMutexW(None, False, NOMBRE_MUTEX)


# ---------------------------------------------------------------------------
# Apagado (decisión 0018): una sola forma de terminar, que siempre termina
# ---------------------------------------------------------------------------

NOMBRE_EVENTO_DETENER = "SICE_CECyTEM_Senguio_detener"  # «SICE.exe --detener» lo activa
_apagando = threading.Lock()


def terminar(servidor, codigo: int = 0) -> None:
    """Detiene el servidor y cierra el proceso. Si algo se atora, a los 20 s se cierra igual."""
    if not _apagando.acquire(blocking=False):
        threading.Event().wait()  # otro hilo ya está apagando y cerrará el proceso
    vigilante = threading.Timer(20, lambda: os._exit(codigo))
    vigilante.daemon = True
    vigilante.start()
    try:
        servidor.detener()
        registro.info("SICE detenido")
    except Exception:
        registro.exception("Error al detener el servidor; se cierra de todos modos")
    finally:
        logging.shutdown()
        os._exit(codigo)


def escuchar_detener(al_recibir) -> bool:
    """Espera, en un hilo, a que otro proceso pida detener el SICE (solo Windows)."""
    if sys.platform != "win32":
        return False
    import ctypes
    from ctypes import wintypes
    kernel32 = ctypes.windll.kernel32
    kernel32.CreateEventW.restype = wintypes.HANDLE
    kernel32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    evento = kernel32.CreateEventW(None, True, False, NOMBRE_EVENTO_DETENER)
    if not evento:
        registro.warning("No se pudo crear el evento para «--detener»")
        return False

    def esperar():
        if kernel32.WaitForSingleObject(evento, 0xFFFFFFFF) == 0:
            registro.info("Se pidió detener el SICE (SICE.exe --detener)")
            al_recibir()
    threading.Thread(target=esperar, name="esperar-detener", daemon=True).start()
    return True


def pedir_detener() -> bool:
    """Avisa al SICE que está corriendo que se detenga. Devuelve False si no hay ninguno."""
    if sys.platform != "win32":
        return False
    import ctypes
    from ctypes import wintypes
    kernel32 = ctypes.windll.kernel32
    kernel32.OpenEventW.restype = wintypes.HANDLE
    kernel32.SetEvent.argtypes = [wintypes.HANDLE]
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    evento = kernel32.OpenEventW(0x0002, False, NOMBRE_EVENTO_DETENER)  # EVENT_MODIFY_STATE
    if not evento:
        return False
    kernel32.SetEvent(evento)
    kernel32.CloseHandle(evento)
    return True


def buscar_navegador() -> str | None:
    """Edge o Chrome, para abrir el SICE como ventana de aplicación."""
    candidatos = []
    for variable in ("PROGRAMFILES(X86)", "PROGRAMFILES", "LOCALAPPDATA"):
        base = os.environ.get(variable)
        if base:
            candidatos += [Path(base) / "Microsoft/Edge/Application/msedge.exe",
                           Path(base) / "Google/Chrome/Application/chrome.exe"]
    return next((str(c) for c in candidatos if c.is_file()), None)


def ventanas_del_navegador() -> dict[int, str]:
    """Ventanas visibles de Edge o Chrome (clase Chrome_WidgetWin_1) con su título. Solo Windows."""
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.windll.user32
    encontradas: dict[int, str] = {}

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def revisar(hwnd, _lparam):
        if user32.IsWindowVisible(hwnd):
            clase = ctypes.create_unicode_buffer(64)
            user32.GetClassNameW(hwnd, clase, 64)
            if clase.value == "Chrome_WidgetWin_1":
                titulo = ctypes.create_unicode_buffer(512)
                user32.GetWindowTextW(hwnd, titulo, 512)
                encontradas[hwnd] = titulo.value
        return True

    user32.EnumWindows(revisar, 0)
    return encontradas


def maximizar_ventana_nueva(antes: set[int], url: str) -> bool:
    """Maximiza la ventana del SICE que se acaba de abrir. Edge ignora «--start-maximized» cuando
    recuerda el tamaño de la vez anterior, así que se le pide directamente a Windows."""
    import ctypes
    import time
    user32 = ctypes.windll.user32
    direccion = url.split("//", 1)[-1].rstrip("/")
    for _ in range(60):  # hasta 15 segundos
        time.sleep(0.25)
        for hwnd, titulo in ventanas_del_navegador().items():
            if hwnd not in antes and ("SICE" in titulo or direccion in titulo):
                user32.ShowWindow(hwnd, 3)  # SW_MAXIMIZE
                user32.SetForegroundWindow(hwnd)
                registro.info("Ventana del SICE maximizada")
                return True
    registro.info("No se encontró la ventana del SICE para maximizarla")
    return False


def abrir_ventana(url: str) -> threading.Thread | None:
    """Abre la ventana del SICE maximizada. Devuelve el hilo que la maximiza (o None)."""
    navegador = buscar_navegador()
    if navegador:
        try:
            antes = set(ventanas_del_navegador()) if sys.platform == "win32" else set()
            subprocess.Popen([navegador, f"--app={url}", "--start-maximized"])
            if sys.platform != "win32":
                return None
            hilo = threading.Thread(target=maximizar_ventana_nueva, args=(antes, url), name="maximizar", daemon=True)
            hilo.start()
            return hilo
        except Exception:
            registro.exception("No se pudo abrir %s", navegador)
    webbrowser.open(url)
    return None


def copiar_al_portapapeles(texto: str) -> None:
    if sys.platform == "win32":
        subprocess.run(["clip"], input=texto.encode("utf-16"), check=False,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


# ---------------------------------------------------------------------------
# Iniciar junto con Windows (el mismo acceso directo que crea el instalador)
# ---------------------------------------------------------------------------

ACCESO_INICIO = "SICE (segundo plano).lnk"


def acceso_inicio() -> Path:
    """Acceso directo en la carpeta Inicio de todos los usuarios (decisión 0018)."""
    base = Path(os.environ.get("PROGRAMDATA") or r"C:\ProgramData")
    return base / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "StartUp" / ACCESO_INICIO


def inicio_con_windows() -> bool:
    return acceso_inicio().is_file()


def puede_cambiar_inicio() -> bool:
    """Solo desde SICE.exe en Windows: el acceso directo apunta al ejecutable instalado."""
    return sys.platform == "win32" and getattr(sys, "frozen", False)


def cambiar_inicio_con_windows(activar: bool) -> None:
    """Crea o quita el acceso directo. Necesita permisos de administrador (lanza OSError si no los hay)."""
    ruta = acceso_inicio()
    if not activar:
        ruta.unlink(missing_ok=True)
        return
    ejecutable = Path(sys.executable)
    # Las rutas van en variables de entorno para no tener que escaparlas dentro del comando.
    entorno = dict(os.environ, SICE_ACCESO=str(ruta), SICE_EXE=str(ejecutable), SICE_DIR=str(ejecutable.parent))
    comando = ("$a = (New-Object -ComObject WScript.Shell).CreateShortcut($env:SICE_ACCESO); "
               "$a.TargetPath = $env:SICE_EXE; $a.Arguments = '--segundo-plano'; "
               "$a.WorkingDirectory = $env:SICE_DIR; $a.Save()")
    resultado = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", comando],
                               env=entorno, capture_output=True, timeout=60, check=False,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if resultado.returncode != 0 or not ruta.is_file():
        raise PermissionError(resultado.stderr.decode(errors="replace").strip() or "no se pudo crear el acceso directo")


def ejecutar_como_administrador(argumentos: list[str]) -> bool:
    """Vuelve a abrir SICE.exe con permisos de administrador (Windows pide confirmación).

    Devuelve False si no se pudo o si la persona eligió «No» en el aviso de Windows.
    """
    if sys.platform != "win32":
        return False
    import ctypes
    parametros = subprocess.list2cmdline(argumentos)
    return ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, parametros, None, 0) > 32


# ---------------------------------------------------------------------------
# Servidor en un hilo (se puede detener y volver a arrancar)
# ---------------------------------------------------------------------------

class Servidor:
    """waitress en un hilo propio que se puede detener aunque haya ventanas con conexiones abiertas.

    `server.close()` de waitress solo cierra el socket que escucha: las conexiones que la
    ventana del SICE deja abiertas («keep-alive») seguían atendiéndose y el servidor nunca
    se detenía. Por eso el ciclo es propio: revisa una bandera y, al detener, cierra todas las
    conexiones y los hilos de trabajo desde el mismo hilo del servidor.
    """

    def __init__(self, app, puerto: int):
        self.app = app
        self.puerto = puerto
        self._servidor = None
        self._hilo: threading.Thread | None = None
        self._parar = threading.Event()
        self.red = False

    def iniciar(self, red: bool) -> None:
        from waitress import create_server
        self.red = red
        host = "0.0.0.0" if red else "127.0.0.1"
        self._parar = threading.Event()
        self._servidor = create_server(self.app, host=host, port=self.puerto, threads=8)
        self._hilo = threading.Thread(target=self._ciclo, args=(self._servidor, self._parar),
                                      name="servidor-sice", daemon=True)
        self._hilo.start()
        registro.info("Servidor en %s:%s (datos en %s)", host, self.puerto, self.app.config["DATA_DIR"])

    @staticmethod
    def _ciclo(servidor, parar: threading.Event) -> None:
        from waitress import wasyncore
        mapa = servidor._map
        try:
            while not parar.is_set() and mapa:
                wasyncore.loop(timeout=0.5, map=mapa, count=1, use_poll=servidor.adj.asyncore_use_poll)
        except Exception:
            registro.exception("Error en el servidor")
        finally:
            wasyncore.close_all(mapa, ignore_all=True)
            servidor.task_dispatcher.shutdown(timeout=5)

    def detener(self) -> None:
        servidor, hilo = self._servidor, self._hilo
        self._servidor = self._hilo = None
        self._parar.set()
        if servidor is not None:
            try:
                servidor.pull_trigger()  # despierta el ciclo para que vea la bandera al instante
            except Exception:
                pass
        if hilo is not None:
            hilo.join(timeout=10)
            if hilo.is_alive():
                registro.warning("El servidor no se detuvo en 10 segundos")

    def esperar(self) -> None:
        while self._hilo is not None and self._hilo.is_alive():
            self._hilo.join(timeout=1)


# ---------------------------------------------------------------------------
# Ícono junto al reloj
# ---------------------------------------------------------------------------

def direccion_red(servidor: Servidor) -> str | None:
    direcciones = direcciones_locales()
    return f"http://{direcciones[0]}:{servidor.puerto}" if servidor.red and direcciones else None


def hacer_respaldo(app) -> str:
    from .auditoria import registrar
    from .db import get_db
    from .respaldos import crear
    if app.config.get("BASE_DANADA"):
        raise RuntimeError("la base de datos está dañada. Abre el SICE en esta PC para restaurar un respaldo.")
    with app.app_context():
        resultado = crear(app.config["DATABASE"], app.config["DATA_DIR"], "manual")
        registrar("respaldo.crear", "respaldos", None, {"archivo": resultado["ruta"].name, "desde": "ícono del reloj"},
                  usuario_nombre="ícono del reloj")
        get_db().commit()
    texto = f"Respaldo creado: {resultado['ruta'].name}"
    if resultado["aviso"]:
        texto += f"\n{resultado['aviso']}"
    return texto


def ejecutar_bandeja(app, servidor: Servidor, directorio: Path) -> None:
    import pystray
    from PIL import Image

    def apagar():
        """Quita el ícono y apaga en otro hilo: no depende de que el ciclo del ícono termine."""
        try:
            icono.visible = False
            icono.stop()
        except Exception:
            registro.exception("No se pudo quitar el ícono")
        threading.Thread(target=terminar, args=(servidor,), name="apagar", daemon=True).start()

    imagen = Image.open(Path(__file__).parent / "static" / "img" / "sice-64.png")
    url_local = f"http://127.0.0.1:{servidor.puerto}/"

    def abrir(_icono=None, _item=None):
        abrir_ventana(url_local)

    def texto_direccion(_item):
        direccion = direccion_red(servidor)
        return f"Copiar dirección para otras PCs: {direccion}" if direccion else "Acceso desde otras PCs: desactivado"

    def copiar(_icono, _item):
        direccion = direccion_red(servidor)
        if direccion:
            copiar_al_portapapeles(direccion)
            icono.notify(f"{direccion} copiada. Pégala en el navegador de la otra PC.", "SICE")

    def reiniciar(red: bool):
        servidor.detener()
        servidor.iniciar(red)

    def alternar_inicio(_icono, _item):
        activar = not inicio_con_windows()
        hecho = "Listo: el SICE se iniciará junto con Windows." if activar else \
            "Listo: el SICE ya no se iniciará junto con Windows."
        try:
            cambiar_inicio_con_windows(activar)
            icono.notify(hecho, "SICE")
            return
        except (OSError, subprocess.SubprocessError):
            pass  # sin permisos de administrador: se pide a Windows
        if not ejecutar_como_administrador(["--inicio-windows", "si" if activar else "no"]):
            icono.notify("No se cambió: hace falta el permiso de administrador.", "SICE")
            return

        def confirmar():
            for _ in range(120):
                if inicio_con_windows() == activar:
                    icono.notify(hecho, "SICE")
                    return
                threading.Event().wait(0.5)
            icono.notify("No se pudo cambiar el inicio junto con Windows. Detalles en sice.log.", "SICE")
        threading.Thread(target=confirmar, daemon=True).start()

    def alternar_red(_icono, _item):
        nueva = not servidor.red
        configuracion.guardar(directorio, red=nueva)
        reiniciar(nueva)
        direccion = direccion_red(servidor)
        icono.notify(f"Acceso desde otras PCs activado: {direccion}" if nueva
                     else "Acceso desde otras PCs desactivado.", "SICE")

    def respaldar(_icono, _item):
        def hacer():
            try:
                icono.notify(hacer_respaldo(app), "SICE")
            except Exception as error:  # se informa al usuario en lugar de cerrar el programa
                registro.exception("Respaldo desde el ícono")
                mensaje(f"No se pudo hacer el respaldo: {error}")
        en_otro_hilo(hacer, "respaldo")

    def abrir_carpeta(_icono, _item):
        if sys.platform == "win32":
            os.startfile(directorio)  # noqa: S606 - abre el Explorador de Windows

    def reiniciar_servidor(_icono, _item):
        red = configuracion.leer(directorio)["red"]
        reiniciar(red)
        icono.notify("Servidor reiniciado.", "SICE")

    preguntando = threading.Lock()

    def salir(_icono, _item):
        def preguntar():
            if not preguntando.acquire(blocking=False):
                return  # el cuadro ya está abierto
            try:
                if mensaje("Si sales, nadie podrá usar el SICE (tampoco desde otras PCs) hasta que lo vuelvas "
                           "a abrir.\n\n¿Detener el SICE?", pregunta=True):
                    registro.info("Salir desde el ícono del reloj")
                    apagar()
            finally:
                preguntando.release()
        en_otro_hilo(preguntar, "confirmar-salir")

    icono = pystray.Icon("SICE", imagen, "SICE · Inventario CECyTEM Senguio", menu=pystray.Menu(
        pystray.MenuItem("Abrir SICE", abrir, default=True),
        pystray.MenuItem(texto_direccion, copiar, enabled=lambda _item: servidor.red),
        pystray.MenuItem("Configuración", pystray.Menu(
            pystray.MenuItem("Iniciar el SICE junto con Windows", alternar_inicio,
                             checked=lambda _item: inicio_con_windows(),
                             enabled=lambda _item: puede_cambiar_inicio()),
            pystray.MenuItem("Permitir el acceso desde otras PCs de la red local", alternar_red,
                             checked=lambda _item: servidor.red),
        )),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Hacer respaldo ahora", respaldar),
        pystray.MenuItem("Abrir carpeta de datos y respaldos", abrir_carpeta),
        pystray.MenuItem("Reiniciar servidor", reiniciar_servidor),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Salir (detener el SICE)", salir),
    ))
    escuchar_detener(apagar)
    app.config["APAGAR"] = apagar  # botón «Detener el SICE» dentro del programa
    icono.run()


# ---------------------------------------------------------------------------
# Programa principal
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="SICE", description="SICE: servidor con ícono junto al reloj")
    parser.add_argument("--segundo-plano", action="store_true", help="No abrir la ventana al arrancar")
    parser.add_argument("--sin-bandeja", action="store_true", help="Sin ícono junto al reloj (pruebas)")
    parser.add_argument("--puerto", "--port", type=int, help="Puerto (por omisión, el de sice.ini)")
    parser.add_argument("--detener", action="store_true", help="Detener el SICE que está corriendo y terminar")
    parser.add_argument("--inicio-windows", choices=["si", "no"],
                        help="Crear o quitar el inicio junto con Windows y terminar (necesita administrador)")
    args = parser.parse_args(argv)
    global _SIN_DIALOGOS
    _SIN_DIALOGOS = args.sin_bandeja

    directorio = directorio_datos()
    configurar_registro(directorio)
    if args.detener:
        return detener_el_que_corre(args.puerto or configuracion.leer(directorio)["puerto"])
    if args.inicio_windows:
        try:
            cambiar_inicio_con_windows(args.inicio_windows == "si")
        except (OSError, subprocess.SubprocessError):
            registro.exception("No se pudo cambiar el inicio junto con Windows")
            return 1
        registro.info("Inicio junto con Windows: %s", args.inicio_windows)
        return 0
    ajustes = configuracion.leer(directorio)
    puerto = args.puerto or ajustes["puerto"]
    url_local = f"http://127.0.0.1:{puerto}/"

    # Un solo servidor por PC (decisión 0007): si ya hay uno, solo se abre la ventana.
    if sice_corriendo(puerto):
        if not args.segundo_plano:
            hilo = abrir_ventana(url_local)
            if hilo is not None:
                hilo.join(timeout=16)  # este proceso termina enseguida: se espera a maximizarla
        return 0
    if puerto_ocupado(puerto):
        mensaje(f"El puerto {puerto} está ocupado por otro programa, así que el SICE no puede arrancar.\n\n"
                f"Cierra ese programa o cambia el puerto en {configuracion.archivo(directorio)}.")
        return 1

    global _MUTEX
    _MUTEX = crear_mutex()  # se mantiene vivo mientras corre el programa
    try:
        from . import create_app
        app = create_app()
        servidor = Servidor(app, puerto)
        servidor.iniciar(ajustes["red"])
    except Exception as error:
        registro.exception("No se pudo arrancar el SICE")
        mensaje(f"No se pudo arrancar el SICE:\n{error}\n\nDetalles en {directorio / 'sice.log'}")
        return 1

    if not args.segundo_plano:
        abrir_ventana(url_local)
    app.config["APAGAR"] = lambda: en_otro_hilo(lambda: terminar(servidor), "apagar")
    if args.sin_bandeja:
        escuchar_detener(lambda: terminar(servidor))
        servidor.esperar()
        return 0
    try:
        ejecutar_bandeja(app, servidor, directorio)
    except Exception:
        # Sin ícono (por ejemplo, si falta la librería): el servidor sigue funcionando.
        registro.exception("No se pudo mostrar el ícono junto al reloj; el servidor sigue corriendo")
        escuchar_detener(lambda: terminar(servidor))
        servidor.esperar()
        return 0
    # El ciclo del ícono terminó («Salir»): se cierra el proceso sin esperar a nada más.
    terminar(servidor)
    return 0


def detener_el_que_corre(puerto: int) -> int:
    """«SICE.exe --detener»: 0 si se detuvo, 1 si no respondió, 2 si no había ninguno corriendo."""
    import time
    if not pedir_detener():
        return 2 if not sice_corriendo(puerto) else 1
    for _ in range(50):
        time.sleep(0.5)
        if not sice_corriendo(puerto):
            return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
