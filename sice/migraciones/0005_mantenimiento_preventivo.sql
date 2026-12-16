-- Migración 0005: mantenimiento preventivo (Fase 5).
-- Ver docs/base-de-datos.md y docs/modulos/mantenimiento.md.
--
-- * planes_mantenimiento: qué servicio se repite, cada cuántos días y a qué
--   equipos aplica (tipos de bien y, opcionalmente, una sola ubicación).
--   La fecha del último servicio de cada equipo NO se guarda aquí: se toma de
--   «mantenimientos» (el último servicio del mismo tipo). Así, registrar el
--   servicio como siempre basta para que el recordatorio se actualice.
-- * La «última actualización del antivirus» (problema 14) es el último
--   mantenimiento de tipo «antivirus»; el plan de antivirus avisa cuándo toca.
--
-- Los planes no se borran: se desactivan. «tipo_mantenimiento» y «tipos_bien»
-- se validan en el código (sice/catalogos.py), como en la migración 0003.

CREATE TABLE planes_mantenimiento (
    id                  INTEGER PRIMARY KEY,
    nombre              TEXT    NOT NULL,
    tipo_mantenimiento  TEXT    NOT NULL,             -- clave de TIPOS_MANTENIMIENTO
    frecuencia_dias     INTEGER NOT NULL CHECK (frecuencia_dias BETWEEN 1 AND 3650),
    tipos_bien          TEXT    NOT NULL,             -- claves de TIPOS_BIEN separadas por comas
    ubicacion_id        INTEGER REFERENCES ubicaciones (id),  -- NULL = todas las ubicaciones
    instrucciones       TEXT,                         -- pasos a seguir (p. ej. antivirus por USB)
    activo              INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1)),
    creado_en           TEXT    NOT NULL,
    actualizado_en      TEXT    NOT NULL
);

CREATE INDEX ix_mantenimientos_bien_tipo ON mantenimientos (bien_id, tipo, fecha);

CREATE TRIGGER planes_mantenimiento_no_borrar
BEFORE DELETE ON planes_mantenimiento
BEGIN
    SELECT RAISE(ABORT, 'Los planes de mantenimiento no se borran: se desactivan');
END;

-- Planes iniciales (supuestos: ver docs/pendientes-validacion.md). Se pueden
-- cambiar o desactivar desde Mantenimiento → Preventivo.
INSERT INTO planes_mantenimiento
    (nombre, tipo_mantenimiento, frecuencia_dias, tipos_bien, instrucciones, creado_en, actualizado_en)
VALUES
    ('Actualizar antivirus', 'antivirus', 30, 'pc,laptop',
     'Las PCs del laboratorio no tienen internet:
1. En una PC con internet, descarga la actualización sin conexión del antivirus.
2. Revisa esa USB con el antivirus y cópiala.
3. En cada equipo, instala la actualización desde la USB.
4. Registra el servicio en el SICE (puedes marcar todo el laboratorio a la vez).',
     strftime('%Y-%m-%d %H:%M:%S', 'now', 'localtime'), strftime('%Y-%m-%d %H:%M:%S', 'now', 'localtime')),
    ('Limpieza física', 'limpieza', 180, 'pc,laptop',
     'Limpieza de polvo (gabinete, ventiladores, teclado y mouse) con el equipo apagado y desconectado.',
     strftime('%Y-%m-%d %H:%M:%S', 'now', 'localtime'), strftime('%Y-%m-%d %H:%M:%S', 'now', 'localtime'));
