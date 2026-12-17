<div align="center">

<img src="docs/readme/banner.svg" alt="SICE · Sistema de Inventario y Control de Equipos" width="100%">

<br>

<a href="https://github.com/darkhmdda/SICE/releases/latest"><img src="https://img.shields.io/github/v/release/darkhmdda/SICE?style=for-the-badge&label=Descargar%20para%20Windows&labelColor=183d29&color=1f6f43" alt="Descargar para Windows"></a>

<a href="LICENSE"><img src="https://img.shields.io/badge/licencia-propietaria%20%C2%B7%20todos%20los%20derechos%20reservados-183d29?style=flat-square" alt="Licencia propietaria: todos los derechos reservados"></a>
<a href="https://github.com/darkhmdda/SICE/actions/workflows/windows.yml"><img src="https://github.com/darkhmdda/SICE/actions/workflows/windows.yml/badge.svg" alt="Pruebas e instalador"></a>
<img src="https://img.shields.io/badge/Python-3.10%2B-2f9e62?style=flat-square&labelColor=183d29" alt="Python 3.10 o superior">
<img src="https://img.shields.io/badge/Flask-SQLite-2f9e62?style=flat-square&labelColor=183d29" alt="Flask y SQLite">
<img src="https://img.shields.io/badge/funciona-sin%20internet-2f9e62?style=flat-square&labelColor=183d29" alt="Funciona sin internet">

**El inventario del CECyTEM plantel Senguio, en una sola PC y sin depender de internet.**<br>
Sabe dónde está cada equipo, quién lo tiene, qué le falla y cuándo le toca mantenimiento.

<br>

<img src="docs/readme/inicio.webp" alt="Pantalla de inicio del SICE con fallas por atender, préstamos, mantenimiento preventivo, laboratorios del día y consumibles por pedir" width="100%">

</div>

<img src="docs/readme/separador.svg" alt="" width="100%">

## ✨ Lo que lo hace especial

<table>
<tr>
<td width="50%" valign="top">

### 📴 Funciona sin internet
Se instala en una PC de oficina y ahí vive todo. Si hay red local, las demás PCs y los celulares lo abren desde el navegador, sin instalar nada.

</td>
<td width="50%" valign="top">

### 🏷️ Cada equipo con su código QR
Imprime etiquetas con folio y código QR. Al escanearlo con un celular conectado a la red del plantel, se abre la ficha del equipo.

</td>
</tr>
<tr>
<td width="50%" valign="top">

### 🔔 Lo pendiente salta a la vista
El inicio junta las fallas atrasadas, los préstamos vencidos, el mantenimiento que toca y los consumibles por pedir. El menú avisa con un número.

</td>
<td width="50%" valign="top">

### 📥 Empieza con el Excel que ya tienes
Importa el inventario actual desde Excel. Reconoce encabezados comunes, muestra una vista previa con los errores y guarda todo o nada.

</td>
</tr>
<tr>
<td width="50%" valign="top">

### 🛟 Nada se pierde, ni con un apagón
No se borra: se da de baja. Lo guardado llega al disco al instante, lo que se estaba escribiendo se recupera, y si un corte daña la base, el SICE lo detecta y restaura el último respaldo sano.

</td>
<td width="50%" valign="top">

### 👥 Cada quien ve lo suyo
Tres roles: administrador, oficina y docente. El docente reporta fallas y reserva el laboratorio; la oficina presta equipo. Tras 5 intentos fallidos, ese acceso espera 15 minutos.

</td>
</tr>
</table>

<img src="docs/readme/separador.svg" alt="" width="100%">

## 🗓️ Laboratorios: el horario de la semana de un vistazo

Cada docente reserva su hora y el sistema no deja que dos grupos se encimen. Las clases que se repiten se reservan de una vez hasta por 26 semanas. Al terminar, se registra el uso en la bitácora, y si un equipo falló ese día, aparece ahí mismo.

<div align="center">
<img src="docs/readme/laboratorios.webp" alt="Horario semanal del laboratorio de cómputo con las reservaciones de cada grupo" width="100%">
</div>

