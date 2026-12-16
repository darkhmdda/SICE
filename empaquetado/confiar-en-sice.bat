@echo off
rem SICE: confiar en el certificado con el que se firma el programa.
rem Se ejecuta UNA vez en cada PC del plantel, como administrador,
rem con SICE-certificado.cer en la misma carpeta. Ver docs/empaquetado.md.
setlocal
set "CODIGO=0"
net session >nul 2>&1
if errorlevel 1 goto sin_permiso
set "CER=%~dp0SICE-certificado.cer"
if not exist "%CER%" goto sin_archivo
certutil -addstore -f Root "%CER%" >nul
if errorlevel 1 goto error
certutil -addstore -f TrustedPublisher "%CER%" >nul
if errorlevel 1 goto error
echo Listo: esta PC ya reconoce al SICE como editor verificado.
goto fin

:sin_permiso
echo Haz clic derecho en este archivo y elige "Ejecutar como administrador".
set "CODIGO=1"
goto fin

:sin_archivo
echo No se encontro SICE-certificado.cer junto a este archivo.
set "CODIGO=1"
goto fin

:error
echo No se pudo agregar el certificado.
set "CODIGO=1"

:fin
if /i not "%~1"=="/silencioso" pause
exit /b %CODIGO%
