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

Las credenciales reales nunca se suben a GitHub. Plantillas con valores ficticios:
`.env.example` (desarrollo local) y `.streamlit/secrets.toml.example` (Streamlit Cloud).

## Pruebas

```bash
python -m pytest -q tests/test_importacion.py                       # importación
psql "$BASE_PRUEBAS" -f db/schema.sql -f db/seed_ficticio.sql        # base de PRUEBAS
python tests/db/probar_consultas.py "$BASE_PRUEBAS"                 # consultas
psql "$BASE_PRUEBAS" -f tests/db/test_restricciones.sql             # 10 errores esperados
```

## Acceso

La versión 1 no tiene inicio de sesión propio: la app se publica como **privada** en
Streamlit Community Cloud y solo entran las cuentas invitadas. Los roles *consulta* y
*edición* llegan en la siguiente fase.

## Estado

- [x] Base de datos creada en Supabase (migración `001_esquema_inicial`) y probada.
- [x] Versión 1 de la app: importar jugadores, sesiones, pasar lista, ver asistencia
      (lógica y SQL probados; pantallas pendientes de verificar en Streamlit Cloud).
- [ ] Inicio de sesión con roles *consulta* y *edición*.
- [x] Despliegue en Streamlit Community Cloud (app privada, conectada a Supabase por Session pooler).
