# Guía de desarrollo

## Preparar el entorno

Requisitos: Python 3.10 o superior y git.

```bash
git clone https://github.com/darkhmdda/SICE.git
```

```bash
cd SICE
```

```bash
python -m venv .venv
```

Activar el entorno (Windows):

```bash
.venv\Scripts\activate
```

Activar el entorno (Linux / macOS):

```bash
source .venv/bin/activate
```

```bash
pip install -r requirements-dev.txt
```

## Ejecutar

| Comando | Uso |
|---|---|
| `python run.py --debug` | Desarrollo: recarga al guardar y muestra los errores en el navegador |
| `python run.py` | Como en producción (waitress), en http://127.0.0.1:8090 |
| `python run.py --red` | Además acepta otras PCs de la red (muestra las direcciones) |
| `python run.py --port 8095` | Otro puerto |
| `python -m sice.escritorio` | Como `SICE.exe`: ícono junto al reloj y ventana (Windows) |

En Windows, **`iniciar.bat`** (doble clic) hace todo lo anterior desde un menú: crea el entorno virtual la primera vez, reinstala las dependencias si cambian, arranca en local, en red o en modo desarrollo, corre las pruebas, construye el instalador y detiene el servidor.

Los datos de desarrollo quedan en `instance/`. Para empezar de cero, cierra el servidor y borra esa carpeta.

Para usar otra carpeta de datos (Linux / macOS):

```bash
SICE_DATA_DIR=/ruta/datos python run.py --debug
```

En Windows (PowerShell):

```bash
$env:SICE_DATA_DIR="C:\ruta\datos"; python run.py --debug
```

## Generar el ejecutable

Ver [empaquetado](empaquetado.md). Resumen: `python empaquetado/construir.py` genera `dist/SICE/`.

## Pruebas

```bash
pytest
```

- Cada prueba usa una carpeta de datos temporal y nunca toca `instance/`.
- `tests/conftest.py` tiene ayudas: `crear_admin`, `iniciar_sesion` y `enviar` (envía formularios con su token CSRF), y los *fixtures* `admin` (cliente con sesión de administrador) y `consultar` (consulta directa a la base).
- **Todo cambio debe tener pruebas** y todas deben pasar antes de hacer commit.
- Revisión de imports y nombres sin usar: `python -m pyflakes sice tests` (opcional, `pip install pyflakes`).
- En cada push, GitHub Actions corre las pruebas en Windows y Linux y prueba el `.exe` (`.github/workflows/windows.yml`).

## Convenciones

### Idioma
- Interfaz, documentación, mensajes de commit y **nombres en el código en español** (`usuarios`, `registrar`, `fecha_baja`), sin acentos ni ñ en los identificadores.
- Los términos técnicos estándar se quedan como son (`app`, `request`, `commit`).

### Código
- Un módulo por área (`sice/<modulo>.py`) con su `Blueprint` y su carpeta `templates/<modulo>/`.
- Las vistas que modifican datos:
  1. Validan la entrada y muestran los errores con `flash(..., "danger")`.
  2. Ejecutan el SQL con parámetros `?`.
  3. Llaman a `registrar(accion, entidad, id, cambios)`.
  4. Hacen **un solo** `db.commit()` al final.
