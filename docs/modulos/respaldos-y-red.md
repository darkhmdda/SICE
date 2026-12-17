# Respaldos, red local y programa de Windows

**Desde:** v0.5.0 (fase 4). Código:
- `sice/respaldos.py` y `sice/templates/respaldos/`.
- `sice/configuracion.py` y `sice/red.py`.
- `sice/escritorio.py`, `empaquetado/`.

Atiende el problema 12: «si la PC del sistema falla, se pierden los registros». También el requisito de usar el sistema desde varias PCs. Decisiones: [0007](../decisiones/0007-servidor-en-segundo-plano.md) y [0011](../decisiones/0011-instalacion-windows.md).

## Respaldos

Página **Administración → Respaldos y red** (permiso `respaldos.gestionar`, solo el administrador).

| Respaldo | Cuándo | Se borra solo |
|---|---|---|
| Automático | Uno al día: al primer uso después de 24 h del anterior | Sí. Se conservan los N más recientes (30 por omisión) |
| Manual | Botón «Hacer respaldo ahora», o desde el ícono junto al reloj | No |
| Antes de actualizar | Al arrancar una versión nueva que trae migraciones, antes de aplicarlas | No |
| Antes de restaurar | Antes de restaurar otro respaldo | No |

- Se guardan en `<carpeta de datos>\respaldos\sice-AAAAMMDD-HHMMSS-<tipo>.db`.
- Se hacen con la API de respaldo de SQLite: la copia es consistente aunque alguien esté capturando en ese momento.
- **Copia adicional** a una USB u otro disco: se configura la carpeta (por ejemplo `E:\Respaldos SICE`). Si no está conectada, el respaldo se hace igual en la PC y la página lo avisa.
- **Copia a la nube** (fase 6, opcional): una segunda carpeta, dentro de la carpeta que sincroniza el programa de nube de la oficina. El SICE solo copia el archivo ahí; ese programa lo sube cuando hay internet. El SICE no se conecta a internet ni guarda contraseñas ([decisión 0014](../decisiones/0014-extras-de-la-fase-6.md)).
  - Si la carpeta no existe al guardar la configuración, no se guarda. Si deja de existir después, el respaldo se hace igual y se avisa.
- En la USB y en la carpeta de la nube también se conservan solo los N respaldos automáticos más recientes; los manuales no se borran.
- **Descargar** cualquier respaldo desde el navegador.
- **Restaurar:**
  1. Se elige un respaldo y se escribe `RESTAURAR` para confirmar.
  2. Primero se respalda lo actual («antes de restaurar»).
  3. Se revisa que el archivo sea una base del SICE sana y que no sea de una versión más nueva.
  4. Se actualiza su estructura si es de una versión anterior.
  5. Todos deben iniciar sesión de nuevo.
- Para traer un respaldo de otra PC, se copia el `.db` a la carpeta de respaldos.

## Cortes de luz (v0.8.0)

Qué hace el SICE para que un apagón no haga perder información ([decisión 0015](../decisiones/0015-cortes-de-luz.md)):

| Momento del apagón | Qué pasa |
|---|---|
| Después de que la pantalla dijo «guardado» | Ya está en el disco (`synchronous = FULL`). No se pierde. |
| A la mitad de un guardado | SQLite lo deshace completo al volver: no queda un registro a medias. Hay que capturarlo de nuevo. |
| Mientras alguien llenaba un formulario | El navegador guardó un **borrador** en esa PC. Al volver a abrir la página, se recupera con un aviso («Descartar» lo quita). |
| A la mitad de un respaldo o de su copia a USB o nube | Queda un `….parcial` que no cuenta como respaldo y se borra al arrancar. Los respaldos anteriores siguen intactos. |
| A la mitad de guardar la configuración | `sice.ini` queda como estaba, completo. |

- **Cada respaldo se revisa** antes de aceptarlo. Si sale dañado, no se guarda, no se borran los anteriores y se avisa.
- **Al arrancar, se revisa la base.** El resultado aparece en esta página («Revisión de la base al arrancar: sana»).
- **Si la base está dañada**, el SICE entra en **modo de recuperación**:
  1. Guarda una copia de los archivos dañados en `<carpeta de datos>\danadas\AAAAMMDD-HHMMSS\` (no se borran).
  2. No hace respaldos automáticos ni actualiza la base, para no reemplazar los respaldos buenos.
  3. Todas las páginas muestran los respaldos sanos, del más reciente al más antiguo.
  4. **Desde la PC del servidor** (en otra PC solo aparece el aviso), se elige uno y se escribe `RESTAURAR`.
  5. Se pierde lo capturado después de ese respaldo: anotarlo para capturarlo de nuevo. Queda en la auditoría como «Recuperación tras una base dañada».
  - Si no hay respaldos sanos en la carpeta, copiar uno de la USB o de la nube a la carpeta `respaldos` y volver a cargar la página.

**Recomendado en el plantel** (fuera del programa):
- Un **no-break (UPS)** para la PC del servidor y, si se usa la red, para el módem o switch.
- En la BIOS de la PC del servidor, que **encienda sola al volver la luz** (opción tipo «Restore on AC power loss: Power On»), y dejar marcada «Iniciar el SICE junto con Windows» en el instalador.
- Tener configurada la copia a USB o a la nube: si el disco se daña, los respaldos de la PC también se pierden.

## Red local

- Por omisión, el SICE solo acepta conexiones de la misma PC (`127.0.0.1`).
- Con **«Permitir el acceso desde otras PCs»** escucha en `0.0.0.0`, y las demás PCs entran con `http://IP-de-la-PC:8090`. La dirección aparece en la página de respaldos y en el ícono del reloj (que la copia al portapapeles).
- Se activa al instalar (casilla del instalador), desde el ícono del reloj (se aplica al momento) o desde la página (se aplica al reiniciar el servidor).
- El instalador agrega una regla del Firewall de Windows para `SICE.exe`, solo para redes privadas y de dominio.

