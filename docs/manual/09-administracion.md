# Administración

**Quién puede:** solo el **administrador**. Todo está en el menú **Administración** (las ubicaciones se explican en [Inventario](02-inventario.md#ubicaciones)).

## Usuarios

Cada persona que use el SICE debe tener **su propio usuario**: así todo queda registrado a su nombre.

### Crear un usuario

**Administración → Usuarios → Nuevo usuario.**

1. **Nombre completo** y **Usuario** (con el que entrará).
2. **Rol:** Administrador, Oficina o Docente (ver [Tipos de usuario](01-primeros-pasos.md#tipos-de-usuario)).
3. **Contraseña inicial** (dos veces), de al menos 8 caracteres.
4. Haz clic en **Guardar** y dale la contraseña a la persona.

La primera vez que entre, el SICE le pedirá cambiarla por una suya.

### Si alguien olvidó su contraseña

En **Usuarios**, junto a esa persona, haz clic en **Restablecer contraseña**. El SICE crea una contraseña nueva y la muestra **una sola vez**: anótala y dásela. Al entrar, tendrá que cambiarla.

Tu propia contraseña no se restablece así: usa **Cambiar contraseña** en el menú de tu nombre.

### Cuando alguien deja el plantel

Abre el usuario con **Editar** y desmarca **Usuario activo**. Ya no podrá entrar, y su historial se conserva. Los usuarios no se borran.

- Nadie puede desactivarse a sí mismo ni cambiar su propio rol.
- Siempre debe quedar al menos un administrador activo.

> [!TIP]
> Conviene que haya **dos administradores** (por ejemplo, el encargado y alguien de la dirección), por si uno no está.

## Registro de cambios

**Administración → Registro de cambios** muestra **quién hizo qué, cuándo y desde qué PC**: altas, ediciones, traslados, bajas, fallas, préstamos, entradas al sistema, respaldos… con el detalle «antes → después» de lo que cambió.

Filtra por **Usuario**, **Acción** y fechas (**Desde**, **Hasta**). Los registros no se pueden modificar ni borrar. Desde la ficha de un equipo hay un enlace a los cambios de ese equipo.

## Respaldos

Un **respaldo** es una copia completa de toda la información del SICE. **Administración → Respaldos y red.**

El SICE respalda solo:

| Respaldo | Cuándo | Se borra solo |
|---|---|---|
| **Automático** | Uno al día, la primera vez que se usa después de 24 horas | Sí: se guardan los más recientes (30, si no se cambia) |
| **Manual** | Con **Hacer respaldo ahora** o desde el ícono junto al reloj | No |
| **Antes de actualizar** | Al instalar una versión nueva | No |
| **Antes de restaurar** | Antes de restaurar otro respaldo | No |

Cada respaldo se revisa antes de aceptarlo. La página también muestra el resultado de la **revisión de la base al arrancar** («sana»).

### Copia a USB o a la nube

Si el disco de la PC se daña, los respaldos de esa PC también se pierden. Por eso conviene una copia fuera de ella. En **Configuración**:

- **Copiar también cada respaldo a:** una carpeta en una USB o en otro disco, por ejemplo `E:\Respaldos SICE`. Si la USB no está conectada, el respaldo se hace igual en la PC y la página lo avisa.
- **Copia a la nube** (opcional): una carpeta dentro de la que sincroniza el programa de nube de la oficina. El SICE solo deja ahí la copia; ese programa la sube cuando hay internet.
- **Respaldos automáticos que se conservan:** cuántos guardar.

Haz clic en **Guardar**.

### Descargar un respaldo

En la lista de respaldos, el botón de descarga baja el archivo `.db` al navegador. Guárdalo en un lugar seguro.

### Restaurar un respaldo

Restaurar regresa **toda** la información a como estaba en ese momento. Lo que se capturó después se pierde.

1. En la lista, junto al respaldo, haz clic en **Restaurar…**.
2. Escribe **RESTAURAR** para confirmar y haz clic en **Restaurar**.
3. Antes de restaurar, el SICE respalda lo actual («antes de restaurar»), por si te equivocaste de respaldo.
4. Todos deben volver a iniciar sesión.

Para usar un respaldo de otra PC o de la USB, copia el archivo `.db` a la **carpeta de respaldos** (su ubicación aparece en la página) y recarga la página.

![Página de respaldos y red](img/respaldos.png)

## Usar el SICE desde otras PCs

Al principio el SICE solo se puede usar en la PC del servidor. Para que las oficinas entren desde sus PCs:

1. En **Respaldos y red → Configuración**, marca **Permitir el acceso desde otras PCs de la red local** y haz clic en **Guardar** (se aplica al reiniciar el SICE), o actívalo desde el ícono junto al reloj (se aplica al momento).
2. La página muestra la dirección, por ejemplo `http://192.168.1.10:8090`. Las demás PCs la escriben en su navegador.
3. La primera vez, Windows puede preguntar si permite el acceso: elige **Permitir**.

> [!NOTE]
> La PC del servidor debe estar encendida para que las demás puedan entrar. Conviene que conserve su dirección en la red (dirección fija en el módem).

## El ícono junto al reloj

En la PC del servidor, el SICE tiene un ícono junto al reloj de Windows. Con **clic derecho**:

- **Abrir SICE.**
- **Copiar dirección para otras PCs.**
- **Configuración:** las mismas opciones que se eligen al instalar. Haz clic en una para marcarla o desmarcarla:
  - **Iniciar el SICE junto con Windows:** arranca solo al encender la PC. Windows pide permiso de administrador para cambiarla.
  - **Permitir el acceso desde otras PCs de la red local:** se aplica al momento.
- **Hacer respaldo ahora.**
- **Abrir carpeta de datos y respaldos.**
- **Reiniciar servidor.**
- **Salir (detener el SICE):** apaga el SICE (pide confirmación) y el ícono desaparece. Mientras está apagado, nadie puede usarlo. Para volver a encenderlo, abre el SICE desde el menú Inicio o el escritorio.

### Detener el SICE desde el programa

En la **PC del servidor**, el administrador también puede apagarlo sin usar el ícono: en el menú de su nombre → **Detener el SICE** (o en **Administración → Respaldos y red**), y luego **Sí, detener el SICE**. Desde otras PCs o el celular esta opción no aparece, porque desde ahí nadie podría volver a encenderlo.

## Si se va la luz

El SICE está preparado para los apagones:

- Lo que ya decía **guardado** no se pierde.
- Si la luz se va a la mitad de un guardado, ese registro no se guarda a medias: hay que capturarlo de nuevo.
- Si se va mientras alguien llena un formulario, al volver a abrir la página se recuperan los datos escritos (aviso con **Descartar**).
- Un respaldo interrumpido no cuenta, y los anteriores siguen intactos.

**Si la base de datos se daña** (algo muy raro), el SICE entra en **modo de recuperación** y lo avisa en todas las páginas:

1. Ve a la **PC del servidor** (desde otras PCs solo se ve el aviso).
2. Elige el respaldo sano más reciente.
3. Escribe **RESTAURAR** y confirma.
4. Vuelve a capturar lo que se hizo después de ese respaldo.

Los archivos dañados no se borran: se guardan aparte por si hacen falta.

**Recomendaciones para el plantel:**

- Un **no-break** para la PC del servidor (y para el módem, si se usa la red).
- Configurar la PC para que **encienda sola al volver la luz** (opción de la BIOS, que puede hacer el técnico).
- Tener configurada la copia a **USB** o a la **nube**.

## Actualizar el SICE

1. Descarga el instalador de la versión nueva.
2. Ejecútalo en la PC del servidor. Si el SICE está abierto, te pedirá cerrarlo (clic derecho en el ícono junto al reloj → **Salir**).
3. Sigue los pasos. Tus datos se conservan, y el SICE hace un respaldo solo antes de actualizar.

Al **desinstalar**, los datos y respaldos de `C:\ProgramData\SICE` **no se borran**.
