# Documentación del SICE

Índice de toda la documentación del proyecto. Se mantiene al día con el código: un cambio no está terminado hasta que su documentación también lo está (ver [Guía de desarrollo § Documentación](guia-desarrollo.md#documentación)).

## Manual de usuario
- [Manual de usuario](manual/README.md): cómo usar el SICE, paso a paso. Es el mismo que se abre en el programa con el botón «Ayuda».
- Toda esta documentación también se publica en **Word** en cada versión, en Releases (`SICE-documentacion-X.Y.Z.docx`). Ver [empaquetado](empaquetado.md#documentación-en-word).

## Visión general
- [Plan de fases](plan-de-fases.md): las 7 fases, qué incluye cada una y su estado.
- [Requerimientos](requerimientos.md): contexto del plantel, los 21 problemas, los módulos, los requisitos no funcionales y la trazabilidad problema → módulo → fase.
- [Pendientes de validar](pendientes-validacion.md): preguntas para el plantel y supuestos con los que trabajamos mientras tanto.

## Técnica
- [Arquitectura](arquitectura.md): componentes, flujo de una petición, carpetas y despliegue.
- [Base de datos](base-de-datos.md): tablas actuales, migraciones y modelo planeado.
- [Guía de desarrollo](guia-desarrollo.md): instalación, pruebas, convenciones y cómo agregar módulos.
- [Empaquetado para Windows](empaquetado.md): generar el `.exe`, probarlo y la revisión automática en Windows.
- [Decisiones técnicas](decisiones/README.md): registro de cada decisión y su porqué.

## Módulos
- [Inventario de equipos](modulos/inventario.md) (incluye ubicaciones e importación desde Excel)
- [Reportes de falla](modulos/fallas.md)
- [Mantenimiento](modulos/mantenimiento.md) (incluye el preventivo)
- [Préstamos](modulos/prestamos.md)
- [Reportes, estadísticas y etiquetas QR](modulos/reportes.md)
- [Software y licencias](modulos/software.md)
- [Laboratorios: reservaciones y bitácora de uso](modulos/laboratorio.md)
- [Consumibles](modulos/consumibles.md)
- [Respaldos, red local y programa de Windows](modulos/respaldos-y-red.md)
- [Usuarios y roles](modulos/usuarios-y-roles.md)
- [Registro de cambios (auditoría)](modulos/auditoria.md)
- [Manual de usuario dentro del programa](modulos/manual.md)

## Bitácora por fase
- [Fase 0: cimientos](fases/fase-0.md)
- [Fase 1: inventario de equipos](fases/fase-1.md)
- [Fase 2: fallas y mantenimiento](fases/fase-2.md)
- [Fase 3: préstamos y tablero](fases/fase-3.md)
- [Fase 4: instalador, red local y respaldos](fases/fase-4.md)
- [Fase 5: reportes, QR y prevención](fases/fase-5.md)
- [Fase 6: software, laboratorios, consumibles y nube](fases/fase-6.md)

## Historial
- [CHANGELOG](../CHANGELOG.md): cambios por versión.
