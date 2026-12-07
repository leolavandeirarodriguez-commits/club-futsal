import streamlit as st

from club import repositorio as repo
from vistas.comun import leer

st.title("⚽ Club de Fútbol Sala")

datos = leer(repo.contadores)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Equipos", datos["equipos"])
c2.metric("Jugadores", datos["jugadores"])
c3.metric("Sesiones", datos["sesiones"])
c4.metric("Asistencias registradas", datos["asistencias"])

st.subheader("Cómo empezar")
st.markdown(
    """
1. **Configuración** → crea el equipo (categoría y temporada), los espacios y los técnicos.
2. **Jugadores** → importa la plantilla desde Excel (con vista previa) o añade jugadores uno a uno.
3. **Sesiones y asistencia** → crea la sesión y pasa lista.
4. **Informe de asistencia** → consulta el porcentaje de cada jugador.
"""
)
