# Fase 6 · Extras: software, laboratorios, consumibles y nube

**Versión:** 0.7.0 · **Fecha:** 2026-12-16 · **Estado:** ✅ terminada

## Objetivo

Cubrir los problemas que quedaban del análisis: software y licencias sin documentar (8), uso del laboratorio sin bitácora (11 y 13), consumibles que se acaban sin aviso (16) y choques de horario en el laboratorio (20). También el respaldo a la nube.

## Qué se hizo

| Elemento | Archivos |
|---|---|
| Software y licencias por equipo | Migración `0006_laboratorio_software_consumibles.sql`, `sice/software.py`, `sice/templates/software/`, tarjeta en `inventario/ficha.html` |
| Reservaciones con horario semanal y sin choques | `sice/laboratorio.py`, `laboratorio/semana.html`, `reservar.html`, `reservacion.html` |
| Bitácora de uso, ligada a las fallas | `sice/laboratorio.py`, `laboratorio/bitacora*.html`, `fallas.py` y `fallas/detalle.html` («En el lugar») |
| Consumibles con existencia, mínimo y movimientos | `sice/consumibles.py`, `sice/templates/consumibles/` |
| Copia de cada respaldo a una carpeta de la nube | `sice/configuracion.py` (`copia_nube`), `sice/respaldos.py`, `respaldos/lista.html` |
| Menú «Laboratorios» y «Recursos», avisos en el inicio | `base.html`, `inicio.py`, `inicio.html`, `__init__.py` (aviso de consumibles en el menú) |
| Menú en una sola línea con más secciones | `base.html` (`navbar-expand-xl`, nombre de usuario recortado), `sice.css` |
| Pruebas | `tests/test_fase6.py` (21 pruebas) y ajustes en `test_respaldos.py` |

Documentación: [software](../modulos/software.md), [laboratorios](../modulos/laboratorio.md), [consumibles](../modulos/consumibles.md), [respaldos § nube](../modulos/respaldos-y-red.md), [base de datos](../base-de-datos.md) y [decisión 0014](../decisiones/0014-extras-de-la-fase-6.md).

## Decisiones tomadas en esta fase

- **Las reservaciones no se enciman** y la repetición semanal es todo o nada ([0014](../decisiones/0014-extras-de-la-fase-6.md)).
- **La bitácora es aparte de la reservación** y se cruza con las fallas por lugar, fecha y hora, sin columnas nuevas.
- **La existencia de un consumible solo cambia con movimientos** que no se pueden modificar ni borrar.
- **Nube = carpeta sincronizada:** el SICE sigue sin conectarse a internet.
- Permisos nuevos: `software.gestionar` y `laboratorio.administrar` (administrador); `laboratorio.usar` (todos); `consumibles.ver` y `consumibles.gestionar` (administrador y oficina).
- El menú pasa a abrirse en una sola línea desde 1200 px (antes 992 px); en pantallas de 1200 a 1399 px se ocultan los íconos del menú para que quepa todo.

## Cómo verificarlo

1. **Recursos → Software y licencias → Agregar programa** con 2 licencias. En el detalle, elegir un laboratorio con 3 computadoras y «Marcar todos»: aparece «1 de más» en el catálogo y en el inicio. Desinstalar desde la ficha de un equipo: el aviso desaparece y queda el historial.
2. **Laboratorios → Reservar** el martes de 8:00 a 10:00. Intentar otra de 9:00 a 11:00 el mismo martes: se rechaza diciendo con cuál choca. Probar «Repetir cada semana hasta» un mes después.
3. Abrir la reservación de hoy → **Registrar el uso en la bitácora**, con una incidencia. Reportar una falla de un equipo de ese laboratorio: su ficha dice qué grupo estaba.
4. Entrar como docente: puede reservar y cancelar lo suyo, pero no lo de otro docente.
5. **Recursos → Consumibles → Agregar** con existencia 3 y mínimo 1. Registrar una salida de 2: aparece el número amarillo en «Recursos» y la tarjeta en el inicio. Intentar una salida de 5: se rechaza.
6. **Administración → Respaldos y red:** escribir la carpeta de la nube (por ejemplo, dentro de la carpeta sincronizada de la oficina) y «Hacer respaldo ahora»: la copia aparece ahí.

## Revisión completa (v0.7.1)

Al terminar las fases 5 y 6 se revisó todo el programa:

| Revisión | Cómo | Resultado |
|---|---|---|
| Páginas | Todas las rutas GET, con los tres roles y 30 combinaciones de parámetros raros (páginas negativas, fechas imposibles, números gigantes, comillas) | 3 tipos de error interno, corregidos |
| Formularios | Los 62 formularios POST, con 14 valores extremos cada uno (vacío, negativo, `nan`, 3,000 caracteres, fórmulas, HTML) | 2 tipos de error interno, corregidos |
| Seguridad | Textos dentro de JavaScript, el filtro «safe», CSRF, redirecciones, inicio de sesión | Una vulnerabilidad XSS en dos avisos de confirmación, corregida; bloqueo por intentos y cabeceras de seguridad agregados |
| Velocidad | 3,000 equipos y 5,000 servicios | Todas las páginas en menos de 60 ms; el PDF del inventario completo (unas 60 hojas) en unos 4 s |

Los arreglos están en el [CHANGELOG](../../CHANGELOG.md) (versión 0.7.1) y tienen pruebas en `tests/test_fase6.py`.

## Pendiente

- Validar el horario del plantel (07:00 a 21:00, lunes a sábado) y si se reserva por horas libres o por módulos.
- Validar quién maneja los consumibles (se supuso la oficina) y si los docentes deben ver el horario de los laboratorios (hoy sí).
