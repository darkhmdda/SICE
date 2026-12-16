# Módulo: usuarios y roles

**Fase:** 0 · **Código:** `sice/auth.py`, `sice/usuarios.py`, `sice/permisos.py`, `sice/acceso.py` · **Problema:** 9

## Qué resuelve

La información no debe depender de una sola persona: cada quien entra con su usuario y todo queda registrado a su nombre. Cuando alguien deja el plantel, su cuenta se desactiva y su historial se conserva.

## Roles

| Rol | Clave | Para quién | Estado |
|---|---|---|---|
| Administrador | `admin` | El encargado del inventario | Activo |
| Oficina | `oficina` | Personal administrativo | Activo: consulta el inventario, reporta fallas, registra préstamos, maneja consumibles y usa los laboratorios |
| Docente | `docente` | Docentes que reportan fallas | Activo desde la fase 2: consulta el inventario, reporta fallas y, desde la fase 6, reserva laboratorios y llena la bitácora |

## Permisos

Las vistas piden **permisos**, no roles. La tabla de verdad está en `sice/permisos.py`.

| Permiso | Descripción | admin | oficina | docente |
|---|---|:-:|:-:|:-:|
| `usuarios.gestionar` | Crear, editar y desactivar usuarios; restablecer contraseñas | ✅ | — | — |
| `auditoria.ver` | Consultar el registro de cambios | ✅ | — | — |
| `inventario.ver` | Consultar el inventario, la ficha, el historial y los mantenimientos | ✅ | ✅ | ✅ |
| `inventario.editar` | Alta, edición, traslado, estado y baja de bienes | ✅ | — | — |
| `inventario.importar` | Importar desde Excel | ✅ | — | — |
| `ubicaciones.gestionar` | Crear, editar y desactivar ubicaciones | ✅ | — | — |
| `fallas.ver` | Consultar las fallas y su seguimiento | ✅ | ✅ | ✅ |
| `fallas.reportar` | Reportar fallas y agregar notas | ✅ | ✅ | ✅ |
| `fallas.atender` | Atender, resolver, cancelar, reabrir y cambiar prioridad | ✅ | — | — |
| `mantenimiento.registrar` | Registrar servicios de mantenimiento | ✅ | — | — |
| `mantenimiento.planear` | Crear, editar y desactivar planes de mantenimiento preventivo | ✅ | — | — |
| `inventario.etiquetas` | Imprimir etiquetas con código QR | ✅ | — | — |
| `prestamos.ver` | Consultar los préstamos y sus vales | ✅ | ✅ | — |
| `prestamos.gestionar` | Registrar préstamos, devoluciones, prórrogas y cancelaciones | ✅ | ✅ | — |
| `respaldos.gestionar` | Hacer, descargar y restaurar respaldos; configurar la red local | ✅ | — | — |
| `software.gestionar` | Alta de programas y licencias; instalarlos y desinstalarlos de los equipos | ✅ | — | — |
| `laboratorio.usar` | Ver el horario y la bitácora, reservar, registrar uso; cancelar y corregir lo propio | ✅ | ✅ | ✅ |
| `laboratorio.administrar` | Cancelar o corregir reservaciones y registros de cualquier persona | ✅ | — | — |
| `consumibles.ver` | Consultar los consumibles y sus existencias | ✅ | ✅ | — |
| `consumibles.gestionar` | Alta de consumibles; entradas, salidas y conteos | ✅ | ✅ | — |

> Que la oficina solo consulte el inventario y que solo el administrador atienda las fallas son **supuestos**: si en el plantel es distinto, basta con ajustar `PERMISOS_POR_ROL` en `sice/permisos.py`.

Los reportes no tienen un permiso propio: cada exportación pide el permiso de ver su módulo (`inventario.ver`, `fallas.ver`, `prestamos.ver`, `auditoria.ver`).

## Flujos

### Configuración inicial
1. La primera vez, cualquier página redirige a `/configuracion-inicial`.
2. Se crea el administrador (nombre, usuario y contraseña de al menos 8 caracteres).
3. Desde ese momento esa página ya no está disponible.

### Inicio de sesión
- Usuario sin distinguir mayúsculas; la contraseña sí las distingue.
- Error con mensaje único («usuario o contraseña incorrectos, o desactivado»).
- **Bloqueo por intentos (v0.7.1):** después de 5 contraseñas equivocadas para el mismo usuario desde la misma PC en 15 minutos, esa PC debe esperar 15 minutos (`INTENTOS_MAXIMOS` y `MINUTOS_BLOQUEO` en `sice/auth.py`). Se cuenta por PC para que alguien en otra máquina no pueda dejar fuera al encargado en la suya, y sin distinguir mayúsculas en el usuario. Los intentos se toman del registro de cambios (`sesion.fallida`), así que no hay tabla nueva.
- Cada intento, correcto o fallido, queda en la auditoría.
- La sesión dura 8 horas.

### Alta de usuario (administrador)
1. **Usuarios → Nuevo usuario**: nombre, usuario, rol y contraseña inicial.
2. El usuario queda con **contraseña temporal**: al entrar, el sistema lo obliga a cambiarla antes de hacer cualquier otra cosa.

### Restablecer contraseña (administrador)
- Genera una contraseña aleatoria de 10 caracteres, sin caracteres que se confundan (0/O, 1/l/I).
- Se muestra **una sola vez**, para dársela al usuario; se marca como temporal.
- El administrador no puede restablecer la suya: usa «Cambiar contraseña».

### Desactivar
- En **Editar**, desmarcar «Usuario activo». Si tenía una sesión abierta, se cierra en su siguiente clic.
- Reglas: nadie puede desactivarse ni cambiar su propio rol, y siempre debe quedar al menos un administrador activo.
- **No existe borrar**: lo impide la propia base de datos.

## Qué se registra en la auditoría

`sistema.configuracion_inicial`, `sesion.inicio`, `sesion.fallida`, `sesion.cierre`, `usuario.crear`, `usuario.editar` (solo los campos que cambiaron), `usuario.restablecer_password` y `usuario.cambiar_password`. Las contraseñas y sus hashes **nunca** se registran.

## Pruebas

`tests/test_auth.py`, `tests/test_usuarios.py`.
