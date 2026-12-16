# 0018 · Configuración desde el ícono y apagado completo con «Salir»

- **Estado:** aceptada
- **Fecha:** 2026-12-16
- **Versión:** 0.10.1

## Contexto

- **«Salir» no apagaba el SICE.** El cuadro «¿Detener el SICE?» se aceptaba, pero el programa seguía corriendo y solo se podía cerrar con el Administrador de tareas. La causa: `server.close()` de waitress solo cierra el socket que escucha; las conexiones que la ventana del SICE deja abiertas («keep-alive») seguían atendiéndose y el hilo del servidor nunca terminaba. «Reiniciar servidor» tenía el mismo problema: el servidor anterior seguía vivo.
- Se pidió poder cambiar **después de instalar** las opciones «Servidor» del instalador (iniciar junto con Windows y acceso desde otras PCs) sin volver a instalar.

## Decisión

1. **Ciclo propio del servidor:** `Servidor` corre el ciclo de waitress con una bandera. `detener()` la activa y despierta el ciclo, que cierra todas las conexiones y los hilos de trabajo desde el mismo hilo del servidor. Lo que se estaba guardando termina antes de cerrar.
2. **«Salir» cierra el proceso:** primero se quita el ícono, luego se detiene el servidor y el proceso termina con `os._exit(0)`, para que nunca quede vivo sin ícono.
3. **Submenú «Configuración»** en el ícono, con los mismos textos del instalador:
   - **Iniciar el SICE junto con Windows:** crea o quita el mismo acceso directo que crea el instalador (`SICE (segundo plano).lnk` en la carpeta Inicio de todos los usuarios). Esa carpeta necesita administrador: el ícono vuelve a abrir `SICE.exe --inicio-windows si|no` con permiso de administrador y Windows lo pide. Se usa la misma ruta para que el desinstalador lo siga quitando.
   - **Permitir el acceso desde otras PCs de la red local:** la opción que ya existía (se guarda en `sice.ini`, sin administrador), movida aquí.

## Alternativas descartadas

- **Pantalla de configuración en la página web:** el inicio con Windows es de la PC del servidor y necesita administrador; desde otra PC no tiene sentido.
- **Inicio por usuario (`HKCU\...\Run`) sin administrador:** quedarían dos formas de arrancar y la del instalador no se podría quitar sin permisos.

## Consecuencias

- El CI comprueba en Windows que `--inicio-windows no/si` quita y crea el acceso directo con el destino correcto, y que el desinstalador lo quita.
- Prueba automática: detener con una conexión abierta termina en menos de 3 segundos y sin hilos vivos.
