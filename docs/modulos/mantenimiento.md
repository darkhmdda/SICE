# Módulo: mantenimiento

**Fase:** 2 · **Versión:** 0.3.0 · **Problemas:** 1, 7 y 14 (registro en la fase 2) y 15; el calendario preventivo y los recordatorios son de la fase 5
**Código:** `sice/mantenimiento.py` · **Plantillas:** `sice/templates/mantenimiento/`

## Qué resuelve

Saber **qué se le ha hecho a cada equipo** (problema 7): limpiezas, formateos, instalaciones, reparaciones, cambios de pieza y actualizaciones de antivirus. Así no se repiten reparaciones y hay historial para decidir reemplazos.

## Cómo se registra

1. **Un equipo:** «Mantenimiento → Registrar servicio», o «Mantenimiento» en la ficha del equipo.
2. **Varios equipos de una ubicación:** «A todo un laboratorio…». Aparecen los equipos vigentes de esa ubicación, con las computadoras primero y ya marcadas. Se registra **un servicio por cada equipo marcado**. Ideal para «limpieza de todo el Laboratorio 1» o «antivirus actualizado por USB en el Laboratorio 2».
3. **Al resolver una falla:** la casilla «Registrar también como mantenimiento» (marcada por defecto) crea el servicio ligado a esa falla.

Datos: equipo, **servicio**, **fecha** (no puede ser futura), quién lo realizó, descripción y, si viene de una falla, la falla.

Tipos de servicio: limpieza, formateo o reinstalación, instalación de programas, **actualización de antivirus**, reparación, cambio de pieza, configuración u optimización, revisión general, otro (`sice/catalogos.py`).

## No se modifica ni se borra

Un mantenimiento registrado es un hecho: los triggers impiden modificarlo o borrarlo. Si algo se capturó mal, se registra otro servicio con la aclaración en la descripción. La pantalla lo advierte antes de guardar.

## Dónde se ve

- **Ficha del equipo:** sección «Mantenimiento», con enlace a la falla si la hubo.
- **Detalle de la falla:** «Mantenimiento registrado».
- **Lista general** (`/mantenimiento/`): filtros por servicio, ubicación y fechas, y búsqueda por equipo, descripción o quién lo hizo.

## Permisos

| Acción | Permiso | Roles |
|---|---|---|
| Ver la lista y los servicios en las fichas | `inventario.ver` | Todos |
| Registrar | `mantenimiento.registrar` | Administrador |
| Ver el preventivo y exportar | `inventario.ver` | Todos |
| Crear, editar y desactivar planes | `mantenimiento.planear` | Administrador |

## Auditoría

Acción `mantenimiento.registrar`: un registro por equipo, con el folio del equipo, el tipo, la fecha y, si aplica, la falla. Los planes: `plan.crear`, `plan.editar`, `plan.activar` y `plan.desactivar`.

## Mantenimiento preventivo (fase 5)

Pestaña **Mantenimiento → Preventivo** (`/mantenimiento/preventivo/`, `sice/preventivo.py`). Resuelve los problemas 14 (antivirus) y 15 (sin preventivo).

- Un **plan** dice qué servicio se repite, **cada cuántos días** y a qué equipos aplica: tipos de bien y, si se quiere, una sola ubicación. Tabla `planes_mantenimiento` (migración 0005).
- **No se captura nada aparte.** El último servicio de cada equipo es su último mantenimiento del mismo tipo. Registrar el servicio como siempre (uno, o todo el laboratorio) actualiza el calendario ([decisión 0013](../decisiones/0013-preventivo-calculado.md)).
- **Próxima fecha = último servicio + frecuencia.** Si nunca se ha hecho, toca ya.
- Estados:
  - **Toca ya:** la fecha ya llegó o pasó.
  - **Próximo:** en los siguientes 7 días (`DIAS_AVISO_PREVENTIVO`).
  - **Al día.**
- Solo cuentan los equipos **en uso** (funciona o con falla). Los que están fuera de servicio o dados de baja no.
- **Planes iniciales** (supuestos, ver [pendientes](../pendientes-validacion.md)), que se pueden editar o desactivar:
  - «Actualizar antivirus» cada 30 días en computadoras, con los pasos para hacerlo por USB, sin internet.
  - «Limpieza física» cada 180 días.
- **Último antivirus de un equipo:** aparece en su ficha y en la columna «Último antivirus» del Excel del inventario.

Dónde se ve:
- **Pantalla Preventivo:**
  - Cada plan con lo que toca por ubicación y un botón **Registrar**, que abre el registro de varios equipos con el servicio elegido y **ya marcados los equipos a los que les toca**.
  - Calendario de los próximos 60 días.
- **Detalle del plan:** cada equipo con su último servicio, la próxima fecha y el estado.
- **Ficha del equipo:** tarjeta «Mantenimiento preventivo».
- **Tablero de inicio y menú:** número amarillo con los equipos a los que ya les toca algún servicio. Solo lo ve quien puede registrar mantenimiento.
- **Exportar:** «Mantenimiento preventivo pendiente» en PDF o Excel, con una columna para anotar fecha y firma al hacerlo.

Los planes no se borran: se desactivan.

## Exportar

El historial se exporta a Excel o PDF con los filtros de la lista (botón **Exportar**). Ver [reportes](reportes.md).

## Pruebas

`tests/test_reportes.py` prueba el preventivo (calendario, registrar desde el plan, ficha, planes, permisos). `tests/test_mantenimiento.py`: un equipo, varios de una ubicación (ignora equipos de otra), validaciones, filtros y triggers. Los mantenimientos creados al resolver fallas se prueban en `tests/test_fallas.py`.
