# 0007 · El servidor corre en segundo plano, independiente de la ventana

**Fecha:** 2026-12-16 · **Estado:** aceptada; implementada en la fase 4 con los ajustes de la [0011](0011-instalacion-windows.md) (ventana de Edge en lugar de pywebview)

## Contexto
Con pywebview, lo más sencillo es arrancar el servidor dentro del mismo proceso de la ventana. Pero si el encargado **cierra la ventana**, el servidor se apaga y las demás PCs de oficina se quedan sin sistema a media captura.

## Decisión
En la fase 4:
- El servidor (waitress) corre como un proceso en segundo plano con un **ícono junto al reloj** de Windows (opciones: abrir SICE, ver la dirección para otras PCs, hacer un respaldo, salir). Opcionalmente, como servicio de Windows.
- Arranca con Windows (acceso directo en la carpeta de Inicio).
- La **ventana** (pywebview) es solo un cliente más: cerrarla no detiene el servidor.
- Si no hay WebView2 (por ejemplo, Windows 7), «Abrir SICE» usa el navegador predeterminado.

## Consecuencias
- Cerrar la ventana no afecta a nadie.
- Hay que evitar dos servidores a la vez en la misma PC (comprobar si el puerto ya está en uso).
