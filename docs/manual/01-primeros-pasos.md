# Primeros pasos

## Qué es el SICE

El SICE es un programa que se usa desde el navegador, pero **no necesita internet**. Se instala en una PC del plantel (la «PC del servidor») y ahí se guarda toda la información. Las demás PCs de la red del plantel pueden entrar a él escribiendo su dirección en el navegador, si el encargado lo permite.

Todo lo que se registra queda guardado a nombre de quien lo hizo, con fecha y hora. Nada importante se borra: los equipos se **dan de baja**, los usuarios se **desactivan** y los préstamos se **cancelan**, pero su historial se conserva.

## Abrir el SICE

**En la PC del servidor:**

1. Busca el ícono **SICE** en el escritorio o en el menú Inicio y ábrelo.
2. Se abre una ventana con la pantalla para entrar.

Junto al reloj de Windows aparece el ícono del SICE mientras está funcionando. Cerrar la ventana **no apaga** el SICE: las demás PCs pueden seguir usándolo. Con clic derecho en ese ícono hay más opciones (ver [Administración](09-administracion.md#el-ícono-junto-al-reloj)).

**En otra PC del plantel:**

1. Abre el navegador (por ejemplo, Edge o Chrome).
2. Escribe la dirección que te dé el encargado, por ejemplo `http://192.168.1.10:8090`.
3. Guárdala en favoritos para la próxima vez.

> [!NOTE]
> Si no abre en otra PC, el acceso desde la red puede estar apagado o la PC del servidor puede estar apagada. Ver [Preguntas frecuentes](10-preguntas-frecuentes.md).

## La primera vez: crear el administrador

La primera vez que se abre el SICE después de instalarlo, pide crear la cuenta del **administrador**, que es la del encargado del inventario:

1. Escribe tu **Nombre completo**, el **Usuario** con el que vas a entrar y una **Contraseña** de al menos 8 caracteres (dos veces).
2. Haz clic en **Crear administrador**.

Esta pantalla solo aparece una vez. Después, el administrador crea las cuentas de los demás desde **Administración → Usuarios** (ver [Administración](09-administracion.md#usuarios)).

## Entrar y salir

1. Escribe tu **Usuario** y tu **Contraseña** y haz clic en **Entrar**.
2. Para salir, haz clic en tu nombre (arriba a la derecha) → **Cerrar sesión**.

- El usuario no distingue mayúsculas; la contraseña sí.
- La sesión dura 8 horas. Después hay que volver a entrar.
- Si te equivocas de contraseña 5 veces seguidas, esa PC debe esperar 15 minutos antes de volver a intentar.

**Contraseña temporal:** cuando el administrador te crea la cuenta o te restablece la contraseña, la primera vez que entres el SICE te pedirá cambiarla por una tuya.

**Cambiar tu contraseña:** clic en tu nombre → **Cambiar contraseña**.

> [!IMPORTANT]
> No compartas tu usuario. Todo lo que se hace con él queda registrado a tu nombre.

## El menú

La barra verde de arriba siempre está visible. Según tu tipo de usuario verás algunas de estas opciones:

| Menú | Para qué |
|---|---|
| **Inicio** | El tablero con lo pendiente del día |
| **Inventario** | Equipos, sus fichas, búsqueda e importación desde Excel |
| **Fallas** | Reportes de falla y su seguimiento |
| **Mantenimiento** | Servicios realizados y mantenimiento preventivo |
| **Préstamos** | Vales de préstamo y devoluciones |
| **Reportes** | Estadísticas, listas para descargar y etiquetas |
| **Laboratorios** | Reservaciones y bitácora de uso |
| **Recursos** | Software y licencias, y consumibles |
| **Administración** | Usuarios, ubicaciones, respaldos y registro de cambios |
| **Ayuda** | Este manual, abierto en el capítulo de la pantalla actual |

Justo debajo del logo del SICE están los botones **←** (atrás), **→** (adelante) y **⟳** (recargar), porque la ventana del SICE no tiene los del navegador. También funcionan **Alt + ←**, **Alt + →** y **F5**.

Los **números de color** junto a un menú avisan de algo pendiente: rojo para fallas atrasadas o préstamos vencidos, amarillo para mantenimientos que ya tocan o consumibles por agotarse.

## El tablero de inicio

Al entrar se ve el **tablero**, con lo que hay que atender:

- **Fallas pendientes**, por prioridad, y las más urgentes.
- **Préstamos vencidos o que vencen hoy**.
- **Mantenimiento preventivo** que ya toca.
- **Laboratorios hoy**: las reservaciones del día.
- **Licencias de software** y **Consumibles por pedir**, solo cuando hay algo que avisar.
- Botones rápidos: **Reportar falla** y **Nuevo préstamo**.

![Tablero de inicio con los pendientes del día](img/inicio.png)

## En el celular

Si está activado el acceso desde otras PCs, el SICE también se usa desde el navegador del celular, conectado a la misma red (Wi-Fi) del plantel, con la misma dirección que las demás PCs.

- El menú se abre con el botón **☰** de arriba a la derecha.
- Las listas se ven como **tarjetas** (también en tablets): cada renglón muestra todos sus datos, uno debajo de otro.
- El menú y los botones **← → ⟳** están en todas las páginas, también en las de imprimir (etiquetas, hojas y vale); al imprimir no salen en el papel.
- Cada quien ve las mismas opciones que en la PC, según su tipo de usuario. Por ejemplo, **Nuevo bien**, **Etiquetas** e **Importar desde Excel** solo aparecen si entras como administrador.

## Tipos de usuario

| Puede… | Administrador | Oficina | Docente |
|---|:-:|:-:|:-:|
| Consultar el inventario, las fichas y el mantenimiento | ✅ | ✅ | ✅ |
| Reportar fallas y agregar notas | ✅ | ✅ | ✅ |
| Reservar laboratorios y llenar la bitácora | ✅ | ✅ | ✅ |
| Registrar préstamos y devoluciones | ✅ | ✅ | — |
| Manejar consumibles | ✅ | ✅ | — |
| Dar de alta, editar, trasladar y dar de baja equipos; importar desde Excel | ✅ | — | — |
| Atender y cerrar fallas; registrar mantenimiento | ✅ | — | — |
| Software, etiquetas, usuarios, respaldos y registro de cambios | ✅ | — | — |

El **administrador** es el encargado del inventario. **Oficina** es el personal administrativo y **Docente**, los profesores.

## Buscar y filtrar

Casi todas las listas tienen arriba un **buscador** y **filtros** (por ubicación, tipo, estado, fechas…). Escribe y haz clic en **Buscar**.

- Los equipos se encuentran por su folio, también escrito corto: «EQ-42» o «eq42» encuentran **EQ-00042**.
- Las fallas, por su folio: «F-2026-3».
- Para quitar los filtros, usa **Limpiar** (en el inventario) o vuelve a abrir esa opción del menú.

## Si se va la luz mientras escribes

Lo que escribes en un formulario se guarda solo en esa PC mientras lo llenas. Si se va la luz (o se cierra el navegador) antes de **Guardar**, al volver a abrir esa página aparece un aviso y tus datos siguen ahí. Si no los quieres, haz clic en **Descartar**.

Lo que ya se guardó **no se pierde** con un apagón. Más detalles en [Administración](09-administracion.md#si-se-va-la-luz).
