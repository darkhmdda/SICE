# Módulo: manual de usuario

**Versión:** 0.10.0 · **Código:** `sice/manual.py`, `sice/marcado.py` · **Plantillas:** `sice/templates/manual/` · **Texto:** [`docs/manual/`](../manual/README.md) · **Decisión:** [0017](../decisiones/0017-manual-y-documentacion-word.md)

## Qué hace

- Muestra el [manual de usuario](../manual/README.md) dentro del SICE, con el mismo texto que el repositorio.
- Botón **Ayuda** en el menú: abre el capítulo de la sección en la que se está (`AYUDA_POR_SECCION`). También en el menú del usuario → **Manual de usuario**.
- Barra lateral con los capítulos y las secciones del capítulo abierto; botones de capítulo anterior y siguiente.
- **Búsqueda** en todo el manual por secciones (títulos de nivel 2 y 3), sin distinguir mayúsculas ni acentos.
- **Imprimir** cada capítulo (sin menú ni barra lateral), o guardarlo como PDF.

## Pantallas

| Pantalla | Ruta | Permiso |
|---|---|---|
| Portada | `/manual/` | Sesión iniciada (todos los roles) |
| Capítulo | `/manual/<nombre>` (sin el número: `/manual/inventario`) | Sesión iniciada |
| Búsqueda | `/manual/buscar?q=…` | Sesión iniciada |
| Imágenes | `/manual/img/<archivo>` | Sesión iniciada |

El manual no tiene un permiso propio: no contiene datos del plantel y lo necesita cualquier usuario.

## Cómo se escribe

- Un archivo por capítulo: `docs/manual/NN-nombre.md`. El número da el orden; el primer título (`# …`) es el nombre del capítulo.
- Los capítulos se enlazan entre sí con su archivo (`[fallas](03-fallas.md#reportar-una-falla)`); el SICE convierte esos enlaces en sus propias direcciones.
- Imágenes en `docs/manual/img/`, PNG de 1280 px de ancho, reducidas a 256 colores. Se toman con **datos de demostración inventados**, sin marcas ni datos personales.
- Avisos: `> [!NOTE]`, `> [!TIP]`, `> [!IMPORTANT]`, `> [!WARNING]`, `> [!CAUTION]`.
- Escribir para el personal del plantel: pasos numerados, nombres de botones en **negritas**, sin términos técnicos.

## Lector de Markdown (`sice/marcado.py`)

`analizar(texto)` devuelve bloques (título, párrafo, lista, tabla, código, aviso, imagen, línea) con su texto dividido en tramos (negrita, cursiva, código, enlace). `a_html()` los convierte a HTML escapando todo el texto. Lo usan el manual dentro del programa y la [documentación en Word](../empaquetado.md#documentación-en-word).

## Pruebas

`tests/test_manual.py`: el lector (listas anidadas, tablas, avisos, escape de HTML, anclas como GitHub), que toda la documentación se pueda leer, que cada enlace e imagen del manual exista, las páginas y su permiso, la búsqueda, el botón de ayuda por sección y el acceso del docente. `tests/test_documentacion.py`: que el Word incluya todos los documentos y resuelva todos los enlaces.