### 🏷️ Etiquetas listas para imprimir

<div align="center">
<img src="docs/readme/etiquetas.webp" alt="Etiquetas con folio, número de inventario, descripción, ubicación y código QR" width="100%">
</div>

<img src="docs/readme/separador.svg" alt="" width="100%">

## 🧰 Qué puede hacer

| Módulo | Qué resuelve |
|---|---|
| 🖥️ **Inventario** | Ficha de cada bien con folio `EQ-00042`, ubicación, estado, especificaciones, periféricos y su historial completo. |
| ⚠️ **Fallas** | Reportes con folio, prioridad y seguimiento hasta que se resuelven. Avisa cuando una falla se atrasa. |
| 🔧 **Mantenimiento** | Servicios a un equipo o a todo un laboratorio, y el calendario de mantenimiento preventivo calculado solo. |
| 📤 **Préstamos** | Vale imprimible para firmar, varios equipos por vale, devoluciones por equipo y avisos de vencidos. |
| 🗓️ **Laboratorios** | Reservaciones por semana, clases que se repiten y bitácora de uso. |
| 💿 **Software y licencias** | Programas instalados en cada equipo y aviso de licencias excedidas o por vencer. |
| 📦 **Consumibles** | Existencias de tinta, tóner y otros materiales, con aviso cuando hay que pedir. |
| 📊 **Reportes** | Estadísticas de fallas y equipos, y listas para descargar en Excel o PDF. |

| Se lleva bien con | Cómo |
|---|---|
| 📗 **Excel** | Importa el inventario y exporta cualquier lista con sus filtros. |
| 📄 **PDF** | Listas, vales de préstamo e inventario por ubicación con renglones para firmar. |
| 📱 **Celular** | El código QR de la etiqueta abre la ficha del equipo en la red del plantel. |
| 🌐 **Red local** | Las PCs de oficina lo usan desde el navegador. |
| 💾 **USB o carpeta en la nube** | Copia cada respaldo a otra unidad o a una carpeta que se sincroniza cuando hay internet. |
| 🪟 **Windows** | Instalador, ícono junto al reloj y arranque junto con Windows. |

<details>
<summary><b>📋 Lista completa de funciones</b></summary>

<br>

**Inventario**
- Alta, edición, traslado, cambio de estado y baja de bienes (nunca se borran).
- Búsqueda por folio (`EQ-42`, `eq42`), número de inventario, serie, marca, modelo o responsable, y filtros por ubicación, tipo y estado.
- Especificaciones de computadoras (procesador, RAM, disco y sistema operativo) y periféricos asignados.
- Historial de movimientos de cada bien.
- Importación desde Excel con plantilla, reconocimiento de encabezados comunes, asignación de periféricos a su computadora, vista previa y confirmación en una sola transacción.
- Hoja impresa de cada equipo, con sus periféricos, fallas, mantenimientos y firmas.

**Fallas y mantenimiento**
- Reportes con folio anual `F-2026-0001`, tipo, causa, prioridad y notas de seguimiento.
- Ciclo completo: abierta, en proceso, resuelta o cancelada, y se puede reabrir.
- Aviso de equipos marcados con falla que no tienen reporte pendiente.
- Hoja impresa de una sola falla para firmar o guardar como PDF.
- Registro de servicios a un equipo o a varios a la vez, ligados a la falla que atendieron.
- Mantenimiento preventivo calculado a partir del último servicio de cada tipo.

**Préstamos**
- Vale con folio `P-2026-0001`, varios equipos y fecha comprometida de regreso.
- Devolución parcial o total; si un equipo regresa dañado, se abre su reporte de falla.
- Prórroga con motivo y cancelación sin borrar el préstamo.

**Laboratorios, software y consumibles**
- Horario semanal por laboratorio, de lunes a sábado, de 07:00 a 21:00.
- Reservaciones sin empalmes, clases repetidas hasta por 26 semanas y cancelación.
- Bitácora de uso con los alumnos, la actividad y las fallas del día en ese lugar.
- Catálogo de programas con tipo de licencia, número de licencias y vencimiento.
- Consumibles con entradas, salidas, conteos y mínimo para pedir.

