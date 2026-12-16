# Módulo de préstamos

**Desde:** v0.4.0 (fase 3) · **Código:** `sice/prestamos.py`, `sice/templates/prestamos/` · **Tablas:** `prestamos`, `prestamo_bienes` ([base de datos](../base-de-datos.md#prestamos-0004))

Atiende el problema 2: «periféricos y proyectores que se pierden sin saber quién los tiene».

## Qué hace

- **Vale de préstamo** con folio anual `P-2027-0001`. Registra quién se lleva el equipo, su área o grupo, su teléfono, para qué lo usa, cuándo sale y **cuándo se compromete a regresarlo**.
- **Varios equipos en un vale.** Por ejemplo, un proyector, su cable HDMI y una extensión. Cada equipo se devuelve por separado.
- **Vale imprimible** (`/prestamos/<id>/vale`) con espacio para la firma de quien entrega y de quien recibe.
- **Devolución** por equipo, indicando cómo regresó:
  - «Regresó bien».
  - «Con detalles menores»: pide una observación.
  - «Con falla»: pide una observación y **crea el reporte de falla automáticamente**, ligado al préstamo. El equipo queda «Con falla».
- **Cambiar la fecha de devolución** (prórroga), siempre con un motivo. El cambio queda en el registro de cambios.
- **Cancelar** un préstamo capturado por error, con motivo. Solo se puede si no se ha devuelto ningún equipo. El préstamo no se borra: queda como cancelado.
- **Vencidos:** un préstamo está vencido si sigue sin devolverse y ya pasó su fecha. Se muestra en:
  - La lista de préstamos (fila roja, y el filtro «Vencidos»).
  - El tablero de inicio, junto con los que vencen hoy.
  - El menú, como número rojo junto a «Préstamos».
  - La ficha del equipo, como aviso rojo.

## Reglas

| Regla | Dónde se aplica |
|---|---|
| Un equipo no puede estar en dos préstamos sin devolver | Código e índice único parcial en la base (`ux_prestamo_bien_pendiente`) |
| No se prestan equipos fuera de servicio ni dados de baja | Código (`ESTADOS_NO_PRESTABLES`). Un equipo «con falla» sí se presta, con aviso |
| La fecha de devolución debe ser posterior al momento del préstamo | Código y `CHECK` en la base |
| Un equipo prestado no se puede dar de baja | Inventario: primero se registra la devolución |
| Una devolución registrada no cambia; un préstamo cerrado no se reabre | Triggers `prestamo_bienes_devolucion_fija` y `prestamos_cerrado_fijo` |
| Los préstamos no se borran | Triggers `prestamos_no_borrar` y `prestamo_bienes_no_borrar` |
| Fecha sugerida de devolución: hoy a las 15:00 (o mañana, si ya pasó) | `HORA_DEVOLUCION` en `sice/catalogos.py` (supuesto) |

## En el inventario

- La lista del inventario marca los equipos **Prestados** y tiene el filtro «Prestados ahora».
- La ficha del equipo muestra el aviso de préstamo, sus últimos préstamos y el botón **Prestar**.

## Permisos

| Permiso | Admin | Oficina | Docente |
|---|:-:|:-:|:-:|
| `prestamos.ver` | ✅ | ✅ | — |
| `prestamos.gestionar` (prestar, devolver, prórroga, cancelar) | ✅ | ✅ | — |

Que la oficina registre préstamos es un **supuesto** ([pendientes](../pendientes-validacion.md)), y depende de la pregunta 7 de esa lista.

## Auditoría

`prestamo.crear`, `prestamo.devolver` (y `falla.reportar` si un equipo regresó con falla), `prestamo.prorroga` y `prestamo.cancelar`.

## Pruebas

`tests/test_prestamos.py` cubre:
- Folio y validaciones.
- Préstamo con varios equipos y su vale.
- Que un equipo no se preste dos veces (también en la base).
- Devolución parcial y total.
- Devolución con falla que genera el reporte.
- Prórroga y cancelación.
- Vencidos en la lista, el tablero, el menú y la ficha.
- Que no se pueda dar de baja un equipo prestado.
- Triggers y permisos.
