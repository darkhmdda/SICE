# Módulo: inventario de equipos

**Fase:** 1 · **Versión:** 0.2.0 · **Problemas:** 2 (en parte), 4, 5, 7 (en parte), 10, 18, 19 (en parte)
**Código:** `sice/inventario.py`, `sice/ubicaciones.py`, `sice/importacion.py`, `sice/catalogos.py` · **Plantillas:** `sice/templates/inventario/`, `sice/templates/ubicaciones/`

## Qué resuelve

- Sustituye el control en papel o en Excel suelto por un inventario con búsqueda y filtros (problema 4).
- Guarda el número de inventario oficial y el responsable del resguardo (problema 5).
- Registra las bajas con motivo y fecha sin borrar nada (problema 10).
- Registra los traslados con fecha, responsable e historial (problema 18).
- Guarda las especificaciones técnicas de cada computadora (problema 19). El reporte de las que no cumplen con lo que pide cada carrera está en [reportes](reportes.md).
- Asigna los periféricos a cada PC (parte del problema 2).

## Conceptos

### Ubicaciones
Laboratorios, oficinas, aulas y bodega. Se **desactivan**, no se borran, y solo si ya no tienen bienes vigentes.

### Bienes
Todo lo inventariable va en una sola tabla con un campo de **tipo**: computadora, laptop, monitor, teclado, mouse, proyector, pantalla, impresora, no-break, equipo de red, bocinas, cámara, cable, mueble u otro. El catálogo está en `sice/catalogos.py`; agregar un tipo no requiere migración.

- **Folio del SICE:** `EQ-00042`. Se deriva del id, no se guarda. Se puede buscar como «EQ-42» o «eq42».
- **Número de inventario oficial:** opcional, pero no se puede repetir (sin distinguir mayúsculas).
- **Especificaciones** (procesador, RAM, disco y sistema operativo): solo se piden para computadoras y laptops.

### Estados

| Estado | Significado | Cómo se cambia |
|---|---|---|
| Funciona | En uso normal | «Cambiar estado» |
| Con falla | Funciona mal (lento, virus, falla parcial) | «Cambiar estado» (en la fase 2, también al reportar una falla) |
| Fuera de servicio | No se puede usar | «Cambiar estado» |
| Dado de baja | Ya no forma parte del inventario | «Dar de baja». **Es definitivo** |

### Periféricos asignados
Un monitor, teclado, mouse, etc. puede **pertenecer a una computadora**. Reglas:
1. Un periférico asignado está siempre en la misma ubicación que su computadora. Al asignarlo, se traslada solo si hace falta.
2. Si se **traslada la computadora**, sus periféricos se van con ella; cada uno recibe su propio movimiento de traslado.
3. Si se traslada **solo el periférico**, deja de pertenecer a esa computadora.
4. Si se da de baja la computadora (o el periférico), la asignación se libera.
5. Una computadora no se asigna a otra, y un equipo con periféricos no puede dejar de ser computadora.

### Historial (movimientos)
Cada bien tiene su historial en la ficha: alta, traslado, cambio de estado, asignación y baja. Cada entrada guarda la fecha, quién la capturó, el responsable físico (opcional) y observaciones. **No se puede modificar ni borrar.**
El «Registro de cambios» (auditoría) guarda además el detalle técnico de cada dato modificado; desde la ficha hay un enlace a lo que corresponde a ese bien.

## Pantallas

| Pantalla | Ruta | Permiso |
|---|---|---|
| Lista con búsqueda y filtros | `/inventario/` | `inventario.ver` |
| Ficha del bien (datos, periféricos, historial y acciones) | `/inventario/<id>` | `inventario.ver`; las acciones piden `inventario.editar` |
| Nuevo bien | `/inventario/nuevo` | `inventario.editar` |
| Editar | `/inventario/<id>/editar` | `inventario.editar` |
| Trasladar / cambiar estado / dar de baja (POST desde la ficha) | `/inventario/<id>/trasladar`, `/estado`, `/baja` | `inventario.editar` |
| Ubicaciones | `/ubicaciones/` | `ubicaciones.gestionar` |
| Importar desde Excel | `/inventario/importar/` | `inventario.importar` |
| Hoja impresa del equipo (datos, periféricos, fallas, mantenimiento y firmas) | `/inventario/<id>/hoja` | `inventario.ver` |

**Búsqueda:** el texto se busca en folio, número oficial, serie, marca, modelo, descripción, responsable, procesador y observaciones. Los filtros son ubicación, tipo y estado. Por defecto **no se muestran las bajas**; para verlas, filtra por «Dado de baja» o «Todos».

**Captura rápida:** en un laboratorio con 30 PCs iguales, «Guardar y capturar otro igual» (o «Duplicar» en la ficha) abre un formulario nuevo con los mismos datos. Solo se copian los datos comunes: el número oficial, la serie y la asignación quedan vacíos.

**«Editar» no cambia la ubicación ni el estado.** Tienen sus propias acciones en la ficha para que siempre quede movimiento en el historial.

## Importación desde Excel

