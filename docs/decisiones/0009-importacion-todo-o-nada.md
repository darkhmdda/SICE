# 0009 · La importación desde Excel es de todo o nada, con vista previa

**Fecha:** 2026-12-16 · **Estado:** aceptada

## Contexto
La carga inicial del inventario vendrá de un Excel que no controlamos: con títulos arriba, encabezados con distintos nombres, celdas mal escritas y números repetidos. Si se importan solo las filas buenas, el usuario corrige el archivo, lo vuelve a subir y **duplica** las que ya habían entrado.

## Decisión
- Subir el archivo **no guarda nada**: se muestra una vista previa con los errores de cada fila.
- Solo si no hay ningún error aparece el botón «Importar». Al confirmar se revisa otra vez y se importan **todas las filas en una sola transacción**, o ninguna.
- Las ubicaciones que no existen se crean en esa misma transacción.
- El archivo se guarda temporalmente con un nombre aleatorio (token hexadecimal de 32 caracteres, validado) y se borra al terminar.

## Consecuencias
- No hay importaciones a medias ni duplicados por reintentos.
- Un archivo grande con un solo error no entra hasta corregirlo; la vista previa señala exactamente qué fila y qué problema.
- Importar dos veces el mismo archivo con números oficiales los rechaza la segunda vez («ya lo tiene EQ-…»). Sin números oficiales sí se duplicaría: la vista previa es la protección.
