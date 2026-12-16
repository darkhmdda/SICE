# Reportes de falla

**Quién puede:** todos ven las fallas, las reportan y les agregan notas. Solo el **administrador** las atiende, cambia su prioridad, las resuelve, las cancela o las reabre.

## Cómo funciona

Cada falla recibe un **folio** como **F-2026-0001** (año y número, que vuelve a empezar cada año) y pasa por estos estados:

| Estado | Significa |
|---|---|
| **Abierta** | Se reportó y nadie la ha tomado |
| **En proceso** | Alguien la está atendiendo |
| **Resuelta** | Se arregló: tiene qué se hizo y la causa |
| **Cancelada** | No procedía (duplicada, no era falla…) |

Las **abiertas** y **en proceso** son las **pendientes**. Una resuelta o cancelada se puede **reabrir** si vuelve a fallar.

## Reportar una falla

Desde **Fallas → Reportar falla**, desde el tablero de inicio o desde la ficha del equipo (**Reportar falla**, que ya trae el equipo elegido).

1. **Equipo:** escribe el folio (EQ-…), la marca, la descripción o el laboratorio y elígelo de la lista.
2. **¿Qué pasa?:** el tipo de falla (no enciende, lento, virus, falta un programa, pieza dañada, periférico, red, imagen o audio, configuración cambiada, otro).
3. **¿Se puede usar el equipo?:** «Sí, pero con problemas» o «No, está fuera de servicio».
4. **Descripción:** qué se observó, desde cuándo, qué mensaje aparece.
5. **¿Quién vio la falla?:** el docente, alumno o personal que la detectó, y el **Grupo** si aplica.
6. **Prioridad:** alta si impide dar clase, media si molesta pero hay alternativa, baja si puede esperar.
7. **Causa probable** (opcional).
8. Haz clic en **Reportar**.

El equipo pasa a «Con falla» o «Fuera de servicio» según lo que elegiste, **solo si es peor** que su estado actual. Si el equipo ya tiene otras fallas pendientes, el SICE lo avisa.

> [!TIP]
> Una buena descripción ahorra tiempo: «La PC 12 del Laboratorio 1 no enciende desde el lunes; la luz de la fuente parpadea» es mejor que «no sirve».

## La lista de fallas

**Fallas** muestra las **pendientes**, de la más urgente a la menos. Las **atrasadas** se marcan en rojo:

| Prioridad | Atrasada si lleva abierta… |
|---|---|
| Alta | 2 días o más |
| Media | 7 días o más |
| Baja | 15 días o más |

Hay filtros por estado, prioridad, tipo y ubicación, y un buscador (por folio, equipo o descripción). **Exportar** descarga la lista en Excel o PDF.

Si un equipo está marcado «Con falla» o «Fuera de servicio» en el inventario pero **no tiene reporte**, la lista lo muestra en un aviso amarillo con el botón **Reportar**.

## Atender y resolver (administrador)

Abre la falla desde la lista. En su detalle están el reporte, el **seguimiento** (todo lo que ha pasado) y los botones.

**Atender:** haz clic en **Atender**, escribe una nota si quieres y luego **Marcar «en proceso» a mi cargo**. Así todos saben que alguien la tiene.

**Agregar una nota** (cualquier usuario): escribe en el cuadro del seguimiento, por ejemplo «se pidió la pieza», y agrégala.

**Resolver:**

1. Haz clic en **Resolver**.
2. Escribe **¿Qué se hizo?** y elige la **Causa** (desgaste, eléctrica, mal uso, virus, software, defecto de fábrica, desconocida u otra).
3. Elige **¿Cómo quedó el equipo?**. El SICE sugiere «Funciona», o «Con falla» si el equipo tiene otras fallas pendientes.
4. Deja marcado **Registrar también como mantenimiento del equipo** para que el trabajo quede en su historial de mantenimiento, con su tipo, fecha y quién lo hizo.
5. Haz clic en **Resolver**.

**Cambiar la prioridad:** **Prioridad**, elige la nueva y **Cambiar**.

**Cancelar:** **Cancelar**, escribe el motivo (duplicada, no era falla…), elige si cambia el estado del equipo y **Cancelar falla**.

**Reabrir:** en una falla resuelta o cancelada, **Reabrir**, escribe el motivo (por ejemplo, «volvió a fallar») y **Reabrir falla**. El equipo vuelve a «Con falla».

![Detalle de una falla con su seguimiento y los botones para atenderla](img/falla.png)

> [!NOTE]
> El seguimiento no se puede modificar ni borrar. Si algo se escribió mal, agrega una nota que lo aclare.

## Qué grupo estaba en el laboratorio

Si la falla es de un equipo de un laboratorio y ese día se llenó la [bitácora de uso](06-laboratorios.md#bitácora-de-uso), el detalle de la falla muestra qué grupo y qué docente estaban en ese lugar a la hora del reporte. Sirve para aclarar casos de mal uso.

## Hoja impresa de una falla

Cuando alguien pide un comprobante de un solo caso, o para archivar la reparación con firmas:

1. Abre la falla y haz clic en **Imprimir hoja**.
2. Haz clic en **Imprimir**, o elige **Guardar como PDF**.

La hoja trae los datos del equipo, el reporte, la atención (causa, quién la atendió, solución y días que estuvo abierta), los mantenimientos ligados y el seguimiento, con firmas de quien reportó, quien atendió y quien recibe el equipo de conformidad.

Para la lista de varias fallas, usa **Exportar** en la lista. Para el historial completo de un equipo, usa la [hoja del equipo](02-inventario.md#hoja-impresa-del-equipo).
