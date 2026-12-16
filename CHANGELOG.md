# Historial de cambios

Todos los cambios importantes del proyecto se anotan aquí, del más reciente al más antiguo.
Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/); las versiones siguen
[versionado semántico](https://semver.org/lang/es/).

Cada entrada dice qué cambió **para quien usa el sistema** y, si aplica, la migración de base de datos.

## [Sin publicar]

_Nada todavía._

## [0.1.0] – 2026-12-16 · Fase 0: cimientos

### Agregado
- Estructura del proyecto Flask con fábrica de aplicación (`sice/__init__.py`).
- Base de datos SQLite con sistema de migraciones numeradas (`sice/migraciones/`).
  - **Migración 0001:** tablas `usuarios` y `auditoria`, y triggers que impiden borrar usuarios y modificar o borrar la auditoría.
- Configuración inicial: la primera vez que se abre el sistema se crea la cuenta del administrador.
- Inicio y cierre de sesión con contraseña. Las contraseñas se guardan con hash y la sesión dura 8 horas.
- Usuarios con roles (administrador y oficina; el rol docente queda reservado para la fase 2): alta, edición, desactivación y contraseña temporal.
- Contraseña temporal obligatoria de cambiar en el primer acceso.
- Registro de cambios (auditoría): quién, qué, cuándo y desde qué PC, con filtros y páginas.
- Protección CSRF en todos los formularios.
- Interfaz en español con Bootstrap 5.3.9 y Bootstrap Icons 1.13.2 incluidos en el proyecto (sin CDN).
- Servidor de producción con waitress (`python run.py`).
- 26 pruebas automáticas con pytest.
- Documentación inicial en `docs/`.
