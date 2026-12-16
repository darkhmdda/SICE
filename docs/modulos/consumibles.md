# Consumibles

**Fase 6 · versión 0.7.0.** Código: `sice/consumibles.py` y `sice/templates/consumibles/`.
Problema que resuelve: 16 (no se sabe qué consumibles quedan).

## Qué hace

- **Lista de consumibles** (Recursos → Consumibles): tóner, tinta, cable de red, mouse y teclados de repuesto…
  - Cada uno tiene unidad (pieza, caja, cartucho, metro…), existencia, mínimo y para qué se usa.
  - El nombre no se repite, sin importar mayúsculas.
- **Movimientos**, desde el detalle del consumible:
  - **Entrada:** llegó material (compra, donación). Suma.
  - **Salida:** se entregó o se usó. Resta, y **no puede sacar más de lo que hay**. Se anota a quién o a dónde y, si aplica, en qué equipo se usó (`EQ-…`).
  - **Ajuste:** conteo físico. La existencia pasa a ser lo que se contó.
  - Al darlo de alta se puede poner la existencia actual; se registra como una entrada «Existencia inicial».
  - Las cantidades aceptan decimales con punto o coma (por ejemplo, metros de cable).
- **Aviso** cuando la existencia llega al mínimo (o a cero si el mínimo es 0):
  - Etiqueta «Por agotarse» o «Agotado» en la lista.
  - Tarjeta **«Consumibles por pedir»** en el tablero de inicio.
  - Número amarillo en el menú **Recursos** (para quien registra movimientos).
  - Filtro «Solo los que hay que pedir».
- **Exportar** a Excel o PDF. El PDF trae una columna en blanco para el **conteo físico**.
- Los consumibles **no se borran**: se desactivan y dejan de aparecer en la lista y en los avisos.

## Reglas

- **La existencia solo cambia con un movimiento.** Editar el consumible cambia el nombre, la unidad, el mínimo o «para qué», nunca la existencia.
- Cada movimiento guarda la existencia de antes y la de después. **No se modifica ni se borra** (lo impide la base de datos): un error se corrige con un ajuste.
- La fecha del movimiento no puede ser futura.

## Permisos

| Acción | Permiso | Roles |
|---|---|---|
| Ver lista, detalle y exportar | `consumibles.ver` | Administrador y oficina |
| Alta, edición, desactivar y movimientos | `consumibles.gestionar` | Administrador y oficina |

La oficina los maneja porque suele ser quien recibe y entrega el material ([pendiente de validar](../pendientes-validacion.md)).

## Base de datos

Tablas `consumibles` y `consumibles_movimientos` (migración 0006). Ver [base de datos](../base-de-datos.md#consumibles-y-consumibles_movimientos-0006).

## Auditoría

`consumible.crear`, `consumible.editar` (incluye activar y desactivar) y `consumible.movimiento` (con la existencia antes y después).

## Pruebas

`tests/test_fase6.py`: entradas, salidas (sin quedar en negativo), ajuste, decimales con coma, avisos en el menú y el inicio, nombre único, desactivar, exportación y triggers que impiden modificar o borrar movimientos.
