@echo off
setlocal EnableDelayedExpansion
title SICE - menu de desarrollo
cd /d "%~dp0"

rem ================================================================
rem  SICE: arranque rapido para probar el proyecto desde el codigo.
rem  Doble clic, elige una opcion y se abre solo.
rem  La primera vez crea el entorno virtual (.venv) e instala todo.
rem  (En el plantel no se usa esto: se usa el instalador SICE-instalador.exe)
rem ================================================================

set "PUERTO=8090"
set "PY=.venv\Scripts\python.exe"

if not exist run.py (
    echo ERROR: este archivo debe estar en la carpeta del proyecto, junto a run.py.
    pause
    exit /b 1
)

call :preparar || goto fin_error

:menu
cls
echo ==========================================================
echo        SICE - Inventario CECyTEM Senguio (desarrollo)
echo ==========================================================
echo.
echo   1. Abrir en esta PC        (http://127.0.0.1:%PUERTO%)
echo   2. Abrir para la red local (celulares y PCs de la misma red)
echo   3. Modo desarrollo         (se recarga al guardar cambios)
echo.
echo   4. Ejecutar las pruebas
echo   5. Construir el ejecutable y el instalador
echo.
echo   6. Detener el servidor
echo   7. Salir
echo.
set "OP="
set /p "OP=Elige una opcion y presiona Enter: "
if "%OP%"=="1" goto local
if "%OP%"=="2" goto red
if "%OP%"=="3" goto desarrollo
if "%OP%"=="4" goto pruebas
if "%OP%"=="5" goto construir
if "%OP%"=="6" goto detener
if "%OP%"=="7" goto salir
goto menu

rem ---------------------------------------------------------------
:local
call :detener_silencioso
call :iniciar "" || goto fin
start "" "http://127.0.0.1:%PUERTO%"
echo.
echo  LISTO. SICE esta corriendo en:  http://127.0.0.1:%PUERTO%
goto abierto

:red
call :detener_silencioso
call :iniciar "--red" || goto fin
start "" "http://127.0.0.1:%PUERTO%"
echo.
echo  LISTO. Desde otro equipo de la misma red abre:
echo.
for /f "usebackq delims=" %%a in (`%PY% -c "from sice.red import direcciones_locales as d; print('\n'.join(d()))"`) do echo        http://%%a:%PUERTO%
echo.
echo  Si Windows pregunta por el Firewall, permite el acceso en "Redes privadas".
goto abierto

:desarrollo
call :detener_silencioso
call :iniciar "--debug" || goto fin
start "" "http://127.0.0.1:%PUERTO%"
echo.
echo  LISTO. Modo desarrollo: al guardar un archivo .py el servidor se reinicia solo.
goto abierto

:pruebas
echo.
"%PY%" -m pytest -q
echo.
pause
goto menu

:construir
echo.
"%PY%" empaquetado\construir.py --instalador
echo.
echo  El ejecutable queda en dist\SICE\ y el instalador en dist\
echo  (el instalador necesita Inno Setup 6: winget install JRSoftware.InnoSetup)
pause
goto menu

:abierto
echo.
echo ----------------------------------------------------------
echo  No cierres la ventana "SICE - servidor".
echo  Para terminar regresa a este menu y elige 6.
echo ----------------------------------------------------------
pause
goto menu

:detener
call :detener_silencioso
echo.
echo  Servidor detenido.
pause
goto menu

:salir
endlocal
exit /b 0

:fin
echo.
pause
goto menu

:fin_error
echo.
pause
exit /b 1

rem ================================================================
rem  Subrutinas
rem ================================================================

:preparar
rem Crea el entorno virtual la primera vez y reinstala si cambian las dependencias.
if not exist "%PY%" (
    echo Preparando el entorno por primera vez, espera un momento...
    set "BASE="
    where py >nul 2>&1 && set "BASE=py -3"
    if not defined BASE where python >nul 2>&1 && set "BASE=python"
    if not defined BASE (
        echo ERROR: no se encontro Python. Instala Python 3.10 o superior desde python.org
        echo y marca "Add python.exe to PATH".
        exit /b 1
    )
    !BASE! -c "import sys; sys.exit(sys.version_info < (3, 10))" || (
        echo ERROR: se necesita Python 3.10 o superior.
        exit /b 1
    )
    !BASE! -m venv .venv || exit /b 1
)
fc /b requirements-dev.txt .venv\requisitos-instalados.txt >nul 2>&1 && fc /b requirements.txt .venv\requisitos-base.txt >nul 2>&1
if errorlevel 1 (
    echo Instalando dependencias...
    "%PY%" -m pip install --disable-pip-version-check -q -r requirements-dev.txt || (
        echo ERROR: no se pudieron instalar las dependencias. Revisa tu conexion a internet.
        exit /b 1
    )
    copy /y requirements-dev.txt .venv\requisitos-instalados.txt >nul
    copy /y requirements.txt .venv\requisitos-base.txt >nul
)
exit /b 0

:iniciar
echo Iniciando SICE...
start "SICE - servidor" cmd /k ""%PY%" run.py --port %PUERTO% %~1"
"%PY%" -c "import sys, time; from sice.red import sice_corriendo; sys.exit(0 if any(sice_corriendo(%PUERTO%) or time.sleep(1) for _ in range(30)) else 1)"
if errorlevel 1 (
    echo ERROR: SICE no respondio en 30 segundos.
    echo Revisa el mensaje en la ventana "SICE - servidor".
    exit /b 1
)
exit /b 0

:detener_silencioso
rem Cierra lo que escuche en el puerto del SICE.
for /f "tokens=5" %%p in ('netstat -ano ^| findstr /c:":%PUERTO% " ^| findstr /i "LISTENING ESCUCHANDO"') do taskkill /pid %%p /t /f >nul 2>&1
exit /b 0
