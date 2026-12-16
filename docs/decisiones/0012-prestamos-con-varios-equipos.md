# 0012 · Un préstamo agrupa varios equipos que se devuelven por separado

**Fecha:** 2026-12-16 · **Estado:** aceptada

## Contexto
En el plantel casi nunca se presta un solo objeto: va el proyector con su cable, su control y una extensión. Con un registro por equipo habría tres vales para una sola persona, y no se vería que van juntos. Pero a veces se devuelve primero una parte, o una pieza regresa dañada.

## Decisión
- `prestamos` es el vale (folio, persona, fechas) y `prestamo_bienes` contiene cada equipo con su propia devolución.
- El vale se cierra («devuelto») cuando se devuelve el último equipo.
- Un equipo que regresa «con falla» genera su reporte de falla en la misma operación ([0010](0010-fallas-cambian-estado-del-equipo.md): solo empeora el estado del equipo).
- Un índice único parcial en la base impide que un equipo esté en dos préstamos sin devolver.
- Se cancela solo un vale del que no se devolvió nada (captura por error). Después de devolver algo, lo correcto es registrar la devolución.

## Consecuencias
- Un solo vale firmado por préstamo, como en papel.
- La historia de cada equipo (ficha) muestra sus préstamos, aunque hayan sido parte de un vale con más cosas.
