# Fase 0 · Cimientos

**Versión:** 0.1.0 · **Fecha:** 2026-12-16 · **Estado:** ✅ terminada (sin la validación en el plantel, que se pospuso)

## Objetivo

Dejar lista la base que usan todos los módulos: estructura del proyecto, base de datos con migraciones, seguridad (login, roles, CSRF) y auditoría. Así lo crítico no se tiene que reconstruir más adelante.

## Qué se hizo

| Elemento | Archivos |
|---|---|
| Fábrica de la aplicación y configuración | `sice/__init__.py` |
| Conexión SQLite (WAL, llaves foráneas) y migraciones | `sice/db.py`, `sice/migraciones/0001_usuarios_y_auditoria.sql` |
| Configuración inicial, login, logout y cambio de contraseña | `sice/auth.py`, `sice/templates/auth/` |
| Roles y permisos | `sice/permisos.py`, `sice/acceso.py` |
| Administración de usuarios | `sice/usuarios.py`, `sice/templates/usuarios/` |
| Auditoría y su pantalla | `sice/auditoria.py`, `sice/templates/auditoria/` |
| Protección CSRF | `sice/csrf.py` |
| Interfaz base y tablero | `sice/templates/base.html`, `sice/inicio.py`, `sice/static/` |
| Servidor | `run.py` (waitress o `--debug`) |
| Pruebas | `tests/` (26 pruebas) |
| Documentación | `README.md`, `CHANGELOG.md`, `docs/` |

## Ajustes respecto al análisis original

1. **Usuarios, roles y auditoría se adelantaron** del módulo 5 a la fase 0 ([decisión 0006](../decisiones/0006-auditoria-desde-el-inicio.md)).
2. **Un solo servidor HTTP** abre la base de datos; nunca se comparte por red ([0002](../decisiones/0002-un-solo-servidor-http.md)).
3. **El servidor quedará en segundo plano**, independiente de la ventana ([0007](../decisiones/0007-servidor-en-segundo-plano.md)). Se implementa en la fase 4.
4. **Sin ORM**: SQL directo con migraciones propias ([0003](../decisiones/0003-sqlite-sin-orm-con-migraciones.md)).
5. **Nunca borrar**: lo hacen cumplir triggers en la base ([0005](../decisiones/0005-nunca-borrar.md)).

## Cómo verificarlo

1. Instalar y ejecutar según la [guía de desarrollo](../guia-desarrollo.md).
2. Abrir http://127.0.0.1:5000 → aparece **Configuración inicial**. Crear el administrador.
3. Iniciar sesión → aparece el **tablero** con los módulos próximos.
4. **Usuarios → Nuevo usuario** (rol Oficina). Cerrar sesión y entrar con ese usuario: el sistema obliga a cambiar la contraseña, y después no aparecen los menús de Usuarios ni Registro de cambios.
5. Volver como administrador → **Registro de cambios**: aparecen todos los pasos anteriores con fecha, usuario e IP.
6. Desconectar internet y recargar: los estilos e íconos se siguen viendo.
7. `pytest` → 26 pruebas pasan.

## Pendiente o pospuesto

- **Validación en el plantel** (preguntas y Excel real) → [pendientes-validacion.md](../pendientes-validacion.md).
- ~~Bloqueo temporal tras varios intentos de login fallidos~~ → hecho en la v0.7.1.
- ~~Respaldo antes de migrar~~ → hecho en la fase 4.

## Siguiente: fase 1 · Inventario

Ver el [plan de fases](../plan-de-fases.md#fase-1--inventario-de-equipos-).
