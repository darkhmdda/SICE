# Plan de fases

El sistema se construye por fases. Cada fase termina con algo que **funciona y se puede probar**. La versión mínima útil (MVP) son las fases 0 a 3; con ella se hace el piloto en el plantel.

Estados: ✅ terminada · 🚧 en curso · ⏳ pendiente

| Fase | Nombre | Problemas | Estado |
|---|---|---|---|
| 0 | Cimientos | 9 | ✅ v0.1.0 |
| 1 | Inventario de equipos | 4, 5, 10, 18, 19 | ✅ v0.2.0 |
| 2 | Fallas y mantenimiento | 1, 3, 7, 13, 17 | ✅ v0.3.0 |
| 3 | Préstamos y tablero de pendientes | 2 | ✅ v0.4.0 |
| 4 | Instalador de Windows, red local y respaldos | 12 | ✅ v0.5.0 |
| 5 | Reportes, etiquetas QR y prevención | 6, 14, 15, 17, 19, 21 | ✅ v0.6.0 |
| 6 | Extras: software, laboratorios, consumibles y nube | 8, 11, 13, 16, 20 | ✅ v0.7.0 |

Los números de problema se refieren a la tabla de [requerimientos](requerimientos.md#problemas-detectados).

---

## Fase 0 · Cimientos ✅

**Objetivo:** dejar la base sobre la que se construye todo, para que lo crítico (seguridad, auditoría y estructura de datos) no se tenga que rehacer después.

- [x] Proyecto Flask con fábrica de aplicación y blueprints.
- [x] SQLite con migraciones numeradas y modo WAL.
- [x] Configuración inicial (crear al primer administrador).
- [x] Inicio de sesión, roles y permisos.
- [x] Administración de usuarios: alta, edición, desactivación y contraseña temporal.
- [x] Registro de auditoría desde el primer día, que no se puede modificar ni borrar.
- [x] Protección CSRF.
- [x] Bootstrap e íconos locales (sin CDN).
- [x] Pruebas automáticas.
- [x] Documentación inicial.
- [ ] Validación en el plantel. **Se pospuso**: se trabaja con supuestos ([pendientes de validar](pendientes-validacion.md)).

Detalle: [fases/fase-0.md](fases/fase-0.md)

## Fase 1 · Inventario de equipos ✅

**Objetivo:** tener el inventario real dentro del sistema.

- [x] Catálogo de **ubicaciones** (laboratorios, oficinas, aulas, bodega).
- [x] **Bienes:** PCs, periféricos, proyectores y otros, en una sola tabla con campo de tipo.
  - [x] Número de inventario oficial (único) y responsable del resguardo (problema 5).
  - [x] Estado: funciona / con falla / fuera de servicio / dado de baja.
  - [x] Fecha de adquisición y especificaciones técnicas (problema 19).
  - [x] Periféricos asignados a una PC, que viajan con ella.
- [x] Búsqueda y filtros por ubicación, tipo y estado.
- [x] **Traslados** con fecha, responsable e historial (problema 18).
- [x] **Bajas** definitivas con motivo y fecha, sin borrar nada (problema 10).
- [x] Historial de movimientos en la ficha de cada bien.
- [x] **Importación desde Excel** con plantilla propia, encabezados alternativos, vista previa y todo o nada.
- [x] «Guardar y capturar otro igual» y «Duplicar», para laboratorios con equipos iguales.
- [x] Tablero con resumen por estado y por ubicación.
- [x] Permisos: `inventario.ver`, `inventario.editar`, `inventario.importar` y `ubicaciones.gestionar`.
- [x] **Prueba temprana del `.exe`**: script de PyInstaller y revisión automática en Windows (GitHub Actions).
- [ ] Prueba en una PC real del plantel (pendiente; el `.exe` ya se puede descargar de GitHub Actions).

Detalle: [fases/fase-1.md](fases/fase-1.md)

## Fase 2 · Fallas y mantenimiento ✅

- [x] Reportes de falla con folio anual (`F-2027-0001`), equipo, tipo, descripción, quién la vio, grupo, prioridad y causa probable.
- [x] Estados abierta → en proceso → resuelta / cancelada, y reabrir; seguimiento con notas.
- [x] Lista de pendientes por prioridad y antigüedad, con marca de **atrasadas**.
- [x] El reporte empeora el estado del equipo; al resolver se elige cómo quedó ([decisión 0010](decisiones/0010-fallas-cambian-estado-del-equipo.md)).
- [x] Causa obligatoria al resolver, incluidas «mal uso» (problema 13) y «eléctrica» (problema 17).
- [x] Mantenimiento: servicios de un equipo o de **todo un laboratorio**, y registro automático al resolver una falla (problema 7).
- [x] La baja de un equipo cancela sus fallas pendientes.
- [x] Rol **docente** habilitado (consulta y reporta).
- [x] Tablero con las fallas pendientes.

Detalle: [fases/fase-2.md](fases/fase-2.md)

## Fase 3 · Préstamos y tablero ✅

- [x] Préstamos con vale (folio `P-2027-0001`): qué se presta, a quién, salida, fecha comprometida y devolución ([decisión 0012](decisiones/0012-prestamos-con-varios-equipos.md)).
- [x] Varios equipos por vale; devolución por equipo; si regresa con falla se crea el reporte.
- [x] Vale imprimible para firmar; prórroga y cancelación con motivo.
- [x] Alerta de préstamos vencidos (lista, tablero, menú y ficha del equipo).
- [x] Tablero de inicio con pendientes: fallas, préstamos vencidos o que vencen hoy, y equipos fuera de servicio.
- [x] Menú con la sección actual resaltada y avisos en rojo; ícono propio del SICE.
- **Fin del MVP → piloto en el plantel.**

Detalle: [fases/fase-3.md](fases/fase-3.md)

## Fase 4 · Instalador, red local y respaldos ✅

- [x] Empaquetado con PyInstaller e instalador con Inno Setup (probado en Windows en cada push).
- [x] **El servidor corre en segundo plano** con ícono junto al reloj, independiente de la ventana ([0007](decisiones/0007-servidor-en-segundo-plano.md)).
- [x] Ventana: Edge o Chrome en modo aplicación, o el navegador ([0011](decisiones/0011-instalacion-windows.md); reemplaza a pywebview).
- [x] Modo red local: escuchar en `0.0.0.0` y mostrar o copiar la dirección para las demás PCs; regla del Firewall.
- [x] Carpeta de datos en `C:\ProgramData\SICE`; configuración por PC en `sice.ini`; puerto 8090.
- [x] Respaldo automático diario con `sqlite3.backup`, copia a USB, conservar los N más recientes; descargar y restaurar.
- [x] Respaldo automático antes de aplicar migraciones.
- [x] `iniciar.bat`: menú para probar el proyecto desde el código.

Detalle: [fases/fase-4.md](fases/fase-4.md)

## Fase 5 · Reportes, QR y prevención ✅

- [x] Exportar a Excel (`openpyxl`) y PDF (`fpdf2`) **cada lista con sus filtros**: inventario (por laboratorio, con firmas), fallas, préstamos, mantenimiento y preventivo pendiente.
- [x] Etiquetas imprimibles con folio y código QR (`qrcode`) que abre la ficha desde el celular (problema 6).
- [x] Estadísticas: fallas por tipo, causa y ubicación, equipos con más fallas, tiempo de atención, fuera de servicio, antigüedad y más viejos (problemas 17 y 21).
- [x] Computadoras que no cumplen una RAM o un disco mínimos (problema 19).
- [x] Calendario de mantenimiento preventivo con recordatorios en el tablero y el menú (problema 15).
- [x] Última actualización del antivirus por equipo y plan para actualizarlo por USB (problema 14).
- [x] Correcciones de la prueba de la 0.5.0: ícono nítido en la barra de tareas, menú fijo arriba, tablas que no se parten y equipos importados con falla que no aparecían en Fallas.

## Fase 6 · Extras: software, laboratorios, consumibles y nube ✅

- [x] Software y licencias por equipo o por laboratorio, con avisos de licencias de más y por vencer (problema 8).
- [x] Bitácora de uso del laboratorio por grupo y horario, ligada a las fallas (problemas 11 y 13).
- [x] Reservación del laboratorio con horario semanal, sin choques y repetición semanal (problema 20).
- [x] Consumibles con existencia mínima, movimientos y aviso (problema 16).
- [x] Respaldo a la nube mediante una carpeta sincronizada.
- [x] Revisión completa del programa (v0.7.1): errores con datos extremos, seguridad y velocidad.
- [x] Protección contra cortes de luz y licencia propietaria (v0.8.0): [decisión 0015](decisiones/0015-cortes-de-luz.md).
- [x] La importación asigna periféricos; hojas impresas de una falla y de un equipo; firma gratuita del programa (v0.9.0): [decisión 0016](decisiones/0016-firma-autofirmada.md).
- [x] Manual de usuario en el repositorio y dentro del programa; documentación completa en Word (v0.10.0): [decisión 0017](decisiones/0017-manual-y-documentacion-word.md).
- [x] «Salir» apaga el SICE por completo (v0.10.1, v0.10.2 y v0.11.0: cuadro en su propio hilo y botón «Detener el SICE») y submenú «Configuración» en el ícono junto al reloj (v0.10.1): [decisión 0018](decisiones/0018-configuracion-desde-el-icono.md).
- [x] Todas las pantallas adaptadas al celular (tablas como tarjetas) y botones Atrás, Adelante y Recargar (v0.11.0; debajo de la barra, menú más holgado en v0.11.1; bajo el logo y ventana maximizada en v0.11.2; revisión de todas las pantallas en 8 anchos y botones en las páginas para imprimir en v0.11.3; menú también en etiquetas, hojas y vale en v0.11.4): [decisión 0019](decisiones/0019-celular-y-navegacion.md).

Detalle: [fases/fase-6.md](fases/fase-6.md)
