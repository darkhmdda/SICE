# 0002 · Un solo servidor HTTP abre la base de datos

**Fecha:** 2026-12-16 · **Estado:** aceptada

## Contexto
Una idea tentadora para compartir datos entre PCs es poner `sice.db` en una carpeta compartida de Windows e instalar el programa en cada PC. SQLite **no es confiable sobre carpetas de red**: los bloqueos de archivo en SMB fallan y la base se puede corromper sin aviso.

## Decisión
- Solo **una PC** (el servidor) ejecuta SICE y abre `sice.db`, en su disco local.
- Las demás PCs entran por el navegador a `http://IP-del-servidor:8090` (puerto cambiado de 5000 a 8090 en la [decisión 0011](0011-instalacion-windows.md)).
- **Nunca** se pone `sice.db` en una carpeta de red. Esto se documenta en el manual de instalación (fase 4).

## Consecuencias
- No hay riesgo de corrupción por la red.
- La PC servidor debe estar encendida para que las demás usen el sistema ([0007](0007-servidor-en-segundo-plano.md)).
- Por defecto el servidor solo escucha en `127.0.0.1` (la misma PC). El modo red local (`0.0.0.0`) se habilita a propósito en la fase 4.
