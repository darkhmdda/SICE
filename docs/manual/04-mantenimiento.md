# Mantenimiento

**Quién puede:** todos consultan los servicios y el calendario preventivo. Solo el **administrador** registra servicios y crea o cambia los planes.

El menú **Mantenimiento** tiene dos pestañas: **Servicios realizados** (lo que ya se hizo) y **Preventivo** (lo que toca hacer).

## Registrar un servicio

Cada limpieza, formateo, instalación, reparación, cambio de pieza o actualización de antivirus se registra para saber qué se le ha hecho a cada equipo.

**A un equipo:** **Mantenimiento → Registrar servicio** (o **Mantenimiento** en la ficha del equipo), pestaña **Un equipo**.

1. **Equipo:** escribe el folio, la marca o la descripción y elígelo.
2. **Servicio:** limpieza, formateo o reinstalación, instalación de programas, actualización de antivirus, reparación, cambio de pieza, configuración u optimización, revisión general u otro.
3. **Fecha** (no puede ser futura) y **Realizó** (quién lo hizo).
4. **Descripción** (opcional): por ejemplo, «se instaló el paquete de oficina y se limpió el disco».
5. Haz clic en **Registrar**.

**A todo un laboratorio:** pestaña **Varios equipos de una ubicación**.

1. Elige la ubicación. Aparecen sus equipos, con las computadoras ya marcadas.
2. Ajusta la selección (**Marcar todos** o **Ninguno**).
3. Llena el servicio, la fecha y quién lo hizo, y haz clic en **Registrar**.

Se guarda **un servicio por cada equipo marcado**. Es ideal para «limpieza de todo el Laboratorio 1» o «antivirus actualizado por USB en el Laboratorio 2».

> [!NOTE]
> Al [resolver una falla](03-fallas.md#atender-y-resolver-administrador), el servicio se registra solo si dejas marcada esa casilla.

> [!WARNING]
> Un servicio registrado **no se puede modificar ni borrar**. Si algo se capturó mal, registra otro servicio con la aclaración en la descripción.

## Consultar los servicios

**Servicios realizados** muestra todos, del más reciente al más antiguo, con filtros por servicio, ubicación y fechas, y un buscador (equipo, descripción o quién lo hizo). **Exportar** descarga la lista en Excel o PDF.

Los servicios de un equipo también están en su ficha, y los de una falla, en el detalle de la falla.

## Mantenimiento preventivo

El preventivo dice **a qué equipos ya les toca** un servicio que se repite, como el antivirus o la limpieza. No hay que capturar nada aparte: el SICE lo calcula con los servicios que ya registras.

**Cómo se calcula:** próxima fecha = último servicio de ese tipo + cada cuántos días. Si un equipo nunca lo ha tenido, le toca ya.

| Estado | Significa |
|---|---|
| **Toca ya** | La fecha llegó o ya pasó |
| **Próximo** | Toca en los próximos 7 días |
| **Al día** | Todavía no toca |

Solo cuentan los equipos **en uso** (que funcionan o tienen falla). Los que están fuera de servicio o dados de baja no.

**Planes que vienen de inicio** (se pueden cambiar o desactivar):

- **Actualizar antivirus** cada 30 días en las computadoras, con los pasos para hacerlo por USB, sin internet.
- **Limpieza física** cada 180 días.

![Pestaña Preventivo con lo que toca por ubicación](img/preventivo.png)

### Hacer lo que toca

1. Abre **Mantenimiento → Preventivo**.
2. En el plan, busca la ubicación y haz clic en **Registrar**.
3. Se abre el registro de varios equipos con el servicio elegido y **ya marcados los equipos a los que les toca**.
4. Revisa, pon la fecha y quién lo hizo, y haz clic en **Registrar**.

Al registrarlo, esos equipos pasan a **Al día**. El número amarillo del menú y el tablero de inicio muestran cuántos equipos tienen algo que **toca ya**.

**Para imprimir la lista de pendientes:** usa **Exportar** en **Preventivo**. El PDF trae una columna para anotar la fecha y la firma al hacerlo.

### Crear o cambiar un plan

**Preventivo → Nuevo plan**, o abre un plan y edítalo.

1. **Nombre**, por ejemplo «Actualizar antivirus».
2. **Servicio que se repite** y **Cada cuántos días** (30 = mensual, 180 = semestral, 365 = anual).
3. **Equipos a los que aplica:** los tipos de equipo y, si quieres, una sola **Ubicación**.
4. **Cómo hacerlo** (opcional): los pasos, para quien lo haga.
5. Haz clic en **Guardar**.

Los planes no se borran: se desactivan, y aparecen en **Planes desactivados**.
