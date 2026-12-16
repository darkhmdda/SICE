# Pendientes de validar en el plantel

Por ahora no es posible hacer las preguntas ni conseguir el Excel o formato real. **Se trabaja con los supuestos de abajo**, elegidos para que cambiarlos después cueste poco. Cuando se obtenga una respuesta, se anota aquí con la fecha y se revisa el impacto.

## Preguntas

| # | Pregunta | Qué decide | Respuesta |
|---|---|---|---|
| 1 | ¿Las PCs de oficina están en red entre sí? ¿El internet de oficina es estable? | Si el sistema se usa desde varias PCs o desde una sola. Si vale la pena el respaldo en la nube. | _Pendiente_ |
| 2 | ¿Cuántos laboratorios hay y cuántas PCs tiene cada uno? | Volumen de datos y catálogo de ubicaciones. | _Pendiente_ |
| 3 | ¿Qué versión de Windows y cuánta RAM tienen las PCs de oficina? | Versión de Python, si se puede usar pywebview (WebView2) y el rendimiento esperado. | _Pendiente_ |
| 4 | ¿Existe un inventario oficial con número de inventario o resguardo? ¿Lo pueden compartir? | Campos obligatorios y formato del número oficial. | _Pendiente_ |
| 5 | ¿Llevan el control en papel, en Excel o en ambos? ¿Se puede ver el formato? | Diseño de la importación desde Excel. | _Pendiente_ |
| 6 | ¿Quién atiende hoy las fallas y cómo se las reportan? | Flujo de estados de las fallas y roles. | _Pendiente_ |
| 7 | ¿Cómo se prestan hoy los proyectores, cables y otros equipos? | Diseño del módulo de préstamos. | _Pendiente_ |
| 8 | ¿En qué PC de oficina se puede instalar el sistema? | Requisitos del instalador y del servidor. | _Pendiente_ |
| 9 | ¿Quiénes usarían el sistema y qué necesita ver cada uno? | Roles y permisos definitivos. | _Pendiente_ |
| 10 | ¿Cuáles de los problemas 5 a 21 sí pasan en el plantel? | Prioridad de las fases 5 y 6. | _Pendiente_ |

## Supuestos actuales

| Supuesto | Por qué | Si resulta falso… |
|---|---|---|
| Las PCs de oficina tienen **Windows 10 u 11** | Es lo más común hoy y permite Python 3.10 o superior y WebView2. | Con Windows 7: Python 3.8 como máximo, que obliga a bajar a Flask 2.3 (Flask 3.1 pide 3.9 o superior); sin pywebview, abriendo el navegador. El código ya usa `from __future__ import annotations` para facilitar ese cambio. Se revisa en la prueba temprana de la fase 1. |
| **Puede haber red local**, pero no se depende de ella | El sistema ya es web; por defecto escucha solo en la propia PC. | Sin red, todo se usa desde una sola PC (ya funciona así). |
| **No hay formato oficial de Excel** disponible | No lo tenemos aún. | La fase 1 hizo una **plantilla propia** y una importación que reconoce muchos encabezados alternativos ([inventario § Importación](modulos/inventario.md#importación-desde-excel)). Cuando llegue el formato real, se agregan sus encabezados a `ALIAS` en `sice/importacion.py`, sin tocar la base de datos. |
| Roles: **administrador** (encargado), **oficina** y **docente**. Oficina y docente **consultan y reportan fallas**; solo el encargado captura el inventario y **atiende** las fallas | Es lo que describe el análisis. | Los permisos están en un solo archivo (`sice/permisos.py`); agregar o ajustar roles es barato. |
| El número de inventario oficial es **texto libre y opcional** | No conocemos su formato; puede tener letras, guiones o faltar en equipos viejos. | Si tiene formato fijo, se agrega validación. |
| Un plantel, **cientos de equipos** (no miles) | Tamaño típico. | SQLite aguanta muchísimo más; no cambia nada. |
| Hora local de la PC para todas las fechas | El sistema funciona en un solo lugar. | — |
| Una falla se considera **atrasada** a los 2 (alta), 7 (media) o 15 (baja) días | Valores razonables para un plantel. | Se ajustan en `DIAS_ATRASO` (`sice/catalogos.py`). |

## Registro de respuestas

_Aún no hay respuestas. Formato sugerido:_

```
### AAAA-MM-DD · Pregunta N
Respuesta: …
Impacto: … (y qué documentos o fases se actualizaron)
```
