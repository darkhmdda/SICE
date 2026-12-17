# Decisiones técnicas

Cada decisión importante se escribe en un archivo corto para que, meses después (o alguien más), se entienda **por qué** el sistema es como es.

Formato de cada archivo: **Contexto → Decisión → Consecuencias**, con fecha y estado (*aceptada*, *reemplazada por NNNN*). Una decisión no se edita para cambiarla: se escribe una nueva que la reemplaza.

| # | Decisión | Estado |
|---|---|---|
| [0001](0001-web-local-flask-sqlite.md) | Aplicación web local con Flask y SQLite, empaquetada para Windows | Aceptada |
| [0002](0002-un-solo-servidor-http.md) | Un solo servidor HTTP abre la base; nunca compartir el `.db` por red | Aceptada |
| [0003](0003-sqlite-sin-orm-con-migraciones.md) | SQL directo, sin ORM, con migraciones numeradas | Aceptada |
| [0004](0004-recursos-locales-sin-cdn.md) | Todos los recursos de la interfaz dentro del proyecto, sin CDN | Aceptada |
| [0005](0005-nunca-borrar.md) | Los registros importantes nunca se borran | Aceptada |
| [0006](0006-auditoria-desde-el-inicio.md) | Usuarios, roles y auditoría desde la fase 0 | Aceptada |
| [0007](0007-servidor-en-segundo-plano.md) | El servidor corre en segundo plano, independiente de la ventana | Aceptada; implementada en la fase 4 (ajustada por la 0011) |
| [0008](0008-paginas-en-servidor.md) | Páginas generadas en el servidor, sin framework de JavaScript | Aceptada |
| [0009](0009-importacion-todo-o-nada.md) | Importación desde Excel de todo o nada, con vista previa | Aceptada |
| [0010](0010-fallas-cambian-estado-del-equipo.md) | Las fallas cambian el estado del equipo, pero un reporte nunca lo mejora | Aceptada |
| [0011](0011-instalacion-windows.md) | Instalación en Windows: ventana de Edge, datos en ProgramData, sice.ini y puerto 8090 | Aceptada |
| [0012](0012-prestamos-con-varios-equipos.md) | Un préstamo agrupa varios equipos que se devuelven por separado | Aceptada |
| [0013](0013-preventivo-calculado.md) | El preventivo se calcula con los servicios registrados; las etiquetas usan una dirección corta | Aceptada |
| [0014](0014-extras-de-la-fase-6.md) | Reservaciones sin choques, bitácora ligada a las fallas, existencias por movimientos y nube por carpeta sincronizada | Aceptada |
| [0015](0015-cortes-de-luz.md) | Cortes de luz: guardado en disco al instante, archivos sin medias tintas, revisión al arrancar, modo de recuperación y borradores | Aceptada |
| [0016](0016-firma-autofirmada.md) | Firma del programa con un certificado propio y gratuito; las PCs del plantel confían en él una vez | Aceptada |
| [0017](0017-manual-y-documentacion-word.md) | Manual de usuario en Markdown, dentro del programa y en Word, con un lector propio | Aceptada |
| [0018](0018-configuracion-desde-el-icono.md) | Configuración desde el ícono y apagado completo con «Salir» | Aceptada |
| [0019](0019-celular-y-navegacion.md) | Pantallas para celular (tablas como tarjetas) y botones de navegación | Aceptada |
