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
- **Desde la v0.5.0**, si la base ya tiene datos y hay migraciones pendientes, primero se hace un respaldo `antes-de-migrar-NNNN` ([respaldos](modulos/respaldos-y-red.md)).

| # | Archivo | Versión | Contenido |
|---|---|---|---|
| 0001 | `0001_usuarios_y_auditoria.sql` | 0.1.0 | Tablas `usuarios` y `auditoria`; triggers de no borrado |
| 0002 | `0002_inventario.sql` | 0.2.0 | Tablas `ubicaciones`, `bienes` y `movimientos`; triggers de no borrado, baja definitiva e historial inmutable |
| 0003 | `0003_fallas_y_mantenimiento.sql` | 0.3.0 | Tablas `fallas`, `fallas_seguimiento` y `mantenimientos`; triggers de no borrado e inmutabilidad |
| 0004 | `0004_prestamos.sql` | 0.4.0 | Tablas `prestamos` y `prestamo_bienes`; índice único de préstamo pendiente; triggers de no borrado y cierre definitivo |
| 0005 | `0005_mantenimiento_preventivo.sql` | 0.6.0 | Tabla `planes_mantenimiento` con dos planes iniciales (antivirus y limpieza); índice `mantenimientos(bien_id, tipo, fecha)`; trigger de no borrado |
| 0006 | `0006_laboratorio_software_consumibles.sql` | 0.7.0 | Tablas `software`, `software_instalado`, `reservaciones`, `bitacora_uso`, `consumibles` y `consumibles_movimientos`; triggers de no borrado, reservación cancelada fija y movimientos inmutables |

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

### `fallas` (0003)

| Campo | Tipo | Descripción |
|---|---|---|
| `id` | INTEGER PK | |
| `anio`, `numero` | INTEGER, únicos juntos | Folio `F-{anio}-{numero:04d}`; el consecutivo reinicia cada año |
| `bien_id` | → bienes | Equipo con la falla |
| `fecha_reporte` | TEXT | |
| `reportado_por` | TEXT | Persona que vio la falla (docente, alumno, personal) |
| `grupo` | TEXT | Grupo que usaba el equipo (opcional; para el problema 13) |
| `descripcion` | TEXT | |
| `tipo` | TEXT | Clave de `TIPOS_FALLA` (se valida en el código) |
| `prioridad` | TEXT CHECK | `alta`, `media` o `baja` |
| `estado` | TEXT CHECK | `abierta`, `en_proceso`, `resuelta` o `cancelada` |
| `causa` | TEXT | Clave de `CAUSAS_FALLA`. Probable al reportar; obligatoria al resolver |
| `atendida_por_id`, `fecha_atencion` | → usuarios, TEXT | Quién la tomó y cuándo |
| `solucion` | TEXT | Qué se hizo |
| `fecha_cierre`, `cerrada_por_id` | TEXT, → usuarios | Al resolver o cancelar |
| `capturada_por_id` | → usuarios | Quién la capturó en el sistema |
| `creado_en`, `actualizado_en` | TEXT | |

CHECK: una falla `resuelta` exige `solucion`, `causa` y `fecha_cierre`; una `cancelada` exige `fecha_cierre`.
Índices: `(estado, prioridad, fecha_reporte)` y `bien_id`. Trigger `fallas_no_borrar`.

### `fallas_seguimiento` (0003)

| Campo | Tipo | Descripción |
|---|---|---|
| `id` | INTEGER PK | Orden |
| `falla_id` | → fallas | |
| `fecha`, `usuario_id` | TEXT, → usuarios | Cuándo y quién |
| `tipo` | TEXT CHECK | `reporte`, `atencion`, `nota`, `prioridad`, `resolucion`, `cancelacion` o `reapertura` |
| `estado_anterior`, `estado_nuevo` | TEXT | En los cambios de estado |
| `nota` | TEXT | Descripción, nota, motivo o solución |

Triggers `seguimiento_no_modificar` y `seguimiento_no_borrar`.

### `mantenimientos` (0003)

| Campo | Tipo | Descripción |
|---|---|---|
| `id` | INTEGER PK | |
| `bien_id` | → bienes | |
| `falla_id` | → fallas | Opcional: la falla que resolvió |
| `fecha` | TEXT | `AAAA-MM-DD`: cuándo se hizo el servicio (no puede ser futura) |
| `tipo` | TEXT | Clave de `TIPOS_MANTENIMIENTO` (se valida en el código) |
| `descripcion`, `realizado_por` | TEXT | |
| `usuario_id`, `creado_en` | → usuarios, TEXT | Quién lo capturó y cuándo |

Índices `(bien_id, fecha)` y `fecha`. Triggers `mantenimientos_no_modificar` y `mantenimientos_no_borrar`.

