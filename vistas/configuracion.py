import pandas as pd
import streamlit as st

from club import repositorio as repo
from club.dominio import CARGOS
from club.importacion import normalizar_dni
from club.permisos import ROLES
from vistas.comun import aviso_pendiente, escribir, leer, puede_aqui

st.title("Configuración")
if not puede_aqui("configuracion"):           # también se comprueba al guardar
    st.error("Solo el presidente puede cambiar la configuración.")
    st.stop()
aviso_pendiente()

pestana_equipos, pestana_espacios, pestana_tecnicos, pestana_usuarios = st.tabs(
    ["Equipos", "Espacios", "Técnicos", "Usuarios"])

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
                ok, r = escribir(repo.crear_equipo, categoria.strip(), temporada, nombre.strip() or None, permiso="configuracion")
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
                ok, r = escribir(repo.crear_espacio, nombre.strip(), capacidad, ubicacion.strip() or None, permiso="configuracion")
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
                                 format_func=etiquetas.get, key="tecnicos_equipo")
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
                                     cargo, telefono.strip() or None, email.strip().lower() or None,
                                     permiso="configuracion")
                    if ok:
                        st.session_state["aviso"] = f"Técnico {nombre.strip()} añadido a {etiquetas[equipo_id]}."
                        st.rerun()
                    st.error(r)

with pestana_usuarios:
    st.caption("Personas que pueden entrar con su DNI. El invitado no necesita usuario.")
    usuarios = leer(repo.listar_usuarios)
    if usuarios:
        df = pd.DataFrame(usuarios)
        df["vinculado_a"] = df["tecnico"].fillna(df["jugador"]).fillna("—")
        df["rol"] = df["rol"].map(lambda r: ROLES[r]["nombre"])
        st.dataframe(df[["nombre", "rol", "dni", "vinculado_a", "activo"]], hide_index=True, width="stretch",
                     column_config={"nombre": "Nombre", "rol": "Cargo", "dni": "DNI",
                                    "vinculado_a": "Técnico / jugador", "activo": "Activo"})
    equipos = leer(repo.listar_equipos)
    cargos = [k for k in ROLES if k != "invitado"]
    rol = st.selectbox("Cargo del nuevo usuario", cargos, format_func=lambda k: ROLES[k]["nombre"],
                       key="usuario_rol")
    tecnico_id = jugador_id = None
    if rol in ("entrenador", "jugador") and equipos:
        etiquetas = {e["id"]: e["etiqueta"] for e in equipos}
        eq = st.selectbox("Equipo", list(etiquetas), format_func=etiquetas.get, key="usuario_equipo")
        if rol == "entrenador":
            opciones = {t["id"]: t["nombre_completo"] for t in leer(repo.listar_tecnicos, eq)}
            tecnico_id = st.selectbox("Técnico", list(opciones), format_func=opciones.get,
                                      index=None, placeholder="Elige el técnico", key="usuario_tecnico")
        else:
            opciones = {j["id"]: f'{j["nombre"]} {j["apellidos"] or ""}'.strip()
                        for j in leer(repo.listar_jugadores, eq)}
            jugador_id = st.selectbox("Jugador", list(opciones), format_func=opciones.get,
                                      index=None, placeholder="Elige el jugador", key="usuario_jugador")
        nombre_defecto = (opciones.get(tecnico_id or jugador_id) or "")
    else:
        nombre_defecto = ""
    with st.form("nuevo_usuario", clear_on_submit=True):
        c1, c2 = st.columns(2)
        nombre = c1.text_input("Nombre *", value=nombre_defecto)
        dni_txt = c2.text_input("DNI *", max_chars=10, placeholder="12345678A")
        if st.form_submit_button("Crear usuario", type="primary"):
            dni, error = normalizar_dni(dni_txt)
            if error or not dni:
                st.error(error or "El DNI es obligatorio.")
            elif not nombre.strip():
                st.error("El nombre es obligatorio.")
            elif rol == "entrenador" and not tecnico_id:
                st.error("Elige qué técnico es (así solo podrá editar su equipo).")
            elif rol == "jugador" and not jugador_id:
                st.error("Elige qué jugador es.")
            else:
                ok, r = escribir(repo.crear_usuario, dni, nombre.strip(), rol, tecnico_id, jugador_id,
                                 permiso="configuracion")
                if ok:
                    st.session_state["aviso"] = f"Usuario {nombre.strip()} ({ROLES[rol]['nombre']}) creado."
                    st.rerun()
                st.error(r)
