-- Migración 0004: préstamos de equipo (Fase 3).
-- Ver docs/base-de-datos.md y docs/modulos/prestamos.md.
--
-- * prestamos: el «vale» con folio anual P-2027-0001: quién se lleva el equipo,
--   para qué, cuándo sale y cuándo se compromete a regresarlo.
-- * prestamo_bienes: los equipos de cada préstamo (un proyector, su cable y una
--   extensión van en un mismo vale). Cada uno se devuelve por separado.
--   «pendiente» = 1 mientras no se devuelve: un bien no puede estar en dos
--   préstamos pendientes a la vez (índice único parcial).
--
-- Un préstamo no se borra: se cancela con motivo (solo si no se devolvió nada).

CREATE TABLE prestamos (
    id                  INTEGER PRIMARY KEY,
    anio                INTEGER NOT NULL,
    numero              INTEGER NOT NULL,
    solicitante         TEXT    NOT NULL,           -- quién se lleva el equipo
    area                TEXT,                       -- grupo, academia u oficina
    contacto            TEXT,                       -- teléfono o extensión (opcional)
    motivo              TEXT,                       -- para qué lo usa
    fecha_salida        TEXT    NOT NULL,
    fecha_compromiso    TEXT    NOT NULL,           -- cuándo debe regresar (AAAA-MM-DD HH:MM:SS)
    observaciones       TEXT,                       -- cómo salió, accesorios, etc.
    estado              TEXT    NOT NULL DEFAULT 'activo'
                        CHECK (estado IN ('activo', 'devuelto', 'cancelado')),
    fecha_cierre        TEXT,                       -- última devolución o cancelación
    motivo_cancelacion  TEXT,
    entregado_por_id    INTEGER REFERENCES usuarios (id),
    creado_en           TEXT    NOT NULL,
    actualizado_en      TEXT    NOT NULL,
    UNIQUE (anio, numero),
    CHECK (fecha_compromiso >= fecha_salida),
    CHECK (estado = 'activo' OR fecha_cierre IS NOT NULL),
    CHECK (estado != 'cancelado' OR motivo_cancelacion IS NOT NULL)
);

CREATE INDEX ix_prestamos_estado ON prestamos (estado, fecha_compromiso);

CREATE TABLE prestamo_bienes (
    id                    INTEGER PRIMARY KEY,
    prestamo_id           INTEGER NOT NULL REFERENCES prestamos (id),
    bien_id               INTEGER NOT NULL REFERENCES bienes (id),
    pendiente             INTEGER NOT NULL DEFAULT 1 CHECK (pendiente IN (0, 1)),
    fecha_devolucion      TEXT,
    condicion_devolucion  TEXT CHECK (condicion_devolucion IN ('bien', 'con_detalles', 'con_falla')),
    observaciones_devolucion TEXT,
    recibido_por_id       INTEGER REFERENCES usuarios (id),
    falla_id              INTEGER REFERENCES fallas (id),   -- si regresó con falla, el reporte que se generó
    UNIQUE (prestamo_id, bien_id),
    -- Devuelto = tiene fecha y condición. (Al cancelar el préstamo, queda sin pendiente y sin fecha.)
    CHECK (fecha_devolucion IS NULL OR (condicion_devolucion IS NOT NULL AND pendiente = 0))
);

CREATE UNIQUE INDEX ux_prestamo_bien_pendiente ON prestamo_bienes (bien_id) WHERE pendiente = 1;
CREATE INDEX ix_prestamo_bienes_bien ON prestamo_bienes (bien_id);

CREATE TRIGGER prestamos_no_borrar
BEFORE DELETE ON prestamos
BEGIN
    SELECT RAISE(ABORT, 'Los préstamos no se borran: se cancelan.');
END;

CREATE TRIGGER prestamo_bienes_no_borrar
BEFORE DELETE ON prestamo_bienes
BEGIN
    SELECT RAISE(ABORT, 'Los equipos de un préstamo no se borran.');
END;

-- Una devolución registrada ya no se cambia.
CREATE TRIGGER prestamo_bienes_devolucion_fija
BEFORE UPDATE ON prestamo_bienes
WHEN OLD.fecha_devolucion IS NOT NULL
BEGIN
    SELECT RAISE(ABORT, 'Una devolución registrada no se modifica.');
END;

-- Un préstamo cerrado (devuelto o cancelado) ya no cambia.
CREATE TRIGGER prestamos_cerrado_fijo
BEFORE UPDATE ON prestamos
WHEN OLD.estado != 'activo'
BEGIN
    SELECT RAISE(ABORT, 'Un préstamo devuelto o cancelado no se modifica.');
END;
