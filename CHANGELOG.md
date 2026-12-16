# Historial de cambios

Todos los cambios importantes del proyecto se anotan aquí, del más reciente al más antiguo.
Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/); las versiones siguen
[versionado semántico](https://semver.org/lang/es/).

Cada entrada dice qué cambió **para quien usa el sistema** y, si aplica, la migración de base de datos.

## [Sin publicar]

_Nada todavía._

## [0.2.0] – 2026-12-16 · Fase 1: inventario de equipos

### Agregado
- **Migración 0002:** tablas `ubicaciones`, `bienes` y `movimientos`. Triggers que impiden borrar, que hacen definitiva la baja y que protegen el historial.
- **Ubicaciones:** laboratorios, oficinas, aulas y bodega; se desactivan solo si no tienen bienes.
- **Inventario:**
  - Alta, edición, búsqueda (folio, número oficial, serie, marca, modelo, responsable…) y filtros por ubicación, tipo y estado.
  - Folio `EQ-00001`.
  - Número de inventario oficial único y responsable del resguardo.
  - Especificaciones técnicas de las computadoras.
- **Ficha del bien:** datos, periféricos asignados, historial de movimientos y acciones.
- **Traslados** con responsable y observaciones. Una PC se lleva sus periféricos.
- **Cambio de estado** (funciona, con falla, fuera de servicio) y **baja definitiva** con motivo y fecha, sin borrar nada.
- **Periféricos asignados** a una computadora.
- «Guardar y capturar otro igual» y «Duplicar».
- **Importación desde Excel:**
  - Plantilla con listas desplegables.
  - Reconoce encabezados alternativos y títulos arriba.
  - Valores flexibles («Bueno», «8 GB», «2015»).
  - Vista previa con errores por fila; importa todo o nada.
  - Crea las ubicaciones que falten.
- **Tablero de inicio** con totales por estado y por ubicación.
- Registro de cambios: filtro por registro (enlace desde la ficha) y folio enlazado.
- **Empaquetado:** `empaquetado/construir.py` (PyInstaller). Revisión automática en GitHub Actions: pruebas en Windows (Python 3.10 y 3.12) y Linux, y arranque del `.exe` en Windows.
- Permisos `inventario.ver` (administrador y oficina), y `inventario.editar`, `inventario.importar` y `ubicaciones.gestionar` (administrador).
- Dependencias nuevas: openpyxl 3.1.5 (ejecución) y PyInstaller 6.22.3 (desarrollo).
- 71 pruebas automáticas.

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
