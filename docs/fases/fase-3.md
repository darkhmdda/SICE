# Fase 3 · Préstamos y tablero de pendientes

**Versión:** 0.4.0 · **Fecha:** 2026-12-16 · **Estado:** ✅ terminada (se entregó junto con la fase 4)

## Objetivo

Saber siempre quién tiene cada proyector, cable o laptop prestados y cuándo los regresa (problema 2), y reunir en la pantalla de inicio todo lo que necesita atención. Con esta fase se completa el MVP para el piloto en el plantel.

## Qué se hizo

| Elemento | Archivos |
|---|---|
| Migración 0004: préstamos y sus equipos | `sice/migraciones/0004_prestamos.sql` |
| Préstamos: lista, nuevo, detalle, vale, devolución, prórroga y cancelación | `sice/prestamos.py`, `sice/templates/prestamos/` |
| Devolución con falla → reporte automático | `fallas.crear_falla()` (extraída de la vista de reporte) |
| Inventario: «Prestado», filtro, ficha, botón Prestar y bloqueo de baja | `sice/inventario.py`, `sice/templates/inventario/` |
| Tablero de pendientes | `sice/inicio.py`, `sice/templates/inicio.html` |
| Menú con sección resaltada, desplegable de administración y avisos | `sice/templates/base.html`, `sice/__init__.py` (`seccion_actual`, `avisos_del_menu`), `sice/static/css/sice.css` |
| Ícono propio (favicon) | `sice/static/img/`, `sice/static/favicon.ico` |
| Pruebas | `tests/test_prestamos.py` (13) y menú/ícono en `tests/test_respaldos.py` |

Documentación: [préstamos](../modulos/prestamos.md), [base de datos](../base-de-datos.md#prestamos-0004), [usuarios y roles](../modulos/usuarios-y-roles.md) y [decisión 0012](../decisiones/0012-prestamos-con-varios-equipos.md).

## Decisiones tomadas en esta fase

- **Un vale con varios equipos**, que se devuelven por separado ([0012](../decisiones/0012-prestamos-con-varios-equipos.md)).
- **La base impide prestar dos veces el mismo equipo**, no solo el código (índice único parcial).
- **Se prestan equipos «con falla»** (con aviso), pero no los que están fuera de servicio.
- **Fecha de devolución con hora**, porque en la escuela muchos préstamos son por unas horas. La sugerida es hoy a las 15:00 (supuesto).
- **Cancelar solo si no se devolvió nada**: después, lo correcto es registrar la devolución.
- **La oficina registra préstamos** (supuesto, pregunta 7).

## Mejoras visuales pedidas durante la fase

- **Menú resaltado:**
  - La sección actual se ve con fondo claro y una línea blanca abajo (`aria-current="page"`).
  - La importación cuenta como parte de Inventario.
  - Ubicaciones, Usuarios, Registro de cambios y Respaldos van en «Administración ▾», para que el menú quepa en pantallas de 1280 px.
- **Ícono de la pestaña:**
  - Antes aparecía el de otro proyecto. El SICE no tenía ícono, el navegador pedía `/favicon.ico` y usaba el que tenía guardado para `127.0.0.1:5000`, que también era el puerto del otro proyecto.
  - Ahora hay un ícono propio, con `?v=versión` para que el navegador no use uno guardado.
  - El primer diseño se veía irregular: la cinta estaba descentrada y las caras no eran simétricas. En la v0.5.0 se rediseñó: se probaron cuatro opciones y el encargado eligió una caja blanca en perspectiva con geometría simétrica (tres caras con distinto tono y cinta en la tapa).
  - El ícono se dibuja en `sice.svg`. De ahí salen `sice.ico` y los PNG; los tamaños de 16 a 32 px marcan más la cinta.
  - En la fase 4 el puerto cambió a 8090.

## Cómo verificarlo

1. **Inventario → un proyector → Prestar.** Agregar otro equipo (cable) con «Agregar otro equipo» y registrar.
2. **Vale para firmar:** se abre la hoja para imprimir, con las dos firmas.
3. En el inventario, los dos equipos salen como **Prestado**, y el filtro «Prestados ahora» los muestra.
4. Devolver solo el cable, «Regresó bien»: el préstamo sigue activo. Devolver el proyector como «Regresó con falla» con una observación: se crea la falla y el préstamo se cierra.
5. Prestar algo con fecha de devolución de dentro de unos minutos. Al pasar esa hora, el tablero y el menú muestran el préstamo vencido.
6. Intentar dar de baja un equipo prestado: lo impide.
7. `pytest` → todas las pruebas pasan.

## Pendiente o pospuesto

- Confirmar con el plantel cómo se presta hoy (pregunta 7), quién registra los préstamos y la hora habitual de devolución.
- Reporte de préstamos vencidos en Excel/PDF → fase 5.
- Avisos por correo o WhatsApp → no aplica sin internet; el tablero y el menú cumplen esa función.
