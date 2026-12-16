# Reportes, estadísticas y etiquetas

**Fase 5 · versión 0.6.0.** Código: `sice/reportes.py`, `sice/exportar.py` y la ruta `exportar` de cada módulo.
Problemas que resuelve: 4 (exportación), 6 (etiquetas), 17 y 21 (estadísticas) y 19 (equipos que no cumplen).

## Exportar a Excel y PDF

Cada lista tiene un botón **Exportar** que descarga **lo mismo que se ve, con los mismos filtros**, sin la paginación:

| Lista | Ruta | Permiso |
|---|---|---|
| Inventario | `/inventario/exportar/<xlsx\|pdf>` | `inventario.ver` |
| Fallas | `/fallas/exportar/<xlsx\|pdf>` | `fallas.ver` |
| Préstamos | `/prestamos/exportar/<xlsx\|pdf>` | `prestamos.ver` |
| Servicios de mantenimiento | `/mantenimiento/exportar/<xlsx\|pdf>` | `inventario.ver` |
| Mantenimiento preventivo pendiente | `/mantenimiento/preventivo/exportar/<xlsx\|pdf>` | `inventario.ver` |

- **Excel** (`openpyxl`):
  - Todas las columnas, con título, filtros aplicados y fecha.
  - Encabezado fijo con autofiltro, y números como números.
  - Un texto que empieza con «=» se guarda como texto, nunca como fórmula.
- **PDF** (`fpdf2`):
  - Tamaño carta; horizontal si las columnas no caben.
  - Logo, título, filtros, número de página y fecha de impresión.
  - Solo las columnas más útiles impresas (`Columna(pdf=False)` deja una solo en el Excel).
  - Usa la fuente básica del PDF (Latin-1): los acentos y la ñ salen bien, y los caracteres raros se cambian por equivalentes (`texto_pdf`).
- **Inventario de una sola ubicación en PDF:** lleva al final renglones para firmar entrega y recepción.

Para agregar una exportación a un módulo: describir las columnas con `exportar.Columna(titulo, funcion, ancho, pdf=True)` y devolver `exportar.respuesta(formato, nombre_archivo, titulo, columnas, filas, detalle=…)`. Conviene reutilizar `filtros_de_lista(args)` del módulo para que el archivo coincida con la pantalla.

## Reportes y estadísticas (`/reportes/`)

Menú **Reportes**. Lo ven todos los que consultan el inventario. Las estadísticas de fallas solo aparecen con `fallas.ver`.

- **Reportes para descargar:** inventario por ubicación, fallas pendientes, préstamos vencidos o sin devolver, preventivo pendiente y equipos fuera de servicio.
- **Fallas del año** (con selector de año o «Todos»):
  - Por tipo, por causa (la de las resueltas, o la probable en las pendientes) y por ubicación.
  - Equipos con más de una falla.
  - Días promedio para resolver, por prioridad.
- **Equipos:**
  - Antigüedad por rangos (menos de 3, 3 a 5, 5 a 8, 8 o más años, y sin fecha).
  - Fuera de servicio.
  - Los 15 más viejos (candidatos a reemplazo).
- **Computadoras que no cumplen** una RAM o un disco mínimos: lo que pide el programa de la carrera. Las que no tienen el dato capturado también aparecen.

Las barras son HTML y CSS (`.barra-estadistica`), sin librerías de gráficas.

## Etiquetas con código QR (`/reportes/etiquetas`)

Permiso `inventario.etiquetas` (administrador). Se llega desde Reportes, desde el botón **Etiquetas** del inventario (con la ubicación y el tipo del filtro) o desde la ficha de un equipo.

- **Selección:** una ubicación (y opcionalmente un tipo) o una lista de folios (`EQ-00001, EQ-2…`). Máximo 300 por hoja.
- **Tamaños:**
  - Mediana: 7 × 3.5 cm.
  - Chica: 5 × 2.5 cm.
  - Medidas reales en milímetros: hay que imprimir al 100 %.
- **Contenido:** folio grande, número oficial, tipo, marca y modelo, ubicación y el código QR.
- **El QR contiene la dirección corta `http://IP:8090/e/EQ-00042`.** Al escanearlo con un celular conectado a la red del plantel, se abre la ficha (pide iniciar sesión). La ruta `/e/<folio>` (`sice/inicio.py`) redirige a la ficha, así que las etiquetas siguen sirviendo aunque cambien las demás direcciones del sistema ([decisión 0013](../decisiones/0013-preventivo-calculado.md#etiquetas)).
  - La dirección se elige en la pantalla: la de la página actual o las de las tarjetas de red de la PC. También se puede usar «solo el folio».
  - Si el acceso desde otras PCs está apagado, la pantalla lo advierte.
  - **La PC servidor debe tener una IP fija** (ver [pendientes](../pendientes-validacion.md)).
- El código QR se genera como SVG dentro de la página (`qrcode`), sin imágenes ni internet.

## Pruebas

`tests/test_reportes.py`:
- Exportaciones en Excel y PDF de cada lista, con sus filtros y la protección contra fórmulas.
- Estadísticas.
- Etiquetas y la ruta del QR.
- Preventivo.
- Equipos que no cumplen.
- Equipos con falla sin reporte.
- Permisos.
