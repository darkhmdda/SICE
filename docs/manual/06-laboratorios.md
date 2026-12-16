# Laboratorios

**Quién puede:** todos ven el horario y la bitácora, reservan y registran el uso. Cada quien cancela o corrige **lo suyo**; el **administrador** puede cancelar o corregir lo de cualquiera.

El menú **Laboratorios** tiene dos pestañas: **Reservaciones** y **Bitácora de uso**.

## Reservaciones

**Laboratorios → Reservaciones** muestra el **horario de la semana** de un laboratorio, de lunes a sábado y de 07:00 a 21:00.

- Elige el laboratorio arriba.
- Usa los botones para ir a la semana anterior, la siguiente o la actual.
- Cada reservación aparece en su hora, con el grupo y el docente. Una palomita indica que ya tiene su registro en la bitácora.

![Horario semanal de un laboratorio](img/laboratorio.png)

### Reservar

1. Haz clic en un espacio libre del horario (ya trae el día y la hora), o en **Reservar**.
2. Revisa **Laboratorio**, **Fecha** y el horario (**De** … a …).
3. Escribe el **Grupo**, el **Docente responsable** y, si quieres, la **Práctica o materia**.
4. Para el horario de todo el semestre, llena **Repetir cada semana hasta** (máximo 26 semanas).
5. Haz clic en **Reservar**.

Reglas:

- **Las reservaciones nunca se enciman.** Si el horario choca con otra del mismo laboratorio, el SICE no la guarda y dice con cuál choca. Una que empieza justo cuando otra termina sí cabe.
- No se reserva en una fecha pasada, en domingo ni fuera del horario del plantel.
- Si repites cada semana y **alguna** semana choca, no se reserva ninguna y se listan los choques. Ajusta el horario o la fecha final y vuelve a intentar.

Solo se pueden reservar las ubicaciones de tipo **Laboratorio** (ver [Ubicaciones](02-inventario.md#ubicaciones)).

### Cancelar una reservación

Abre la reservación, haz clic en **Cancelar reservación**, escribe el **Motivo** y confirma. El horario queda libre. La reservación no se borra: queda como cancelada.

## Bitácora de uso

La bitácora registra **quién usó el laboratorio, cuándo y si pasó algo**. Sirve para saber qué grupo estaba cuando se dañó o desconfiguró un equipo.

### Registrar el uso

Lo más fácil es desde la reservación: ábrela y haz clic en **Registrar el uso en la bitácora**; los datos ya vienen llenos. Si no había reservación, usa **Bitácora de uso → Registrar uso**.

1. Revisa **Laboratorio**, **Fecha**, **Entrada** y **Salida**.
2. **Grupo**, número de **Alumnos** y **Responsable**.
3. **Actividad o práctica**.
4. **Incidencias:** equipo maltratado, desconfigurado, faltante… Déjalo vacío si no pasó nada.
5. Haz clic en **Guardar**.

La fecha no puede ser futura: la bitácora es de lo que ya pasó. Cada reservación tiene un solo registro.

> [!TIP]
> Si en la sesión se dañó un equipo, además de anotarlo en **Incidencias**, [reporta la falla](03-fallas.md#reportar-una-falla). El registro de la bitácora muestra las fallas reportadas ese día en ese laboratorio.

### Consultar y corregir

**Bitácora de uso** lista los registros con buscador (grupo, responsable, actividad, incidencias), filtros por laboratorio y fechas, y **Solo con incidencias**. **Exportar** la descarga en Excel o PDF.

Para corregir un registro, ábrelo y edítalo. Lo puede hacer quien lo capturó o el administrador, y el cambio queda en el registro de cambios con el antes y el después. Los registros no se borran.
