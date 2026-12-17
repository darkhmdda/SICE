# 0019 · Pantallas para celular y botones de navegación

- **Estado:** aceptada
- **Fecha:** 2026-12-17
- **Versión:** 0.11.0

## Contexto

- Al abrir el SICE en un celular, las tablas solo mostraban 3 o 4 columnas y el resto quedaba cortado a la derecha. En la ficha de un equipo, la fila de botones se salía de la pantalla y obligaba a alejar la vista.
- La ventana del SICE (Edge o Chrome en modo aplicación, decisión 0007) no tiene botones Atrás, Adelante ni Recargar.

## Decisión

1. **Tablas como tarjetas en pantallas de menos de 992 px** (celular y tablet; hasta 0.11.2 era 768 px, pero en tablet varias listas no cabían), para todas las tablas a la vez y sin tocar cada plantilla:
   - `sice/static/js/sice.js` lee los títulos de cada tabla (`<thead>`) y pone el nombre de la columna en cada celda (`data-label`).
   - `sice.css` muestra cada renglón como tarjeta, con «Columna: valor» en cada línea. Las celdas con campos de formulario muestran el nombre arriba y el campo a todo lo ancho.
   - Solo en pantalla: al imprimir siguen siendo tablas.
   - Excepciones: el horario semanal de laboratorios lleva `no-tarjetas` (se desplaza de lado). Las tablas sin títulos del inicio usan `tabla-renglones` (cada renglón en varias líneas).
2. **Filas de botones con `flex-wrap`**, para que bajen de renglón.
3. **Manual:** en el celular, la lista de capítulos se abre con un botón, para que el texto quede arriba.
4. **Botones ←, → y ⟳** en todas las pantallas (`data-navegar` en `sice.js`), en `sice/templates/_navegacion.html`. Desde 0.11.3 también en «Página no encontrada». Desde 0.11.4 **todas las páginas heredan de `base.html`**, también Etiquetas, las hojas para imprimir y el vale: antes eran páginas sueltas sin menú, y quien las abría solo podía salir con las flechas. Al imprimir, `sice.css` oculta el menú, las flechas y el pie, y la hoja usa todo el ancho del papel. Desde 0.11.2 van **justo debajo del logo**, alineados con él: dentro de la barra la apretaban.
5. **Menú en una sola línea** de 1200 a 1599 px (por ejemplo, una pantalla de 1920 con el texto de Windows al 125 %): «Ayuda» solo con su ícono; los íconos del menú se quitan solo de 1200 a 1479 px, donde no caben; el nombre del usuario se recorta. Comprobado ancho por ancho, con barra de desplazamiento y un nombre largo.
6. **La ventana del SICE abre maximizada.** Edge ignora `--start-maximized` cuando recuerda el tamaño anterior, así que `SICE.exe` busca la ventana nueva (clase `Chrome_WidgetWin_1`, título con «SICE») y le pide a Windows que la maximice (`ShowWindow`). El CI lo comprueba con `empaquetado/probar_ventana.py`.

7. **Revisión de todas las pantallas** con `empaquetado/revisar_pantallas.js` (desde 0.11.3): recorre todos los enlaces con los tres tipos de usuario y revisa cada página en 8 anchos, de 360 a 1920 px; también avisa si una página con sesión no tiene el menú. Se corre antes de publicar cambios de pantallas.

## Alternativas descartadas

- **Escribir `data-label` a mano en cada celda de cada plantilla:** son más de 25 tablas, y cada tabla nueva tendría que acordarse de hacerlo.
- **Una aplicación aparte para celular:** duplicaría pantallas; el SICE ya es una página web.

## Consecuencias

- Una tabla nueva se ve bien en el celular sin hacer nada, si tiene `<thead>`.
- Si el navegador no ejecuta JavaScript, las tablas se ven como antes (con desplazamiento de lado).
