-- 004 · Permisos de un solo uso para el almacén de imágenes.
-- La app (con su conexión a la base) crea un permiso para UNA acción sobre UNAS rutas;
-- la Edge Function «imagenes-ejercicios» lo consume (lo borra) y hace la operación con la
-- clave secreta, que nunca sale de Supabase. Caducan a los 2 minutos.
CREATE TABLE IF NOT EXISTS club.tokens_almacen (
    token     text PRIMARY KEY CHECK (length(token) >= 40),
    accion    text NOT NULL CHECK (accion IN ('subir', 'descargar', 'borrar')),
    rutas     text[] NOT NULL CHECK (cardinality(rutas) BETWEEN 1 AND 50),
    creado_en timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE club.tokens_almacen ENABLE ROW LEVEL SECURITY;
DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
    REVOKE ALL ON club.tokens_almacen FROM anon, authenticated;
  END IF;
END $$;
