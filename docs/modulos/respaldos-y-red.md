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
- **Ventana:** Microsoft Edge (o Chrome) en «modo aplicación», sin pestañas ni barra de direcciones. Si no hay ninguno, se usa el navegador predeterminado. **Cerrar la ventana no detiene el servidor.**
- **Menú del ícono junto al reloj** (clic derecho):
  - Abrir SICE.
  - Copiar dirección para otras PCs.
  - Permitir acceso desde otras PCs.
  - Hacer respaldo ahora.
  - Abrir carpeta de datos y respaldos.
  - Reiniciar servidor.
  - Salir (pide confirmación).
- **Inicio con Windows:** el instalador pone `SICE.exe --segundo-plano` en la carpeta de Inicio. El servidor queda listo sin abrir ventana.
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
- `tests/test_escritorio.py`: arranque, paro y reinicio del servidor, segunda instancia, puerto ocupado y respaldo desde el ícono.
- El instalador se prueba en Windows en GitHub Actions: instalación silenciosa, arranque, segunda instancia y desinstalación que conserva los datos.
