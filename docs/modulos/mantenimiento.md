# Módulo: mantenimiento

**Fase:** 2 · **Versión:** 0.3.0 · **Problemas:** 1, 7 y 14 (registro; el calendario preventivo y los recordatorios van en la fase 5)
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

## Auditoría

Acción `mantenimiento.registrar`: un registro por equipo, con el folio del equipo, el tipo, la fecha y, si aplica, la falla.

## Pendiente (fase 5)

- Calendario de mantenimiento preventivo con recordatorios (problema 15).
- Recordatorio de actualizar el antivirus por equipo, a partir de su último servicio «Actualización de antivirus» (problema 14).
- Exportar el historial.

## Pruebas

`tests/test_mantenimiento.py`: un equipo, varios de una ubicación (ignora equipos de otra), validaciones, filtros y triggers. Los mantenimientos creados al resolver fallas se prueban en `tests/test_fallas.py`.
