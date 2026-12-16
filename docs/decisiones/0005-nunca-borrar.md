# 0005 · Los registros importantes nunca se borran

**Fecha:** 2026-12-16 · **Estado:** aceptada

## Contexto
Problemas 9 y 10: si se borran usuarios o equipos, se pierde el historial y el inventario deja de cuadrar en revisiones y en la entrega-recepción.

## Decisión
- Usuarios: se **desactivan** (`activo = 0`).
- Equipos (fase 1): se **dan de baja** con motivo y fecha (`estado = 'dado_de_baja'`).
- La auditoría no se modifica ni se borra.
- Se hace cumplir con **triggers en la base de datos** (`RAISE(ABORT)` en `DELETE`/`UPDATE`), no solo en la interfaz.

## Consecuencias
- El historial completo siempre está disponible.
- Las listas deben filtrar por activos o vigentes por defecto.
- Corregir un error de captura se hace editando (y queda en la auditoría), no borrando.
