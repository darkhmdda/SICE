# 0015 · Protección contra cortes de luz

**Fecha:** 2026-12-16 · **Estado:** aceptada

## Contexto
En el plantel la luz se va sin aviso. La PC que hace de servidor se apaga de golpe, a veces a la mitad de un guardado, de un respaldo o de un formulario a medio llenar. Lo que debe pasar:
1. Lo que el sistema ya confirmó como guardado no se pierde.
2. Un archivo a medio escribir no puede pasar por bueno, en especial un respaldo.
3. Si aun así la base se daña (un disco que falla, un apagón en el peor momento), el sistema lo detecta y ayuda a recuperarse, sin empeorarlo.
4. Lo que alguien estaba escribiendo en un formulario se puede recuperar.

## Decisión

### Base de datos: WAL + `synchronous = FULL`
- La base ya usaba WAL ([0003](0003-sqlite-sin-orm-con-migraciones.md)). Con WAL, SQLite siempre termina o deshace cada transacción: un apagón no deja un guardado a la mitad.
- Cada conexión pide **`PRAGMA synchronous = FULL`** (`sice/db.py`): cada `commit()` se escribe en el disco antes de responder. Con `NORMAL` (lo común con WAL) un apagón puede deshacer los últimos guardados que la pantalla ya había confirmado. El costo es de milisegundos por guardado; en este sistema no se nota.
- Como cada vista hace **un solo `commit()`** con su registro de auditoría ([0006](0006-auditoria-desde-el-inicio.md)), el cambio y su registro se guardan juntos o no se guarda ninguno.

### Archivos: temporal, asentar y cambiar de nombre
- `sice.ini`, `secret_key`, cada respaldo y sus copias a la USB o a la nube se escriben primero en un archivo `….parcial`. Se asientan en el disco (`fsync`) y solo entonces se cambian de nombre al definitivo (`os.replace`, que es de un solo paso). Funciones: `utiles.escribir_seguro` y `utiles.reemplazar_seguro`.
- Si la luz se va a la mitad, queda el archivo anterior completo y un `.parcial` que no cuenta: la lista de respaldos solo lee `*.db`. Los `.parcial` de los respaldos se borran al arrancar.
- **Cada respaldo se revisa** (`PRAGMA quick_check`) antes de recibir su nombre. Si sale dañado, se descarta, no se depuran los anteriores y se avisa. Así una base dañada nunca desplaza a los respaldos buenos.
- Una `secret_key` vacía (un apagón mientras se creaba, en versiones anteriores) se vuelve a generar. Solo obliga a iniciar sesión de nuevo.

### Revisión al arrancar y modo de recuperación
- Al arrancar se revisa la base con `PRAGMA quick_check` (`sice/recuperacion.py`). Con miles de registros tarda menos de un segundo.
- Si está dañada:
  - se copian los archivos dañados a `datos/danadas/AAAAMMDD-HHMMSS/` (nunca se borran: un técnico podría rescatar algo);
  - no se aplican migraciones ni se hacen respaldos automáticos, y el ícono del reloj tampoco respalda;
  - **todas las páginas muestran el modo de recuperación** (respuesta 503), que ofrece los respaldos que pasan la revisión, del más reciente al más antiguo.
- **Restaurar solo desde la PC del servidor** (dirección 127.0.0.1). Sin base no hay usuarios con quienes iniciar sesión; estar frente a esa PC es el permiso. Desde otra PC solo se ve el aviso. Se pide escribir RESTAURAR, como en la restauración normal.
- La restauración copia el respaldo a un `.parcial`, quita el WAL de la base dañada (ya está copiado) y lo pone en su lugar con `os.replace`. No usa `respaldos.restaurar`: ese primero respalda la base actual con la API de SQLite, y las dos cosas fallan con una base dañada. Queda en la auditoría como `respaldo.recuperar`.

### Borradores de formularios en el navegador
- `static/js/borradores.js` guarda en el navegador de esa PC (`localStorage`) lo que se escribe en los formularios POST. Si se va la luz antes de «Guardar», al volver a abrir la página se recupera y aparece un aviso con «Descartar».
- Se guarda por usuario y por página. Se borra al enviar el formulario y a los 7 días.
- Nunca se guardan contraseñas, archivos ni el token CSRF. Los formularios con contraseña o con `data-sin-borrador` (las confirmaciones de restaurar) no se guardan.
- Es una ayuda local, no un segundo lugar de datos: lo que vale es lo que se guarda en el SICE. Sigue la [0008](0008-paginas-en-servidor.md): JavaScript pequeño, sin framework.

## Alternativas descartadas
- **Reparar la base automáticamente:** las herramientas de rescate de SQLite pueden recuperar registros a medias y mezclarlos sin avisar. Es mejor un respaldo sano y saber qué se perdió.
- **Restaurar solo, sin preguntar:** se perdería lo capturado después del respaldo sin que nadie lo sepa. La persona tiene que decidir y anotar lo que falta.
- **Guardar los borradores en el servidor:** si la luz se va, también se va el servidor. Y llenaría la base de capturas a medias.
- **Respaldos más seguidos:** con WAL y `FULL` lo guardado no se pierde por un apagón. El respaldo diario es para el caso raro de daño. Si se necesita, la frecuencia se puede ajustar después.

## Consecuencias
- Lo que el SICE confirma como guardado sobrevive a un apagón.
- Ningún archivo a medias se toma por bueno.
- Si la base se daña, se pierde como máximo lo capturado desde el último respaldo sano (por omisión, uno al día), y el sistema lo dice.
- **Lo que el programa no puede hacer:** un no-break (UPS) en la PC del servidor y en el módem o switch evita el apagón. Es lo más recomendable y queda en [pendientes de validar](../pendientes-validacion.md). También conviene configurar en la BIOS que la PC encienda sola al volver la luz y dejar «Iniciar el SICE junto con Windows».
