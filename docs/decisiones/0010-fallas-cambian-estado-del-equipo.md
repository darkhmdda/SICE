# 0010 · Las fallas cambian el estado del equipo, pero un reporte nunca lo mejora

**Fecha:** 2026-12-16 · **Estado:** aceptada

## Contexto
El estado del equipo («Funciona», «Con falla», «Fuera de servicio») y las fallas están relacionados. Si se manejan por separado, el inventario dice «Funciona» mientras hay tres reportes abiertos, o un equipo queda «Con falla» para siempre aunque ya se reparó. Pero tampoco se puede calcular solo:
- Un reporte leve no debe hacer que un equipo «Fuera de servicio» pase a «Con falla».
- Al resolver una falla, el equipo puede seguir mal por otra.

## Decisión
- **Al reportar**, quien reporta indica si el equipo se puede usar. El estado del equipo **solo empeora** (funciona → con falla → fuera de servicio), nunca mejora.
- **Al resolver**, quien atiende elige cómo quedó el equipo. Se sugiere «Funciona», o «Con falla» si tiene otras fallas pendientes, y el sistema lo avisa.
- **Al cancelar**, se puede elegir el estado o dejarlo como está.
- **Al reabrir**, el equipo vuelve a «Con falla» si estaba mejor.
- Cada cambio pasa por `cambiar_estado_bien()`, así que queda en el historial de movimientos del equipo («Falla F-2027-0001») y en la auditoría.
- **La baja de un equipo cancela sus fallas pendientes.**

## Consecuencias
- El inventario y las fallas no se contradicen en los casos normales, y la persona decide en los dudosos.
- El estado se puede seguir cambiando a mano desde la ficha (por ejemplo, si alguien lo arregla sin reportarlo).
