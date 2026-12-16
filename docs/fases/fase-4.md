# Fase 4 · Instalador de Windows, red local y respaldos

**Versión:** 0.5.0 · **Fecha:** 2026-12-16 · **Estado:** ✅ terminada (se entregó junto con la fase 3)

## Objetivo

Que el SICE se instale como cualquier programa, quede encendido en segundo plano, pueda usarse desde otras PCs de la red y no pierda los datos si la PC falla (problema 12).

## Qué se hizo

| Elemento | Archivos |
|---|---|
| Programa de Windows con ícono junto al reloj | `sice/escritorio.py`, `empaquetado/sice_escritorio.py` |
| Construcción del `.exe` sin consola y con ícono | `empaquetado/construir.py` |
| Instalador | `empaquetado/sice.iss` |
| Configuración por PC (`sice.ini`) | `sice/configuracion.py` |
| Red local y detección de un SICE ya abierto (`/salud`) | `sice/red.py`, `sice/inicio.py`, `run.py --red` |
| Respaldos: automáticos, manuales, antes de migrar, USB, descarga y restauración | `sice/respaldos.py`, `sice/templates/respaldos/`, `sice/db.py` |
| Carpeta de datos `C:\ProgramData\SICE` | `sice/__init__.py` (`directorio_datos_predeterminado`) |
| Menú de desarrollo para Windows | `iniciar.bat`, `.gitattributes` (CRLF) |
| Revisión automática del instalador y publicación en Releases con cada etiqueta `vX.Y.Z` | `.github/workflows/windows.yml`, `empaquetado/notas_version.py` |
| Pruebas | `tests/test_respaldos.py`, `tests/test_escritorio.py` (120 pruebas en total) |

Documentación: [respaldos, red y programa de Windows](../modulos/respaldos-y-red.md), [empaquetado](../empaquetado.md) y [decisión 0011](../decisiones/0011-instalacion-windows.md).

## Decisiones tomadas en esta fase

- **Edge en modo aplicación en lugar de pywebview** ([0011](../decisiones/0011-instalacion-windows.md)):
  - Evita WebView2/pythonnet.
  - La ventana queda en un proceso aparte del servidor, como pide la [0007](../decisiones/0007-servidor-en-segundo-plano.md).
- **Puerto 8090.** El 5000 chocaba con otro proyecto Flask en la misma PC, y de ahí venía el ícono equivocado.
- **`sice.ini` fuera de la base.** Restaurar un respaldo no cambia la red ni la USB configuradas.
- **Respaldo automático disparado por el uso** (como máximo uno al día), sin tareas programadas de Windows. Si nadie usa el sistema, no hay cambios que respaldar.
- **Los respaldos automáticos se depuran solos; los demás no.**
- **Restaurar siempre respalda antes, valida el archivo y cierra todas las sesiones.**
- **Windows 8.1 o superior** para la PC servidor. Las demás PCs solo necesitan un navegador.
- **El instalador siempre agrega la regla del Firewall** (solo redes privadas y de dominio). Así se puede activar la red después sin pedir permisos de administrador.

## Hallazgos

- **Fines de línea:** un `.bat` con LF falla en `goto` y en las etiquetas. Se fijó CRLF con `.gitattributes` para `.bat` e `.iss`. El `.iss` se guarda en UTF-8 con BOM para que Inno Setup muestre bien los acentos.
- **Versiones:** Pillow 13 ya no soporta Python 3.10 (el mínimo del proyecto). Se fijó Pillow 12.3.0.
- **Ejecutable sin consola:** no hay salida estándar, así que los errores van a `sice.log` y los avisos importantes a un cuadro de mensaje.

## Cómo verificarlo

1. Descargar `SICE-instalador-0.5.0.exe` de **Releases** (o `iniciar.bat` → opción 5) e instalarlo, marcando «Iniciar con Windows».
2. Se abre la ventana del SICE (sin barra de direcciones) y aparece la caja verde junto al reloj. Cerrar la ventana: el ícono sigue. Doble clic en el ícono: se vuelve a abrir.
3. Clic derecho en el ícono → «Permitir acceso desde otras PCs» → «Copiar dirección…». Abrirla desde otra PC o desde un celular de la misma red.
4. **Administración → Respaldos y red:** hacer un respaldo, configurar una USB y hacer otro (se copia ahí). Quitar la USB, hacer otro y ver el aviso.
5. Capturar algo, **restaurar** el respaldo anterior: lo capturado desaparece y hay un respaldo «antes de restaurar».
6. Reiniciar Windows: el SICE arranca solo, sin ventana.
7. Desinstalar: `C:\ProgramData\SICE` conserva `sice.db` y los respaldos.

## Pendiente o pospuesto

- Probarlo en una PC real del plantel (preguntas 1, 3 y 8 de [pendientes](../pendientes-validacion.md)).
- Firmar el instalador con un certificado, para quitar el aviso de SmartScreen: depende de tener un certificado (no aplica por ahora).
- Respaldo en la nube: solo si las oficinas tienen internet estable (fase 6).
