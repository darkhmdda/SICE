# Software y licencias

**Fase 6 · versión 0.7.0.** Código: `sice/software.py`, `sice/templates/software/` y la tarjeta «Software instalado» de la ficha del equipo.
Problema que resuelve: 8 (software y licencias sin documentar).

## Qué hace

- **Catálogo de programas** (Recursos → Software y licencias):
  - Nombre y versión. No se repite el mismo nombre con la misma versión, sin importar mayúsculas.
  - Tipo de licencia: libre, gratuita, educativa o comercial (`TIPOS_LICENCIA`).
  - Cuántas licencias se tienen (vacío = sin límite).
  - Fecha de vencimiento y número de licencia, contrato o factura.
- **Instalaciones:** qué programa tiene cada computadora y desde cuándo.
  - Desde el programa: se elige una ubicación y se marcan sus computadoras (botón «Marcar todos» para un laboratorio completo). Solo aparecen PC y laptops que no estén dadas de baja.
  - Desde la ficha del equipo: «Agregar programa…».
  - Registrar dos veces el mismo programa en el mismo equipo no lo duplica.
- **Desinstalar** no borra: guarda la fecha de desinstalación y el registro pasa al historial. El programa se puede volver a instalar después.
- **Avisos:**
  - **«N de más»:** hay más equipos con el programa que licencias compradas.
  - **«Vence en N d»:** la licencia vence en 30 días o menos (`DIAS_AVISO_LICENCIA`).
  - **«Vencida»:** ya pasó la fecha.
  - Aparecen en el catálogo, en el detalle del programa y en el tablero de inicio (tarjeta «Licencias de software», solo cuando hay algo que avisar).
- **Exportar** a Excel o PDF. El Excel incluye el número de licencia y la lista de equipos de cada programa.
- Los programas **no se borran**: se desactivan y dejan de ofrecerse para instalar.

## Reglas

- «En uso» cuenta las instalaciones vigentes en equipos que **no están dados de baja**. Al dar de baja un equipo, su licencia queda libre sin tener que desinstalar nada.
- La fecha de instalación o desinstalación no puede ser futura. La desinstalación tampoco puede ser anterior a la instalación.
- El número de licencia lo puede ver cualquiera que vea el inventario. Por eso el formulario pide **no escribir contraseñas** ahí.

## Permisos

| Acción | Permiso | Roles |
|---|---|---|
| Ver catálogo, detalle y exportar | `inventario.ver` | Todos |
| Alta, edición, desactivar, instalar y desinstalar | `software.gestionar` | Administrador |

## Base de datos

Tablas `software` y `software_instalado` (migración 0006). Ver [base de datos](../base-de-datos.md#software-y-software_instalado-0006).

## Auditoría

`software.crear`, `software.editar` (incluye activar y desactivar), `software.instalar` y `software.desinstalar`.

## Pruebas

`tests/test_fase6.py`: instalación por ubicación (ignora otros lugares y equipos que no son computadoras), aviso de licencias de más y de vencimiento, historial al desinstalar, exportación (un número que empieza con «=» queda como texto), permisos y triggers que impiden borrar.
