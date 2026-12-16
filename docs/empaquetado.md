# Empaquetado e instalador para Windows

Estado: **instalador completo (fase 4, v0.5.0)**. Detalles del programa: [respaldos, red y programa de Windows](modulos/respaldos-y-red.md). Decisión: [0011](decisiones/0011-instalacion-windows.md).

## Descargar el instalador ya hecho

Cada push construye y prueba el instalador en GitHub Actions (`.github/workflows/windows.yml`).
1. Abrir el repositorio en GitHub → pestaña **Actions** → la ejecución más reciente en verde.
2. Bajar el artefacto **SICE-instalador**. Se conserva 30 días y trae `SICE-instalador-X.Y.Z.exe`.

## Instalar en la PC del plantel

1. Ejecutar `SICE-instalador-X.Y.Z.exe`. Pide permisos de administrador.
2. Elegir las opciones:
   - «Iniciar el SICE junto con Windows»: recomendado en la PC que hará de servidor.
   - «Permitir el acceso desde otras PCs de la red local»: solo si las oficinas lo usarán desde sus PCs.
3. Al terminar, se abre el SICE y pide crear la cuenta del administrador.

Si Windows SmartScreen avisa «Windows protegió su PC», elegir «Más información → Ejecutar de todas formas»: el instalador no está firmado.

- **Actualizar:** ejecutar el instalador de la versión nueva. Si el SICE está abierto, pide cerrarlo (clic derecho en el ícono junto al reloj → Salir). Los datos se conservan, y al arrancar se respaldan solos antes de actualizar la base.
- **Desinstalar:** «Agregar o quitar programas». Los datos y respaldos de `C:\ProgramData\SICE` **no se borran**.

### Qué anotar en la prueba del plantel
- Versión de Windows y RAM de la PC.
- Si arranca y cuánto tarda.
- Si el antivirus lo bloquea.
- Si se abre la ventana (Edge) o el navegador.
- Si las otras PCs entran por la red.
- El contenido de `C:\ProgramData\SICE\sice.log` si algo falla.

Anotarlo en [pendientes de validar](pendientes-validacion.md) (preguntas 1 y 3).

## Construirlo en una PC con Windows

Con Python 3.10 o superior y [Inno Setup 6](https://jrsoftware.org/isinfo.php):

```bash
winget install JRSoftware.InnoSetup
```

Después, con el entorno virtual del proyecto activado (o con la opción 5 de `iniciar.bat`):

```bash
python empaquetado/construir.py --instalador
```

Resultado:
- `dist\SICE\SICE.exe`: el programa. La carpeta funciona también sin instalar. Si se crea una carpeta `datos\` junto al `.exe`, los datos se guardan ahí (modo portátil).
- `dist\SICE-instalador-X.Y.Z.exe`: el instalador.

Sin `--instalador`, solo se genera `dist\SICE\`.

## Revisión automática (GitHub Actions)

`.github/workflows/windows.yml` corre en cada push:
1. **Pruebas** en Windows con Python 3.10 (mínimo soportado) y 3.12, y en Linux con 3.13.
2. **Ejecutable e instalador** en Windows:
   1. Construye ambos (instala Inno Setup si falta).
   2. Instala en silencio con las opciones «inicio» y «red».
   3. Comprueba `sice.ini`.
   4. Arranca `SICE.exe --segundo-plano --sin-bandeja`.
   5. Revisa `/salud`, la configuración inicial, Bootstrap, el ícono y la base en `C:\ProgramData\SICE`.
   6. Comprueba que un segundo `SICE.exe` detecte el primero.
   7. Desinstala y verifica que los datos sigan ahí.
3. Publica el instalador como artefacto **SICE-instalador**.

## Detalles técnicos

| Pieza | Archivo |
|---|---|
| Programa con ícono junto al reloj | `sice/escritorio.py` (entrada: `empaquetado/sice_escritorio.py`) |
| Construcción (PyInstaller `--onedir --windowed`, ícono, datos) | `empaquetado/construir.py` |
| Instalador (Inno Setup, UTF-8 con BOM y fines de línea CRLF) | `empaquetado/sice.iss` |
| Ícono | `sice/static/img/sice.ico` (generado de `sice.svg`) |

- Se incluyen `sice/templates`, `sice/static` y `sice/migraciones` como datos.
- Importaciones ocultas: `waitress` y `pystray._win32`.
- `build/` y `dist/` no se suben al repositorio.
- La versión del instalador sale de `__version__` (`sice/__init__.py`).
