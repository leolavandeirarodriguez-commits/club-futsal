"""Punto de entrada de la aplicación (Streamlit Community Cloud: streamlit_app.py)."""
import streamlit as st

st.set_page_config(page_title="Club de Fútbol Sala", page_icon="⚽", layout="wide")

paginas = st.navigation({
    "": [st.Page("vistas/inicio.py", title="Inicio", icon=":material/home:", default=True)],
    "Día a día": [
        st.Page("vistas/sesiones.py", title="Sesiones y asistencia", icon=":material/fact_check:"),
        st.Page("vistas/asistencia.py", title="Informe de asistencia", icon=":material/bar_chart:"),
    ],
    "Datos": [
        st.Page("vistas/jugadores.py", title="Jugadores", icon=":material/groups:"),
        st.Page("vistas/configuracion.py", title="Configuración", icon=":material/settings:"),
    ],
})
paginas.run()
