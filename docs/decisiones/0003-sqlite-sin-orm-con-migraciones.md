# 0003 · SQL directo sin ORM, con migraciones numeradas

**Fecha:** 2026-12-16 · **Estado:** aceptada

## Contexto
Un ORM (SQLAlchemy) con Alembic resuelve las migraciones, pero agrega dos dependencias grandes, más tamaño al ejecutable y una capa que hay que aprender y depurar. El sistema tiene pocas tablas y una sola base de datos (SQLite).

## Decisión
- Módulo `sqlite3` de Python con consultas SQL **parametrizadas** (`?`).
- Migraciones como archivos `.sql` numerados (`0001_…`), aplicados al arrancar; la versión se guarda en `PRAGMA user_version`.
- Una migración publicada no se edita nunca.

## Consecuencias
- El SQL está a la vista: fácil de entender, de explicar en la documentación y de depurar.
- Cero dependencias extra y un ejecutable más pequeño.
- Las instalaciones viejas se actualizan solas al abrir una versión nueva.
- Cambios complejos en SQLite (quitar columnas o cambiar un `CHECK`) requieren reconstruir la tabla dentro de la migración. Por eso el rol `docente` ya se incluyó en el `CHECK` desde la 0001.
