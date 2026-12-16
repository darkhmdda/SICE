# SICE: instrucciones para Claude

Sistema de inventario del CECyTEM Senguio. Flask + SQLite, funciona sin internet. Todo en español.

## Antes de empezar
- Leer `docs/plan-de-fases.md` (fase actual) y `docs/guia-desarrollo.md` (convenciones).
- Las decisiones de `docs/decisiones/` son reglas: no contradecirlas sin escribir una decisión nueva.

## Reglas clave
- Cambios de estructura de la base **solo** con una nueva `sice/migraciones/NNNN_….sql`; nunca editar una existente.
- Nunca borrar registros importantes: desactivar o dar de baja.
- Cada vista que modifica datos llama a `registrar()` y hace un solo `commit()`.
- Las vistas piden permisos (`@permiso_requerido`); los permisos se definen en `sice/permisos.py`.
- Todo formulario POST lleva `{{ campo_csrf() }}`.
- Nada de CDN: las librerías de interfaz van en `sice/static/vendor/`.

## Documentación obligatoria
Un cambio no está terminado sin su documentación. Seguir la tabla de «Documentación» en `docs/guia-desarrollo.md`: CHANGELOG, manual de usuario (`docs/manual/`), base-de-datos, modulos/, decisiones/, plan-de-fases, fases/fase-N, requerimientos y pendientes-validacion, según aplique.

## Comandos
- Pruebas: `pytest` (deben pasar todas antes de hacer commit).
- Ejecutar: `python run.py --debug`.
