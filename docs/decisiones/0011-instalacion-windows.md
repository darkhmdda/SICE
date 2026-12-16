# 0011 · Instalación en Windows: ventana de Edge, datos en ProgramData, sice.ini y puerto 8090

**Fecha:** 2026-12-16 · **Estado:** aceptada · Ajusta la [0007](0007-servidor-en-segundo-plano.md) (la ventana) y la [0002](0002-un-solo-servidor-http.md) (el puerto)

## Contexto
La fase 4 pedía un instalador, el servidor en segundo plano, una ventana propia con pywebview, el modo red local y respaldos. Al implementarlo:
- **pywebview** en Windows necesita WebView2 y pythonnet. Eso agrega dependencias pesadas, problemas conocidos con PyInstaller y una ventana que vive en el mismo proceso que el servidor, cuando la decisión 0007 los quiere separados.
- Los **datos junto al `.exe`** (prueba de la fase 1) no sirven en `Program Files`, que no es escribible para un usuario normal.
- Algunos ajustes dependen de la PC y no del plantel: red, puerto y USB de respaldo. Si estuvieran en la base, una restauración los cambiaría.
- El **puerto 5000** es el que usan por omisión muchos proyectos Flask. En la PC del encargado ya había otro proyecto en ese puerto: se mezclaban el ícono de la pestaña y los servidores.

## Decisión
- **Ventana:** se abre Microsoft Edge (incluido en Windows 10 y 11) o Chrome en «modo aplicación» (`--app=URL`): sin pestañas ni barra de direcciones. Si no hay ninguno, se usa el navegador predeterminado. Es un proceso aparte: cerrarlo no detiene el servidor. **No se usa pywebview.**
- **Servidor e ícono:** `SICE.exe` (sin consola) arranca waitress en un hilo y pone el ícono junto al reloj con `pystray`. Crea el mutex `SICE_CECyTEM_Senguio`, que el instalador usa para pedir que se cierre el SICE antes de actualizar.
- **Instalador:** Inno Setup 6, en español. Hace lo siguiente:
  - Instala en `Program Files\SICE` y crea `C:\ProgramData\SICE` con permiso de escritura para todos los usuarios.
  - Crea los accesos directos (menú Inicio, escritorio opcional) y el arranque con Windows en segundo plano.
  - Agrega la regla del Firewall solo para redes privadas y de dominio.
  - Activa la red local de forma opcional.
  - Al desinstalar, **no borra los datos**.
- **Configuración por PC:** `sice.ini` en la carpeta de datos.
- **Puerto 8090** por omisión, configurable en `sice.ini`.
- **Respaldos:** API de respaldo de SQLite (nunca copiar el archivo a mano). Hay un automático diario disparado por el uso (sin tareas programadas de Windows), otro antes de cada migración y otro antes de restaurar.
- **Windows 8.1 o superior.** `SICE.exe` se construye con Python 3.12. Windows 7 no está soportado ([pendientes](../pendientes-validacion.md)).

## Consecuencias
- Menos dependencias y un `.exe` más pequeño; la ventana se comporta como una aplicación.
- La «ventana» depende de que exista Edge o Chrome. Sin ellos, se abre una pestaña del navegador y funciona igual.
- Los datos de una prueba portátil (`datos\` junto al `.exe`) se siguen usando si esa carpeta existe.
- Los enlaces o marcadores a `:5000` dejan de funcionar: hay que usar `:8090`.
