# Fase 5 · Reportes, etiquetas QR y prevención

**Versión:** 0.6.0 · **Fecha:** 2026-12-16 · **Estado:** ✅ terminada

## Objetivo

Sacar la información del sistema (Excel, PDF y estadísticas para justificar compras), identificar cada equipo con una etiqueta y dejar de depender de la memoria para el mantenimiento preventivo y el antivirus.

## Qué se hizo

| Elemento | Archivos |
|---|---|
| Exportar cualquier lista a Excel o PDF con sus filtros | `sice/exportar.py`; `exportar` en `inventario.py`, `fallas.py`, `prestamos.py`, `mantenimiento.py`, `preventivo.py`; macro `menu_exportar` |
| Reportes y estadísticas | `sice/reportes.py`, `sice/templates/reportes/tablero.html` |
| Etiquetas con QR y dirección corta `/e/<folio>` | `sice/reportes.py`, `sice/templates/reportes/etiquetas.html`, `sice/inicio.py` |
| Mantenimiento preventivo y antivirus | Migración `0005_mantenimiento_preventivo.sql`, `sice/preventivo.py`, `sice/templates/preventivo/` |
| Avisos en el tablero, el menú y la ficha | `inicio.html`, `base.html`, `inventario/ficha.html` |
| Equipos con falla sin reporte | `sice/importacion.py` (crea el reporte), `sice/fallas.py` y `fallas/lista.html` (aviso) |
| Ícono para tamaños chicos, menú fijo | `sice/static/img/sice-chico.svg` y PNG de 16 a 192 px, `base.html` (`sticky-top`) |
| Prueba de los reportes dentro del `.exe` instalado | `empaquetado/probar_exe.py`, `.github/workflows/windows.yml` |
| Pruebas | `tests/test_reportes.py` y ajustes en `test_importacion.py` y `test_respaldos.py` |

Documentación: [reportes](../modulos/reportes.md), [mantenimiento § preventivo](../modulos/mantenimiento.md#mantenimiento-preventivo-fase-5), [base de datos](../base-de-datos.md) y [decisión 0013](../decisiones/0013-preventivo-calculado.md).

## Correcciones a partir de la prueba de la 0.5.0

| Lo que se vio | Causa | Arreglo |
|---|---|---|
| El ícono de la barra de tareas se veía borroso | La ventana de Edge usa el ícono de la página (16 o 32 px) y la caja ocupaba poco espacio en esos tamaños | Dibujo propio para tamaños chicos (la misma caja más grande, `sice-chico.svg`), PNG nítidos de 16, 32, 48 y 192 px en la página y un `.ico` con cada tamaño dibujado por separado |
| Equipos «Con falla» en el inventario, pero ninguno en Fallas | Se importaron desde Excel con ese estado y nunca se creó su reporte | La importación ahora abre un reporte para cada equipo que llega con falla. La lista de fallas avisa de los equipos con falla sin reporte (los ya importados), con un botón para reportar que trae lo que dice «Observaciones» |
| Al bajar por una lista larga, el menú se iba | El menú no era fijo | El menú se queda siempre arriba (`sticky-top`) |
| «SICE-CMP-018» se partía en dos renglones en pantallas chicas | Columnas sin `text-nowrap` | Folio, número oficial y estado no se parten |
| «10 biens» bajo la lista del inventario | El plural se armaba con «s» | La paginación acepta el plural |

## Decisiones tomadas en esta fase

- **El preventivo se calcula con los servicios ya registrados** ([0013](../decisiones/0013-preventivo-calculado.md)). No hay que capturar nada aparte.
- **La exportación reutiliza los filtros de cada lista** (`filtros_de_lista`): lo que se descarga es lo que se ve.
- **PDF con la fuente básica (Latin-1):** no hay que incluir archivos de fuentes y los acentos y la ñ salen bien.
- **Estadísticas con barras HTML**, sin librerías de gráficas: más ligero y sin JavaScript.
- **Etiquetas en HTML con medidas en milímetros** (impresión directa desde el navegador), en lugar de un PDF.
- Permisos nuevos: `mantenimiento.planear` e `inventario.etiquetas` (administrador). Los reportes los ve quien puede ver cada módulo.

## Cómo verificarlo

1. **Inventario → Exportar → Excel / PDF.** Probar con un filtro de ubicación: el PDF de una ubicación trae renglones para firmar.
2. **Reportes:** estadísticas de fallas por año, antigüedad, más viejos y «Computadoras que no cumplen» (escribir RAM mínima 8).
3. **Inventario → Etiquetas:** elegir un laboratorio, imprimir al 100 %. Con «Permitir acceso desde otras PCs» activado, escanear el QR con el celular conectado a la misma red: abre la ficha.
4. **Mantenimiento → Preventivo:** «Actualizar antivirus» muestra las computadoras que les toca. Con «Registrar» en un laboratorio, guardar: pasan a «al día» y el número amarillo del menú baja.
5. **Ficha de un equipo:** tarjeta «Mantenimiento preventivo» con el último antivirus.
6. **Fallas:** si hay equipos marcados con falla sin reporte, aparece el aviso amarillo con «Reportar».
7. Bajar por una lista larga: el menú se queda arriba.

## Pendiente

- Probar la impresión de etiquetas en la impresora del plantel y ajustar el tamaño si tienen hojas de etiquetas.
- Confirmar las frecuencias de antivirus y limpieza con el encargado.
