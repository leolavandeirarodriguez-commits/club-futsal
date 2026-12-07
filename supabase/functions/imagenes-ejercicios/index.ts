// Edge Function «imagenes-ejercicios»: sube, descarga y borra imágenes del bucket PRIVADO
// «ejercicios». La clave secreta la pone Supabase en el entorno (SUPABASE_SECRET_KEYS) y nunca
// sale de aquí. Cada petición necesita un permiso de un solo uso que la app crea en
// club.tokens_almacen con su conexión a la base de datos: sirve para UNA acción y UNAS rutas.
import postgres from "npm:postgres@3.4.5";
import { createClient } from "npm:@supabase/supabase-js@2";

const BUCKET = "ejercicios";
const RUTA = /^equipo-\d+\/ejercicio-\d+\/[0-9a-f]{32}\.(png|jpg|webp)$/;
const TIPOS = new Set(["image/png", "image/jpeg", "image/webp"]);
const MAX_BYTES = 2 * 1024 * 1024;

const sql = postgres(Deno.env.get("SUPABASE_DB_URL")!, { max: 1, prepare: false });

function claveSecreta(): string {
  try {
    const claves = JSON.parse(Deno.env.get("SUPABASE_SECRET_KEYS") ?? "{}");
    if (claves.default) return claves.default;
  } catch (_) { /* se usa la alternativa */ }
  return Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
}
const supabase = createClient(Deno.env.get("SUPABASE_URL")!, claveSecreta(), {
  auth: { persistSession: false, autoRefreshToken: false },
});

const respuesta = (cuerpo: unknown, status = 200) =>
  new Response(JSON.stringify(cuerpo), { status, headers: { "Content-Type": "application/json" } });

Deno.serve(async (req) => {
  if (req.method !== "POST") return respuesta({ error: "Método no permitido" }, 405);
  let cuerpo: { token?: unknown; content_type?: unknown; data_base64?: unknown };
  try {
    cuerpo = await req.json();
  } catch {
    return respuesta({ error: "Petición no válida" }, 400);
  }
  const token = cuerpo.token;
  if (typeof token !== "string" || token.length < 40) return respuesta({ error: "Sin autorización" }, 401);

  // Consume el permiso (un solo uso) y limpia los caducados
  const filas = await sql`
    DELETE FROM club.tokens_almacen
    WHERE token = ${token} AND creado_en > now() - interval '2 minutes'
    RETURNING accion, rutas`;
  await sql`DELETE FROM club.tokens_almacen WHERE creado_en < now() - interval '10 minutes'`;
  if (filas.length === 0) return respuesta({ error: "Sin autorización" }, 401);

  const accion = filas[0].accion as string;
  const rutas = filas[0].rutas as string[];
  if (!rutas.every((r) => RUTA.test(r))) return respuesta({ error: "Ruta no válida" }, 400);
  const almacen = supabase.storage.from(BUCKET);

  if (accion === "subir") {
    const tipo = String(cuerpo.content_type ?? "");
    if (!TIPOS.has(tipo) || typeof cuerpo.data_base64 !== "string") {
      return respuesta({ error: "Imagen no válida" }, 400);
    }
    const bytes = Uint8Array.from(atob(cuerpo.data_base64), (c) => c.charCodeAt(0));
    if (bytes.length > MAX_BYTES) return respuesta({ error: "La imagen supera 2 MB" }, 413);
    const { error } = await almacen.upload(rutas[0], bytes, { contentType: tipo, upsert: false });
    return error ? respuesta({ error: "No se pudo subir" }, 502) : respuesta({ ok: true });
  }
  if (accion === "descargar") {
    const { data, error } = await almacen.download(rutas[0]);
    if (error || !data) return respuesta({ error: "No se pudo descargar" }, 404);
    return new Response(data, { headers: { "Content-Type": data.type || "application/octet-stream" } });
  }
  if (accion === "borrar") {
    const { error } = await almacen.remove(rutas);
    return error ? respuesta({ error: "No se pudo borrar" }, 502) : respuesta({ ok: true });
  }
  return respuesta({ error: "Acción no válida" }, 400);
});
