# 0004 · Todos los recursos de la interfaz dentro del proyecto

**Fecha:** 2026-12-16 · **Estado:** aceptada

## Contexto
Si la página carga Bootstrap o íconos desde un CDN y no hay internet, el sistema se ve roto. En los laboratorios no hay internet, y en las oficinas no se sabe si es estable.

## Decisión
- Bootstrap 5.3.9 (CSS y JS) y Bootstrap Icons 1.13.2 (CSS y fuentes) se copiaron a `sice/static/vendor/`, con sus licencias (MIT).
- Se usa la tipografía del sistema operativo: no hay fuentes externas.
- Toda librería futura de interfaz se agrega igual; **ninguna plantilla puede apuntar a una URL externa**.

## Consecuencias
- Funciona igual con o sin internet (verificado en la fase 0).
- Actualizar Bootstrap significa reemplazar los archivos a mano y anotar la versión en el CHANGELOG.
