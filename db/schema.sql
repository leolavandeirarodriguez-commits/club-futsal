-- =====================================================================
-- Club de Fútbol Sala — script de creación de una base NUEVA
-- PostgreSQL 15+ (compatible con Supabase)
--
-- Todo vive en el esquema "club", que NO se expone a la API pública de
-- Supabase: solo la aplicación (desde el servidor) accede a estos datos.
--
-- Convenciones:
--   * Claves técnicas (id) en todas las tablas: los nombres, fechas o el
--     DNI pueden repetirse o faltar, así que no sirven como identificador.
--   * NULL = dato desconocido. Nunca se inventan valores obligatorios.
--   * estado_ficha distingue datos 'provisional' de 'confirmada'.
-- =====================================================================

CREATE SCHEMA IF NOT EXISTS club;
SET search_path TO club;

-- ---------------------------------------------------------------------
-- EQUIPO (Categoría + Temporada)
-- ---------------------------------------------------------------------
CREATE TABLE equipos (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    categoria   text NOT NULL CHECK (length(trim(categoria)) > 0),
    temporada   text NOT NULL CHECK (temporada ~ '^\d{4}-\d{4}$'),   -- p. ej. 2026-2027
    nombre      text,                                               -- opcional: "Juvenil A"
    creado_en   timestamptz NOT NULL DEFAULT now(),
    UNIQUE (categoria, temporada, nombre)
);

-- ---------------------------------------------------------------------
-- JUGADORES (cada jugador pertenece a un único equipo — Tiene 1:N)
-- ---------------------------------------------------------------------
CREATE TABLE jugadores (
    id                bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    equipo_id         bigint NOT NULL REFERENCES equipos(id) ON DELETE RESTRICT,
    dorsal            smallint CHECK (dorsal IS NULL OR dorsal BETWEEN 1 AND 99),
    posicion          text CHECK (posicion IS NULL OR posicion IN ('portero','cierre','ala','pivot','universal')),
    nombre            text NOT NULL CHECK (length(trim(nombre)) > 0),
    apellidos         text,
    dni               text UNIQUE CHECK (dni IS NULL OR dni ~ '^[0-9XYZxyz][0-9]{7}[A-Za-z]$'),
    fecha_nacimiento  date CHECK (fecha_nacimiento IS NULL OR fecha_nacimiento > DATE '1920-01-01'),
    altura_cm         numeric(5,1) CHECK (altura_cm IS NULL OR altura_cm BETWEEN 80 AND 250),
    peso_kg           numeric(5,1) CHECK (peso_kg IS NULL OR peso_kg BETWEEN 15 AND 200),
    telefono          text,
    email             text CHECK (email IS NULL OR email ~ '^[^@\s]+@[^@\s]+\.[^@\s]+$'),
    disponibilidad    text NOT NULL DEFAULT 'disponible'
                      CHECK (disponibilidad IN ('disponible','lesionado','enfermo','sancionado','baja')),
    estado_ficha      text NOT NULL DEFAULT 'provisional'
                      CHECK (estado_ficha IN ('provisional','confirmada')),
    creado_en         timestamptz NOT NULL DEFAULT now(),
    UNIQUE (equipo_id, dorsal)
);

