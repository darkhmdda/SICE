# 0013 · El preventivo se calcula con los servicios registrados; las etiquetas usan una dirección corta

**Fecha:** 2026-12-16 · **Estado:** aceptada

## Contexto
La fase 5 pide un calendario de mantenimiento preventivo (problema 15) y la fecha de la última actualización del antivirus de cada equipo (problema 14). El encargado ya registra servicios (fase 2), incluso para todo un laboratorio a la vez. Si el preventivo guardara su propia «fecha del último servicio», habría que capturar todo dos veces y las dos fechas acabarían por no coincidir.

También pide etiquetas con código QR (problema 6), que se pegan en los equipos y duran años.

## Decisión
- Un **plan** (`planes_mantenimiento`) solo dice qué servicio se repite, cada cuántos días y a qué equipos aplica.
- **El último servicio de cada equipo se calcula** con el último `mantenimientos` del mismo tipo. No se guarda en otro lugar.
- Próxima fecha = último servicio + frecuencia. Si nunca se ha hecho, **toca ya**.
- La «última actualización del antivirus» es el último servicio de tipo `antivirus`. No hay columna nueva en `bienes`.
- El cálculo se hace en Python en cada consulta, con un índice `(bien_id, tipo, fecha)`. Para cientos de equipos es instantáneo y siempre está al día.

### Etiquetas
- El QR contiene `http://IP:puerto/e/EQ-00042`. `/e/<folio>` es una ruta corta y estable que redirige a la ficha, así que una etiqueta impresa sigue sirviendo aunque cambie la estructura de las demás direcciones.
- Se escanea con la cámara del celular conectado a la red del plantel; no hace falta una app.
- Se genera como SVG en el servidor (`qrcode`, sin Pillow): nítido al imprimir y sin internet.

## Consecuencias
- Registrar un servicio, como siempre, actualiza solo el calendario y el número del menú.
- Al crear la migración, todas las computadoras quedan en «toca ya» porque no tienen servicios previos. Es la realidad y se resuelve registrando el servicio de todo el laboratorio en un paso.
- Si la IP de la PC servidor cambia, las etiquetas ya impresas dejan de abrir la ficha, aunque el folio impreso sigue sirviendo para buscarla. Por eso se pide una IP fija ([pendientes](../pendientes-validacion.md)).