## Configuración: `sice.ini`

En la carpeta de datos. No va en la base de datos para que una restauración no la cambie.

```ini
[servidor]
red = 0          ; 1 = aceptar otras PCs
puerto = 8090

[respaldos]
copia_en =       ; carpeta adicional (USB)
copia_nube =     ; carpeta sincronizada con la nube (fase 6)
conservar = 30   ; automáticos que se conservan
```

## Programa de Windows (`SICE.exe`)

- **Doble clic:** si el SICE no está corriendo, arranca el servidor y el ícono junto al reloj y abre la ventana. Si ya está corriendo, solo abre la ventana.
- **Ventana:** Microsoft Edge (o Chrome) en «modo aplicación», sin pestañas ni barra de direcciones, maximizada. Si no hay ninguno, se usa el navegador predeterminado. **Cerrar la ventana no detiene el servidor.**
- **Menú del ícono junto al reloj** (clic derecho):
  - Abrir SICE.
  - Copiar dirección para otras PCs.
  - **Configuración**, con las mismas dos opciones del instalador:
    - Iniciar el SICE junto con Windows. Crea o quita el acceso directo de la carpeta Inicio; Windows pide permiso de administrador ([decisión 0018](../decisiones/0018-configuracion-desde-el-icono.md)).
    - Permitir el acceso desde otras PCs de la red local. Se guarda en `sice.ini` y se aplica al momento.
  - Hacer respaldo ahora.
  - Abrir carpeta de datos y respaldos.
  - Reiniciar servidor.
  - Salir (pide confirmación; el cuadro se abre en su propio hilo para no congelar el ícono). Quita el ícono, detiene el servidor (cierra también las conexiones abiertas) y termina el proceso; si algo se atora, a los 20 s se cierra igual. `SICE.exe --detener` hace lo mismo desde fuera (lo usan el CI y el desinstalador).
- **Inicio con Windows:** el instalador (o la opción del ícono) pone `SICE.exe --segundo-plano` en la carpeta de Inicio de todos los usuarios (`SICE (segundo plano).lnk`). El servidor queda listo sin abrir ventana. `SICE.exe --inicio-windows si|no` lo crea o lo quita; lo usa el ícono al pedir permiso de administrador.
- **Detener el servidor:** el ciclo de waitress es propio (`Servidor._ciclo`). Al detener se cierran también las conexiones que la ventana deja abiertas; antes, `server.close()` solo cerraba el socket que escucha y el SICE no se apagaba con «Salir».
- **Un solo servidor por PC:** antes de arrancar se consulta `/salud`. Si el puerto lo ocupa otro programa, se avisa con un mensaje.
- **Errores:** se guardan en `sice.log`, en la carpeta de datos.

## Carpeta de datos

| Caso | Carpeta |
|---|---|
| Variable `SICE_DATA_DIR` | La que indique |
| `SICE.exe` con una carpeta `datos\` junto a él (modo portátil, como la prueba de la fase 1) | `datos\` |
| `SICE.exe` instalado | `C:\ProgramData\SICE` (todos los usuarios pueden escribir; no se borra al desinstalar) |
| Desarrollo (`python run.py`) | `instance\` del proyecto |

## Pruebas

- `tests/test_respaldos.py`:
  - Configuración y red.
  - `/salud`.
  - Respaldo manual, descarga (y que no se puedan descargar otros archivos) y copia a USB con su aviso.
  - Restauración y rechazo de archivos ajenos.
  - Automático diario y depuración.
  - Respaldo antes de migrar.
  - Menú resaltado e ícono.
- `tests/test_cortes_de_luz.py`: escritura segura, `synchronous = FULL`, respaldo revisado y `.parcial` limpiado, `secret_key` vacía, modo de recuperación (copia de la dañada, sin respaldos automáticos, solo desde la PC del servidor, restaurar y volver a entrar), sin respaldos sanos y borradores en las páginas.
- `tests/test_escritorio.py`: arranque, paro y reinicio del servidor, segunda instancia, puerto ocupado y respaldo desde el ícono.
- El instalador se prueba en Windows en GitHub Actions: instalación silenciosa, arranque, segunda instancia y desinstalación que conserva los datos.