-- ---------------------------------------------------------------------
-- TÉCNICOS (cada técnico pertenece a un único equipo — Tiene 1:N)
-- ---------------------------------------------------------------------
CREATE TABLE tecnicos (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    equipo_id   bigint NOT NULL REFERENCES equipos(id) ON DELETE RESTRICT,
    cargo       text CHECK (cargo IS NULL OR cargo IN ('primer entrenador','segundo entrenador',
                                               'preparador físico','entrenador de porteros',
                                               'delegado','otro')),
    nombre      text NOT NULL CHECK (length(trim(nombre)) > 0),
    apellidos   text,
    telefono    text,
    email       text CHECK (email IS NULL OR email ~ '^[^@\s]+@[^@\s]+\.[^@\s]+$'),
    creado_en   timestamptz NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------
-- ESPACIOS
-- ---------------------------------------------------------------------
CREATE TABLE espacios (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nombre      text NOT NULL UNIQUE CHECK (length(trim(nombre)) > 0),
    capacidad   integer CHECK (capacidad IS NULL OR capacidad > 0),
    ubicacion   text
);

-- ---------------------------------------------------------------------
-- SESIONES de entrenamiento
--   Equipo obligatorio (en el modelo solo se deducía a través del técnico).
-- ---------------------------------------------------------------------
CREATE TABLE sesiones (
    id            bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    equipo_id     bigint NOT NULL REFERENCES equipos(id) ON DELETE RESTRICT,
    tecnico_id    bigint REFERENCES tecnicos(id) ON DELETE SET NULL,    -- Dirige
    espacio_id    bigint REFERENCES espacios(id) ON DELETE SET NULL,    -- Se realiza en
    fecha         date NOT NULL,
    hora          time NOT NULL,
    duracion_min  smallint CHECK (duracion_min IS NULL OR duracion_min BETWEEN 1 AND 300),
    observaciones text,
    creado_en     timestamptz NOT NULL DEFAULT now(),
    UNIQUE (equipo_id, fecha, hora)
);

-- Realiza: asistencia de jugadores a sesiones.
-- Regla (disparador más abajo): solo jugadores del equipo de la sesión.
CREATE TABLE asistencias (
    sesion_id   bigint NOT NULL REFERENCES sesiones(id) ON DELETE CASCADE,
    jugador_id  bigint NOT NULL REFERENCES jugadores(id) ON DELETE RESTRICT,
    tipo        text NOT NULL CHECK (tipo IN ('asiste','retraso','falta justificada',
                                              'falta injustificada','lesionado')),
    PRIMARY KEY (sesion_id, jugador_id)
);

-- ---------------------------------------------------------------------
-- TAREAS (bloques de una sesión) y EJERCICIOS (cada uno de una tarea)
-- ---------------------------------------------------------------------
CREATE TABLE tareas (
    id            bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    sesion_id     bigint NOT NULL REFERENCES sesiones(id) ON DELETE CASCADE,
    orden         smallint NOT NULL CHECK (orden > 0),
    tipo          text NOT NULL,
    duracion_min  smallint CHECK (duracion_min IS NULL OR duracion_min BETWEEN 1 AND 300),
    objetivo      text,
    UNIQUE (sesion_id, orden)
);

CREATE TABLE ejercicios (
    id            bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    tarea_id      bigint NOT NULL REFERENCES tareas(id) ON DELETE CASCADE,
    orden         smallint NOT NULL DEFAULT 1 CHECK (orden > 0),
    nombre        text NOT NULL CHECK (length(trim(nombre)) > 0),
    tipo          text,
    descripcion   text,
    duracion_min  smallint CHECK (duracion_min IS NULL OR duracion_min BETWEEN 1 AND 300),
    dificultad    smallint CHECK (dificultad IS NULL OR dificultad BETWEEN 1 AND 5),
    material      text,
    objetivo      text,
    imagen_path   text,         -- ruta dentro del bucket privado de Supabase Storage
    UNIQUE (tarea_id, orden)
);

-- ---------------------------------------------------------------------
-- PARTIDOS y estadísticas por jugador (Juegan)
-- ---------------------------------------------------------------------
CREATE TABLE partidos (
    id              bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    equipo_id       bigint NOT NULL REFERENCES equipos(id) ON DELETE RESTRICT,
    fecha           date NOT NULL,
    hora            time,
    rival           text NOT NULL CHECK (length(trim(rival)) > 0),
    competicion     text,
    local_visitante text NOT NULL CHECK (local_visitante IN ('local','visitante','neutral')),
    goles_favor     smallint CHECK (goles_favor IS NULL OR goles_favor >= 0),     -- NULL = no jugado aún
    goles_contra    smallint CHECK (goles_contra IS NULL OR goles_contra >= 0),
    creado_en       timestamptz NOT NULL DEFAULT now(),
    CHECK ((goles_favor IS NULL) = (goles_contra IS NULL)),
    UNIQUE (equipo_id, fecha, rival)
);

CREATE TABLE participaciones (
    partido_id        bigint NOT NULL REFERENCES partidos(id) ON DELETE CASCADE,
    jugador_id        bigint NOT NULL REFERENCES jugadores(id) ON DELETE RESTRICT,
    goles             smallint NOT NULL DEFAULT 0 CHECK (goles >= 0),
    asistencias       smallint NOT NULL DEFAULT 0 CHECK (asistencias >= 0),
    minutos           smallint CHECK (minutos IS NULL OR minutos BETWEEN 0 AND 60),
    tarjetas_amarillas smallint NOT NULL DEFAULT 0 CHECK (tarjetas_amarillas BETWEEN 0 AND 2),
    tarjetas_rojas    smallint NOT NULL DEFAULT 0 CHECK (tarjetas_rojas BETWEEN 0 AND 1),
    faltas            smallint NOT NULL DEFAULT 0 CHECK (faltas >= 0),
    PRIMARY KEY (partido_id, jugador_id)
);

-- ---------------------------------------------------------------------
-- USUARIOS DE LA APP (migración 002): acceso por DNI con cargo
-- ---------------------------------------------------------------------
CREATE TABLE usuarios_app (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    dni         text NOT NULL UNIQUE CHECK (dni ~ '^[0-9XYZ][0-9]{7}[A-Z]$'),
    nombre      text NOT NULL CHECK (length(trim(nombre)) > 0),
    rol         text NOT NULL CHECK (rol IN ('entrenador','directivo','presidente','jugador')),
    tecnico_id  bigint REFERENCES tecnicos(id) ON DELETE CASCADE,   -- obligatorio si es entrenador
    jugador_id  bigint REFERENCES jugadores(id) ON DELETE CASCADE,  -- obligatorio si es jugador
    activo      boolean NOT NULL DEFAULT true,
    creado_en   timestamptz NOT NULL DEFAULT now(),
    CHECK ((rol = 'entrenador') = (tecnico_id IS NOT NULL)),
    CHECK ((rol = 'jugador') = (jugador_id IS NOT NULL))
);


-- ---------------------------------------------------------------------
-- PERMISOS DE UN SOLO USO para el almacén de imágenes (migración 004)
-- ---------------------------------------------------------------------
CREATE TABLE tokens_almacen (
    token     text PRIMARY KEY CHECK (length(token) >= 40),
    accion    text NOT NULL CHECK (accion IN ('subir', 'descargar', 'borrar')),
    rutas     text[] NOT NULL CHECK (cardinality(rutas) BETWEEN 1 AND 50),
    creado_en timestamptz NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------
-- Regla: asistencia y estadísticas solo de jugadores del mismo equipo.
-- Se comprueba al registrar; si el jugador cambia después de equipo,
-- su historial anterior se conserva.
-- ---------------------------------------------------------------------
CREATE FUNCTION comprobar_mismo_equipo() RETURNS trigger
LANGUAGE plpgsql SET search_path = '' AS $$
DECLARE eq_evento bigint; eq_jugador bigint;
BEGIN
  IF TG_TABLE_NAME = 'asistencias' THEN
    SELECT equipo_id INTO eq_evento FROM club.sesiones WHERE id = NEW.sesion_id;
  ELSE
    SELECT equipo_id INTO eq_evento FROM club.partidos WHERE id = NEW.partido_id;
  END IF;
  SELECT equipo_id INTO eq_jugador FROM club.jugadores WHERE id = NEW.jugador_id;
  IF eq_evento IS DISTINCT FROM eq_jugador THEN
    RAISE EXCEPTION 'El jugador % no pertenece al equipo de este registro', NEW.jugador_id
      USING ERRCODE = 'check_violation';
  END IF;
  RETURN NEW;
END $$;

CREATE TRIGGER asistencias_mismo_equipo BEFORE INSERT OR UPDATE OF sesion_id, jugador_id
  ON asistencias FOR EACH ROW EXECUTE FUNCTION comprobar_mismo_equipo();
CREATE TRIGGER participaciones_mismo_equipo BEFORE INSERT OR UPDATE OF partido_id, jugador_id
  ON participaciones FOR EACH ROW EXECUTE FUNCTION comprobar_mismo_equipo();

-- ---------------------------------------------------------------------
-- Índices para las consultas habituales
-- ---------------------------------------------------------------------
CREATE INDEX ON sesiones (fecha);
CREATE INDEX ON asistencias (jugador_id);
CREATE INDEX ON partidos (fecha);
CREATE INDEX ON participaciones (jugador_id);
CREATE INDEX ON jugadores (equipo_id);
CREATE INDEX ON tecnicos (equipo_id);
CREATE INDEX ON jugadores (lower(apellidos), lower(nombre));

-- ---------------------------------------------------------------------
-- Vista: resumen de asistencia por jugador y equipo
-- ---------------------------------------------------------------------
CREATE VIEW v_asistencia_jugador WITH (security_invoker = true) AS
SELECT  j.equipo_id,
        j.id   AS jugador_id,
        j.dorsal,
        j.nombre || coalesce(' ' || j.apellidos, '') AS jugador,
        count(a.sesion_id)                                        AS sesiones_registradas,
        count(*) FILTER (WHERE a.tipo IN ('asiste','retraso'))    AS presentes,
        round(100.0 * count(*) FILTER (WHERE a.tipo IN ('asiste','retraso'))
              / nullif(count(a.sesion_id), 0), 1)                 AS porcentaje_asistencia
FROM jugadores j
LEFT JOIN asistencias a ON a.jugador_id = j.id
GROUP BY j.equipo_id, j.id, j.dorsal, j.nombre, j.apellidos;

-- Seguridad en Supabase: RLS activado sin políticas = nadie accede por la
-- API pública; la app entra con su propia conexión de servidor.
DO $$
DECLARE t text;
BEGIN
  FOR t IN SELECT tablename FROM pg_tables WHERE schemaname = 'club' LOOP
    EXECUTE format('ALTER TABLE club.%I ENABLE ROW LEVEL SECURITY', t);
  END LOOP;
END $$;

-- Las funciones de la API pública (anon / authenticated) no pueden entrar
-- en el esquema "club" aunque alguien lo exponga por error.
DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
    REVOKE ALL ON SCHEMA club FROM anon, authenticated;
    REVOKE ALL ON ALL TABLES IN SCHEMA club FROM anon, authenticated;
  END IF;
END $$;
