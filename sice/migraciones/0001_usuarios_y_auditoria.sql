-- Migración 0001: usuarios y registro de auditoría (Fase 0).
-- Ver docs/base-de-datos.md para la explicación de cada campo.
--
-- Regla del sistema: los registros importantes NUNCA se borran. Los usuarios
-- se desactivan y la auditoría no se puede modificar ni borrar; los triggers
-- de abajo lo hacen cumplir en la propia base de datos.

CREATE TABLE usuarios (
    id                     INTEGER PRIMARY KEY,
    usuario                TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    nombre                 TEXT    NOT NULL,
    password_hash          TEXT    NOT NULL,
    rol                    TEXT    NOT NULL CHECK (rol IN ('admin', 'oficina', 'docente')),
    activo                 INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1)),
    debe_cambiar_password  INTEGER NOT NULL DEFAULT 0 CHECK (debe_cambiar_password IN (0, 1)),
    creado_en              TEXT    NOT NULL,
    actualizado_en         TEXT    NOT NULL,
    ultimo_acceso          TEXT
);

CREATE TABLE auditoria (
    id              INTEGER PRIMARY KEY,
    fecha           TEXT    NOT NULL,
    usuario_id      INTEGER REFERENCES usuarios (id),
    usuario_nombre  TEXT,              -- copia del nombre: el registro se entiende aunque el usuario cambie
    accion          TEXT    NOT NULL,  -- p. ej. 'usuario.crear', 'sesion.inicio'
    entidad         TEXT,              -- tabla afectada, p. ej. 'usuarios'
    entidad_id      INTEGER,           -- id del registro afectado
    detalle         TEXT,              -- JSON con los cambios {campo: [antes, después]}
    origen          TEXT               -- dirección IP de la PC desde donde se hizo
);

CREATE INDEX ix_auditoria_fecha   ON auditoria (fecha);
CREATE INDEX ix_auditoria_entidad ON auditoria (entidad, entidad_id);
CREATE INDEX ix_auditoria_usuario ON auditoria (usuario_id);

CREATE TRIGGER auditoria_no_modificar
BEFORE UPDATE ON auditoria
BEGIN
    SELECT RAISE(ABORT, 'El registro de auditoría no se puede modificar');
END;

CREATE TRIGGER auditoria_no_borrar
BEFORE DELETE ON auditoria
BEGIN
    SELECT RAISE(ABORT, 'El registro de auditoría no se puede borrar');
END;

CREATE TRIGGER usuarios_no_borrar
BEFORE DELETE ON usuarios
BEGIN
    SELECT RAISE(ABORT, 'Los usuarios no se borran: se desactivan');
END;
