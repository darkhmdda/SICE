# Inventario de equipos

**Quién puede:** todos consultan el inventario y las fichas. Solo el **administrador** da de alta, edita, traslada, cambia el estado, da de baja e importa.

## Conceptos

- **Bien:** cualquier cosa del inventario: computadora, laptop, monitor, teclado, mouse, proyector, pantalla, impresora, no-break, equipo de red, bocinas, cámara, cable, mueble u otro.
- **Folio del SICE:** cada bien recibe uno al darlo de alta, como **EQ-00042**. Es el que va en la etiqueta con código QR.
- **No. de inventario oficial:** el número del resguardo del plantel, si lo tiene. Es opcional, pero no se puede repetir.
- **Ubicación:** dónde está el bien (laboratorio, oficina, aula, bodega…).
- **Estado:**

| Estado | Significa |
|---|---|
| **Funciona** | En uso normal |
| **Con falla** | Funciona mal: lento, con virus, una falla parcial |
| **Fuera de servicio** | No se puede usar |
| **Dado de baja** | Ya no forma parte del inventario. Es definitivo |

## Ubicaciones

Antes de capturar equipos, crea las ubicaciones del plantel: **Administración → Ubicaciones → Nueva ubicación**.

1. Escribe el **Nombre** como se le conoce en el plantel: «Laboratorio 1», «Dirección», «Aula 5».
2. Elige el **Tipo**: laboratorio, oficina, aula, bodega u otro. Las de tipo **Laboratorio** son las que se pueden reservar (ver [Laboratorios](06-laboratorios.md)).
3. Haz clic en **Guardar**.

Las ubicaciones no se borran: se **desactivan** desde **Editar** (desmarcando **Activa**), y solo si ya no tienen equipos.

> [!TIP]
> Si vas a importar el inventario desde Excel, no hace falta crear las ubicaciones antes: la importación crea las que falten.

## Dar de alta un equipo

**Inventario → Nuevo bien.**

1. Elige el **Tipo** y la **Ubicación**.
2. Llena lo que sepas: **No. de inventario oficial**, **No. de serie**, **Marca**, **Modelo**, **Fecha de adquisición**, **Descripción** (por ejemplo, «PC lugar 5») y **Responsable del resguardo**. Al menos uno de marca, modelo, descripción, número oficial o serie es obligatorio.
3. Si es computadora o laptop, aparecen sus **especificaciones**: **Procesador**, **RAM (GB)**, **Disco (GB)** y **Sistema operativo**.
4. Si es un periférico (monitor, teclado, mouse…), en **Pertenece a una computadora** puedes elegir de qué PC es.
5. Elige el **Estado** y escribe **Observaciones** si hace falta.
6. Haz clic en **Guardar**.

**Captura rápida de un laboratorio:** si tienes 30 PCs iguales, usa **Guardar y capturar otro igual**. Se abre un formulario nuevo con los mismos datos; solo cambia el número oficial y la serie. En la ficha de un equipo, **Duplicar** hace lo mismo.

> [!NOTE]
> Si no sabes el día exacto de la compra, pon el 1 de enero de ese año.

## La ficha del equipo

Haz clic en un equipo de la lista para abrir su **ficha**. Ahí está todo lo de ese equipo:

- Sus datos y especificaciones.
- **Periféricos** asignados (si es computadora) o la computadora a la que pertenece.
- **Historial**: alta, traslados, cambios de estado, asignaciones y baja, con fecha y quién lo hizo.
- **Fallas** y **mantenimiento** que ha tenido, **software** instalado, **préstamos** y su **mantenimiento preventivo**.
- Arriba, los botones **Reportar falla**, **Mantenimiento**, **Imprimir hoja**, **Etiqueta**, **Editar** y **Duplicar**.
- A la derecha, los recuadros **Trasladar**, **Cambiar estado** y **Dar de baja** (solo el administrador los ve), y **Prestar** en la parte de préstamos.

![Ficha de un equipo con sus datos, periféricos e historial](img/ficha.png)

## Trasladar, cambiar estado y dar de baja

Estas acciones están en recuadros a la derecha de la ficha y siempre dejan su registro en el historial. Por eso **Editar** no cambia la ubicación ni el estado.

**Trasladar** (mover a otra ubicación):

1. En el recuadro **Trasladar** de la ficha, elige la nueva ubicación.
2. Si quieres, escribe quién lo mueve o lo recibe y una observación.
3. Haz clic en **Trasladar**.

