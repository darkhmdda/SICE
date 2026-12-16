# 0008 · Páginas generadas en el servidor, sin framework de JavaScript

**Fecha:** 2026-12-16 · **Estado:** aceptada

## Contexto
Las PCs de oficina pueden ser equipos modestos. Un framework de JavaScript (React, Vue) agrega compilación, dependencias de npm y más carga en el navegador.

## Decisión
- Páginas HTML generadas con **Jinja2** en el servidor y formularios normales.
- JavaScript solo para detalles (el JS de Bootstrap, confirmaciones). Si más adelante hace falta interactividad, se evaluará una librería pequeña y local (por ejemplo, htmx) con una nueva decisión.

## Consecuencias
- Rápido en equipos modestos y sin paso de compilación.
- Funciona en navegadores viejos.
- Cada acción recarga la página; es aceptable para este tipo de sistema.