- Las acciones de auditoría nuevas se agregan al diccionario `ACCIONES` de `sice/auditoria.py`.
- Los catálogos fijos (tipos, estados, motivos) van en `sice/catalogos.py`, con clave para la base y texto para la pantalla.
- Piezas de plantilla repetidas (paginación, etiquetas de estado y prioridad) van en `sice/templates/_macros.html`. **Las macros importadas no ven las variables de contexto**: los catálogos que usen deben registrarse como globales de Jinja en `create_app()`.
- Para evitar importaciones circulares entre módulos (`inventario` ↔ `fallas` ↔ `mantenimiento`), la dependencia «hacia atrás» se importa dentro de la función que la usa, con un comentario.
- Los permisos nuevos se agregan a `PERMISOS` y a `PERMISOS_POR_ROL` en `sice/permisos.py`, y se documentan en [usuarios y roles](modulos/usuarios-y-roles.md).
- Todo formulario POST lleva `{{ campo_csrf() }}`.
- Nada de CDN: cualquier librería de interfaz se descarga a `sice/static/vendor/` con su licencia.
- **Celular** ([decisión 0019](decisiones/0019-celular-y-navegacion.md)): toda pantalla debe usarse en un celular de 390 px de ancho.
  - Toda página hereda de `base.html` (`{% extends "base.html" %}`), también las que son para imprimir: así tienen el menú, los botones ← → ⟳ y `sice.js`. Lo que no debe salir en el papel lleva `no-imprimir`; los estilos propios de la página van en `{% block estilos %}` y `{% block ancho %}container-fluid{% endblock %}` da todo el ancho. Una prueba revisa que ninguna plantilla arme su propio `<html>`.
  - Antes de publicar cambios de pantallas, correr `node empaquetado/revisar_pantallas.js` (ver [decisión 0019](decisiones/0019-celular-y-navegacion.md)).
  - Las tablas con `<thead>` se ven como tarjetas en pantallas de menos de 992 px (celular y tablet): `sice/static/js/sice.js` pone el nombre de cada columna en sus celdas. No hace falta nada más; una tabla que deba seguir siendo tabla (como el horario semanal) lleva la clase `no-tarjetas`.
  - Las filas de botones llevan `d-flex flex-wrap gap-2`, para que bajen de renglón si no caben.

### Base de datos
- Cambios de estructura **solo** con una migración nueva: `sice/migraciones/NNNN_descripcion.sql`. Ver [base de datos](base-de-datos.md#migraciones).
- No se borran registros importantes: se desactivan o se dan de baja.

### Git
- Ramas por tema; commits pequeños con mensaje en español y en imperativo: «Agrega catálogo de ubicaciones».
- No se suben `build/` ni `dist/` (ejecutables).
- No se suben `instance/`, `.venv/` ni bases de datos (ya están en `.gitignore`).
- Los `.bat` y `.iss` se guardan con fin de línea **CRLF** (`.gitattributes`); con LF, `goto` y las etiquetas de un `.bat` fallan. Los `.bat` usan solo ASCII (sin acentos) para no depender de la página de códigos de la consola.

## Documentación

La documentación es parte del trabajo, no un extra. **Un cambio no está terminado hasta que esté documentado.** Lista para cada cambio:

| Si el cambio… | Actualiza |
|---|---|
| Agrega o cambia algo visible para el usuario | `CHANGELOG.md` (sección «Sin publicar») y su capítulo del [manual de usuario](manual/README.md) (`docs/manual/`; la captura, si la pantalla cambió mucho) |
| Agrega una migración | `docs/base-de-datos.md` (tabla de migraciones y descripción de las tablas) |
| Agrega un módulo | `docs/modulos/<modulo>.md`, `docs/README.md`, un capítulo del manual y su entrada en `AYUDA_POR_SECCION` (`sice/manual.py`) |
| Agrega o cambia permisos o roles | `docs/modulos/usuarios-y-roles.md` |
| Toma una decisión técnica importante | Nuevo `docs/decisiones/NNNN-….md` |
| Avanza una fase | `docs/plan-de-fases.md` y `docs/fases/fase-N.md` |
| Resuelve un problema de la tabla | Columna «Estado» de `docs/requerimientos.md` |
| Recibe una respuesta del plantel | `docs/pendientes-validacion.md` |

Al terminar una fase:
1. Mover «Sin publicar» del CHANGELOG a una versión nueva.
2. Actualizar `__version__` en `sice/__init__.py`.
3. Completar `docs/fases/fase-N.md` con lo hecho, cómo verificarlo y lo que quedó pendiente.
