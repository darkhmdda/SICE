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

## Modelo planeado (fases 1 a 3)

Borrador para guiar el diseño; se confirma al empezar cada fase.

```
ubicaciones (id, nombre, tipo[laboratorio|oficina|bodega|otro], activo)

bienes (id, folio_interno, numero_inventario_oficial, tipo[pc|monitor|teclado|mouse|proyector|impresora|cable|otro],
        marca, modelo, numero_serie, descripcion,
        ubicacion_id → ubicaciones, asignado_a_id → bienes   -- periférico de una PC
        responsable_resguardo, estado[funciona|con_falla|fuera_de_servicio|dado_de_baja],
        fecha_adquisicion, procesador, ram_gb, disco_gb, sistema_operativo,
        motivo_baja, fecha_baja, creado_en, actualizado_en)

movimientos (id, bien_id → bienes, fecha, tipo[alta|traslado|cambio_estado|baja|asignacion],
             ubicacion_origen_id, ubicacion_destino_id, estado_anterior, estado_nuevo,
             responsable, observaciones, usuario_id)          -- historial del equipo

fallas (id, folio, bien_id, fecha_reporte, reportado_por, descripcion,
        tipo[hardware|software|virus|red|mal_uso|otro], causa[desgaste|electrica|mal_uso|virus|desconocida|otra],
        prioridad[baja|media|alta], estado[abierta|en_proceso|resuelta], fecha_cierre, solucion, usuario_id)

mantenimientos (id, bien_id, falla_id NULL, fecha, tipo[limpieza|formateo|instalacion|reparacion|antivirus|otro],
                descripcion, realizado_por, usuario_id)

prestamos (id, bien_id, solicitante, area, fecha_salida, fecha_compromiso, fecha_devolucion,
           estado_entrega, estado_devolucion, observaciones, usuario_id)
```

Diferencia entre `movimientos` y `auditoria`: `movimientos` es el **historial del equipo** (lo que le pasó físicamente y se muestra en su ficha); `auditoria` es el **registro técnico** de quién cambió qué dato en el sistema.