### `prestamos` (0004)

| Campo | Tipo | Descripción |
|---|---|---|
| `id` | INTEGER PK | |
| `anio`, `numero` | INTEGER, únicos juntos | Folio `P-{anio}-{numero:04d}` |
| `solicitante` | TEXT | Quién se lleva el equipo |
| `area`, `contacto`, `motivo` | TEXT | Grupo u oficina, teléfono, para qué (opcionales) |
| `fecha_salida` | TEXT | Momento del préstamo |
| `fecha_compromiso` | TEXT | Cuándo debe regresar (`AAAA-MM-DD HH:MM:SS`); CHECK ≥ `fecha_salida` |
| `observaciones` | TEXT | Cómo salió, accesorios |
| `estado` | TEXT CHECK | `activo`, `devuelto` o `cancelado` |
| `fecha_cierre` | TEXT | Obligatoria si no está activo |
| `motivo_cancelacion` | TEXT | Obligatorio si está cancelado |
| `entregado_por_id` | → usuarios | Quién lo registró |
| `creado_en`, `actualizado_en` | TEXT | |

Índice `(estado, fecha_compromiso)`. Triggers `prestamos_no_borrar` y `prestamos_cerrado_fijo` (un préstamo devuelto o cancelado ya no cambia).

### `prestamo_bienes` (0004)

| Campo | Tipo | Descripción |
|---|---|---|
| `id` | INTEGER PK | |
| `prestamo_id`, `bien_id` | → prestamos, → bienes | Únicos juntos |
| `pendiente` | INTEGER 0/1 | 1 mientras no se devuelve |
| `fecha_devolucion` | TEXT | |
| `condicion_devolucion` | TEXT CHECK | `bien`, `con_detalles` o `con_falla` |
| `observaciones_devolucion` | TEXT | |
| `recibido_por_id` | → usuarios | |
| `falla_id` | → fallas | Reporte creado si regresó con falla |

- Índice único parcial `ux_prestamo_bien_pendiente (bien_id) WHERE pendiente = 1`: un bien no puede estar en dos préstamos sin devolver.
- CHECK: una devolución con fecha exige la condición y `pendiente = 0`.
- Triggers `prestamo_bienes_no_borrar` y `prestamo_bienes_devolucion_fija`.

### `planes_mantenimiento` (0005)

| Campo | Tipo | Descripción |
|---|---|---|
| `id` | INTEGER PK | |
| `nombre` | TEXT | «Actualizar antivirus» |
| `tipo_mantenimiento` | TEXT | Clave de `TIPOS_MANTENIMIENTO`; validada en el código |
| `frecuencia_dias` | INTEGER CHECK 1–3650 | Cada cuántos días toca |
| `tipos_bien` | TEXT | Claves de `TIPOS_BIEN` separadas por comas (`pc,laptop`) |
| `ubicacion_id` | → ubicaciones | NULL = todas |
| `instrucciones` | TEXT | Pasos a seguir |
| `activo` | 0/1 | Los planes se desactivan, no se borran (trigger `planes_mantenimiento_no_borrar`) |
| `creado_en`, `actualizado_en` | TEXT | |

- **La fecha del último servicio no se guarda en el plan.** Se calcula con el último `mantenimientos.fecha` del mismo tipo para cada equipo ([decisión 0013](decisiones/0013-preventivo-calculado.md)). El índice `ix_mantenimientos_bien_tipo (bien_id, tipo, fecha)` hace rápida esa consulta.
- La migración crea dos planes iniciales: antivirus cada 30 días y limpieza cada 180, ambos para computadoras.

### `software` y `software_instalado` (0006)

`software`:

| Campo | Tipo | Descripción |
|---|---|---|
| `id` | INTEGER PK | |
| `nombre`, `version` | TEXT | `UNIQUE (nombre, version)`; el código además compara sin mayúsculas |
| `tipo_licencia` | TEXT | Clave de `TIPOS_LICENCIA` (libre, gratuita, educativa, comercial); validada en el código |
| `licencias` | INTEGER CHECK > 0 | Licencias compradas; NULL = sin límite |
| `vence` | TEXT | AAAA-MM-DD, si la licencia vence |
| `clave_o_contrato` | TEXT | Número de licencia, contrato o factura |
| `notas` | TEXT | |
| `activo` | 0/1 | Se desactiva, no se borra (trigger `software_no_borrar`) |
| `creado_en`, `actualizado_en` | TEXT | |

`software_instalado`:

