"""Punto de entrada de la aplicación (Streamlit Community Cloud: streamlit_app.py)."""
import streamlit as st

from vistas.comun import usuario
from vistas.estilo import aplicar_estilo

st.set_page_config(page_title="Club de Fútbol Sala", page_icon="⚽", layout="wide")
aplicar_estilo()

if "usuario" not in st.session_state:
    st.navigation([st.Page("vistas/acceso.py", title="Acceso", icon=":material/login:")],
                  position="hidden").run()
    st.stop()

yo = usuario()
with st.sidebar:
    st.markdown(f'<div class="cargo"><span class="punto {"invitado" if yo.rol == "invitado" else ""}"></span>'
                f'<b>{yo.cargo}</b><br><small>{"" if yo.rol == "invitado" else yo.nombre}</small></div>',
                unsafe_allow_html=True)
    if st.button("Cerrar sesión", width="stretch"):
        for clave in list(st.session_state.keys()):
            del st.session_state[clave]
        st.rerun()

secciones = {
    "": [st.Page("vistas/inicio.py", title="Club", icon=":material/home:", default=True),
         st.Page("vistas/jugadores.py", title="Plantilla", icon=":material/groups:"),
         st.Page("vistas/sesiones.py", title="Sesiones", icon=":material/calendar_month:"),
         st.Page("vistas/partidos.py", title="Partidos", icon=":material/sports_soccer:"),
         st.Page("vistas/asistencia.py", title="Asistencia", icon=":material/bar_chart:")],
}
if yo.rol == "presidente":
    secciones["Administración"] = [st.Page("vistas/configuracion.py", title="Configuración",
                                           icon=":material/settings:")]
st.navigation(secciones).run()
