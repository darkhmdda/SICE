# Historial de cambios

Todos los cambios importantes del proyecto se anotan aquí, del más reciente al más antiguo.
Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/); las versiones siguen
[versionado semántico](https://semver.org/lang/es/).

Cada entrada dice qué cambió **para quien usa el sistema** y, si aplica, la migración de base de datos.

## [Sin publicar]

_Nada todavía._

## [0.11.4] – 2026-12-17 · Menú en Etiquetas y en las hojas para imprimir

### Corregido
- **Etiquetas, Hoja del equipo, Hoja de falla y el Vale de préstamo no tenían el menú de arriba**: se habían hecho como páginas sueltas para imprimir. Ahora tienen el menú y los botones ← → ⟳ como todas las demás. **Al imprimir no salen**: solo sale la hoja, del mismo tamaño que antes, y las etiquetas a su medida real.
- En pantalla, las hojas y el vale se ven como una hoja de papel blanca.
- En el celular, el botón «Imprimir etiquetas» ya no se aprieta en tres renglones.

### Revisado
- El revisor de pantallas ahora también avisa si una página con sesión no tiene el menú. Se volvió a correr: 166 páginas en 8 anchos, sin fallas.

## [0.11.3] – 2026-12-17 · Revisión completa de todas las pantallas

### Corregido
- **Faltaban los botones ← → ⟳** en las páginas que se abren solas: **Etiquetas**, **Hoja del equipo**, **Hoja de falla**, **Vale de préstamo** y «Página no encontrada».
- **En tablets (768 a 991 px) varias listas no cabían** (Inventario, Fallas, Mantenimiento, Laboratorios, Usuarios, el plan preventivo) y había que desplazarlas de lado. Ahora en tablet también se ven como tarjetas.
- **La lista de fallas no cabía a 1024 px** de ancho.
- **Las hojas para imprimir y el vale se salían de la pantalla en celulares chicos.**
- El horario semanal de laboratorios ocupa menos ancho.

### Revisado
- Se revisaron **todas las páginas** con los tres tipos de usuario (77 del administrador, 49 de oficina y 40 de docente) en **8 anchos de pantalla**, de celular (360 px) a PC grande (1920 px). El revisor quedó en el repositorio (`empaquetado/revisar_pantallas.js`) para repetirlo en cada versión.
- Pruebas nuevas: toda página completa tiene los botones ← → ⟳, el script `sice.js` y la etiqueta para celular.

## [0.11.2] – 2026-12-17 · Ventana maximizada de verdad y botones bajo el logo

### Corregido
- **La ventana del SICE seguía abriendo en tamaño chico.** Edge no hace caso a «abrir maximizado» cuando recuerda el tamaño anterior; ahora el SICE busca su ventana y le pide a Windows que la maximice ([decisión 0019](docs/decisiones/0019-celular-y-navegacion.md)). El CI lo comprueba en Windows.
- **Desaparecieron los íconos del menú en pantalla maximizada** (con el texto de Windows al 125 %). Volvieron; solo se ocultan entre 1200 y 1479 px de ancho, donde no caben.

### Cambiado
- Los botones **← → ⟳** van justo debajo del logo del SICE.

## [0.11.1] – 2026-12-17 · Menú más holgado y ventana maximizada

### Corregido
- **El título de la ventana en Reportes mostraba código HTML** (todo el recuadro de «Computadoras que no cumplen los requisitos» copiado por error en el título, desde la 0.6.0). Ahora dice «Reportes». Una prueba nueva revisa el título de todas las pantallas.
- **El menú de arriba se veía apretado**: «Ayuda» se partía en dos renglones y, en algunos anchos, el botón con tu nombre bajaba a otra línea. Ahora cabe en una sola línea en todos los anchos de PC ([decisión 0019](docs/decisiones/0019-celular-y-navegacion.md)).
- **La ventana del SICE abría en un tamaño fijo**, sin maximizar. Ahora abre maximizada.

### Cambiado
- Los botones **← → ⟳** pasaron de la barra verde a debajo de ella, a la izquierda.
- 2 pruebas automáticas nuevas (214 en total).

## [0.11.0] – 2026-12-17 · Celular, botón «Detener el SICE» y navegación

### Agregado
- **El SICE en el celular** ([decisión 0019](docs/decisiones/0019-celular-y-navegacion.md)): todas las pantallas se revisaron a tamaño de celular.
  - Las listas se ven como **tarjetas**: cada renglón muestra todas sus columnas, una debajo de otra. Antes se cortaban a la derecha.
  - En la ficha y en los detalles, los botones bajan de renglón en lugar de salirse de la pantalla.
  - El tablero de inicio y el manual se acomodan al celular (los capítulos del manual se abren con un botón).
- **Botones ← → ⟳** (atrás, adelante, recargar) junto al nombre SICE, porque la ventana del SICE no tiene los del navegador.
- **Botón «Detener el SICE»** dentro del programa: menú de tu nombre o Respaldos y red. Solo el administrador y solo en la PC del servidor. Queda en el registro de cambios.

### Corregido
- **El cuadro «¿Detener el SICE?» del ícono se congelaba** (ni «Sí» ni «No» respondían). Ahora se abre por separado y no bloquea el ícono ([decisión 0018](docs/decisiones/0018-configuracion-desde-el-icono.md)).

### Pruebas
- 4 pruebas automáticas nuevas (212 en total). El CI prueba el botón «Detener el SICE» con el `.exe` real y el ícono activo.

## [0.10.2] – 2026-12-17 · «Salir» cierra el SICE de verdad

### Corregido
- **«Salir (detener el SICE)» seguía sin cerrar el programa en Windows** y solo se podía cerrar con el Administrador de tareas. Ahora el apagado no depende del ícono: corre por separado, detiene el servidor y cierra el proceso; si algo se atora, se cierra igual a los 20 segundos ([decisión 0018](docs/decisiones/0018-configuracion-desde-el-icono.md)). Cada paso queda en `sice.log`.

### Agregado
- `SICE.exe --detener`: detiene el SICE que está corriendo. El desinstalador lo usa para apagarlo con orden antes de quitarlo.
- El CI comprueba en Windows real que el `.exe`, con ícono y con una conexión abierta, se apaga.
- 2 pruebas automáticas nuevas (206 en total).

## [0.10.1] – 2026-12-16 · «Salir» apaga el SICE y configuración desde el ícono

### Corregido
- **«Salir (detener el SICE)» no apagaba el programa** cuando la ventana del SICE había estado abierta: había que cerrarlo con el Administrador de tareas. Ahora se detiene el servidor, se cierran las conexiones y el programa termina ([decisión 0018](docs/decisiones/0018-configuracion-desde-el-icono.md)). «Reiniciar servidor» también reinicia de verdad.

### Agregado
- **Configuración** en el menú del ícono junto al reloj, con las mismas opciones del instalador:
  - **Iniciar el SICE junto con Windows** (Windows pide permiso de administrador).
  - **Permitir el acceso desde otras PCs de la red local** (antes estaba suelta en el menú).
- 2 pruebas automáticas nuevas (204 en total) y comprobación en Windows del inicio junto con Windows.

## [0.10.0] – 2026-12-16 · Manual de usuario y documentación en Word

### Agregado
- **Manual de usuario** ([decisión 0017](docs/decisiones/0017-manual-y-documentacion-word.md)): 10 capítulos paso a paso, con capturas de pantalla y preguntas frecuentes. Está en el repositorio ([`docs/manual/`](docs/manual/README.md)) y **dentro del programa**:
  - Botón **Ayuda** en el menú: abre el capítulo de la pantalla en la que estás. También en el menú de tu nombre → **Manual de usuario**.
  - Índice de capítulos y de secciones, capítulo anterior y siguiente, y **búsqueda** que no distingue acentos.
  - Cada capítulo se puede **imprimir** o guardar como PDF.
- **Toda la documentación en Word:** cada versión publicada trae `SICE-documentacion-X.Y.Z.docx`, con portada, contenido, el manual de usuario, la visión general, la documentación técnica, los módulos, las decisiones, la bitácora de cada fase, el historial de versiones y la licencia.
- Al imprimir cualquier página del SICE ya no salen el menú ni el pie.
- 13 pruebas automáticas nuevas (202 en total).

## [0.9.0] – 2026-12-16 · Periféricos al importar, hojas impresas y firma

### Agregado
- **La importación asigna los periféricos a su computadora.** Nueva columna opcional «Pertenece a (computadora)» en la plantilla (también se reconoce «Pertenece a», «Asignado a», «Conectado a»…). Se llena con el No. inventario oficial, el No. de serie o la descripción de la computadora en el mismo archivo, o con su folio `EQ-00042` si ya está en el SICE. El periférico toma la ubicación de su computadora. La vista previa marca los errores: computadora no encontrada, varias que coinciden o una computadora que «pertenece» a otra.
- **Hoja impresa de una falla** («Imprimir hoja» en el detalle de la falla): datos del equipo, reporte, atención, mantenimientos ligados, seguimiento y espacios para firmar (reportó, atendió, recibe de conformidad).
- **Hoja impresa de un equipo** («Imprimir hoja» en la ficha): datos, especificaciones, periféricos, fallas y mantenimiento, con firmas del encargado y del responsable del resguardo.
- Ambas hojas salen en tamaño carta y se guardan como PDF desde el diálogo de impresión del navegador.
- **Firma del programa, gratuita** ([decisión 0016](docs/decisiones/0016-firma-autofirmada.md)): con un certificado propio, `SICE.exe`, el instalador y el desinstalador salen firmados y con sello de tiempo. Cada versión trae `SICE-certificado.cer` y `confiar-en-sice.bat`: ejecutado una vez como administrador en una PC del plantel, Windows muestra el editor verificado. Se activa al guardar el certificado en los secretos de GitHub (`empaquetado/crear-certificado.ps1` lo crea). En otras PCs, el aviso de SmartScreen sigue igual.
- 5 pruebas automáticas nuevas (189 en total).

## [0.8.0] – 2026-12-16 · Protección contra cortes de luz y licencia

### Agregado
- **Protección contra cortes de luz** ([decisión 0015](docs/decisiones/0015-cortes-de-luz.md)):
  - Cada guardado se escribe en el disco antes de confirmarse: si se va la luz después de «guardado», no se pierde.
  - Los respaldos, sus copias a la USB o a la nube, `sice.ini` y la clave de las sesiones se escriben primero en un archivo temporal y solo se cambian de nombre al estar completos. Un apagón a la mitad ya no deja un archivo roto que parezca bueno.
  - Cada respaldo se revisa antes de aceptarlo. Si sale dañado, no se guarda y no se borran los anteriores.
  - **Borradores en el navegador:** lo que se escribe en un formulario se guarda en esa PC. Si se va la luz antes de «Guardar», al volver a abrir la página se recupera con un aviso («Descartar» lo quita). No guarda contraseñas.
  - **Revisión de la base al arrancar.** Si está dañada, el SICE entra en **modo de recuperación**: guarda una copia de lo dañado, no respalda ni actualiza nada, y desde la PC del servidor permite restaurar el último respaldo sano.
  - La página de Respaldos muestra el resultado de la revisión al arrancar.
- **Licencia propietaria** (`LICENSE`): todos los derechos reservados. El instalador la muestra y hay que aceptarla; también va como `LICENCIA.txt` junto al programa. Lista de [licencias de terceros](docs/licencias-de-terceros.md).
- 11 pruebas automáticas nuevas (184 en total).

### Documentación
- README renovado: banner animado, capturas con datos de demostración inventados, funciones, instalación paso a paso, identidad visual (logo y paleta) y licencia. Los recursos están en `docs/readme/`.
- Sección «Cortes de luz» en [respaldos y red](docs/modulos/respaldos-y-red.md), con recomendaciones para el plantel (no-break, encendido automático).

## [0.7.1] – 2026-12-16 · Revisión completa del programa

Revisión de todo el sistema después de las fases 5 y 6: se abrieron todas las páginas con cada rol y se enviaron todos los formularios (62) con datos extremos, se revisó la seguridad y se midió la velocidad con 3,000 equipos.

### Corregido
- **Errores internos (500) con datos fuera de rango.** Ahora responden con un mensaje o con «No encontrado»:
  - Un número gigante en un formulario o en la dirección (por ejemplo `/inventario/99999999999999999999` o un folio `EQ-999…`).
  - Una semana del año 1 en el horario de laboratorios.
  - Una carpeta de respaldo con una ruta demasiado larga.
  - «Repetir cada semana» hasta una fecha muy lejana: ya no arma la lista de semanas antes de revisar el máximo.
- **Seguridad:** un nombre de programa o de usuario con comillas podía romper el mensaje de confirmación («¿Desinstalar…?», «¿Restablecer contraseña…?») y ejecutar código en el navegador. Ahora el texto se escapa correctamente.
- Límites razonables al número de alumnos (500) y de licencias (1,000,000).

### Agregado
- **Bloqueo por intentos fallidos:** 5 contraseñas equivocadas en 15 minutos para el mismo usuario desde la misma PC hacen esperar 15 minutos.
- Cabeceras de seguridad: el SICE no se puede mostrar dentro de otra página (evita engaños con clics), y el navegador no adivina tipos de archivo.
- 11 pruebas automáticas nuevas (173 en total).

## [0.7.0] – 2026-12-16 · Fase 6: software, laboratorios, consumibles y nube

### Agregado
- **Software y licencias** (menú Recursos):
  - Catálogo de programas con tipo de licencia, cuántas se tienen, vencimiento y número de licencia o contrato.
  - Registrar en qué computadoras está cada programa: en una o en todo un laboratorio a la vez; también desde la ficha del equipo («Software instalado»).
  - Desinstalar guarda la fecha y deja el historial.
  - Avisos de **licencias de más** y de **licencias por vencer** (30 días) o vencidas, también en el inicio.
- **Laboratorios** (menú nuevo):
  - **Reservaciones** con horario semanal de lunes a sábado. Dos reservaciones del mismo laboratorio nunca se enciman; un clic en un hueco libre lo aparta.
  - **Repetir cada semana** para el horario del semestre (todo o nada si alguna semana choca).
  - Cancelar con motivo: cada quien lo suyo y el administrador cualquiera.
  - **Bitácora de uso**: grupo, horario, responsable, alumnos, actividad e incidencias; se llena desde la reservación con un botón.
  - La **ficha de una falla dice qué grupo estaba** en el laboratorio a esa hora, y el registro de la bitácora muestra las fallas de ese día.
  - «Laboratorios hoy» en el tablero de inicio.
- **Consumibles** (menú Recursos):
  - Existencia, unidad y mínimo, con entradas, salidas (nunca más de lo que hay) y ajustes por conteo físico.
  - Aviso al llegar al mínimo en el inicio y con número amarillo en el menú.
  - El PDF trae una columna para el conteo físico.
- **Copia de cada respaldo a la nube:** una segunda carpeta, dentro de la que sincroniza el programa de nube de la oficina. El SICE sigue sin conectarse a internet.
- Exportar a Excel y PDF el software, la bitácora y los consumibles.
- **Migración 0006:** tablas `software`, `software_instalado`, `reservaciones`, `bitacora_uso`, `consumibles` y `consumibles_movimientos`.
- Permisos `software.gestionar`, `laboratorio.usar`, `laboratorio.administrar`, `consumibles.ver` y `consumibles.gestionar`. Decisión 0014. 162 pruebas automáticas.

### Cambiado
- El menú tiene dos secciones más («Laboratorios» y «Recursos»). Se abre en una sola línea desde 1200 px de ancho; en pantallas más chicas se usa el botón ☰. Entre 1200 y 1399 px oculta los íconos para que todo quepa.
- La tarjeta «Fallas por atender» del inicio ya no se estira hasta el alto de la columna de al lado.

## [0.6.0] – 2026-12-16 · Fase 5: reportes, etiquetas QR y mantenimiento preventivo

### Agregado
- **Exportar a Excel y PDF** cada lista con sus filtros (botón «Exportar»):
  - Listas: inventario, fallas, préstamos, servicios de mantenimiento, preventivo pendiente y registro de cambios.
  - El PDF del inventario de una sola ubicación lleva renglones para firmar.
  - El Excel del inventario incluye la fecha del último antivirus.
- **Reportes** (menú nuevo):
  - Reportes listos para descargar.
  - Estadísticas de fallas por tipo, causa y ubicación, equipos con más fallas y días promedio para resolver.
  - Antigüedad de los equipos y los más viejos; equipos fuera de servicio.
  - **Computadoras que no cumplen** una RAM o un disco mínimos.
- **Etiquetas con código QR** para imprimir (dos tamaños, medidas reales):
  - Llevan el folio, el número oficial, el equipo y la ubicación.
  - El QR abre la ficha del equipo desde un celular de la red del plantel (dirección corta `/e/EQ-00042`).
- **Mantenimiento preventivo** (Mantenimiento → Preventivo):
  - Planes que se repiten cada N días, con dos iniciales: antivirus cada 30 días (con los pasos para hacerlo por USB) y limpieza cada 180.
  - Lo que toca por ubicación, con un botón **Registrar** que ya marca los equipos pendientes, y calendario de 60 días.
  - Avisos en el tablero, en la ficha (último antivirus) y número amarillo en el menú.
- **Migración 0005:** tabla `planes_mantenimiento`.
- Permisos `mantenimiento.planear` e `inventario.etiquetas` (administrador). Decisión 0013.
- La revisión automática de Windows descarga reportes PDF/Excel y etiquetas del `SICE.exe` instalado. 141 pruebas automáticas.

### Corregido (de la prueba de la 0.5.0)
- **Ícono borroso en la barra de tareas:** dibujo propio para tamaños chicos (la misma caja, más grande) e íconos nítidos de 16 a 192 px.
- **Equipos «Con falla» que no aparecían en Fallas:**
  - La importación desde Excel ahora abre el reporte de cada equipo que llega con falla.
  - La lista de fallas avisa de los equipos con falla sin reporte, con un botón para reportarla que trae sus observaciones.
- **El menú se queda fijo arriba** al bajar por listas largas.
- Folio, número oficial y estado ya no se parten en dos renglones en pantallas chicas.
- «10 biens» → «10 bienes» bajo la lista del inventario.

### Cambiado
- Dependencias nuevas: `fpdf2` 2.8.5 y `qrcode` 8.2. `Pillow` 12.3.0 ahora se instala en todos los sistemas (la usa fpdf2).

## [0.5.0] – 2026-12-16 · Fase 4: instalador de Windows, red local y respaldos

### Agregado
- **`SICE.exe`** sin consola:
  - El servidor queda en segundo plano con un **ícono junto al reloj**. Su menú: Abrir SICE, Copiar dirección para otras PCs, Permitir acceso desde otras PCs, Hacer respaldo ahora, Abrir carpeta de datos, Reiniciar servidor, Salir.
  - Ventana con **Edge o Chrome en modo aplicación**; cerrarla no detiene el servidor.
  - Un solo servidor por PC: un segundo doble clic solo abre la ventana.
  - Los errores se guardan en `sice.log`.
- **Instalador** con Inno Setup, en español:
  - Instala en `Program Files` con los datos en `C:\ProgramData\SICE`, que no se borran al desinstalar.
  - Accesos directos, arranque con Windows y regla del Firewall.
  - Opción de red local.
  - Pide cerrar el SICE antes de actualizar.
- **Red local:** acepta conexiones de otras PCs (`0.0.0.0`) y muestra o copia la dirección `http://IP:8090`. `python run.py --red` hace lo mismo en desarrollo.
- **Respaldos** (Administración → Respaldos y red):
  - Automático diario, conservando los 30 más recientes.
  - Manual, y siempre **antes de aplicar migraciones** y antes de restaurar.
  - Copia a USB u otro disco, con aviso si no está conectada.
  - Descargar y **restaurar** (con confirmación, validación del archivo y respaldo previo).
- `sice.ini`: configuración de cada PC (red, puerto, carpeta de copia, respaldos a conservar).
- `/salud`: responde sin sesión, para saber si el SICE está corriendo.
- **Publicación en GitHub Releases:** cuando se sube una versión nueva (`__version__` que aún no está publicada), la revisión automática publica el instalador y un zip portátil, con las notas tomadas de este CHANGELOG.
- **`iniciar.bat`:** menú para probar el proyecto en Windows. La primera vez crea el entorno virtual e instala las dependencias. Arranca en local, en la red o en modo desarrollo; también corre las pruebas, construye el instalador y detiene el servidor.
- Permiso `respaldos.gestionar` (solo el administrador).
- La revisión automática en Windows construye el instalador, lo instala en silencio, prueba `SICE.exe` y lo desinstala.
- Decisión 0011. 120 pruebas automáticas.

### Cambiado
- **Ícono del SICE rediseñado:** una caja blanca en perspectiva con geometría simétrica (tres caras con distinto tono y cinta en la tapa) sobre fondo verde. Los tamaños pequeños (pestaña y reloj) usan una cinta más marcada.
- **Puerto por omisión: 8090** (antes 5000, que chocaba con otros proyectos Flask en la misma PC).
- Carpeta de datos del `.exe` instalado: `C:\ProgramData\SICE`. Si hay una carpeta `datos\` junto al `.exe` (prueba de la fase 1), se sigue usando.
- La ventana ya no se hace con pywebview: se usa Edge en modo aplicación (decisión 0011).
- Dependencias nuevas, solo en Windows: `pystray` 0.19.5 y `Pillow` 12.3.0.

## [0.4.0] – 2026-12-16 · Fase 3: préstamos y tablero de pendientes

### Agregado
- **Migración 0004:** tablas `prestamos` y `prestamo_bienes`. Un índice único impide que un equipo esté en dos préstamos sin devolver. Triggers de no borrado y de cierre definitivo.
- **Préstamos** con vale y folio anual `P-2027-0001`:
  - Datos: quién se lo lleva, área, teléfono, para qué y cuándo lo regresa.
  - Varios equipos por vale (decisión 0012).
  - **Vale imprimible** para firmar.
  - Devolución por equipo («bien», «con detalles» o «con falla»). Un equipo que regresa con falla **genera su reporte de falla**.
  - Prórroga y cancelación con motivo.
- **Vencidos:** filtro en la lista, aviso en el tablero, número rojo en el menú y aviso en la ficha del equipo.
- **Tablero de pendientes:**
  - Indicadores de fallas pendientes y atrasadas, préstamos sin devolver y vencidos, y equipos con falla o fuera de servicio.
  - Listas de fallas por atender, préstamos vencidos o que vencen hoy, y equipos fuera de servicio.
- **Inventario:** marca «Prestado» y filtro «Prestados ahora»; ficha con préstamos y botón «Prestar». No se puede dar de baja un equipo prestado.
- **Menú:** la sección actual se ve resaltada. Las opciones de administración van en un desplegable. Hay números rojos de fallas atrasadas y préstamos vencidos.
- **Ícono propio del SICE** en la pestaña del navegador y en el menú (`/favicon.ico` incluido).
- Permisos `prestamos.ver` y `prestamos.gestionar` (administrador y oficina).

### Cambiado
- `fallas.crear_falla()` concentra el registro de una falla; la usan el formulario y la devolución de préstamos.

## [0.3.0] – 2026-12-16 · Fase 2: fallas y mantenimiento

### Agregado
- **Migración 0003:** tablas `fallas`, `fallas_seguimiento` y `mantenimientos`. Triggers que impiden borrar fallas y modificar o borrar el seguimiento y los mantenimientos.
- **Reportes de falla:**
  - Folio anual `F-2027-0001`.
  - Datos: equipo (lista de búsqueda sin librerías externas), tipo, descripción, quién la vio, grupo, prioridad y causa probable.
- **Seguimiento:** atender (queda a cargo de quien atiende), notas, cambio de prioridad, resolver (causa obligatoria, solución y estado final del equipo), cancelar con motivo y reabrir.
- **Lista de pendientes** por prioridad y antigüedad, con marca de **atrasadas**; filtros por estado, prioridad, tipo y ubicación; búsqueda por folio de falla o de equipo.
- **Estado del equipo ligado a sus fallas:** el reporte lo empeora si hace falta, nunca lo mejora; al cerrar se elige cómo quedó. La baja de un equipo cancela sus fallas pendientes.
- **Mantenimiento:**
  - Servicios de un equipo o de varios de una misma ubicación.
  - Registro automático al resolver una falla.
  - Lista con filtros por servicio, ubicación y fechas.
- **Ficha del bien:** secciones de fallas y mantenimiento, y botones «Reportar falla» y «Mantenimiento».
- **Tablero:** fallas pendientes por prioridad, atrasadas y las más urgentes.
- **Rol docente habilitado** (consulta el inventario y reporta fallas); la oficina también reporta.
- Permisos `fallas.ver`, `fallas.reportar`, `fallas.atender` y `mantenimiento.registrar`.
- 92 pruebas automáticas.

### Cambiado
- Los catálogos (estados, prioridades, tipos) son variables globales de las plantillas, para que las macros los vean.
- `inventario.cambiar_estado_bien()` concentra el cambio de estado de un bien (lo usan la ficha y las fallas).

## [0.2.0] – 2026-12-16 · Fase 1: inventario de equipos

### Agregado
- **Migración 0002:** tablas `ubicaciones`, `bienes` y `movimientos`. Triggers que impiden borrar, que hacen definitiva la baja y que protegen el historial.
- **Ubicaciones:** laboratorios, oficinas, aulas y bodega; se desactivan solo si no tienen bienes.
- **Inventario:**
  - Alta, edición, búsqueda (folio, número oficial, serie, marca, modelo, responsable…) y filtros por ubicación, tipo y estado.
  - Folio `EQ-00001`.
  - Número de inventario oficial único y responsable del resguardo.
  - Especificaciones técnicas de las computadoras.
- **Ficha del bien:** datos, periféricos asignados, historial de movimientos y acciones.
- **Traslados** con responsable y observaciones. Una PC se lleva sus periféricos.
- **Cambio de estado** (funciona, con falla, fuera de servicio) y **baja definitiva** con motivo y fecha, sin borrar nada.
- **Periféricos asignados** a una computadora.
- «Guardar y capturar otro igual» y «Duplicar».
- **Importación desde Excel:**
  - Plantilla con listas desplegables.
  - Reconoce encabezados alternativos y títulos arriba.
  - Valores flexibles («Bueno», «8 GB», «2015»).
  - Vista previa con errores por fila; importa todo o nada.
  - Crea las ubicaciones que falten.
- **Tablero de inicio** con totales por estado y por ubicación.
- Registro de cambios: filtro por registro (enlace desde la ficha) y folio enlazado.
- **Empaquetado:** `empaquetado/construir.py` (PyInstaller). Revisión automática en GitHub Actions: pruebas en Windows (Python 3.10 y 3.12) y Linux, y arranque del `.exe` en Windows.
- Permisos `inventario.ver` (administrador y oficina), y `inventario.editar`, `inventario.importar` y `ubicaciones.gestionar` (administrador).
- Dependencias nuevas: openpyxl 3.1.5 (ejecución) y PyInstaller 6.22.3 (desarrollo).
- 71 pruebas automáticas.

## [0.1.0] – 2026-12-16 · Fase 0: cimientos

### Agregado
- Estructura del proyecto Flask con fábrica de aplicación (`sice/__init__.py`).
- Base de datos SQLite con sistema de migraciones numeradas (`sice/migraciones/`).
  - **Migración 0001:** tablas `usuarios` y `auditoria`, y triggers que impiden borrar usuarios y modificar o borrar la auditoría.
- Configuración inicial: la primera vez que se abre el sistema se crea la cuenta del administrador.
- Inicio y cierre de sesión con contraseña. Las contraseñas se guardan con hash y la sesión dura 8 horas.
- Usuarios con roles (administrador y oficina; el rol docente queda reservado para la fase 2): alta, edición, desactivación y contraseña temporal.
- Contraseña temporal obligatoria de cambiar en el primer acceso.
- Registro de cambios (auditoría): quién, qué, cuándo y desde qué PC, con filtros y páginas.
- Protección CSRF en todos los formularios.
- Interfaz en español con Bootstrap 5.3.9 y Bootstrap Icons 1.13.2 incluidos en el proyecto (sin CDN).
- Servidor de producción con waitress (`python run.py`).
- 26 pruebas automáticas con pytest.
- Documentación inicial en `docs/`.
