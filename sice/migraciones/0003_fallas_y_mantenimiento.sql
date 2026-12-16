-- Migración 0003: reportes de falla y mantenimiento (Fase 2).
-- Ver docs/base-de-datos.md, docs/modulos/fallas.md y docs/modulos/mantenimiento.md.
--
-- * fallas: cada reporte, con folio anual F-2027-0001 (anio + numero), prioridad,
--   estado (abierta → en_proceso → resuelta / cancelada) y causa.
-- * fallas_seguimiento: bitácora de cada falla (reporte, atención, notas, cierre,
--   reapertura). No se puede modificar ni borrar.
-- * mantenimientos: servicios hechos a un bien (limpieza, formateo, reparación…),
--   opcionalmente ligados a la falla que resolvieron. No se modifican ni borran.
--
-- «tipo» y «causa» se validan en el código (sice/catalogos.py) para poder
-- agregar valores sin migración; «estado» y «prioridad» llevan CHECK.

CREATE TABLE fallas (
    id                INTEGER PRIMARY KEY,
    anio              INTEGER NOT NULL,
    numero            INTEGER NOT NULL,           -- consecutivo dentro del año
    bien_id           INTEGER NOT NULL REFERENCES bienes (id),
    fecha_reporte     TEXT    NOT NULL,
    reportado_por     TEXT    NOT NULL,           -- persona que vio la falla (docente, alumno, personal)
    grupo             TEXT,                       -- grupo que usaba el equipo, si se sabe
    descripcion       TEXT    NOT NULL,
    tipo              TEXT    NOT NULL,
    prioridad         TEXT    NOT NULL DEFAULT 'media' CHECK (prioridad IN ('baja', 'media', 'alta')),
    estado            TEXT    NOT NULL DEFAULT 'abierta'
                      CHECK (estado IN ('abierta', 'en_proceso', 'resuelta', 'cancelada')),
    causa             TEXT,                       -- probable al reportar; obligatoria al resolver
    atendida_por_id   INTEGER REFERENCES usuarios (id),
    fecha_atencion    TEXT,
    solucion          TEXT,
    fecha_cierre      TEXT,
    cerrada_por_id    INTEGER REFERENCES usuarios (id),
    capturada_por_id  INTEGER REFERENCES usuarios (id),
    creado_en         TEXT    NOT NULL,
    actualizado_en    TEXT    NOT NULL,
    UNIQUE (anio, numero),
    CHECK (estado != 'resuelta' OR (solucion IS NOT NULL AND causa IS NOT NULL AND fecha_cierre IS NOT NULL)),
    CHECK (estado != 'cancelada' OR fecha_cierre IS NOT NULL)
);

CREATE INDEX ix_fallas_estado ON fallas (estado, prioridad, fecha_reporte);
CREATE INDEX ix_fallas_bien   ON fallas (bien_id);

CREATE TABLE fallas_seguimiento (
    id               INTEGER PRIMARY KEY,
    falla_id         INTEGER NOT NULL REFERENCES fallas (id),
    fecha            TEXT    NOT NULL,
    usuario_id       INTEGER REFERENCES usuarios (id),
    tipo             TEXT    NOT NULL
                     CHECK (tipo IN ('reporte', 'atencion', 'nota', 'prioridad', 'resolucion', 'cancelacion', 'reapertura')),
    estado_anterior  TEXT,
    estado_nuevo     TEXT,
    nota             TEXT
);

CREATE INDEX ix_seguimiento_falla ON fallas_seguimiento (falla_id, id);

CREATE TABLE mantenimientos (
    id             INTEGER PRIMARY KEY,
    bien_id        INTEGER NOT NULL REFERENCES bienes (id),
    falla_id       INTEGER REFERENCES fallas (id),
    fecha          TEXT    NOT NULL,              -- AAAA-MM-DD: cuándo se hizo el servicio
    tipo           TEXT    NOT NULL,
    descripcion    TEXT,
    realizado_por  TEXT,                          -- persona que hizo el servicio
    usuario_id     INTEGER REFERENCES usuarios (id),  -- quién lo capturó
    creado_en      TEXT    NOT NULL
);

CREATE INDEX ix_mantenimientos_bien  ON mantenimientos (bien_id, fecha);
CREATE INDEX ix_mantenimientos_fecha ON mantenimientos (fecha);

CREATE TRIGGER fallas_no_borrar
BEFORE DELETE ON fallas
BEGIN
    SELECT RAISE(ABORT, 'Las fallas no se borran: se cancelan');
END;

CREATE TRIGGER seguimiento_no_modificar
BEFORE UPDATE ON fallas_seguimiento
BEGIN
    SELECT RAISE(ABORT, 'El seguimiento de una falla no se puede modificar');
END;

CREATE TRIGGER seguimiento_no_borrar
BEFORE DELETE ON fallas_seguimiento
BEGIN
    SELECT RAISE(ABORT, 'El seguimiento de una falla no se puede borrar');
END;

CREATE TRIGGER mantenimientos_no_modificar
BEFORE UPDATE ON mantenimientos
BEGIN
    SELECT RAISE(ABORT, 'Un mantenimiento registrado no se puede modificar');
END;

CREATE TRIGGER mantenimientos_no_borrar
BEFORE DELETE ON mantenimientos
BEGIN
    SELECT RAISE(ABORT, 'Un mantenimiento registrado no se puede borrar');
END;
