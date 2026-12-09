"""Piezas compartidas por todas las pantallas."""
from __future__ import annotations

import streamlit as st
from sqlalchemy.exc import OperationalError

from club import repositorio as repo
from club.conexion import ConfiguracionInvalida
from club.db import crear_motor, mensaje_error
from club.permisos import INVITADO, SinPermiso, Usuario, exigir, puede


@st.cache_resource(show_spinner=False)
def motor():
    return crear_motor()


def _olvidar_conexion_si_falla(exc: Exception) -> None:
    """Si falla la conexión o la configuración, al recargar se vuelve a leer los Secrets."""
    if isinstance(exc, (OperationalError, ConfiguracionInvalida)):
        motor.clear()


def leer(funcion, *args):
    """Ejecuta una lectura. Si falla, muestra el motivo y detiene la página."""
    try:
        with motor().connect() as conn:
            return funcion(conn, *args)
    except Exception as exc:
        _olvidar_conexion_si_falla(exc)
        st.error(mensaje_error(exc))          # nunca incluye la contraseña
        st.stop()


# ---------------------------------------------------------------------- usuario
def usuario() -> Usuario:
    return st.session_state.get("usuario") or INVITADO


def puede_aqui(permiso: str, equipo_id: int | None = None) -> bool:
    """Para decidir qué botones mostrar. La comprobación de verdad está en escribir()."""
    return puede(usuario(), permiso, equipo_id)


def escribir(funcion, *args, permiso: str, equipo_id: int | None = None, **kwargs):
    """Comprueba el permiso EN EL SERVIDOR y ejecuta la escritura en una única transacción.

    Devuelve (ok, resultado_o_mensaje). Sin permiso no se abre ni la conexión.
    """
    try:
        exigir(usuario(), permiso, equipo_id)
    except SinPermiso as exc:
        return False, str(exc)
    try:
        with motor().begin() as conn:
            return True, funcion(conn, *args, **kwargs)
    except Exception as exc:
        _olvidar_conexion_si_falla(exc)
        return False, mensaje_error(exc)


# ---------------------------------------------------------------------- equipo
def selector_equipo() -> tuple[int, str]:
    """Selector de equipo en la barra lateral; recuerda la elección entre pantallas.

    Entrenadores y jugadores empiezan en su propio equipo.
    """
    equipos = leer(repo.listar_equipos)
    if not equipos:
        st.info("Todavía no hay equipos. Créalos en **Configuración**.")
        st.stop()
    ids = [e["id"] for e in equipos]
    etiquetas = {e["id"]: e["etiqueta"] for e in equipos}
    actual = st.session_state.get("equipo_actual") or usuario().equipo_id
    indice = ids.index(actual) if actual in ids else 0
    elegido = st.sidebar.selectbox("Equipo", ids, index=indice, format_func=etiquetas.get)
    st.session_state["equipo_actual"] = elegido
    return elegido, etiquetas[elegido]


def aviso_pendiente():
    """Muestra (una vez), como aviso flotante, el mensaje guardado tras una acción y lo borra.

    El contenedor se crea SIEMPRE, haya mensaje o no: así las pestañas que van debajo
    no cambian de posición y Streamlit no vuelve a la primera pestaña al recargar.
    """
    st.container()  # se mantiene para que las pestañas no cambien de posición
    mensaje = st.session_state.pop("aviso", None)
    if mensaje:
        st.toast(mensaje, icon="✅")  # aviso flotante que desaparece solo


def solo_lectura(texto: str) -> None:
    """Aviso discreto cuando el cargo actual no puede modificar esta parte."""
    st.caption(f"🔒 {texto}")