| Campo | Tipo | Descripción |
|---|---|---|
| `id` | INTEGER PK | |
| `software_id` | → software | |
| `bien_id` | → bienes | |
| `fecha_instalacion` | TEXT | AAAA-MM-DD |
| `fecha_desinstalacion` | TEXT | NULL = sigue instalado |
| `observaciones` | TEXT | |
| `usuario_id` | → usuarios | Quién lo registró |
| `creado_en` | TEXT | |

- Índice único parcial `ux_software_instalado_vigente (software_id, bien_id) WHERE fecha_desinstalacion IS NULL`.
- Trigger `software_instalado_no_borrar`: desinstalar es poner la fecha.
- Las licencias «en uso» se calculan: instalaciones vigentes en bienes que no están dados de baja.

### `reservaciones` y `bitacora_uso` (0006)

`reservaciones`:

| Campo | Tipo | Descripción |
|---|---|---|
| `id` | INTEGER PK | |
| `ubicacion_id` | → ubicaciones | |
| `fecha` | TEXT | AAAA-MM-DD |
| `hora_inicio`, `hora_fin` | TEXT | HH:MM; CHECK `hora_fin > hora_inicio` |
| `grupo`, `responsable` | TEXT | Grupo y docente a cargo |
| `motivo` | TEXT | Práctica o materia |
| `estado` | TEXT CHECK | `activa` o `cancelada` |
| `motivo_cancelacion` | TEXT | Obligatorio si está cancelada (CHECK) |
| `usuario_id` | → usuarios | Quién la capturó (puede cancelarla) |
| `creado_en`, `actualizado_en` | TEXT | |

- Índice `ix_reservaciones_lugar_fecha (ubicacion_id, fecha)`.
- Triggers `reservaciones_no_borrar` y `reservaciones_cancelada_fija`.
- **Que no se encimen** se revisa en el código, en la misma transacción que el `INSERT` ([decisión 0014](decisiones/0014-extras-de-la-fase-6.md)).

`bitacora_uso`:

| Campo | Tipo | Descripción |
|---|---|---|
| `id` | INTEGER PK | |
| `ubicacion_id` | → ubicaciones | |
| `fecha` | TEXT | AAAA-MM-DD |
| `hora_inicio`, `hora_fin` | TEXT | HH:MM; la salida es opcional (CHECK `hora_fin > hora_inicio` si está) |
| `grupo`, `responsable` | TEXT | |
| `actividad` | TEXT | |
| `alumnos` | INTEGER CHECK ≥ 0 | |
| `incidencias` | TEXT | Qué pasó |
| `reservacion_id` | → reservaciones | Si se llenó desde una reservación |
| `usuario_id` | → usuarios | Quién lo capturó (puede corregirlo) |
| `creado_en`, `actualizado_en` | TEXT | |

- Índice `ix_bitacora_lugar_fecha (ubicacion_id, fecha)`; trigger `bitacora_no_borrar`.

### `consumibles` y `consumibles_movimientos` (0006)

`consumibles`:

| Campo | Tipo | Descripción |
|---|---|---|
| `id` | INTEGER PK | |
| `nombre` | TEXT UNIQUE NOCASE | |
| `unidad` | TEXT | pieza, caja, cartucho, metro… |
| `existencia` | REAL CHECK ≥ 0 | Solo cambia con un movimiento |
| `minimo` | REAL CHECK ≥ 0 | Se avisa cuando `existencia <= minimo` |
| `para_que` | TEXT | |
| `activo` | 0/1 | Se desactiva, no se borra (trigger `consumibles_no_borrar`) |
| `creado_en`, `actualizado_en` | TEXT | |

`consumibles_movimientos`:

| Campo | Tipo | Descripción |
|---|---|---|
| `id` | INTEGER PK | |
| `consumible_id` | → consumibles | |
| `fecha` | TEXT | AAAA-MM-DD |
| `tipo` | TEXT CHECK | `entrada`, `salida` o `ajuste` |
| `cantidad` | REAL | Positiva; en `ajuste` es la existencia contada |
| `existencia_anterior`, `existencia_nueva` | REAL | La nueva, CHECK ≥ 0 |
| `destino` | TEXT | A quién o a dónde salió |
| `bien_id` | → bienes | Equipo en que se usó, si aplica |
| `observaciones` | TEXT | |
| `usuario_id` | → usuarios | |

- Índice `ix_consumibles_movimientos (consumible_id, id)`.
- Triggers `consumibles_movimientos_no_modificar` y `consumibles_movimientos_no_borrar`: un error se corrige con un ajuste.

## Fuera de la base

- `sice.ini` (configuración de la PC: red, puerto, carpetas de copia a USB y a la nube, y respaldos a conservar) y la carpeta `respaldos/` viven junto a `sice.db`, en la carpeta de datos ([respaldos y red](modulos/respaldos-y-red.md)).
