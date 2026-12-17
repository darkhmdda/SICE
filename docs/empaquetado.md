# Empaquetado e instalador para Windows

Estado: **instalador completo (fase 4, v0.5.0)**. Detalles del programa: [respaldos, red y programa de Windows](modulos/respaldos-y-red.md). Decisión: [0011](decisiones/0011-instalacion-windows.md).

## Descargar el instalador

**Versiones publicadas:** en GitHub, sección **Releases** del repositorio (<https://github.com/darkhmdda/SICE/releases>). Cada versión trae:
- `SICE-instalador-X.Y.Z.exe`: el instalador (recomendado).
- `SICE-portable-X.Y.Z.zip`: el programa sin instalar. Se descomprime y se ejecuta `SICE.exe`. Los datos van a `C:\ProgramData\SICE`, o a una carpeta `datos\` junto al `.exe` si se crea.
- `SICE-documentacion-X.Y.Z.docx`: toda la documentación en Word: manual de usuario, documentación técnica, decisiones, historial y licencia ([Documentación en Word](#documentación-en-word)).
- `SICE-certificado.cer` y `confiar-en-sice.bat`: solo cuando el programa está firmado ([Firma](#firma-del-programa-gratuita)).

**Versiones en desarrollo:** cada push construye y prueba el instalador en GitHub Actions. Está en la pestaña **Actions**, en la ejecución más reciente en verde, como artefacto **SICE-instalador**. Se conserva 30 días y hay que iniciar sesión en GitHub para bajarlo.

## Instalar en la PC del plantel

1. Ejecutar `SICE-instalador-X.Y.Z.exe`. Pide permisos de administrador.
2. Elegir las opciones:
   - «Iniciar el SICE junto con Windows»: recomendado en la PC que hará de servidor.
   - «Permitir el acceso desde otras PCs de la red local»: solo si las oficinas lo usarán desde sus PCs.
3. Al terminar, se abre el SICE y pide crear la cuenta del administrador.

Si Windows SmartScreen avisa «Windows protegió su PC», elegir «Más información → Ejecutar de todas formas». Con la firma propia del SICE, ese aviso desaparece en las PCs que confían en el certificado ([Firma](#firma-del-programa-gratuita)).

- **Actualizar:** ejecutar el instalador de la versión nueva. Si el SICE está abierto, pide cerrarlo (clic derecho en el ícono junto al reloj → Salir). Los datos se conservan, y al arrancar se respaldan solos antes de actualizar la base.
- **Desinstalar:** «Agregar o quitar programas». Los datos y respaldos de `C:\ProgramData\SICE` **no se borran**.

### Qué anotar en la prueba del plantel
- Versión de Windows y RAM de la PC.
- Si arranca y cuánto tarda.
- Si el antivirus lo bloquea.
- Si se abre la ventana (Edge) o el navegador.
- Si las otras PCs entran por la red.
- El contenido de `C:\ProgramData\SICE\sice.log` si algo falla.

Anotarlo en [pendientes de validar](pendientes-validacion.md) (preguntas 1 y 3).

## Construirlo en una PC con Windows

Con Python 3.10 o superior y [Inno Setup 6](https://jrsoftware.org/isinfo.php):

```bash
winget install JRSoftware.InnoSetup
```

Después, con el entorno virtual del proyecto activado (o con la opción 5 de `iniciar.bat`):

```bash
python empaquetado/construir.py --instalador
```

Resultado:
- `dist\SICE\SICE.exe`: el programa. La carpeta funciona también sin instalar. Si se crea una carpeta `datos\` junto al `.exe`, los datos se guardan ahí (modo portátil).
- `dist\SICE-instalador-X.Y.Z.exe`: el instalador.

Sin `--instalador`, solo se genera `dist\SICE\`.

## Revisión automática (GitHub Actions)

`.github/workflows/windows.yml` corre en cada push:
1. **Pruebas** en Windows con Python 3.10 (mínimo soportado) y 3.12, y en Linux con 3.13.
2. **Ejecutable e instalador** en Windows:
   1. Construye ambos (instala Inno Setup si falta).
   2. Instala en silencio con las opciones «inicio» y «red».
   3. Comprueba `sice.ini`.
   4. Arranca `SICE.exe --segundo-plano --sin-bandeja`.
   5. Revisa `/salud`, la configuración inicial, Bootstrap, el ícono y la base en `C:\ProgramData\SICE`.
   6. Comprueba que un segundo `SICE.exe` detecte el primero.
   7. Apaga el SICE con `--detener` mientras una conexión sigue abierta.
   8. Arranca el SICE con su ícono, abre la ventana y comprueba que quede maximizada (`empaquetado/probar_ventana.py`). Luego lo apaga con el botón «Detener el SICE» (`probar_exe.py --detener`).
   9. Comprueba el inicio junto con Windows (`--inicio-windows no` y `si`).
   10. Desinstala y verifica que los datos sigan ahí y que se quite el inicio junto con Windows.
   11. **Firma:** con los secretos del certificado, firma y comprueba la firma, el sello de tiempo y `confiar-en-sice.bat`. Sin ellos, hace la misma prueba con un certificado temporal que no se publica.
3. Genera la documentación en Word y publica el instalador, el zip portátil y el Word como artefacto **SICE-instalador**.
4. **Publicar:** si la versión de `__version__` todavía no existe en **Releases**, la crea con su etiqueta `vX.Y.Z`. Sube los dos archivos y usa como notas la sección de esa versión del CHANGELOG (`empaquetado/notas_version.py`). Si ya existe, no hace nada; al ejecutarlo a mano (**Run workflow**), reemplaza sus archivos.

## Revisar todas las pantallas

Con el SICE corriendo y tres usuarios (`admin`, `oficina` y `docente`) con la misma contraseña:

```
node empaquetado/revisar_pantallas.js http://localhost:5000 clave-segura-1
```

Recorre todas las páginas de cada usuario en 8 anchos (360 a 1920 px) y lista lo que se sale de la pantalla, tablas que no caben, páginas sin botones ← → ⟳, menú en dos renglones, títulos raros y errores de JavaScript. Necesita Node y Playwright con Chromium. Lo único que debe salir es el 404 de `/no-existe`.

## Publicar una versión

1. Terminar la fase: CHANGELOG con la sección `## [X.Y.Z]` y `__version__` actualizado en `sice/__init__.py`.
2. Hacer commit y push.
3. GitHub Actions corre las pruebas, construye y prueba el instalador y, como la versión es nueva, la publica en Releases (unos 10 minutos). Si algo falla, no se publica nada.

Para corregir una versión ya publicada se sube una versión nueva (por ejemplo `0.5.1`): una publicación existente no se reemplaza sola. También se puede publicar subiendo a mano una etiqueta `vX.Y.Z` que coincida con `__version__`.

## Documentación en Word

Decisión [0017](decisiones/0017-manual-y-documentacion-word.md). `empaquetado/documentacion.py` junta el manual de usuario y toda la documentación de `docs/` (más el CHANGELOG y la licencia) en un solo `.docx` con portada, contenido, partes, encabezado, número de página, tablas, capturas y enlaces entre documentos. La revisión automática lo genera en cada push y lo publica con cada versión.

Para generarlo en una PC (necesita [Node.js](https://nodejs.org/)):

```bash
npm install --prefix empaquetado --no-save docx@9.7.1
python empaquetado/documentacion.py
```

Resultado: `dist\SICE-documentacion-X.Y.Z.docx`. Al abrirlo, Word pregunta si actualizar los campos: hay que aceptar para que se llene el contenido (índice) con sus números de página.

## Firma del programa (gratuita)

Decisión [0016](decisiones/0016-firma-autofirmada.md). Se usa un certificado **propio (autofirmado)**: no cuesta, pero Windows solo confía en él en las PCs donde se instala.

**1. Crear el certificado (una sola vez, en tu PC con Windows):**

```bash
powershell -ExecutionPolicy Bypass -File empaquetado\crear-certificado.ps1
```

Deja en `Documentos\SICE-firma` el `sice.pfx` (con la clave privada), `SICE-certificado.cer` (pública) y dos `.txt` para GitHub.

**2. Guardarlo en GitHub:** en el repositorio, **Settings → Secrets and variables → Actions → New repository secret**, crear:

| Nombre | Valor |
|---|---|
| `SICE_CERT_PFX_BASE64` | Contenido de `SICE_CERT_PFX_BASE64.txt` |
| `SICE_CERT_CLAVE` | Contenido de `SICE_CERT_CLAVE.txt` |

Después, borrar los dos `.txt` y guardar `sice.pfx` y su clave en un lugar seguro (por ejemplo, una USB). **No se comparten ni se suben al repositorio.**

**3. Volver a publicar firmado:** las versiones nuevas salen firmadas solas. Para firmar la versión que ya está publicada: **Actions → Pruebas y ejecutable de Windows → Run workflow** (en la rama `main`). Reemplaza sus archivos por los firmados.

**4. En cada PC del plantel (una vez):** bajar de Releases `SICE-certificado.cer` y `confiar-en-sice.bat` a la misma carpeta, y ejecutar el `.bat` con clic derecho → **Ejecutar como administrador**. Desde ese momento, el instalador muestra el editor verificado «SICE».

**Lo que no resuelve:** en una PC que no ejecutó el `.bat`, el aviso de SmartScreen sigue igual que sin firma. Solo un certificado comercial (de pago) lo quita en cualquier PC; si algún día se compra, se pone en los mismos secretos sin cambiar el código.

**Construir firmado en tu PC:** con el Windows SDK (trae `signtool.exe`), definir las variables `SICE_CERT_PFX` (ruta del `.pfx`) y `SICE_CERT_CLAVE` antes de `python empaquetado/construir.py --instalador`.

## Detalles técnicos

| Pieza | Archivo |
|---|---|
| Programa con ícono junto al reloj | `sice/escritorio.py` (entrada: `empaquetado/sice_escritorio.py`) |
| Construcción (PyInstaller `--onedir --windowed`, ícono, datos) | `empaquetado/construir.py` |
| Instalador (Inno Setup, UTF-8 con BOM y fines de línea CRLF) | `empaquetado/sice.iss` |
| Ícono | `sice/static/img/sice.svg` (caja blanca en perspectiva sobre verde). `sice.ico` y los PNG se generan de él; los tamaños de 16 a 32 px marcan más la cinta para que se lean bien |
| Notas de cada publicación | `empaquetado/notas_version.py` (toma la sección del CHANGELOG) |

- Se incluyen `sice/templates`, `sice/static` y `sice/migraciones` como datos.
- Importaciones ocultas: `waitress` y `pystray._win32`.
- `build/` y `dist/` no se suben al repositorio.
- La versión del instalador sale de `__version__` (`sice/__init__.py`).
