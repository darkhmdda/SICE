# Requerimientos

Resumen del documento *«Análisis de problemas – Sistema de inventario CECyTEM Senguio»* (15/12/2026), con la trazabilidad de cada problema a su módulo y fase. Si algo cambia tras la [validación en el plantel](pendientes-validacion.md), se actualiza aquí.

## Contexto observado en el plantel

| Aspecto | Lo observado | Implicación |
|---|---|---|
| Internet | Los laboratorios no tienen internet. En las oficinas probablemente sí (por confirmar). | El sistema funciona sin internet. Las librerías van dentro del proyecto. El internet solo se usa para extras (respaldo en la nube). |
| Usuarios | Varias PCs de oficina. No se instala en laboratorios. | Una sola base de datos compartida. Las fallas de laboratorio se registran desde la oficina. |
| Control actual | En papel, quizá también en Excel. | Importar desde Excel la primera vez. Exportar a Excel y PDF. |
| Problemas vistos | Equipos fallando, cosas que se pierden y fallas sin atender. | Son los módulos prioritarios. |

## Problemas detectados

**Origen:** O = observado en el plantel · V = común en planteles públicos, por validar.

| # | Problema | Origen | Solución en el sistema | Módulo | Fase | Estado |
|---|---|---|---|---|---|---|
| 1 | Equipos que no encienden, lentos, con virus o sin programas | O | Estado del equipo e historial de mantenimiento | Fallas / Mantenimiento | 2 | ✅ |
| 2 | Periféricos y proyectores que se pierden sin saber quién | O | Préstamos con responsable; periféricos asignados a cada PC | Préstamos / Inventario | 3 (y 1) | ✅ |
| 3 | Fallas que tardan o nunca se atienden | O | Reportes con folio, prioridad y estado; lista de pendientes | Fallas | 2 | ✅ |
| 4 | Control en papel o en Excel suelto | O | Inventario digital con búsqueda, filtros y exportación | Inventario / Reportes | 1, 5 | ✅ (exportación: fase 5) |
| 5 | Inventario que no coincide con el número oficial o los resguardos | V | Número oficial y responsable del resguardo | Inventario | 1 | ✅ |
| 6 | Equipos sin etiqueta | V | Etiquetas con folio y QR | Reportes | 5 | ⏳ |
| 7 | No se sabe qué se le hizo a cada equipo ni qué tan viejo es | V | Historial por equipo y fecha de adquisición | Inventario / Mantenimiento | 1, 2 | ✅ |
| 8 | Software y licencias sin documentar | V | Lista de software por equipo | Extras | 6 | ⏳ |
| 9 | La información vive en una sola persona | V | Usuarios con roles y todo registrado | Usuarios / Auditoría | 0 | ✅ |
| 10 | Bajas sin documentar | V | Estado «dado de baja» con motivo, sin borrar | Inventario | 1 | ✅ |
| 11 | Uso del laboratorio sin bitácora | V | Bitácora por grupo y horario | Extras | 6 | ⏳ |
| 12 | Si la PC del sistema falla, se pierden los registros | V | Respaldo automático a USB o carpeta | Respaldos | 4 | ✅ |
| 13 | Alumnos que desconfiguran o maltratan equipos | V | Falla tipo «mal uso» ligada a la bitácora | Fallas / Extras | 2, 6 | 🚧 Causa «mal uso» y grupo ✅; bitácora en fase 6 |
| 14 | Virus por USB y antivirus sin actualizar | V | Fecha de la última actualización del antivirus y recordatorio | Mantenimiento | 5 | 🚧 Servicio «actualización de antivirus» ✅; recordatorio en fase 5 |
| 15 | Sin mantenimiento preventivo | V | Calendario preventivo con recordatorios | Mantenimiento | 5 | ⏳ |
| 16 | No se sabe qué consumibles quedan | V | Existencia mínima y aviso | Extras | 6 | ⏳ |
| 17 | Variaciones de voltaje y apagones | V | Causa de la falla («eléctrica») y estadística | Fallas / Reportes | 2, 5 | 🚧 Causa «eléctrica» ✅; estadística en fase 5 |
| 18 | Equipos que se cambian de área sin avisar | V | Traslados con historial de ubicaciones | Inventario | 1 | ✅ |
| 19 | Equipos sin capacidad para el software de la carrera | V | Especificaciones y reporte de los que no cumplen | Inventario / Reportes | 1, 5 | 🚧 Especificaciones ✅; reporte en fase 5 |
| 20 | Choques de horario en el laboratorio | V | Reservación por grupo y horario | Extras | 6 | ⏳ |
| 21 | Falta de datos para justificar compras | V | Estadísticas de fallas y equipos | Reportes | 5 | ⏳ |

## Módulos funcionales (por prioridad)

1. **Inventario de equipos**: problemas 4, 5, 10, 18 y 19. ✅ Fase 1.
2. **Reportes de falla**: problemas 1 y 3. ✅ Fase 2.
3. **Mantenimiento**: problemas 1, 7, 14 y 15. ✅ Registro en la fase 2; preventivo en la fase 5.
4. **Préstamos**: problema 2. ✅ Fase 3.
5. **Usuarios y roles**: problema 9. *Se adelantó a la fase 0* ([decisión 0006](decisiones/0006-auditoria-desde-el-inicio.md)).
6. **Reportes y exportación**: problemas 4, 6, 17 y 21.
7. **Extras opcionales**: problemas 8, 11, 13, 16 y 20.

## Requisitos no funcionales

| Requisito | Cómo se cumple | Estado |
|---|---|---|
| Funciona sin internet, con todo incluido | Bootstrap, íconos y JS dentro de `sice/static/vendor/` ([0004](decisiones/0004-recursos-locales-sin-cdn.md)) | ✅ |
| Instalador sencillo para Windows | PyInstaller + Inno Setup ([empaquetado](empaquetado.md)) | ✅ |
| Varias PCs a la vez con red local | Una PC es el servidor y las demás usan el navegador ([0002](decisiones/0002-un-solo-servidor-http.md)) | ✅ Opción del instalador, del ícono del reloj y de la página de respaldos |
| Respaldo automático y restauración | `sqlite3.backup` diario, antes de migrar y copia a USB ([respaldos](modulos/respaldos-y-red.md)) | ✅ |
| Español, simple y rápido en equipos modestos | Páginas generadas en el servidor, sin frameworks pesados de JS ([0008](decisiones/0008-paginas-en-servidor.md)) | ✅ |
| Contraseña y registro de quién hizo cada cambio | Login, roles y auditoría | ✅ |
