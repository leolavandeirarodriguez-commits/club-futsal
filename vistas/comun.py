"""Piezas compartidas por todas las pantallas."""
from __future__ import annotations

import streamlit as st

from club import repositorio as repo
from club.db import crear_motor, mensaje_error


@st.cache_resource(show_spinner=False)
def motor():
    return crear_motor()


def _mensaje(exc: Exception) -> str:
    if isinstance(exc, RuntimeError):      # p. ej. falta DATABASE_URL (sin datos sensibles)
        return str(exc)
    return mensaje_error(exc)


def leer(funcion, *args):
    """Ejecuta una lectura. Si falla, muestra el motivo y detiene la página."""
    try:
        with motor().connect() as conn:
            return funcion(conn, *args)
    except Exception as exc:
        st.error(_mensaje(exc))
        st.stop()


def escribir(funcion, *args, **kwargs):
    """Ejecuta una escritura en una única transacción. Devuelve (ok, resultado_o_mensaje)."""
    try:
        with motor().begin() as conn:
            return True, funcion(conn, *args, **kwargs)
    except Exception as exc:
        return False, _mensaje(exc)


def selector_equipo() -> tuple[int, str]:
    """Selector de equipo en la barra lateral; recuerda la elección entre pantallas."""
    equipos = leer(repo.listar_equipos)
    if not equipos:
        st.info("Todavía no hay equipos. Créalos en **Configuración**.")
        st.stop()
    ids = [e["id"] for e in equipos]
    etiquetas = {e["id"]: e["etiqueta"] for e in equipos}
    actual = st.session_state.get("equipo_actual")
    indice = ids.index(actual) if actual in ids else 0
    elegido = st.sidebar.selectbox("Equipo", ids, index=indice, format_func=etiquetas.get)
    st.session_state["equipo_actual"] = elegido
    return elegido, etiquetas[elegido]


def aviso_pendiente():
    """Muestra (una vez) el mensaje guardado tras una acción y lo borra."""
    mensaje = st.session_state.pop("aviso", None)
    if mensaje:
        st.success(mensaje)
