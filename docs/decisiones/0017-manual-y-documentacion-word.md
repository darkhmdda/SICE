# 0017 · Manual de usuario en Markdown, dentro del programa y en Word

- **Estado:** aceptada
- **Fecha:** 2026-12-16
- **Versión:** 0.10.0

## Contexto

Se pidió un manual de usuario que esté **en el repositorio y dentro del programa**, y toda la documentación del proyecto en un **Word** ordenado y profesional para descargar.

Riesgos a evitar:
- Que existan tres versiones del manual (repositorio, programa y Word) y se contradigan.
- Agregar dependencias al programa solo para mostrar texto, o depender de internet (decisión 0004).

## Decisión

1. **Una sola fuente:** el manual se escribe en Markdown, en `docs/manual/` (un archivo por capítulo, `NN-nombre.md`, más `README.md` como portada y `img/` con las capturas). GitHub lo muestra tal cual.
2. **Dentro del programa:** `sice/manual.py` lee esos mismos archivos y los muestra en `/manual/` (botón **Ayuda** del menú, que abre el capítulo de la pantalla actual), con índice, búsqueda sin acentos e impresión. `SICE.exe` lleva la carpeta `docs/manual/` dentro.
3. **Lector de Markdown propio** (`sice/marcado.py`, unas 300 líneas): entiende lo que usa la documentación (títulos, listas anidadas, tablas, código, avisos `> [!TIP]`, imágenes y enlaces). No se agrega ninguna dependencia, y el texto siempre se escapa (no se puede inyectar HTML).
4. **Word generado, no escrito a mano:** `empaquetado/documentacion.py` junta el manual y toda la documentación técnica con el mismo lector, y `empaquetado/documentacion_word.js` arma el `.docx` (Node.js y el paquete `docx`, solo al construir; el programa no los usa). Lleva portada, contenido, partes, encabezado y pie con número de página, tablas, capturas y enlaces internos entre documentos.
5. La revisión automática genera el Word en cada push y lo publica en Releases junto al instalador (`SICE-documentacion-X.Y.Z.docx`).

## Consecuencias

- Cambiar algo que ve el usuario obliga a revisar su capítulo en `docs/manual/` (tabla de [Documentación](../guia-desarrollo.md#documentación)). Las pruebas verifican que cada enlace e imagen del manual exista y que cada capítulo esté en la portada.
- El Word siempre coincide con su versión. Su índice es un campo de Word: se llena al abrirlo (Word pregunta si actualizar los campos).
- Las capturas son imágenes fijas: si una pantalla cambia mucho, hay que volver a tomarla (con datos de demostración inventados).