**Reportes y etiquetas**
- Exportación a Excel y PDF de las listas, con sus filtros.
- Fallas del año por tipo, causa y ubicación; antigüedad de los equipos; y computadoras que no cumplen una RAM o un disco mínimos.
- Etiquetas con código QR en dos tamaños, por ubicación o por lista de folios.

**Seguridad y respaldos**
- Usuarios con roles y permisos, contraseñas guardadas como hash y bloqueo tras intentos fallidos.
- Protección contra envíos falsificados en todos los formularios.
- Registro de cambios (auditoría) que no se puede modificar.
- Respaldo automático diario, respaldo manual, respaldo antes de actualizar y restauración.
- Copia de cada respaldo a una USB u otro disco, o a una carpeta sincronizada con la nube.

**Cortes de luz**
- Cada guardado se escribe en el disco antes de confirmarse.
- Respaldos y configuración se escriben completos o no se escriben; cada respaldo se revisa antes de aceptarlo.
- Borradores de los formularios en el navegador: lo que se estaba escribiendo se recupera al volver la luz.
- Revisión de la base al arrancar y modo de recuperación para restaurar el último respaldo sano.

**Windows y red**
- Instalador y versión portátil.
- Ícono junto al reloj para abrir o cerrar el sistema.
- Opción para iniciar junto con Windows y para permitir el acceso desde la red local.
- Todas las pantallas se adaptan al celular: las listas se ven como tarjetas.

**Ayuda**
- Manual de usuario dentro del programa: botón «Ayuda» en cada pantalla, búsqueda y capítulos para imprimir.
- El mismo manual en el repositorio y, junto con toda la documentación técnica, en un Word con cada versión.

</details>

<img src="docs/readme/separador.svg" alt="" width="100%">

## 🚀 Instalación

<table>
<tr>
<td width="64" align="center" valign="top"><h3>1</h3></td>
<td valign="top">

