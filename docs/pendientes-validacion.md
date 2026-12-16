# Pendientes de validar en el plantel

Por ahora no es posible hacer las preguntas ni conseguir el Excel o formato real. **Se trabaja con los supuestos de abajo**, elegidos para que cambiarlos después cueste poco. Cuando se obtenga una respuesta, se anota aquí con la fecha y se revisa el impacto.

## Preguntas

| # | Pregunta | Qué decide | Respuesta |
|---|---|---|---|
| 1 | ¿Las PCs de oficina están en red entre sí? ¿El internet de oficina es estable? | Si el sistema se usa desde varias PCs o desde una sola. Si vale la pena el respaldo en la nube. | _Pendiente_ |
| 2 | ¿Cuántos laboratorios hay y cuántas PCs tiene cada uno? | Volumen de datos y catálogo de ubicaciones. | _Pendiente_ |
| 3 | ¿Qué versión de Windows y cuánta RAM tienen las PCs de oficina? | Si se puede instalar `SICE.exe` (Windows 8.1 o superior) y el rendimiento esperado. | _Pendiente_ |
| 4 | ¿Existe un inventario oficial con número de inventario o resguardo? ¿Lo pueden compartir? | Campos obligatorios y formato del número oficial. | _Pendiente_ |
| 5 | ¿Llevan el control en papel, en Excel o en ambos? ¿Se puede ver el formato? | Diseño de la importación desde Excel. | _Pendiente_ |
| 6 | ¿Quién atiende hoy las fallas y cómo se las reportan? | Flujo de estados de las fallas y roles. | _Pendiente_ |
| 7 | ¿Cómo se prestan hoy los proyectores, cables y otros equipos? | Diseño del módulo de préstamos. | _Pendiente_ |
| 8 | ¿En qué PC de oficina se puede instalar el sistema? | Requisitos del instalador y del servidor. | _Pendiente_ |
| 9 | ¿Quiénes usarían el sistema y qué necesita ver cada uno? | Roles y permisos definitivos. | _Pendiente_ |
| 10 | ¿Cuáles de los problemas 5 a 21 sí pasan en el plantel? | Prioridad de las fases 5 y 6. | _Pendiente_ |
| 11 | ¿Se va la luz seguido? ¿La PC del servidor tiene no-break (UPS)? ¿Su BIOS permite encender sola al volver la luz? | Qué tan probable es un apagón con el sistema abierto y si conviene respaldar más de una vez al día ([0015](decisiones/0015-cortes-de-luz.md)). | _Pendiente_ |

## Supuestos actuales

| Supuesto | Por qué | Si resulta falso… |
|---|---|---|
| La PC servidor tiene **Windows 10 u 11** (8.1 como mínimo) | Es lo más común hoy. `SICE.exe` se construye con Python 3.12 y abre la ventana con Edge ([0011](decisiones/0011-instalacion-windows.md)). | Con Windows 7: habría que construir con Python 3.8 y bajar a Flask 2.3. Las **otras** PCs solo necesitan un navegador, sin importar su Windows. |
| **Puede haber red local**, pero no se depende de ella | El sistema ya es web; por defecto escucha solo en la propia PC. | Sin red, todo se usa desde una sola PC (ya funciona así). |
| **No hay formato oficial de Excel** disponible | No lo tenemos aún. | La fase 1 hizo una **plantilla propia** y una importación que reconoce muchos encabezados alternativos ([inventario § Importación](modulos/inventario.md#importación-desde-excel)). Cuando llegue el formato real, se agregan sus encabezados a `ALIAS` en `sice/importacion.py`, sin tocar la base de datos. |
| Roles: **administrador** (encargado), **oficina** y **docente**. Oficina y docente **consultan y reportan fallas**; la **oficina también registra préstamos y devoluciones**; solo el encargado captura el inventario, **atiende** las fallas y maneja los respaldos | Es lo que describe el análisis. | Los permisos están en un solo archivo (`sice/permisos.py`); agregar o ajustar roles es barato. |
| El número de inventario oficial es **texto libre y opcional** | No conocemos su formato; puede tener letras, guiones o faltar en equipos viejos. | Si tiene formato fijo, se agrega validación. |
| Un plantel, **cientos de equipos** (no miles) | Tamaño típico. | SQLite aguanta muchísimo más; no cambia nada. |
| Hora local de la PC para todas las fechas | El sistema funciona en un solo lugar. | — |
| Un préstamo sin hora indicada se devuelve **hoy a las 15:00** (fin del turno), o mañana si ya pasó | Valor típico de un turno escolar. | Se ajusta en `HORA_DEVOLUCION` (`sice/catalogos.py`); siempre se puede cambiar en el formulario. |
| El SICE usa el **puerto 8090** | El 5000 lo usan muchos proyectos Flask y se mezclaban en la PC del encargado. | Se cambia en `sice.ini` (`[servidor] puerto`). |
| Una falla se considera **atrasada** a los 2 (alta), 7 (media) o 15 (baja) días | Valores razonables para un plantel. | Se ajustan en `DIAS_ATRASO` (`sice/catalogos.py`). |
| El **antivirus** se actualiza **cada 30 días** y la **limpieza física** cada **180**, en todas las computadoras | Frecuencias habituales sin internet en el laboratorio. | Se cambian desde Mantenimiento → Preventivo (editar el plan), sin tocar código. |
| La **PC servidor conserva su IP** en la red | Las etiquetas con QR llevan esa dirección. | Pedir una IP fija o reservada en el módem; si cambia, el folio impreso sigue sirviendo para buscar el equipo. |
| El plantel abre de **lunes a sábado, de 07:00 a 21:00**, y los laboratorios se reservan por **horas libres** (no por módulos fijos) | Cubre los dos turnos habituales. | Se ajustan `HORA_APERTURA` y `HORA_CIERRE` (`sice/catalogos.py`); si se usan módulos fijos, se cambia el formulario de reservar (la tabla guarda horas libres). |
| Los **docentes** reservan, llenan la bitácora y ven el horario; la **oficina** además maneja los **consumibles** | Es quien suele recibir y entregar el material. | Se ajusta en `sice/permisos.py`. |
| Hay un **programa de nube** que sincroniza una carpeta en la PC servidor (opcional) | El SICE no se conecta a internet. | Sin él, se usa solo la copia a USB (ya funciona así). |
| La luz **se puede ir sin aviso** y la PC del servidor **no tiene no-break** | Es lo común en planteles. | Con no-break, la protección del SICE ([0015](decisiones/0015-cortes-de-luz.md)) sigue sirviendo para el caso raro; no hay que cambiar nada. |
| En el Excel del plantel, el periférico dice **a qué computadora pertenece** con su No. inventario o su serie (si lo dice) | Es lo más fácil de capturar. | Si lo indica de otra forma (por ejemplo, «Mesa 5»), se ajusta `_resolver_perifericos` en `sice/importacion.py`; si no lo indica, se asignan después desde la ficha. |
| Las etiquetas se imprimen en **papel adhesivo tamaño carta** y se recortan | No sabemos si hay hojas de etiquetas de un tamaño fijo. | Se agrega el tamaño exacto en `TAMANOS_ETIQUETA` y en el CSS de `reportes/etiquetas.html`. |

## Registro de respuestas

_Aún no hay respuestas. Formato sugerido:_

```
### AAAA-MM-DD · Pregunta N
Respuesta: …
Impacto: … (y qué documentos o fases se actualizaron)
```
