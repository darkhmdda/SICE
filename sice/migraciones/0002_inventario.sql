-- Migración 0002: inventario de equipos (Fase 1).
-- Ver docs/base-de-datos.md y docs/modulos/inventario.md.
--
-- * ubicaciones: laboratorios, oficinas, bodega… (se desactivan, no se borran)
-- * bienes: todo lo inventariable en una sola tabla con campo «tipo»
-- * movimientos: historial de cada bien (alta, traslados, estados, asignación, baja);
--   no se puede modificar ni borrar.
--
-- El folio que se muestra (EQ-00001) se deriva del id; no se guarda.
-- «tipo» se valida en el código (sice/inventario.py) y no con CHECK, para poder
-- agregar tipos sin reconstruir la tabla. «estado» sí lleva CHECK porque es fijo.

CREATE TABLE ubicaciones (
    id              INTEGER PRIMARY KEY,
    nombre          TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    tipo            TEXT    NOT NULL CHECK (tipo IN ('laboratorio', 'oficina', 'bodega', 'aula', 'otro')),
    descripcion     TEXT,
    activo          INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1)),
    creado_en       TEXT    NOT NULL,
    actualizado_en  TEXT    NOT NULL
);

CREATE TABLE bienes (
    id                         INTEGER PRIMARY KEY,
    tipo                       TEXT    NOT NULL,
    numero_inventario_oficial  TEXT    COLLATE NOCASE,
    marca                      TEXT,
    modelo                     TEXT,
    numero_serie               TEXT    COLLATE NOCASE,
    descripcion                TEXT,
    ubicacion_id               INTEGER NOT NULL REFERENCES ubicaciones (id),
    asignado_a_id              INTEGER REFERENCES bienes (id),   -- periférico que pertenece a una PC
    responsable_resguardo      TEXT,
    estado                     TEXT    NOT NULL DEFAULT 'funciona'
                               CHECK (estado IN ('funciona', 'con_falla', 'fuera_de_servicio', 'dado_de_baja')),
    fecha_adquisicion          TEXT,   -- AAAA-MM-DD
    procesador                 TEXT,
    ram_gb                     REAL    CHECK (ram_gb IS NULL OR ram_gb > 0),
    disco_gb                   REAL    CHECK (disco_gb IS NULL OR disco_gb > 0),
    sistema_operativo          TEXT,
    observaciones              TEXT,
    motivo_baja                TEXT,
    fecha_baja                 TEXT,
    creado_en                  TEXT    NOT NULL,
    actualizado_en             TEXT    NOT NULL,
    CHECK (asignado_a_id IS NULL OR asignado_a_id != id),
    CHECK (estado != 'dado_de_baja' OR (motivo_baja IS NOT NULL AND fecha_baja IS NOT NULL))
);

-- El número oficial es opcional, pero si existe no se puede repetir.
CREATE UNIQUE INDEX ux_bienes_numero_oficial
    ON bienes (numero_inventario_oficial) WHERE numero_inventario_oficial IS NOT NULL;
CREATE INDEX ix_bienes_ubicacion ON bienes (ubicacion_id);
CREATE INDEX ix_bienes_estado    ON bienes (estado);
CREATE INDEX ix_bienes_tipo      ON bienes (tipo);
CREATE INDEX ix_bienes_asignado  ON bienes (asignado_a_id);

CREATE TABLE movimientos (
    id                    INTEGER PRIMARY KEY,
    bien_id               INTEGER NOT NULL REFERENCES bienes (id),
    fecha                 TEXT    NOT NULL,
    tipo                  TEXT    NOT NULL
                          CHECK (tipo IN ('alta', 'traslado', 'cambio_estado', 'asignacion', 'baja')),
    ubicacion_origen_id   INTEGER REFERENCES ubicaciones (id),
    ubicacion_destino_id  INTEGER REFERENCES ubicaciones (id),
    estado_anterior       TEXT,
    estado_nuevo          TEXT,
    asignado_anterior_id  INTEGER REFERENCES bienes (id),
    asignado_nuevo_id     INTEGER REFERENCES bienes (id),
    responsable           TEXT,     -- quién entrega / recibe / autoriza (persona física)
    observaciones         TEXT,
    usuario_id            INTEGER REFERENCES usuarios (id)   -- quién lo capturó en el sistema
);

CREATE INDEX ix_movimientos_bien ON movimientos (bien_id, fecha);

CREATE TRIGGER ubicaciones_no_borrar
BEFORE DELETE ON ubicaciones
BEGIN
    SELECT RAISE(ABORT, 'Las ubicaciones no se borran: se desactivan');
END;

CREATE TRIGGER bienes_no_borrar
BEFORE DELETE ON bienes
BEGIN
    SELECT RAISE(ABORT, 'Los bienes no se borran: se dan de baja');
END;

-- Una baja es definitiva: el bien no puede volver a otro estado.
CREATE TRIGGER bienes_baja_definitiva
BEFORE UPDATE OF estado ON bienes
WHEN OLD.estado = 'dado_de_baja' AND NEW.estado != 'dado_de_baja'
BEGIN
    SELECT RAISE(ABORT, 'Un bien dado de baja no puede cambiar de estado');
END;

CREATE TRIGGER movimientos_no_modificar
BEFORE UPDATE ON movimientos
BEGIN
    SELECT RAISE(ABORT, 'El historial de movimientos no se puede modificar');
END;

CREATE TRIGGER movimientos_no_borrar
BEFORE DELETE ON movimientos
BEGIN
    SELECT RAISE(ABORT, 'El historial de movimientos no se puede borrar');
END;
