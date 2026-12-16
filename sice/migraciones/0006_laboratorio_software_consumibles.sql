-- Migración 0006: extras de la fase 6.
-- Ver docs/base-de-datos.md y docs/modulos/{software,laboratorio,consumibles}.md.
--
-- * software / software_instalado: catálogo de programas y licencias, y qué
--   equipo tiene cada uno (problema 8). Desinstalar no borra: cierra el registro.
-- * reservaciones: apartar un laboratorio por fecha y horario (problema 20).
--   No se borran: se cancelan con motivo.
-- * bitacora_uso: quién usó el laboratorio, con qué grupo, cuándo y qué pasó
--   (problemas 11 y 13). Se corrige editando (queda en la auditoría), no se borra.
-- * consumibles / consumibles_movimientos: existencias con mínimo y aviso
--   (problema 16). La existencia solo cambia con un movimiento, que no se
--   modifica ni se borra.
--
-- Los catálogos (tipo de licencia, unidad…) se validan en el código.

CREATE TABLE software (
    id                  INTEGER PRIMARY KEY,
    nombre              TEXT    NOT NULL,
    version             TEXT,
    tipo_licencia       TEXT    NOT NULL,              -- libre, gratuita, educativa, comercial
    licencias           INTEGER CHECK (licencias IS NULL OR licencias > 0),  -- NULL = sin límite
    vence               TEXT,                          -- AAAA-MM-DD, si la licencia vence
    clave_o_contrato    TEXT,                          -- número de licencia, contrato o factura
    notas               TEXT,
    activo              INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1)),
    creado_en           TEXT    NOT NULL,
    actualizado_en      TEXT    NOT NULL,
    UNIQUE (nombre, version)
);

CREATE TABLE software_instalado (
    id                  INTEGER PRIMARY KEY,
    software_id         INTEGER NOT NULL REFERENCES software (id),
    bien_id             INTEGER NOT NULL REFERENCES bienes (id),
    fecha_instalacion   TEXT    NOT NULL,              -- AAAA-MM-DD
    fecha_desinstalacion TEXT,                         -- NULL = sigue instalado
    observaciones       TEXT,
    usuario_id          INTEGER REFERENCES usuarios (id),
    creado_en           TEXT    NOT NULL
);

-- Un programa no puede estar «instalado» dos veces a la vez en el mismo equipo.
CREATE UNIQUE INDEX ux_software_instalado_vigente
    ON software_instalado (software_id, bien_id) WHERE fecha_desinstalacion IS NULL;
CREATE INDEX ix_software_instalado_bien ON software_instalado (bien_id);

CREATE TABLE reservaciones (
    id                  INTEGER PRIMARY KEY,
    ubicacion_id        INTEGER NOT NULL REFERENCES ubicaciones (id),
    fecha               TEXT    NOT NULL,              -- AAAA-MM-DD
    hora_inicio         TEXT    NOT NULL,              -- HH:MM
    hora_fin            TEXT    NOT NULL,
    grupo               TEXT    NOT NULL,
    responsable         TEXT    NOT NULL,              -- docente que estará con el grupo
    motivo              TEXT,
    estado              TEXT    NOT NULL DEFAULT 'activa' CHECK (estado IN ('activa', 'cancelada')),
    motivo_cancelacion  TEXT,
    usuario_id          INTEGER REFERENCES usuarios (id),  -- quién la capturó
    creado_en           TEXT    NOT NULL,
    actualizado_en      TEXT    NOT NULL,
    CHECK (hora_fin > hora_inicio),
    CHECK (estado != 'cancelada' OR motivo_cancelacion IS NOT NULL)
);

CREATE INDEX ix_reservaciones_lugar_fecha ON reservaciones (ubicacion_id, fecha);

