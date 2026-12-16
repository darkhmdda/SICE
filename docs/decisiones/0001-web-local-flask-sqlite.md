# 0001 · Aplicación web local con Flask y SQLite

**Fecha:** 2026-12-16 · **Estado:** aceptada

## Contexto
- El sistema vive en las PCs de oficina y debe funcionar sin internet.
- Debe poder usarse desde varias PCs si hay red local.
- El plan del proyecto pide un «sistema web».
- Lo desarrolla una sola persona que ya conoce Flask.

Opciones evaluadas en el análisis:

| Opción | Sin internet | Varias PCs | «Sistema web» | Esfuerzo |
|---|---|---|---|---|
| **Web local (Flask + SQLite) empaquetada** | Sí | Sí (una PC es el servidor) | Sí | Bajo |
| Flutter para Windows y web | Sí | Solo con una API aparte (dos proyectos) | Sí, con servidor | Alto |
| Escritorio puro (C# WinForms) | Sí | Difícil | No | Medio, tecnología nueva |

## Decisión
Aplicación web con **Flask** y **SQLite**, servida en la propia PC de oficina con **waitress**. En la fase 4 se empaqueta con PyInstaller e Inno Setup y se abre en una ventana propia (pywebview).

## Consecuencias
- Una sola base de código para «programa de Windows» y «web en red local».
- No hay que instalar un servidor de base de datos: SQLite es un archivo.
- SQLite admite una escritura a la vez; para una oficina con pocas personas es más que suficiente.
- Hay que cuidar que solo un proceso abra la base ([0002](0002-un-solo-servidor-http.md)).
