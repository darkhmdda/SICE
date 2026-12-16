# 0014 · Extras de la fase 6: reservaciones sin choques, bitácora ligada a las fallas y existencias por movimientos

**Fecha:** 2026-12-16 · **Estado:** aceptada

## Contexto
La fase 6 agrega cuatro extras que el análisis marcó como deseables: software por equipo (problema 8), bitácora del laboratorio (11 y 13), reservaciones (20) y consumibles (16). También el respaldo a la nube si hay internet. Todavía no hay respuestas del plantel ([pendientes de validación](../pendientes-validacion.md)), así que se buscó lo más sencillo que no haya que rehacer.

## Decisión

### Software
- **Catálogo + instalaciones con fecha de alta y de baja**, en lugar de una lista de texto en cada equipo. Así se cuentan las licencias y queda el historial.
- **Desinstalar cierra el registro**, no lo borra (como en todo el sistema, [0005](0005-nunca-borrar.md)). Un índice único parcial impide dos instalaciones vigentes del mismo programa en el mismo equipo.
- Las licencias en uso **no cuentan equipos dados de baja**: no hay que acordarse de desinstalar al dar de baja.

### Reservaciones
- **Los choques se revisan en el código**, al reservar: `inicio < fin_otra AND fin > inicio_otra` entre las activas del mismo lugar y día. SQLite no tiene una restricción de «rangos que no se enciman». Antes de revisar se aparta la escritura (`BEGIN IMMEDIATE`), así la revisión y el `INSERT` van en la misma transacción: si dos PCs reservan el mismo horario a la vez, la segunda espera y ve la primera.
- **Repetir cada semana es todo o nada**, igual que la importación ([0009](0009-importacion-todo-o-nada.md)): reservar medio semestre con huecos sería peor que no reservar.
- **Se cancelan con motivo**, y una cancelada ya no cambia (trigger). Cada quien cancela lo suyo; el administrador, todo.
- Se reservan las ubicaciones de tipo laboratorio. No se agregó una columna de «reservable».

### Bitácora
- **Es un registro aparte de la reservación**: lo reservado no siempre es lo que pasa (llegan tarde, otro grupo). Se puede llenar desde la reservación.
- **El cruce con las fallas se calcula** (lugar del equipo + fecha y hora del reporte), sin columnas nuevas en `fallas`. La falla ya guarda el grupo si quien reporta lo sabe (fase 2); la bitácora lo completa cuando no.
- Se **corrige editando** con auditoría del antes y el después, como el inventario. No se borra.

### Consumibles
- **La existencia solo cambia con movimientos** que no se modifican ni se borran (triggers), y cada uno guarda la existencia de antes y de después. Es un kárdex sencillo: si algo no cuadra, se ve dónde, y se corrige con un ajuste.
- Sin costos ni proveedores: el problema es saber **qué queda**, no llevar la contabilidad.

### Respaldo a la nube
- **El SICE no se conecta a internet** ([0004](0004-recursos-locales-sin-cdn.md)). Copia cada respaldo a una **carpeta sincronizada** (la del programa de nube que use la oficina), y ese programa la sube cuando hay conexión. No hay contraseñas de servicios en el SICE ni dependencias nuevas.
- Es una segunda carpeta (`copia_nube`), con la misma lógica que la copia a USB.

## Consecuencias
- Seis tablas nuevas en una sola migración (0006) y cinco permisos nuevos.
- La revisión de choques depende de que todas las reservaciones pasen por la aplicación (no hay otra forma de escribir en la base).
- Si el plantel necesita reservar por bloques de su horario oficial (módulos de 50 minutos, por ejemplo), basta con cambiar el formulario: la tabla guarda horas libres.
