# SICE · Sistema de Inventario y Control de Equipos

Sistema de inventario para el **CECyTEM plantel Senguio**. Atiende tres problemas observados en el plantel:

1. Equipos con fallas.
2. Cosas que se pierden.
3. Fallas que nadie atiende.

Es una aplicación web local (Flask + SQLite) que se instala en una PC de oficina y **funciona sin internet**. Si hay red local, las demás PCs de oficina la abren desde el navegador.

> **Estado actual:** v0.5.0. Fases 0 a 4 terminadas: cimientos, inventario con importación desde Excel, fallas y mantenimiento, préstamos y tablero de pendientes, e instalador de Windows con red local y respaldos.
> Ver el [plan de fases](docs/plan-de-fases.md).

## Instalar en el plantel

Descarga `SICE-instalador-X.Y.Z.exe` de [Releases](https://github.com/darkhmdda/SICE/releases) y ejecútalo. Más detalles en [empaquetado](docs/empaquetado.md).

## Inicio rápido (desarrollo)

Requisitos: Python 3.10 o superior.

En Windows, lo más fácil es dar **doble clic a `iniciar.bat`**: prepara todo la primera vez y muestra un menú (abrir en esta PC, en la red local, modo desarrollo, pruebas, construir el instalador, detener).

A mano:

```bash
python -m venv .venv
```

```bash
# Windows
.venv\Scripts\activate
# Linux / macOS
source .venv/bin/activate
```

```bash
pip install -r requirements-dev.txt
```

```bash
python run.py --debug
```

Abre <http://127.0.0.1:8090>. La primera vez, el sistema pide crear la cuenta del administrador.

Pruebas automáticas:

```bash
pytest
```

Generar el ejecutable de Windows: ver [empaquetado](docs/empaquetado.md).

## Documentación

Toda la documentación está en [`docs/`](docs/README.md) y se actualiza con cada cambio del proyecto.

| Documento | Para qué sirve |
|---|---|
| [Plan de fases](docs/plan-de-fases.md) | Qué se construye en cada fase y en qué estado va |
| [Requerimientos](docs/requerimientos.md) | Los 21 problemas, los módulos y su trazabilidad |
| [Arquitectura](docs/arquitectura.md) | Cómo está hecho el sistema por dentro |
| [Base de datos](docs/base-de-datos.md) | Tablas actuales y modelo planeado |
| [Guía de desarrollo](docs/guia-desarrollo.md) | Cómo trabajar en el proyecto y sus convenciones |
| [Decisiones técnicas](docs/decisiones/README.md) | Por qué se eligió cada cosa |
| [Módulo de inventario](docs/modulos/inventario.md) | Cómo funciona el inventario y la importación desde Excel |
| [Módulo de fallas](docs/modulos/fallas.md) | Reportes de falla, seguimiento y pendientes |
| [Módulo de mantenimiento](docs/modulos/mantenimiento.md) | Servicios hechos a los equipos |
| [Módulo de préstamos](docs/modulos/prestamos.md) | Préstamos, devoluciones y vencidos |
| [Respaldos y red](docs/modulos/respaldos-y-red.md) | Respaldos, red local y programa de Windows |
| [Empaquetado](docs/empaquetado.md) | Instalador de Windows: descargar, instalar y construir |
| [Empaquetado para Windows](docs/empaquetado.md) | Cómo generar y probar el `.exe` |
| [Pendientes de validar](docs/pendientes-validacion.md) | Preguntas para el plantel y supuestos actuales |
| [Historial de cambios](CHANGELOG.md) | Qué cambió en cada versión |