1. **Plantilla:** «Inventario → Importar desde Excel → Descarga la plantilla». Tiene tres hojas:
   - «Inventario»: la que se llena. Los encabezados traen ayuda en un comentario.
   - «Ejemplo».
   - «Catálogos»: listas desplegables de tipos y estados.
2. **Excel propio:** también se acepta. La fila de encabezados se busca en las **primeras 10 filas** (los formatos suelen traer un título arriba) y se reconocen nombres alternativos:

   | Campo | Encabezados reconocidos (además del de la plantilla) |
   |---|---|
   | Tipo* | Tipo de bien, Tipo de equipo, Categoría, Clase |
   | Ubicación* | Área, Lugar, Laboratorio, Departamento, Espacio |
   | No. inventario oficial | No. de inventario, Número de inventario, Inventario, No. inv., Clave de inventario |
   | No. de serie | Serie, Núm. de serie, NS, SN, Serial |
   | Descripción | Nombre, Artículo, Bien, Equipo, Concepto |
   | Responsable del resguardo | Responsable, Resguardo, Resguardante |
   | Estado | Condición, Estado físico, Situación |
   | Fecha de adquisición | Fecha, Fecha de compra, Adquisición, Año |
   | RAM / Disco / S.O. | Memoria, Memoria RAM / Disco duro, Almacenamiento, HDD, SSD / SO, S.O. |
   | Pertenece a (computadora) | Pertenece a, Asignado a, Computadora asignada, PC asignada, Conectado a |
   | Otros | Marca, Fabricante, Modelo, Procesador, CPU, Observaciones, Notas, Comentarios |

   Las columnas que no se reconocen se ignoran y se listan en la vista previa.
3. **Valores flexibles:**
   - Tipo: «Computadora», «CPU», «No-break», «UPS», «Switch», etc.
   - Estado: «Bueno» → Funciona, «Regular» → Con falla, «Malo» o «Dañado» → Fuera de servicio; vacío → Funciona.
   - Fechas: fecha de Excel, «15/08/2015», «2015-08-15» o solo el año («2015» → 01/01/2015).
   - RAM y disco: «8», «8 GB», «0,5».
   - Números de inventario que Excel guarda como número («12345.0») se convierten a «12345».
4. **Ubicaciones nuevas:** si una ubicación no existe, se crea. El tipo se adivina por el nombre: «Lab…» → laboratorio, «Dirección» → oficina, «Almacén» → bodega, etc. Después se puede corregir.
5. **Vista previa:** muestra cada fila con sus errores y **no guarda nada**.
6. **Confirmar:** vuelve a revisar el archivo (por si alguien capturó algo mientras tanto) e importa **todas las filas o ninguna**, en una sola transacción. Cada bien recibe su movimiento de alta («Importado desde Excel»), y la importación completa queda en la auditoría.

Límites: archivo `.xlsx` (no `.xls` ni `.csv`), máximo 5 MB y 5,000 filas. Solo se lee la primera hoja.
Los archivos subidos se guardan temporalmente en `datos/importaciones/` y se borran al confirmar, al haber errores o al día siguiente.

### Periféricos (desde la 0.9.0)

La columna opcional **«Pertenece a (computadora)»** asigna cada periférico (monitor, teclado, mouse…) a su computadora al importar. Se busca en este orden:

1. Un folio `EQ-00042`: debe ser una computadora o laptop vigente del SICE.
2. Una computadora **del mismo archivo** con ese No. inventario oficial, No. de serie o descripción. Si coinciden varias, se prefiere la de la misma ubicación.
3. Una computadora **ya registrada** con ese No. inventario oficial o No. de serie.

El periférico toma la ubicación de su computadora. Son errores (y no se importa nada): llenar la columna en una computadora, no encontrar la computadora o que coincidan varias. La auditoría guarda cuántos periféricos se asignaron.

Cuando se tenga el formato real del plantel se revisarán los alias ([pendientes de validar](../pendientes-validacion.md)).

## Exportar, etiquetas y avisos (fase 5)

- **Exportar** la lista a Excel o PDF con los filtros que tenga. El PDF de una sola ubicación lleva renglones para firmar. Ver [reportes](reportes.md).
- **Etiquetas** con código QR desde la lista (con la ubicación y el tipo del filtro) o desde la ficha.
- **Ficha:** tarjeta «Mantenimiento preventivo» con el último antivirus y la próxima fecha de cada plan. También avisa si el equipo está marcado con falla pero no tiene un reporte pendiente.
- **Importación:** cada equipo que llega «Con falla» o «Fuera de servicio» abre su reporte de falla (prioridad media o alta) con lo que diga «Observaciones».

## Auditoría

Acciones nuevas: `ubicacion.crear`, `ubicacion.editar`, `bien.crear`, `bien.editar`, `bien.trasladar`, `bien.cambiar_estado`, `bien.baja` e `inventario.importar`.

## Pruebas

`tests/test_inventario.py` (alta, validaciones, edición, traslados, periféricos, estados, bajas, búsqueda, permisos y tablero) y `tests/test_importacion.py` (plantilla, encabezados alternativos, valores flexibles, errores, todo o nada, seguridad del token y asignación de periféricos).
