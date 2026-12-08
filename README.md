# Club de Fútbol Sala — gestión y organización

Aplicación web para gestionar equipos, jugadores, técnicos, sesiones de entrenamiento,
asistencia, tareas, ejercicios y partidos de un club de fútbol sala.

- **Base de datos:** PostgreSQL en Supabase (esquema `club`, no expuesto a la API pública).
- **Interfaz:** Streamlit (despliegue en Streamlit Community Cloud).
- **Lógica y acceso a datos:** Python + SQLAlchemy.

## Estructura

| Carpeta | Contenido |
|---|---|
| `db/schema.sql` | Crea una base **nueva** desde cero (equivale a la migración 001). |
| `db/migrations/` | Cambios sobre bases existentes (002, 003…). |
| `db/seed_ficticio.sql` | Datos **ficticios** de prueba. Nunca en una base con datos reales. |
| `streamlit_app.py` | Punto de entrada de la app (menú de páginas). |
| `vistas/` | Pantallas de Streamlit (solo interfaz). |
| `club/consultas.py` | Todo el SQL, parametrizado. |
| `club/repositorio.py` | Lecturas y escrituras (transacciones) con SQLAlchemy. |
| `club/importacion.py` | Lectura y validación de Excel/CSV de jugadores. |
| `club/partidos.py` | Reglas de la hoja de partido (resultado y estadísticas). |
| `club/dibujo.py` | Dibujo automático de la pista para ejercicios sin foto. |
| `club/plan.py`, `club/almacen.py` | Plan de sesión e imágenes en el bucket privado `ejercicios`. |
| `club/permisos.py` | Cargos y permisos. |
| `club/dominio.py` | Valores permitidos y reglas compartidas. |
| `club/db.py`, `club/config.py` | Conexión y secretos. |
| `tests/` | Pruebas: importación (pytest), consultas y restricciones (PostgreSQL de pruebas). |

## Decisiones del modelo

- Cada jugador y cada técnico pertenecen a un único equipo (categoría + temporada).
- Cada ejercicio pertenece a una única tarea; cada tarea, a una sesión.
- Sesiones y partidos pertenecen a un equipo; solo se registran asistencias y
  estadísticas de jugadores de ese equipo.
- Identificadores internos (`id`) en todas las tablas; el DNI es opcional y único.
- Un dato vacío significa *desconocido*; `estado_ficha` distingue fichas
  *provisionales* de *confirmadas*.

## Secretos

Las credenciales reales nunca se suben a GitHub. El único Secret que usa la app es `DB_PASSWORD`
(contraseña de la base de datos). Las imágenes no necesitan clave en la app: la Edge Function
`imagenes-ejercicios` (en `supabase/functions/`) usa la clave secreta que Supabase guarda dentro y
solo actúa con un permiso de un solo uso que la app crea en `club.tokens_almacen` (migración 004). Plantillas con valores ficticios:
`.env.example` (desarrollo local) y `.streamlit/secrets.toml.example` (Streamlit Cloud).

## Pruebas

```bash
python -m pytest -q tests/test_importacion.py                       # importación
psql "$BASE_PRUEBAS" -f db/schema.sql -f db/seed_ficticio.sql        # base de PRUEBAS
python tests/db/probar_consultas.py "$BASE_PRUEBAS"                 # consultas
psql "$BASE_PRUEBAS" -f tests/db/test_restricciones.sql             # 10 errores esperados
```

## Acceso y cargos (como el prototipo)

Se entra eligiendo cargo y escribiendo el DNI, o como invitado. Los permisos se
comprueban en el servidor antes de cada escritura (`club/permisos.py`):

| Cargo | Puede |
|---|---|
| Invitado | Solo consultar (sin datos personales) |
| Jugador | Consultar y ver su ficha |
| Directivo | Disponibilidad de jugadores y resumen del club |
| Entrenador | Sesiones, asistencia, jugadores, disponibilidad y partidos **de su equipo** |
| Presidente | Todo, incluida la configuración y los usuarios |

⚠️ Entrar solo con el DNI no es seguro para datos reales: se usa porque es un trabajo de
clase con datos ficticios y la app está publicada como **privada** en Streamlit.

## Estado

- [x] Base de datos creada en Supabase (migración `001_esquema_inicial`) y probada.
- [x] Versión 1 de la app: importar jugadores, sesiones, pasar lista, ver asistencia
      (lógica y SQL probados; pantallas pendientes de verificar en Streamlit Cloud).
- [x] Fase 2: acceso por DNI con 5 cargos, permisos en servidor y aspecto del prototipo.
- [x] Fase 3: partidos y estadísticas por jugador (modelo E-R), con balance y estadísticas de temporada.
- [x] Datos de demostración: `python db/generar_demo.py [AAAA-MM-DD]` y cargar `db/seed_demo.sql` (vacía el esquema club).
- [x] Fase 4: plan de sesión con tareas y ejercicios; imágenes en bucket privado de Supabase Storage (migración 003).
- [x] Despliegue en Streamlit Community Cloud (app privada, conectada a Supabase por Session pooler).