CREATE TABLE bitacora_uso (
    id                  INTEGER PRIMARY KEY,
    ubicacion_id        INTEGER NOT NULL REFERENCES ubicaciones (id),
    fecha               TEXT    NOT NULL,              -- AAAA-MM-DD
    hora_inicio         TEXT    NOT NULL,
    hora_fin            TEXT,
    grupo               TEXT    NOT NULL,
    responsable         TEXT    NOT NULL,
    actividad           TEXT,                          -- materia o práctica
    alumnos             INTEGER CHECK (alumnos IS NULL OR alumnos >= 0),
    incidencias         TEXT,                          -- qué pasó (equipo maltratado, desconfigurado…)
    reservacion_id      INTEGER REFERENCES reservaciones (id),
    usuario_id          INTEGER REFERENCES usuarios (id),
    creado_en           TEXT    NOT NULL,
    actualizado_en      TEXT    NOT NULL,
    CHECK (hora_fin IS NULL OR hora_fin > hora_inicio)
);

CREATE INDEX ix_bitacora_lugar_fecha ON bitacora_uso (ubicacion_id, fecha);

CREATE TABLE consumibles (
    id                  INTEGER PRIMARY KEY,
    nombre              TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    unidad              TEXT    NOT NULL,              -- pieza, caja, paquete, litro…
    existencia          REAL    NOT NULL DEFAULT 0 CHECK (existencia >= 0),
    minimo              REAL    NOT NULL DEFAULT 0 CHECK (minimo >= 0),
    para_que            TEXT,                          -- «Impresora de Dirección», «Mouse de repuesto»
    activo              INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1)),
    creado_en           TEXT    NOT NULL,
    actualizado_en      TEXT    NOT NULL
);

CREATE TABLE consumibles_movimientos (
    id                  INTEGER PRIMARY KEY,
    consumible_id       INTEGER NOT NULL REFERENCES consumibles (id),
    fecha               TEXT    NOT NULL,
    tipo                TEXT    NOT NULL CHECK (tipo IN ('entrada', 'salida', 'ajuste')),
    cantidad            REAL    NOT NULL,              -- positiva; en «ajuste» es la existencia contada
    existencia_anterior REAL    NOT NULL,
    existencia_nueva    REAL    NOT NULL CHECK (existencia_nueva >= 0),
    destino             TEXT,                          -- a quién o a qué se entregó
    bien_id             INTEGER REFERENCES bienes (id),   -- equipo en el que se usó, si aplica
    observaciones       TEXT,
    usuario_id          INTEGER REFERENCES usuarios (id)
);

CREATE INDEX ix_consumibles_movimientos ON consumibles_movimientos (consumible_id, id);

CREATE TRIGGER software_no_borrar BEFORE DELETE ON software
BEGIN SELECT RAISE(ABORT, 'El software no se borra: se desactiva'); END;

CREATE TRIGGER software_instalado_no_borrar BEFORE DELETE ON software_instalado
BEGIN SELECT RAISE(ABORT, 'El historial de software no se borra: se registra la desinstalación'); END;

CREATE TRIGGER reservaciones_no_borrar BEFORE DELETE ON reservaciones
BEGIN SELECT RAISE(ABORT, 'Las reservaciones no se borran: se cancelan'); END;

CREATE TRIGGER reservaciones_cancelada_fija BEFORE UPDATE ON reservaciones
WHEN OLD.estado = 'cancelada'
BEGIN SELECT RAISE(ABORT, 'Una reservación cancelada no se modifica'); END;

CREATE TRIGGER bitacora_no_borrar BEFORE DELETE ON bitacora_uso
BEGIN SELECT RAISE(ABORT, 'La bitácora no se borra'); END;

CREATE TRIGGER consumibles_no_borrar BEFORE DELETE ON consumibles
BEGIN SELECT RAISE(ABORT, 'Los consumibles no se borran: se desactivan'); END;

CREATE TRIGGER consumibles_movimientos_no_modificar BEFORE UPDATE ON consumibles_movimientos
BEGIN SELECT RAISE(ABORT, 'Los movimientos de consumibles no se modifican'); END;

CREATE TRIGGER consumibles_movimientos_no_borrar BEFORE DELETE ON consumibles_movimientos
BEGIN SELECT RAISE(ABORT, 'Los movimientos de consumibles no se borran'); END;
