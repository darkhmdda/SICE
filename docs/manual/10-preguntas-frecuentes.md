# Preguntas frecuentes

## Para entrar

**Olvidé mi contraseña.**
Pídele al administrador que la restablezca (ver [Administración](09-administracion.md#si-alguien-olvidó-su-contraseña)). Te dará una temporal y, al entrar, pondrás una nueva.

**Dice «usuario o contraseña incorrectos, o desactivado».**
Revisa las mayúsculas de la contraseña. Si estás seguro de que es correcta, tu usuario puede estar desactivado: pregúntale al administrador.

**Dice que espere 15 minutos.**
Hubo 5 intentos fallidos desde esa PC. Espera y vuelve a intentar con cuidado, o pide que te restablezcan la contraseña.

**Me sacó del sistema.**
La sesión dura 8 horas. Vuelve a entrar. Si se va la luz mientras llenabas un formulario, tus datos se recuperan al volver a abrir la página.

## En otra PC

**El SICE no abre en otra PC.**
Revisa, en orden:

1. Que la **PC del servidor** esté encendida y con el SICE funcionando (su ícono junto al reloj).
2. Que esté activado **Permitir el acceso desde otras PCs** (ver [Administración](09-administracion.md#usar-el-sice-desde-otras-pcs)).
3. Que la dirección sea la correcta (clic derecho en el ícono → **Copiar dirección para otras PCs**).
4. Que las dos PCs estén en la misma red del plantel.
5. Que Windows de la PC del servidor permita el acceso en su firewall.

**Antes abría y ahora no.**
La PC del servidor pudo cambiar de dirección en la red. Copia la nueva dirección desde su ícono y pide que le asignen una dirección fija en el módem.

**En el celular no veo «Nuevo bien», «Etiquetas» o «Importar desde Excel».**
Esas opciones son solo del administrador. Revisa con qué usuario entraste (menú ☰ → tu nombre).

**El SICE no se cierra con «Salir».**
Usa el menú de tu nombre → **Detener el SICE**, en la PC del servidor (ver [Administración](09-administracion.md#detener-el-sice-desde-el-programa)).

## Con los datos

**No encuentro un equipo.**
Búscalo por su folio corto («eq42»), número oficial o serie. Si fue dado de baja, filtra por estado **Dado de baja** o **Todos**.

**Me equivoqué al capturar.**

- **Datos del equipo:** usa **Editar** en su ficha.
- **Ubicación o estado:** usa **Trasladar** o **Cambiar estado**, para que quede en el historial.
- **Un servicio de mantenimiento o un movimiento de consumible:** no se modifican; registra otro que lo aclare o, en consumibles, un **ajuste**.
- **Una falla:** agrega una nota; si no procedía, el administrador la cancela con el motivo.
- **Un préstamo:** si nadie ha devuelto nada, cancélalo y vuelve a capturarlo.

**¿Por qué no puedo borrar?**
Para que el historial sea confiable, el SICE no borra nada importante: los equipos se dan de baja, los usuarios se desactivan y los préstamos se cancelan. Todo queda en el registro de cambios.

**No veo un botón o un menú.**
Tu tipo de usuario no tiene ese permiso (ver [Tipos de usuario](01-primeros-pasos.md#tipos-de-usuario)). Pídeselo al administrador si lo necesitas.

**La importación de Excel marca errores.**
La vista previa dice qué fila y qué dato. Corrige el Excel y súbelo de nuevo: no se guarda nada hasta que no haya errores. Revisa sobre todo **Tipo** y **Ubicación**, que son obligatorios.

## Imprimir

**Necesito una hoja de un solo equipo o de una sola falla.**
Usa **Imprimir hoja** en la ficha del equipo o en el detalle de la falla (ver [Inventario](02-inventario.md#hoja-impresa-del-equipo) y [Fallas](03-fallas.md#hoja-impresa-de-una-falla)).

**¿Cómo guardo algo en PDF?**
Las listas tienen **Exportar → PDF**. Las hojas, vales y capítulos de este manual se guardan desde **Imprimir**, eligiendo **Guardar como PDF** como impresora.

**Las etiquetas salen de otro tamaño.**
Imprime al **100 %**, sin «ajustar a la página».

## Al instalar

**Windows dice «Windows protegió su PC».**
Haz clic en **Más información → Ejecutar de todas formas**. Si el plantel ejecutó `confiar-en-sice.bat` en esa PC, Windows muestra el editor verificado del SICE.

**¿Se pierden mis datos al actualizar o desinstalar?**
No. Los datos están en `C:\ProgramData\SICE` y se respaldan solos antes de actualizar. Desinstalar no los borra.

## ¿Y si algo falla?

Anota qué estabas haciendo y el mensaje que salió, y avísale al encargado del inventario. En la PC del servidor, el archivo `sice.log` de la carpeta de datos (clic derecho en el ícono → **Abrir carpeta de datos y respaldos**) guarda los errores técnicos.
