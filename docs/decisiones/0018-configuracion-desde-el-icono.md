# 0018 · Configuración desde el ícono y apagado completo con «Salir»

- **Estado:** aceptada
- **Fecha:** 2026-12-16
- **Versión:** 0.10.1

## Contexto

- **«Salir» no apagaba el SICE.** El cuadro «¿Detener el SICE?» se aceptaba, pero el programa seguía corriendo y solo se podía cerrar con el Administrador de tareas. La causa: `server.close()` de waitress solo cierra el socket que escucha; las conexiones que la ventana del SICE deja abiertas («keep-alive») seguían atendiéndose y el hilo del servidor nunca terminaba. «Reiniciar servidor» tenía el mismo problema: el servidor anterior seguía vivo.
- Se pidió poder cambiar **después de instalar** las opciones «Servidor» del instalador (iniciar junto con Windows y acceso desde otras PCs) sin volver a instalar.

## Decisión

1. **Ciclo propio del servidor:** `Servidor` corre el ciclo de waitress con una bandera. `detener()` la activa y despierta el ciclo, que cierra todas las conexiones y los hilos de trabajo desde el mismo hilo del servidor. Lo que se estaba guardando termina antes de cerrar.
2. **«Salir» cierra el proceso, pase lo que pase** (reforzado en 0.10.2, porque en 0.10.1 seguía sin cerrarse en Windows): el ícono se quita y el apagado corre en **su propio hilo** (`terminar()`), sin esperar a que termine el ciclo del ícono. Detiene el servidor, escribe «SICE detenido» en `sice.log` y cierra con `os._exit(0)`. Un vigilante cierra el proceso a los 20 s si algo se atora.
   - **`SICE.exe --detener`** pide lo mismo al SICE que está corriendo (evento de Windows `SICE_CECyTEM_Senguio_detener`). Lo usan el CI, que comprueba en Windows real que el `.exe` con ícono y una conexión abierta se apaga, y el desinstalador, antes de forzar el cierre.
3. **Submenú «Configuración»** en el ícono, con los mismos textos del instalador:
   - **Iniciar el SICE junto con Windows:** crea o quita el mismo acceso directo que crea el instalador (`SICE (segundo plano).lnk` en la carpeta Inicio de todos los usuarios). Esa carpeta necesita administrador: el ícono vuelve a abrir `SICE.exe --inicio-windows si|no` con permiso de administrador y Windows lo pide. Se usa la misma ruta para que el desinstalador lo siga quitando.
   - **Permitir el acceso desde otras PCs de la red local:** la opción que ya existía (se guarda en `sice.ini`, sin administrador), movida aquí.

4. **El cuadro «¿Detener el SICE?» se abre en su propio hilo** (0.11.0). Abierto dentro del hilo del ícono, el cuadro quedaba congelado: ni «Sí» ni «No» respondían. Lo mismo para el aviso de error del respaldo.
5. **Botón «Detener el SICE» dentro del programa** (0.11.0): en el menú del nombre del usuario y en Respaldos y red. Solo para el administrador, solo en `SICE.exe` y solo desde la PC del servidor (desde otra PC nadie podría volver a encenderlo). Queda en el registro de cambios (`sistema.detener`). El CI lo prueba con el `.exe` real y el ícono activo.

## Alternativas descartadas

- **Pantalla de configuración en la página web:** el inicio con Windows es de la PC del servidor y necesita administrador; desde otra PC no tiene sentido.
- **Inicio por usuario (`HKCU\...\Run`) sin administrador:** quedarían dos formas de arrancar y la del instalador no se podría quitar sin permisos.

## Consecuencias

- El CI comprueba en Windows que `--inicio-windows no/si` quita y crea el acceso directo con el destino correcto, y que el desinstalador lo quita.
- Prueba automática: detener con una conexión abierta termina en menos de 3 segundos y sin hilos vivos.
