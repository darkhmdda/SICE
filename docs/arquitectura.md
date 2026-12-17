# Arquitectura

## Vista general

```
 PC servidor (oficina)                                   Otras PCs de oficina
┌──────────────────────────────────────────────┐        ┌──────────────────────────┐
│  Ventana SICE (Edge modo app)      ──┐       │        │  Navegador               │
│  Ícono junto al reloj                ▼       │  red   │  http://192.168.x.x:8090 │
│  Servidor waitress ──► Aplicación Flask ◄────┼────────┤                          │
│                          │                   │ local  └──────────────────────────┘
│                          ▼                   │
│                   sice.db (SQLite, WAL)      │   ← SOLO este proceso abre el archivo
│                   secret_key                 │
│                   sice.ini, respaldos/       │
└──────────────────────────────────────────────┘
```

- **Una sola aplicación web** (Flask) sirve todas las pantallas. Si hay red local, las demás PCs usan la misma aplicación desde el navegador; no se reescribe nada ([decisión 0001](decisiones/0001-web-local-flask-sqlite.md)).
- **Un solo proceso abre la base de datos.** Nunca se comparte `sice.db` por carpeta de red ([decisión 0002](decisiones/0002-un-solo-servidor-http.md)).
- **Sin internet:** todos los recursos de la interfaz están en el proyecto ([decisión 0004](decisiones/0004-recursos-locales-sin-cdn.md)).

## Tecnologías

| Pieza | Elección | Versión | Motivo |
|---|---|---|---|
| Lenguaje | Python | 3.10 o superior | Ya se conoce; buen soporte en Windows |
| Web | Flask | 3.1.3 | Simple, ya se conoce |
| Servidor | waitress | 3.0.2 | Funciona en Windows, sin compilar nada |
| Base de datos | SQLite (`sqlite3` de Python) | La que trae Python | Un solo archivo, sin instalar servidor |
| Interfaz | Jinja2 + Bootstrap 5.3.9 + Bootstrap Icons 1.13.2 | — | Ligera, sin compilar JS ([0008](decisiones/0008-paginas-en-servidor.md)) |
| Pruebas | pytest | 9.2.0 | Estándar de Python |
| Excel | openpyxl | 3.1.5 | Importación y plantilla (fase 1); exportación (fase 5) |
| PDF | fpdf2 | 2.8.5 | Reportes en PDF (fase 5) |
| Código QR | qrcode | 8.2 | Etiquetas (fase 5), generadas como SVG |
| Empaquetado | PyInstaller | 6.22.3 | `.exe` para Windows ([empaquetado](empaquetado.md)) |
| Ícono junto al reloj | pystray | 0.19.5 | Solo en Windows ([0011](decisiones/0011-instalacion-windows.md)) |
| Imágenes | Pillow | 12.3.0 | La usan fpdf2 y el ícono junto al reloj |
| Instalador | Inno Setup | 6 | [empaquetado](empaquetado.md) |

## Estructura de carpetas

```
SICE/
├── run.py                  # Arranca el servidor desde el código (waitress, --red o --debug)
├── requirements.txt        # Dependencias de ejecución
├── requirements-dev.txt    # + dependencias de desarrollo (pytest)
├── pytest.ini
├── sice/                   # Paquete de la aplicación
│   ├── __init__.py         # create_app(): configuración y registro de módulos
│   ├── db.py               # Conexión SQLite y migraciones
│   ├── migraciones/        # 0001_….sql, 0002_….sql … (nunca se editan una vez publicadas)
│   ├── acceso.py           # Decoradores login_requerido / permiso_requerido
│   ├── permisos.py         # Roles y permisos (única fuente de verdad)
│   ├── csrf.py             # Protección CSRF
│   ├── auditoria.py        # registrar() + pantalla «Registro de cambios»
│   ├── auth.py             # Configuración inicial, login, logout y cambio de contraseña
│   ├── usuarios.py         # Administración de usuarios
│   ├── inicio.py           # Tablero
│   ├── catalogos.py        # Tipos de bien, estados, motivos de baja, folio EQ-00001
│   ├── ubicaciones.py      # Catálogo de ubicaciones
│   ├── inventario.py       # Bienes: lista, ficha, alta, edición, traslado, estado, baja
│   ├── importacion.py      # Importación desde Excel y plantilla
│   ├── fallas.py           # Reportes de falla y su seguimiento
│   ├── mantenimiento.py    # Servicios de mantenimiento
│   ├── preventivo.py       # Planes y calendario de mantenimiento preventivo
│   ├── prestamos.py        # Préstamos, devoluciones y vale
│   ├── reportes.py         # Estadísticas, etiquetas con QR y dirección corta /e/<folio>
│   ├── exportar.py         # Excel y PDF de cualquier lista
│   ├── software.py         # Software y licencias por equipo
│   ├── laboratorio.py      # Reservaciones y bitácora de uso de los laboratorios
│   ├── consumibles.py      # Consumibles: existencias, movimientos y avisos
│   ├── respaldos.py        # Respaldos automáticos y manuales, restauración
│   ├── recuperacion.py     # Revisión de la base al arrancar y modo de recuperación (cortes de luz)
│   ├── configuracion.py    # sice.ini (red, puerto, USB y nube de respaldo)
│   ├── red.py              # Direcciones de la PC, ¿ya corre el SICE?
│   ├── escritorio.py       # SICE.exe: servidor en segundo plano + ícono junto al reloj
│   ├── utiles.py           # Fechas, escritura a prueba de cortes de luz y otras utilidades
│   ├── manual.py           # Manual de usuario dentro del programa (lee docs/manual/)
│   ├── marcado.py          # Lector de Markdown propio (manual y documentación en Word)
│   ├── templates/          # Plantillas Jinja2, una carpeta por módulo; _macros.html con piezas comunes
│   └── static/
│       ├── css/sice.css
│       ├── js/borradores.js # Borradores de formularios en el navegador (cortes de luz)
│       ├── js/sice.js       # Tablas como tarjetas en el celular; botones Atrás, Adelante y Recargar
│       ├── img/            # Ícono del SICE (svg, ico, png); favicon.ico
│       └── vendor/         # Bootstrap e íconos descargados (sin CDN)
├── tests/                  # Pruebas automáticas (pytest)
├── iniciar.bat             # Menú para probar el proyecto en Windows (crea el entorno solo)
├── empaquetado/            # construir.py (PyInstaller), sice.iss (Inno Setup), sice_escritorio.py; documentacion.py (Word)
├── .github/workflows/      # Revisión automática: pruebas en Windows y Linux; construye y prueba el instalador
├── docs/                   # Esta documentación; docs/manual/ es el manual de usuario (también dentro del .exe)
└── instance/               # Datos locales (no se sube a git): sice.db, secret_key
```