**Descarga.** Entra a [**Releases**](https://github.com/darkhmdda/SICE/releases/latest) y baja `SICE-instalador-X.Y.Z.exe`. ¿Sin permisos para instalar? Usa `SICE-portable-X.Y.Z.zip`: se descomprime y se abre `SICE.exe`.

</td>
</tr>
<tr>
<td align="center" valign="top"><h3>2</h3></td>
<td valign="top">

**Instala.** Ejecuta el instalador y elige **Iniciar junto con Windows** en la PC que hará de servidor, y **Permitir el acceso desde la red local** si otras PCs lo usarán.

</td>
</tr>
<tr>
<td align="center" valign="top"><h3>3</h3></td>
<td valign="top">

**Empieza.** Al terminar, el SICE se abre y pide crear la cuenta del administrador. Después: ubicaciones, usuarios e inventario (a mano o desde Excel).

</td>
</tr>
</table>

> [!NOTE]
> Si Windows muestra «Windows protegió su PC», elige **Más información → Ejecutar de todas formas**. Para que las PCs del plantel reconozcan la firma del SICE, ejecuta una vez `confiar-en-sice.bat` como administrador (viene en Releases junto al instalador; ver [firma del programa](docs/empaquetado.md#firma-del-programa-gratuita)).
>
> **Para actualizar**, ejecuta el instalador de la versión nueva: los datos se conservan y se respaldan solos antes de cambiar. Al desinstalar, los datos de `C:\ProgramData\SICE` no se borran.

Más detalles en la [guía de empaquetado e instalación](docs/empaquetado.md).

<details>
<summary><b>🛠️ Para desarrollo</b></summary>

<br>

Requisitos: Python 3.10 o superior.

En Windows, lo más fácil es dar **doble clic a `iniciar.bat`**: prepara todo la primera vez y muestra un menú (abrir en esta PC, en la red local, modo desarrollo, pruebas, construir el instalador, detener).

A mano:

```bash
python -m venv .venv
```

```bash
# Windows
.venv\Scripts\activate
# Linux / macOS
source .venv/bin/activate
```

```bash
pip install -r requirements-dev.txt
```

```bash
python run.py --debug
```

Abre <http://127.0.0.1:8090>. La primera vez, el sistema pide crear la cuenta del administrador.

Pruebas automáticas (más de 170):

```bash
pytest
```

Construir el ejecutable y el instalador de Windows:

```bash
python empaquetado/construir.py --instalador
```

Antes de cambiar algo, lee la [guía de desarrollo](docs/guia-desarrollo.md) y el [plan de fases](docs/plan-de-fases.md).

</details>

<img src="docs/readme/separador.svg" alt="" width="100%">

## 📚 Documentación

Toda la documentación está en [`docs/`](docs/README.md) y se actualiza con cada cambio. Cada versión en **Releases** la trae también en un solo **Word** (`SICE-documentacion-X.Y.Z.docx`), lista para imprimir o entregar.

| Documento | Para qué sirve |
|---|---|
| [Manual de usuario](docs/manual/README.md) | Cómo usar el SICE, paso a paso. También dentro del programa (botón «Ayuda») |
| [Plan de fases](docs/plan-de-fases.md) | Qué se construye en cada fase y en qué estado va |
| [Requerimientos](docs/requerimientos.md) | Los 21 problemas, los módulos y su trazabilidad |
| [Arquitectura](docs/arquitectura.md) | Cómo está hecho el sistema por dentro |
| [Base de datos](docs/base-de-datos.md) | Tablas y migraciones |
| [Guía de desarrollo](docs/guia-desarrollo.md) | Cómo trabajar en el proyecto y sus convenciones |
| [Decisiones técnicas](docs/decisiones/README.md) | Por qué se eligió cada cosa |
| [Módulos](docs/README.md) | Inventario, fallas, mantenimiento, préstamos, reportes, laboratorio, software, consumibles, usuarios, auditoría, respaldos y red |
| [Empaquetado](docs/empaquetado.md) | Instalador de Windows: descargar, instalar y construir |
| [Pendientes de validar](docs/pendientes-validacion.md) | Preguntas para el plantel y supuestos actuales |
| [Licencias de terceros](docs/licencias-de-terceros.md) | Bibliotecas que usa el SICE y sus licencias |
| [Historial de cambios](CHANGELOG.md) | Qué cambió en cada versión |

<img src="docs/readme/separador.svg" alt="" width="100%">

## 🎨 Identidad visual

<table>
<tr>
<td width="140" align="center" valign="middle">
<img src="sice/static/img/sice.svg" alt="Logo del SICE" width="96">
</td>
<td valign="middle">

**El logo es una caja.** Una caja de inventario en perspectiva, blanca sobre el verde del sistema, con su cinta de cierre. Tiene una versión para tamaños chicos (`sice-chico.svg`), con trazos más gruesos para la pestaña del navegador y la barra de tareas.

Archivos en [`sice/static/img/`](sice/static/img/). El banner de este documento usa la tipografía Inter.

</td>
</tr>
</table>

<img src="docs/readme/paleta.svg" alt="Paleta de colores: Verde SICE #1F6F43, Verde profundo #183D29, Verde salvia #9FC2AE, Verde niebla #E3F0E8 y Gris papel #F5F6F8" width="100%">

<img src="docs/readme/separador.svg" alt="" width="100%">

## Licencia

**Software propietario. Todos los derechos reservados.** Ver [`LICENSE`](LICENSE).

Que el código se pueda ver aquí no da permiso para usarlo. Sin autorización por escrito del autor, no se permite copiarlo, modificarlo, distribuirlo, venderlo ni usarlo en otro programa. El CECyTEM plantel Senguio está autorizado a instalarlo y usarlo para administrar sus propios equipos.

Las bibliotecas de terceros conservan sus propias licencias: ver [licencias de terceros](docs/licencias-de-terceros.md).

<br>

<div align="center">
<img src="sice/static/img/sice.svg" alt="SICE" width="44">

**SICE** · hecho para que ningún equipo del plantel se quede sin lugar, sin dueño ni sin atención.

<sub>Las capturas usan datos de demostración inventados: las personas, los equipos y los números de inventario son ficticios.</sub>

</div>
