-- 002 · Usuarios de la app y sus cargos (acceso por DNI, como el prototipo)
-- Aplica sobre una base creada con 001. No borra ni modifica datos existentes.
--
-- Aviso: entrar solo con el DNI NO es una autenticación segura (cualquiera que
-- conozca un DNI entra). Se acepta porque es un trabajo de clase con datos
-- ficticios y la app está publicada como PRIVADA en Streamlit (solo entran las
-- cuentas invitadas). Para datos reales habría que usar email + contraseña.

CREATE TABLE IF NOT EXISTS club.usuarios_app (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    dni         text NOT NULL UNIQUE CHECK (dni ~ '^[0-9XYZ][0-9]{7}[A-Z]$'),
    nombre      text NOT NULL CHECK (length(trim(nombre)) > 0),
    rol         text NOT NULL CHECK (rol IN ('entrenador','directivo','presidente','jugador')),
    tecnico_id  bigint REFERENCES club.tecnicos(id) ON DELETE CASCADE,   -- obligatorio si es entrenador
    jugador_id  bigint REFERENCES club.jugadores(id) ON DELETE CASCADE,  -- obligatorio si es jugador
    activo      boolean NOT NULL DEFAULT true,
    creado_en   timestamptz NOT NULL DEFAULT now(),
    CHECK ((rol = 'entrenador') = (tecnico_id IS NOT NULL)),
    CHECK ((rol = 'jugador') = (jugador_id IS NOT NULL))
);

ALTER TABLE club.usuarios_app ENABLE ROW LEVEL SECURITY;
DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
    REVOKE ALL ON club.usuarios_app FROM anon, authenticated;
  END IF;
END $$;
