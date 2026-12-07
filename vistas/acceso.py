"""Pantalla de acceso, como el prototipo: «Soy del club» (cargo + DNI) o «Entrar como invitado»."""
import time

import streamlit as st

from club import repositorio as repo
from club.importacion import normalizar_dni
from club.permisos import INVITADO, ROLES, usuario_desde_fila
from vistas.comun import leer

MAX_INTENTOS, ESPERA_S = 5, 60

# En la pantalla de acceso no hay menú: se oculta la barra lateral (también tras cerrar sesión)
st.markdown('<style>[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], '
            '[data-testid="stExpandSidebarButton"] { display: none !important; }</style>', unsafe_allow_html=True)
st.markdown('<div class="acceso-cabecera"><span class="logo">⚽</span>'
            '<h1>Gestión del club de Fútbol Sala</h1>'
            '<p>Equipos, plantillas y sesiones en un solo sitio.</p></div>', unsafe_allow_html=True)

modo = st.radio("¿Cómo quieres entrar?", ["Soy del club", "Entrar como invitado"],
                horizontal=True, label_visibility="collapsed")

if modo == "Entrar como invitado":
    st.write(ROLES["invitado"]["desc"])
    if st.button("Entrar como invitado", type="primary", width="stretch"):
        st.session_state["usuario"] = INVITADO
        st.rerun()
    st.stop()

cargos = [k for k in ROLES if k != "invitado"]
rol = st.radio("¿Quién eres?", cargos, format_func=lambda k: ROLES[k]["nombre"], horizontal=True)
st.caption(ROLES[rol]["desc"])

bloqueado_hasta = st.session_state.get("acceso_bloqueado_hasta", 0)
with st.form("acceso"):
    dni_txt = st.text_input("Introduce tu DNI", max_chars=10, placeholder="12345678A",
                            help="8 números y una letra (o NIE: X/Y/Z, 7 números y letra)")
    entrar = st.form_submit_button("Entrar", type="primary", width="stretch")

if entrar:
    if time.time() < bloqueado_hasta:
        st.error(f"Demasiados intentos. Espera {int(bloqueado_hasta - time.time())} segundos.")
        st.stop()
    dni, error = normalizar_dni(dni_txt)
    if error or not dni:
        st.error(error or "Escribe tu DNI.")
        st.stop()
    usuario = usuario_desde_fila(leer(repo.acceso, dni, rol))
    if usuario is None:
        intentos = st.session_state.get("acceso_intentos", 0) + 1
        st.session_state["acceso_intentos"] = intentos
        if intentos >= MAX_INTENTOS:
            st.session_state["acceso_bloqueado_hasta"] = time.time() + ESPERA_S
            st.session_state["acceso_intentos"] = 0
        st.error(f"No hay ningún {ROLES[rol]['nombre'].lower()} activo con ese DNI.")
        st.stop()
    st.session_state.pop("acceso_intentos", None)
    st.session_state["usuario"] = usuario
    st.session_state.pop("equipo_actual", None)
    st.rerun()

with st.expander("DNI de demostración (datos ficticios)"):
    st.markdown("""
| Cargo | DNI |
|---|---|
| Presidente | `76290154M` |
| Directivo | `53418209L` |
| Entrenador (Juvenil A) | `32145876H` |
| Jugador (Jugador2) | `45126378X` |
""")
    st.caption("Solo para la demostración en clase. El presidente puede crear más usuarios en Configuración.")
