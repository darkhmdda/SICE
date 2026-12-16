# 0006 · Usuarios, roles y auditoría desde la fase 0

**Fecha:** 2026-12-16 · **Estado:** aceptada

## Contexto
El análisis ponía «usuarios y roles» como módulo 5, después del inventario, las fallas y los préstamos. Pero el requisito de «registro de quién hizo cada cambio» se tiene que cumplir **en cada pantalla que modifica datos**. Agregarlo al final obliga a revisar y modificar todos los módulos ya hechos, y los datos capturados antes no tendrían autor.

## Decisión
Construir el login, los roles con permisos y la auditoría en la fase 0, antes que cualquier módulo de negocio. Cada módulo nuevo usa `registrar()` desde su primera versión.

## Consecuencias
- Todo dato del sistema tiene autor y fecha desde el primer día.
- La fase 0 es un poco más larga, pero las siguientes no tienen que rehacer nada.