Si trasladas una **computadora**, sus periféricos se van con ella. Si trasladas **solo un periférico**, deja de pertenecer a esa computadora.

**Cambiar estado:** en el recuadro **Cambiar estado**, elige el nuevo estado, escribe qué pasó (opcional) y haz clic en **Guardar estado**. Si el equipo tiene una falla, es mejor [reportarla](03-fallas.md): el reporte cambia el estado solo.

**Dar de baja:**

1. En el recuadro **Dar de baja** de la ficha, elige el **Motivo**: obsoleto, descompuesto sin reparación, robado o extraviado, chatarra, donado o transferido, u otro.
2. Pon la **Fecha de baja** y, si quieres, quién la autoriza. Si el motivo es «Otro», escribe el detalle.
3. Haz clic en **Dar de baja**.

> [!WARNING]
> La baja es **definitiva**: el equipo deja de aparecer en las listas (salvo que filtres por «Dado de baja»), sus fallas pendientes se cancelan y sus periféricos quedan libres. No se puede dar de baja un equipo prestado: primero registra su devolución.

## Periféricos

Un monitor, teclado, mouse u otro periférico puede **pertenecer a una computadora**. Así se sabe qué tiene cada lugar del laboratorio.

- Se asigna al darlo de alta o con **Editar**, en **Pertenece a una computadora**.
- El periférico siempre está en la misma ubicación que su computadora.
- La ficha de la computadora muestra sus periféricos.
- Al importar desde Excel también se pueden asignar (ver abajo).

## Buscar en el inventario

En **Inventario**, el buscador encuentra por folio, número oficial, serie, marca, modelo, descripción, responsable, procesador u observaciones. Los filtros son **ubicación**, **tipo** y **estado**, y **Prestados ahora**.

- Las bajas no se muestran si no las pides: filtra por «Dado de baja» o «Todos».
- **Exportar** descarga lo que ves, con los mismos filtros, en Excel o PDF (ver [Reportes](08-reportes-y-etiquetas.md)).

![Lista del inventario con buscador y filtros](img/inventario.png)

## Importar desde Excel

Para cargar de una vez el inventario que ya existe. **Inventario → Importar desde Excel.**

1. **Descarga la plantilla** y llénala, o usa tu propio Excel. El SICE reconoce encabezados comunes («No. de inventario», «Serie», «Área», «Responsable», «Marca», «Estado»…), aunque la tabla tenga un título arriba.
2. Sube el archivo (`.xlsx`, máximo 5 MB y 5,000 filas).
3. Revisa la **vista previa**: muestra cada fila y sus errores. **Todavía no se guarda nada.**
4. Corrige el Excel si hay errores y vuelve a subirlo.
5. Cuando no haya errores, haz clic en **Confirmar**. Se importa **todo o nada**.

Detalles útiles:

- **Estado:** «Bueno» = Funciona, «Regular» = Con falla, «Malo» o «Dañado» = Fuera de servicio. Si está vacío, se toma como Funciona.
- **Fechas:** sirven «15/08/2015», una fecha de Excel o solo el año («2015»).
- **Ubicaciones:** si una no existe, se crea.
- Los equipos que llegan **con falla** o **fuera de servicio** abren su reporte de falla solos, con lo que diga «Observaciones».

**Periféricos al importar:** en la columna **Pertenece a (computadora)** de cada monitor, teclado o mouse, escribe el **No. de inventario**, el **No. de serie** o la **descripción** de su computadora (de ese mismo Excel), o su folio **EQ-00042** si ya está en el SICE. El periférico se va a la ubicación de esa computadora. En las computadoras, esa columna se deja vacía.

> [!TIP]
> Si la vista previa dice que una computadora «coincide con varias», usa un dato que no se repita, como el número de inventario o la serie.

## Hoja impresa del equipo

En la ficha, **Imprimir hoja** abre una página tamaño carta con los datos del equipo, sus periféricos, sus fallas y su mantenimiento, con espacio para la firma del encargado y del responsable del resguardo.

1. Haz clic en **Imprimir hoja**.
2. Haz clic en **Imprimir**.
3. Elige la impresora, o **Guardar como PDF** para tener el archivo.

## Etiquetas

**Etiqueta** en la ficha imprime la etiqueta con código QR de ese equipo. Para imprimir las de todo un laboratorio, usa **Etiquetas** en la lista del inventario (ver [Reportes y etiquetas](08-reportes-y-etiquetas.md#etiquetas-con-código-qr)).
