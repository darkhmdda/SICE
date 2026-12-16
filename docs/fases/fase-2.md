# Fase 2 · Fallas y mantenimiento

**Versión:** 0.3.0 · **Fecha:** 2026-12-16 · **Estado:** ✅ terminada

## Objetivo

Que ninguna falla se quede sin atender: reportarla con folio y prioridad, ver los pendientes y quién los atiende, y cerrarla con su causa y solución. Además, llevar el historial de servicios de cada equipo.

## Qué se hizo

| Elemento | Archivos |
|---|---|
| Migración 0003: fallas, seguimiento y mantenimientos | `sice/migraciones/0003_fallas_y_mantenimiento.sql` |
| Catálogos: tipos y causas de falla, prioridades, estados, atraso y servicios | `sice/catalogos.py` |
| Fallas: lista, reporte, detalle, atender, notas, prioridad, resolver, cancelar y reabrir | `sice/fallas.py`, `sice/templates/fallas/` |
| Mantenimiento de uno o varios equipos | `sice/mantenimiento.py`, `sice/templates/mantenimiento/` |
| Cambio de estado del bien reutilizable; la baja cancela las fallas | `sice/inventario.py` (`cambiar_estado_bien`) |
| Ficha del bien: fallas, mantenimiento y botones de acción | `sice/templates/inventario/ficha.html` |
| Tablero con pendientes | `sice/inicio.py`, `sice/templates/inicio.html` |
| Rol docente habilitado; permisos nuevos | `sice/permisos.py` |
| Catálogos como variables globales de Jinja (los usan las macros) | `sice/__init__.py` |
| Pruebas | `tests/test_fallas.py`, `tests/test_mantenimiento.py` (92 pruebas en total) |

Documentación: [fallas](../modulos/fallas.md), [mantenimiento](../modulos/mantenimiento.md), [base de datos](../base-de-datos.md#fallas-0003), [usuarios y roles](../modulos/usuarios-y-roles.md) y [decisión 0010](../decisiones/0010-fallas-cambian-estado-del-equipo.md).

## Decisiones tomadas en esta fase

- **Folio anual** `F-2027-0001`, calculado de forma atómica en el `INSERT`.
- **Un reporte nunca mejora el estado del equipo**; al cerrar, quien atiende decide cómo quedó ([0010](../decisiones/0010-fallas-cambian-estado-del-equipo.md)).
- **La causa es obligatoria al resolver**: sin ella no habrá estadísticas en la fase 5.
- **Se cancela, no se borra**; las fallas canceladas o resueltas se pueden **reabrir** con un motivo.
- **Seguimiento y mantenimientos inmutables** (triggers).
- **Resolver puede registrar el mantenimiento** en el mismo paso, para no capturar dos veces.
- **Mantenimiento por ubicación**, para los servicios que se hacen a todo un laboratorio.
- **Docente y oficina reportan; solo el administrador atiende** (supuesto, ver [pendientes](../pendientes-validacion.md)).
- **Días para marcar una falla como atrasada:** 2, 7 y 15 según la prioridad (supuesto).

## Hallazgos durante la prueba

- Las macros de `_macros.html` no veían los catálogos que se pasaban por *context processor* (Jinja no pasa el contexto a las macros importadas). Ahora son variables globales de Jinja.
- En «Mantenimiento a todo un laboratorio», los monitores salían antes que las PCs (las marcadas) y estas quedaban fuera de la vista. Ahora las computadoras salen primero.

## Cómo verificarlo

1. Crear un usuario con rol **Docente** y entrar con él. Puede ver el inventario y las fallas y reportar, pero no ve los botones de atender ni de mantenimiento.
2. Como docente: **Fallas → Reportar falla**, escribir «EQ-» y elegir un equipo, prioridad Alta, «No, está fuera de servicio». En su ficha, el equipo queda «Fuera de servicio».
3. Como administrador: el **tablero** muestra la falla pendiente. Abrirla → **Atender** → **Resolver** con la causa «Problema eléctrico», «Funciona» y la casilla de mantenimiento marcada.
4. La ficha del equipo muestra la falla resuelta, el mantenimiento «Cambio de pieza» y los cambios de estado en su historial.
5. **Reabrir** la falla con un motivo: el equipo vuelve a «Con falla».
6. **Mantenimiento → A todo un laboratorio… → Laboratorio 1**, Actualización de antivirus → se registra un servicio por cada PC marcada.
7. Dar de baja un equipo con una falla abierta: la falla queda cancelada.
8. `pytest` → 92 pruebas pasan.

## Pendiente o pospuesto

- Confirmar en el plantel quién atiende las fallas y los días de atraso.
- Estadísticas de fallas por tipo y causa, calendario preventivo y recordatorio del antivirus → fase 5.
- Avisos fuera del sistema (correo o similar) → no aplica sin internet; el tablero cumple esa función.
- Imprimir o exportar el reporte de una falla → fase 5.

## Siguiente: fase 3 · Préstamos y tablero

Ver el [plan de fases](../plan-de-fases.md#fase-3--préstamos-y-tablero-).
