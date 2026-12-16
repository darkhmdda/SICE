# Empaquetado para Windows

Estado: **prueba temprana (fase 1)**. El instalador definitivo es parte de la [fase 4](plan-de-fases.md#fase-4--instalador-red-local-y-respaldos-).

## Generar el ejecutable

En una PC con Windows y Python 3.10 o superior, desde la raíz del proyecto:

```bash
python -m venv .venv
```

```bash
.venv\Scripts\activate
```

```bash
pip install -r requirements-dev.txt
```

```bash
python empaquetado/construir.py
```

Resultado: la carpeta `dist\SICE\` con `SICE.exe` y sus archivos (unos 40 MB). Se puede copiar completa a otra PC **sin instalar Python**.

## Probarlo en una PC del plantel

1. Copiar la carpeta `dist\SICE\` (por ejemplo, con una USB).
2. Ejecutar `SICE.exe`. Se abre una consola: es el servidor, y hay que dejarla abierta.
3. Abrir el navegador en <http://127.0.0.1:5000>.
4. Los datos se guardan en `SICE\datos\` (`sice.db` y `secret_key`), junto al ejecutable.

Si Windows SmartScreen avisa «Windows protegió su PC», usar «Más información → Ejecutar de todas formas» (el ejecutable no está firmado).

### Qué anotar en la prueba
- Versión de Windows y RAM de la PC.
- Si arranca y cuánto tarda.
- Si el antivirus lo bloquea.
- Si el navegador muestra bien los estilos e íconos.
- Lo que se vea en la consola si algo falla.

Anotarlo en [pendientes de validar](pendientes-validacion.md) (pregunta 3).

## Revisión automática en Windows (GitHub Actions)

`.github/workflows/windows.yml` corre en cada push:
1. **Pruebas** en Windows con Python 3.10 (mínimo soportado) y 3.12, y en Linux con 3.13.
2. **Ejecutable:** genera `SICE.exe` en Windows, lo arranca, comprueba que responda la configuración inicial y que se sirva Bootstrap y se cree la base, y lo detiene.
3. Publica la carpeta como artefacto **SICE-windows-prueba** (se conserva 14 días). Se descarga desde la pestaña *Actions* del repositorio en GitHub; sirve para la prueba en el plantel sin compilar nada.

## Detalles técnicos

- Script: `empaquetado/construir.py` (PyInstaller en modo `--onedir`: arranca más rápido que `--onefile`).
- Se incluyen `sice/templates`, `sice/static` y `sice/migraciones` como datos.
- Carpeta de datos cuando corre como ejecutable: `datos/` junto al `.exe` (ver `_directorio_datos` en `sice/__init__.py`). La variable `SICE_DATA_DIR` tiene prioridad.
- `build/` y `dist/` no se suben al repositorio.

## Pendiente para la fase 4
- Ocultar la consola; ícono junto al reloj con «Abrir SICE», «Dirección para otras PCs», «Respaldar» y «Salir» ([decisión 0007](decisiones/0007-servidor-en-segundo-plano.md)).
- Ventana propia con pywebview, o el navegador si no hay WebView2.
- Instalador con Inno Setup: acceso directo, arranque con Windows y datos en `C:\ProgramData\SICE`.
- Ícono del programa e información de versión del `.exe`.
