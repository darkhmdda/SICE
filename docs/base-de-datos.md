# Base de datos

SQLite, un solo archivo (`sice.db`) en la [carpeta de datos](arquitectura.md#carpeta-de-datos).

## Reglas generales

1. **Nada importante se borra.** Los usuarios se desactivan y los equipos se dan de baja (fase 1). Triggers en la base lo hacen cumplir.
2. **Toda modificación deja registro** en `auditoria`, dentro de la misma transacción.
3. **Fechas** como texto `AAAA-MM-DD HH:MM:SS` en hora local (`sice.utiles.ahora()`).
4. **Booleanos** como `INTEGER` 0/1 con `CHECK`.
5. **Llaves foráneas activadas** en cada conexión (`PRAGMA foreign_keys = ON`).
6. **Modo WAL:** se puede leer mientras otra petición escribe.

## Migraciones

- Archivos `sice/migraciones/NNNN_descripcion.sql`, numerados de forma consecutiva desde `0001`.
- La versión aplicada se guarda en `PRAGMA user_version`.
- Al arrancar, `db.migrar()` aplica las pendientes en orden, cada una en una transacción.
- **Una migración publicada nunca se edita.** Para corregir algo se crea una nueva.
- Cada migración se anota en este documento y en el [CHANGELOG](../CHANGELOG.md).

| # | Archivo | Versión | Contenido |
|---|---|---|---|
| 0001 | `0001_usuarios_y_auditoria.sql` | 0.1.0 | Tablas `usuarios` y `auditoria`; triggers de no borrado |
| 0002 | `0002_inventario.sql` | 0.2.0 | Tablas `ubicaciones`, `bienes` y `movimientos`; triggers de no borrado, baja definitiva e historial inmutable |

## Tablas actuales

### `usuarios`

| Campo | Tipo | Descripción |
|---|---|---|
| `id` | INTEGER PK | |
| `usuario` | TEXT, único, sin distinguir mayúsculas | Nombre con el que inicia sesión |
| `nombre` | TEXT | Nombre completo |
| `password_hash` | TEXT | Hash de la contraseña (nunca la contraseña) |
| `rol` | TEXT | `admin`, `oficina` o `docente` (ver [roles](modulos/usuarios-y-roles.md)) |
| `activo` | 0/1 | 0 = desactivado: no puede entrar, pero su historial se conserva |
| `debe_cambiar_password` | 0/1 | 1 = contraseña temporal: debe cambiarla al entrar |
| `creado_en`, `actualizado_en` | TEXT | Fechas de alta y de última modificación |
| `ultimo_acceso` | TEXT | Último inicio de sesión correcto |

Trigger `usuarios_no_borrar`: impide `DELETE`.

### `auditoria`

| Campo | Tipo | Descripción |
|---|---|---|
| `id` | INTEGER PK | Orden cronológico |
| `fecha` | TEXT | Cuándo |
| `usuario_id` | INTEGER → usuarios | Quién (puede ser nulo, por ejemplo en un intento de login con usuario inexistente) |
| `usuario_nombre` | TEXT | Copia del nombre de usuario en ese momento |
| `accion` | TEXT | Clave de la acción (`usuario.crear`…); catálogo en `sice/auditoria.py` |
| `entidad`, `entidad_id` | TEXT, INTEGER | Tabla y registro afectados |
| `detalle` | TEXT (JSON) | Cambios `{"campo": [antes, después]}` u otros datos |
| `origen` | TEXT | IP de la PC desde donde se hizo |

Índices: `fecha`, `(entidad, entidad_id)`, `usuario_id`.
Triggers `auditoria_no_modificar` y `auditoria_no_borrar`: impiden `UPDATE` y `DELETE`.

### `ubicaciones` (0002)

| Campo | Tipo | Descripción |
|---|---|---|
| `id` | INTEGER PK | |
| `nombre` | TEXT, único sin distinguir mayúsculas | «Laboratorio 1», «Dirección» |
| `tipo` | TEXT CHECK | `laboratorio`, `oficina`, `aula`, `bodega` u `otro` |
| `descripcion` | TEXT | Opcional |
| `activo` | 0/1 | Solo se desactiva si no tiene bienes vigentes |
| `creado_en`, `actualizado_en` | TEXT | |

Trigger `ubicaciones_no_borrar`.

### `bienes` (0002)

| Campo | Tipo | Descripción |
|---|---|---|
| `id` | INTEGER PK | El folio que se muestra (`EQ-00042`) se deriva de aquí; no se guarda |
| `tipo` | TEXT | Clave de `TIPOS_BIEN` (`sice/catalogos.py`). **Se valida en el código, sin CHECK**, para poder agregar tipos sin migración |
| `numero_inventario_oficial` | TEXT, sin distinguir mayúsculas | Opcional; índice único parcial (solo si no es NULL) |
| `marca`, `modelo`, `numero_serie`, `descripcion` | TEXT | Al menos uno de estos (o el número oficial) es obligatorio |
| `ubicacion_id` | → ubicaciones | Dónde está |
| `asignado_a_id` | → bienes | Computadora a la que pertenece (periféricos). CHECK: no puede ser él mismo |
| `responsable_resguardo` | TEXT | Persona que firma el resguardo |
| `estado` | TEXT CHECK | `funciona`, `con_falla`, `fuera_de_servicio` o `dado_de_baja` |
| `fecha_adquisicion` | TEXT | `AAAA-MM-DD` |
| `procesador`, `sistema_operativo` | TEXT | Computadoras |
| `ram_gb`, `disco_gb` | REAL CHECK > 0 | Computadoras |
| `observaciones` | TEXT | |
| `motivo_baja`, `fecha_baja` | TEXT | CHECK: obligatorios si `estado = 'dado_de_baja'` |
| `creado_en`, `actualizado_en` | TEXT | |

Índices: único parcial en `numero_inventario_oficial`; `ubicacion_id`, `estado`, `tipo`, `asignado_a_id`.
Triggers:
- `bienes_no_borrar`: impide `DELETE`.
- `bienes_baja_definitiva`: un bien dado de baja no puede cambiar a otro estado.

### `movimientos` (0002)

Historial de cada bien, el que se ve en su ficha.

| Campo | Tipo | Descripción |
|---|---|---|
| `id` | INTEGER PK | |
| `bien_id` | → bienes | |
| `fecha` | TEXT | |
| `tipo` | TEXT CHECK | `alta`, `traslado`, `cambio_estado`, `asignacion` o `baja` |
| `ubicacion_origen_id`, `ubicacion_destino_id` | → ubicaciones | Alta (solo destino) y traslado |
| `estado_anterior`, `estado_nuevo` | TEXT | Alta, cambio de estado y baja |
| `asignado_anterior_id`, `asignado_nuevo_id` | → bienes | Asignación a una computadora |
| `responsable` | TEXT | Persona física que entrega, recibe o autoriza (opcional) |
| `observaciones` | TEXT | |
| `usuario_id` | → usuarios | Quién lo capturó en el sistema |

Índice `(bien_id, fecha)`. Triggers `movimientos_no_modificar` y `movimientos_no_borrar`.

## Modelo planeado (fases 2 y 3)

Borrador para guiar el diseño; se confirma al empezar cada fase.

```
fallas (id, folio, bien_id, fecha_reporte, reportado_por, descripcion,
        tipo[hardware|software|virus|red|mal_uso|otro], causa[desgaste|electrica|mal_uso|virus|desconocida|otra],
        prioridad[baja|media|alta], estado[abierta|en_proceso|resuelta], fecha_cierre, solucion, usuario_id)

mantenimientos (id, bien_id, falla_id NULL, fecha, tipo[limpieza|formateo|instalacion|reparacion|antivirus|otro],
                descripcion, realizado_por, usuario_id)

prestamos (id, bien_id, solicitante, area, fecha_salida, fecha_compromiso, fecha_devolucion,
           estado_entrega, estado_devolucion, observaciones, usuario_id)
```

Diferencia entre `movimientos` y `auditoria`: `movimientos` es el **historial del equipo** (lo que le pasó físicamente y se muestra en su ficha); `auditoria` es el **registro técnico** de quién cambió qué dato en el sistema.
