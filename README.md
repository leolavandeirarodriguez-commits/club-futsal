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
| `tests/db/` | Pruebas de restricciones: cada sentencia debe ser rechazada. |

## Decisiones del modelo

- Cada jugador y cada técnico pertenecen a un único equipo (categoría + temporada).
- Cada ejercicio pertenece a una única tarea; cada tarea, a una sesión.
- Sesiones y partidos pertenecen a un equipo; solo se registran asistencias y
  estadísticas de jugadores de ese equipo.
- Identificadores internos (`id`) en todas las tablas; el DNI es opcional y único.
- Un dato vacío significa *desconocido*; `estado_ficha` distingue fichas
  *provisionales* de *confirmadas*.

## Secretos

Las credenciales reales nunca se suben a GitHub. Plantillas con valores ficticios:
`.env.example` (desarrollo local) y `.streamlit/secrets.toml.example` (Streamlit Cloud).

## Estado

- [x] Base de datos creada en Supabase (migración `001_esquema_inicial`) y probada.
- [ ] Versión 1 de la app: importar jugadores, sesiones, pasar lista, ver asistencia.
- [ ] Inicio de sesión con roles *consulta* y *edición*.
- [ ] Despliegue en Streamlit Community Cloud.