## Ciclo de una petición

1. **waitress** recibe la petición HTTP y se la pasa a Flask.
2. **`csrf._verificar`** (before_request): si es POST, exige un token CSRF válido.
   - **`recuperacion._modo_recuperacion`**: si al arrancar la base salió dañada, todas las páginas muestran el modo de recuperación y no se sigue ([0015](decisiones/0015-cortes-de-luz.md)).
3. **`auth.cargar_usuario`** (before_app_request):
   - Carga `g.usuario` desde la sesión (solo usuarios activos).
   - Si no hay usuarios, redirige a la configuración inicial.
   - Si la contraseña es temporal, redirige a cambiarla.
4. **Decoradores** de la vista: `@login_requerido` o `@permiso_requerido("…")`; si no se cumple, redirige al login o responde 403.
5. **La vista** usa `get_db()`, hace sus cambios, llama a `registrar(...)` y hace **un solo `commit()`**. Así, el cambio y su registro de auditoría se guardan juntos o no se guarda ninguno.
6. Se genera la plantilla Jinja2 y la conexión a la base se cierra al terminar (`teardown_appcontext`).

## Carpeta de datos

`create_app()` decide dónde viven los datos:

| Situación | Carpeta |
|---|---|
| Desarrollo (por defecto) | `instance/` del proyecto |
| Variable de entorno `SICE_DATA_DIR` | La que indique (pruebas y, en la fase 4, el instalador: `C:\ProgramData\SICE`) |
| Ejecutable (`SICE.exe`) sin la variable | `datos\` junto al ejecutable (provisional hasta la fase 4) |

Contenido:
- `sice.db`: base de datos, con sus archivos `-wal` y `-shm` mientras el sistema está abierto.
- `secret_key`: clave aleatoria de las sesiones, generada la primera vez. Si se borra, todos tienen que volver a iniciar sesión, pero no se pierden datos.
- `importaciones/`: archivos de Excel subidos, mientras esperan confirmación (se borran solos).
- `respaldos/`: respaldos de la base. Un `….parcial` es un respaldo que un corte de luz dejó a medias; no cuenta y se borra al arrancar.
- `danadas/`: copias de una base que salió dañada al arrancar ([0015](decisiones/0015-cortes-de-luz.md)). No se borran solas.

## Seguridad

| Amenaza | Medida |
|---|---|
| Robo de contraseñas | Hash con `werkzeug.security` (scrypt); nunca se guardan ni se registran en texto |
| Adivinar qué usuarios existen | Mismo mensaje y mismo tiempo de respuesta para usuario inexistente o contraseña mala |
| Formularios enviados desde otra página (CSRF) | Token por sesión en cada formulario POST |
| Inyección SQL | Siempre parámetros `?`; nunca texto concatenado con datos del usuario |
| Inyección HTML (XSS) | Jinja2 escapa todo por defecto |
| Redirección abierta (`?siguiente=`) | Solo se aceptan rutas internas que empiezan con `/` |
| Usuario desactivado con sesión abierta | Se revisa `activo` en cada petición; la sesión se cierra sola |
| Borrado de evidencia | Triggers que impiden borrar usuarios y modificar o borrar la auditoría |
| Sesión olvidada abierta | Expira a las 8 horas |
| Archivos subidos maliciosos o enormes | Solo `.xlsx`, máximo 5 MB y 5,000 filas; se guardan con un nombre aleatorio validado (nunca el nombre original) y se leen en modo solo lectura |

**Pendiente:** bloquear temporalmente un usuario tras varios intentos fallidos (los intentos ya se registran en la auditoría).
