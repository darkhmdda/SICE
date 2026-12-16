# Fase 1 · Inventario de equipos

**Versión:** 0.2.0 · **Fecha:** 2026-12-16 · **Estado:** ✅ terminada (falta probar el `.exe` en una PC real del plantel)

## Objetivo

Meter el inventario real al sistema: ubicaciones, bienes con su número oficial y resguardo, traslados, estados, bajas e historial, e importar lo que hoy esté en Excel.

## Qué se hizo

| Elemento | Archivos |
|---|---|
| Migración 0002: ubicaciones, bienes y movimientos | `sice/migraciones/0002_inventario.sql` |
| Catálogos (tipos, estados, motivos de baja, folio) | `sice/catalogos.py` |
| Ubicaciones | `sice/ubicaciones.py`, `sice/templates/ubicaciones/` |
| Inventario: lista, ficha, alta, edición, traslado, estado y baja | `sice/inventario.py`, `sice/templates/inventario/` |
| Importación desde Excel | `sice/importacion.py`, `sice/templates/inventario/importar*.html` |
| Tablero con resumen | `sice/inicio.py`, `sice/templates/inicio.html` |
| Permisos nuevos | `sice/permisos.py` |
| Auditoría: acciones nuevas y filtro por registro | `sice/auditoria.py` |
| Macros de plantilla (paginación, estado) | `sice/templates/_macros.html` |
| Empaquetado (prueba temprana) | `empaquetado/construir.py`, `.github/workflows/windows.yml` |
| Pruebas | `tests/test_inventario.py`, `tests/test_importacion.py` (71 pruebas en total) |

Documentación: [módulo de inventario](../modulos/inventario.md), [empaquetado](../empaquetado.md), [base de datos](../base-de-datos.md) y [decisión 0009](../decisiones/0009-importacion-todo-o-nada.md).

## Decisiones tomadas en esta fase

- **Una tabla `bienes` con campo de tipo**, validado en el código (no con CHECK) para agregar tipos sin migración.
- **El folio `EQ-00042` se deriva del id**: no se guarda, no se puede duplicar y no requiere contador.
- **Ubicación y estado solo cambian con acciones propias** (Trasladar, Cambiar estado, Dar de baja), nunca con «Editar», para que siempre quede movimiento.
- **Los periféricos viajan con su PC** y siempre están en su misma ubicación.
- **La baja es definitiva**, y lo hace cumplir un trigger.
- **Importación de todo o nada**, con vista previa ([0009](../decisiones/0009-importacion-todo-o-nada.md)).
- **Rol oficina: solo consulta** el inventario (supuesto; ver [pendientes](../pendientes-validacion.md)).
- **El `.exe` guarda sus datos en `datos/` junto a él** (provisional hasta el instalador de la fase 4).

## Hallazgos durante la prueba

- Al probar con un Excel «del estilo del plantel», el encabezado **«No. de Inventario»** no se reconocía. Se agregaron más variantes de encabezados y pruebas para cada una.
- Un archivo que no es Excel provocaba un error 500. Ahora muestra «No se pudo leer el archivo».

## Cómo verificarlo

1. `python run.py --debug` y entrar como administrador.
2. **Inventario → Importar desde Excel** → descargar la plantilla, llenar 3 o 4 filas (o usar un Excel propio con un título arriba) → subir. Revisar la vista previa y confirmar.
3. Abrir la ficha de un monitor → **Editar** → «Pertenece a una computadora» → elegir una PC. El monitor se mueve a la ubicación de la PC.
4. En la ficha de esa PC → **Trasladar** a otra ubicación: el monitor se mueve con ella, y los dos historiales lo muestran.
5. **Cambiar estado** a «Con falla»: el tablero de Inicio lo cuenta.
6. **Dar de baja** con motivo: desaparece de la lista normal, aparece con el filtro «Dado de baja» y su ficha conserva el historial.
7. Entrar con un usuario de rol Oficina: puede ver el inventario y las fichas, pero no ve los botones de edición (y las rutas de edición responden 403).
8. `pytest` → 71 pruebas pasan.
9. En GitHub, pestaña *Actions*: la revisión «Pruebas y ejecutable de Windows» en verde y el artefacto **SICE-windows-prueba** descargable.

## Pendiente o pospuesto

- Probar el `.exe` en una PC real del plantel ([empaquetado](../empaquetado.md#probarlo-en-una-pc-del-plantel)).
- Ajustar la importación cuando se tenga el formato real.
- La importación no asigna periféricos a computadoras.
- Exportar el inventario a Excel o PDF, etiquetas QR y reporte de especificaciones contra lo que pide cada carrera → fase 5.

## Siguiente: fase 2 · Fallas y mantenimiento

Ver el [plan de fases](../plan-de-fases.md#fase-2--fallas-y-mantenimiento-).
