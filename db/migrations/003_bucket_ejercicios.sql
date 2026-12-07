-- 003 · Bucket PRIVADO de Supabase Storage para las imágenes de los ejercicios.
-- Sin políticas RLS sobre storage.objects para este bucket: solo el servidor de la app,
-- con la clave secreta, puede subir, leer o borrar. No hay acceso público.
-- Límite: 2 MB por imagen; solo PNG, JPG y WEBP. Reaplicable.
-- (Solo aplica en Supabase; en un PostgreSQL normal no existe el esquema storage.)
INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
VALUES ('ejercicios', 'ejercicios', false, 2097152, ARRAY['image/png', 'image/jpeg', 'image/webp'])
ON CONFLICT (id) DO UPDATE SET public = false, file_size_limit = EXCLUDED.file_size_limit,
                               allowed_mime_types = EXCLUDED.allowed_mime_types;
