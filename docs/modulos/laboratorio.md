# Laboratorios: reservaciones y bitácora de uso

**Fase 6 · versión 0.7.0.** Código: `sice/laboratorio.py` y `sice/templates/laboratorio/`.
Problemas que resuelve: 11 (uso sin bitácora), 13 (saber qué grupo estaba cuando se maltrató un equipo) y 20 (choques de horario).

## Reservaciones

Menú **Laboratorios → Reservaciones**.

- **Horario semanal** de cada laboratorio, de lunes a sábado.
  - Una fila por hora, de 07:00 a 21:00 (`HORA_APERTURA` y `HORA_CIERRE`).
  - Cada reservación aparece en la hora en que empieza, con grupo y docente.
  - Botones para la semana anterior, la siguiente y la actual.
  - Un clic en un espacio libre abre el formulario con el día y la hora ya puestos.
  - Si una reservación ya tiene su registro en la bitácora, lleva una palomita.
- **Reservar:** laboratorio, fecha, de qué hora a qué hora, grupo, docente responsable y práctica.
  - **Nunca se enciman:** si el horario choca con otra reservación activa del mismo lugar, se rechaza y se dice con cuál. Una que empieza justo cuando otra termina sí cabe.
  - No se reserva en una fecha pasada ni en domingo, y el horario debe quedar entre la apertura y el cierre.
  - **Repetir cada semana hasta…** aparta el mismo día y hora cada semana, para el horario del semestre (máximo 26 semanas). Es **todo o nada**: si alguna semana choca, no se reserva ninguna y se listan los choques.
- **Lugares que se reservan:** las ubicaciones activas de tipo «Laboratorio». Si no hay ninguna de ese tipo, todas las ubicaciones activas.
- **Cancelar** pide el motivo. Las reservaciones **no se borran**, y una cancelada ya no se puede modificar (lo impide la base de datos). El horario queda libre.
  - Cada quien cancela **las suyas**.
  - Con `laboratorio.administrar` (administrador) se cancela cualquiera.
- El tablero de inicio muestra **«Laboratorios hoy»** con las reservaciones del día.

## Bitácora de uso

Menú **Laboratorios → Bitácora de uso**.

- **Registrar uso:** laboratorio, fecha, hora de entrada y de salida, grupo, número de alumnos, responsable, actividad e **incidencias** (equipo maltratado, desconfigurado, faltante…).
  - Desde una reservación, el botón **«Registrar el uso en la bitácora»** llena los datos. Cada reservación tiene un solo registro: la segunda vez lleva al que ya existe.
  - La fecha no puede ser futura: la bitácora es de lo que ya pasó.
- **Corregir:** quien lo capturó, o el administrador. El cambio queda en el registro de cambios con el antes y el después. **No se borra.**
- **Lista** con búsqueda (grupo, responsable, actividad, incidencias), laboratorio, rango de fechas y «Solo con incidencias». Se exporta a Excel o PDF.

### Bitácora y fallas (problema 13)

- La **ficha de una falla** muestra «En el lugar: grupo 4° C con Prof. Díaz (07:00–08:40) según la bitácora». Sale de los registros de la bitácora de la ubicación del equipo que abarcan la fecha y hora del reporte. Un registro sin hora de salida se toma como abierto hasta el final del día.
- El **registro de la bitácora** muestra las fallas reportadas ese día en equipos de ese lugar, con un enlace para reportar una nueva.

## Permisos

| Acción | Permiso | Roles |
|---|---|---|
| Ver horario y bitácora, reservar, registrar uso, cancelar y corregir lo propio | `laboratorio.usar` | Todos |
| Cancelar o corregir lo de cualquier persona | `laboratorio.administrar` | Administrador |

## Base de datos

Tablas `reservaciones` y `bitacora_uso` (migración 0006). Ver [base de datos](../base-de-datos.md#reservaciones-y-bitacora_uso-0006).

## Auditoría

`reservacion.crear` (una por semana si se repite), `reservacion.cancelar`, `bitacora.registrar` y `bitacora.editar`.

## Pruebas

`tests/test_fase6.py`: choques de horario, validaciones (fecha pasada, domingo, horario invertido o fuera del horario del plantel, más de 26 semanas), repetición todo-o-nada, cancelar solo lo propio, cancelada inmodificable, bitácora desde una reservación, cruce con fallas, corrección auditada y exportación.
