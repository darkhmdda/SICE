# Módulo: reportes de falla

**Fase:** 2 · **Versión:** 0.3.0 · **Problemas:** 1, 3, 13 y 17 (registro en la fase 2; estadísticas en [reportes](reportes.md), fase 5)
**Código:** `sice/fallas.py`, `sice/catalogos.py` · **Plantillas:** `sice/templates/fallas/`

## Qué resuelve

**Fallas que tardan o nunca se atienden (problema 3):**
- Cada falla tiene folio, prioridad y estado.
- Una lista de pendientes ordenada por prioridad y antigüedad marca las **atrasadas**.
- Toda la atención queda registrada: quién atendió, qué se hizo y cuándo.

**Equipos que fallan (problema 1):** el reporte marca el estado del equipo y deja su historial de fallas.

**Mal uso y problemas eléctricos (problemas 13 y 17):** cada falla guarda su **causa**, que se cuentan en las estadísticas de [reportes](reportes.md).

## Ciclo de vida

```
abierta ──(Atender)──► en proceso ──(Resolver)──► resuelta
   │                        │
   └──────(Cancelar)────────┴───────────────────► cancelada

resuelta / cancelada ──(Reabrir)──► abierta
```

| Acción | Desde | Pide | Efecto en el equipo |
|---|---|---|---|
| **Reportar** | — | Equipo, tipo, descripción, quién la vio, prioridad, «¿se puede usar?» y, opcionalmente, grupo y causa probable | Pasa a «Con falla» o «Fuera de servicio», **solo si es más grave** que su estado actual |
| **Atender** | Abierta | Nota opcional | — (la falla queda a cargo de quien la atiende) |
| **Nota** | Cualquiera | Texto | — |
| **Cambiar prioridad** | Pendiente | Nueva prioridad | — |
| **Resolver** | Pendiente | Qué se hizo, **causa**, cómo quedó el equipo y, opcionalmente, registrar el mantenimiento (tipo, fecha y quién lo hizo) | Queda en el estado elegido (sugerido: «Funciona», o «Con falla» si tiene otras fallas pendientes) |
| **Cancelar** | Pendiente | **Motivo** (duplicada, no era falla…) y, opcionalmente, el estado en que queda el equipo | El que se elija, o ninguno |
| **Reabrir** | Resuelta o cancelada | **Motivo** | Vuelve a «Con falla» si estaba mejor |

Además:
- Si un equipo se **da de baja**, sus fallas pendientes se cancelan solas («El equipo se dio de baja») y ya no se pueden reabrir.
- No se puede reportar una falla en un equipo dado de baja.
- Si el equipo ya tiene otras fallas pendientes, el sistema lo avisa.

## Folio

`F-2027-0001`: año y consecutivo, que reinicia cada año. El consecutivo se calcula dentro del mismo `INSERT`, así que dos reportes simultáneos no se repiten, y además lo protege un índice único `(anio, numero)`. En las búsquedas se acepta «F-2027-3» o «f2027-3».

## Prioridad y atraso

| Prioridad | Cuándo usarla | Se marca **atrasada** si lleva abierta… |
|---|---|---|
| Alta | Impide dar clase (por ejemplo, el proyector de un aula) | 2 días o más |
| Media | Molesta, pero hay alternativa | 7 días o más |
| Baja | Puede esperar | 15 días o más |

Los días se ajustan en `DIAS_ATRASO` (`sice/catalogos.py`). Es un **supuesto**: hay que confirmarlo con el encargado.

## Catálogos

- **Tipos de falla**: no enciende, lento, virus, falta un programa, pieza dañada, periférico, red, imagen o audio, configuración cambiada, otro.
- **Causas**: desgaste, eléctrica, mal uso, virus, software, defecto de fábrica, desconocida, otra. Al reportar es la causa *probable* y es opcional; al resolver es **obligatoria**.

Agregar valores no requiere migración (`sice/catalogos.py`).

## Seguimiento

Cada falla tiene una bitácora (`fallas_seguimiento`) con el reporte, la atención, las notas, los cambios de prioridad, la resolución (con causa y solución), la cancelación y la reapertura. Cada entrada guarda la fecha y quién la hizo. **No se puede modificar ni borrar.**

Al reabrir, la solución anterior se borra de la falla, pero queda en el seguimiento.

## Pantallas y permisos

| Pantalla | Ruta | Permiso |
|---|---|---|
| Lista: pendientes por defecto, con filtros por estado, prioridad, tipo y ubicación, y búsqueda | `/fallas/` | `fallas.ver` |
| Reportar (desde el menú, el tablero o la ficha del equipo) | `/fallas/nueva` | `fallas.reportar` |
| Detalle con seguimiento | `/fallas/<id>` | `fallas.ver` |
| Hoja impresa de la falla (para firmar o guardar como PDF) | `/fallas/<id>/hoja` | `fallas.ver` |
| Agregar nota | `/fallas/<id>/nota` | `fallas.reportar` |
| Atender, prioridad, resolver, cancelar y reabrir | `/fallas/<id>/…` | `fallas.atender` |

| Rol | Ver | Reportar y anotar | Atender y cerrar |
|---|:-:|:-:|:-:|
| Administrador | ✅ | ✅ | ✅ |
| Oficina | ✅ | ✅ | — |
| Docente | ✅ | ✅ | — |

**Elegir el equipo:** el campo tiene una lista de búsqueda propia del navegador (`<datalist>`, sin librerías externas). Basta con escribir el folio, la marca, la descripción o el laboratorio. Desde la ficha del equipo, «Reportar falla» ya lo trae elegido.

## Equipos con falla sin reporte (fase 5)

Si un equipo está «Con falla» o «Fuera de servicio» en el inventario pero no tiene una falla pendiente (por ejemplo, se importó así antes de la 0.6.0 o se cambió su estado a mano), la lista de fallas pendientes lo muestra en un aviso amarillo con el botón **Reportar**. El formulario llega con el estado del equipo y sus observaciones. Desde la 0.6.0, la importación abre el reporte sola.

La lista se exporta a Excel o PDF con sus filtros ([reportes](reportes.md)).

## Hoja impresa de una falla (0.9.0)

Para entregar o archivar un solo caso: «Imprimir hoja» en el detalle. Trae los datos del equipo, el reporte, la atención (causa, técnico, solución, días abierta), los mantenimientos ligados y el seguimiento, con tres firmas: reportó, atendió y recibe el equipo de conformidad. Es una página carta; para tenerla en PDF se elige «Guardar como PDF» al imprimir. La ficha del equipo tiene su propia hoja con todas sus fallas y mantenimientos ([inventario](inventario.md)).

## Tablero

En el inicio, quien tiene `fallas.ver` ve el total de pendientes por prioridad, cuántas están atrasadas y las 8 más urgentes.

## Auditoría

Acciones: `falla.reportar`, `falla.atender`, `falla.nota`, `falla.prioridad`, `falla.resolver`, `falla.cancelar` y `falla.reabrir`.

## Pruebas

`tests/test_fallas.py`: folio y consecutivo, efecto en el estado del equipo, validaciones, ciclo completo con mantenimiento, cancelar y reabrir, transiciones inválidas, baja del equipo, orden de pendientes y filtros, atraso, permisos del docente, triggers y las hojas impresas de la falla y del equipo.
