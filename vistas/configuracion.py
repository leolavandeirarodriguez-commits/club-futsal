import pandas as pd
import streamlit as st

from club import repositorio as repo
from club.dominio import CARGOS
from vistas.comun import aviso_pendiente, escribir, leer

st.title("Configuración")
aviso_pendiente()

pestana_equipos, pestana_espacios, pestana_tecnicos = st.tabs(["Equipos", "Espacios", "Técnicos"])

with pestana_equipos:
    equipos = leer(repo.listar_equipos)
    if equipos:
        st.dataframe(pd.DataFrame(equipos)[["categoria", "temporada", "nombre"]], hide_index=True,
                     column_config={"categoria": "Categoría", "temporada": "Temporada", "nombre": "Nombre"})
    with st.form("nuevo_equipo", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        categoria = c1.text_input("Categoría *", placeholder="Juvenil")
        temporada = c2.text_input("Temporada *", placeholder="2026-2027")
        nombre = c3.text_input("Nombre (opcional)", placeholder="Juvenil A")
        if st.form_submit_button("Crear equipo", type="primary"):
            temporada = temporada.strip().replace("/", "-")
            if not categoria.strip() or not temporada:
                st.error("Categoría y temporada son obligatorias.")
            elif not (len(temporada) == 9 and temporada[4] == "-" and temporada.replace("-", "").isdigit()):
                st.error("La temporada debe tener la forma 2026-2027.")
            else:
                ok, r = escribir(repo.crear_equipo, categoria.strip(), temporada, nombre.strip() or None)
                if ok:
                    st.session_state["aviso"] = f"Equipo {nombre or categoria} {temporada} creado."
                    st.rerun()
                st.error(r)

with pestana_espacios:
    espacios = leer(repo.listar_espacios)
    if espacios:
        st.dataframe(pd.DataFrame(espacios).drop(columns=["id"]), hide_index=True)
    with st.form("nuevo_espacio", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        nombre = c1.text_input("Nombre *")
        capacidad = c2.number_input("Capacidad", min_value=1, value=None, step=1)
        ubicacion = c3.text_input("Ubicación")
        if st.form_submit_button("Crear espacio", type="primary"):
            if not nombre.strip():
                st.error("El nombre es obligatorio.")
            else:
                ok, r = escribir(repo.crear_espacio, nombre.strip(), capacidad, ubicacion.strip() or None)
                if ok:
                    st.session_state["aviso"] = f"Espacio «{nombre.strip()}» creado."
                    st.rerun()
                st.error(r)

with pestana_tecnicos:
    equipos = leer(repo.listar_equipos)
    if not equipos:
        st.info("Crea primero un equipo.")
    else:
        etiquetas = {e["id"]: e["etiqueta"] for e in equipos}
        defecto = st.session_state.get("equipo_actual")
        ids = list(etiquetas)
        equipo_id = st.selectbox("Equipo", ids, index=ids.index(defecto) if defecto in ids else 0,
                                 format_func=etiquetas.get)
        tecnicos = leer(repo.listar_tecnicos, equipo_id)
        if tecnicos:
            st.dataframe(pd.DataFrame(tecnicos)[["nombre_completo", "cargo"]], hide_index=True,
                         column_config={"nombre_completo": "Técnico", "cargo": "Cargo"})
        with st.form("nuevo_tecnico", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            nombre = c1.text_input("Nombre *")
            apellidos = c2.text_input("Apellidos")
            cargo = c3.selectbox("Cargo", CARGOS, index=None, placeholder="Desconocido")
            c1, c2 = st.columns(2)
            telefono = c1.text_input("Teléfono")
            email = c2.text_input("Email")
            if st.form_submit_button("Añadir técnico", type="primary"):
                if not nombre.strip():
                    st.error("El nombre es obligatorio.")
                else:
                    ok, r = escribir(repo.crear_tecnico, equipo_id, nombre.strip(), apellidos.strip() or None,
                                     cargo, telefono.strip() or None, email.strip().lower() or None)
                    if ok:
                        st.session_state["aviso"] = f"Técnico {nombre.strip()} añadido a {etiquetas[equipo_id]}."
                        st.rerun()
                    st.error(r)
