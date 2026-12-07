import pandas as pd
import streamlit as st

from club import repositorio as repo
from club.dominio import DISPONIBILIDAD, POSICIONES
from club.importacion import (FilaImportada, clasificar, leer_archivo, normalizar_columnas,
                              plantilla_excel, validar, validar_fila)
from vistas.comun import aviso_pendiente, escribir, leer, puede_aqui, selector_equipo, solo_lectura, usuario

equipo_id, equipo = selector_equipo()
st.title("Plantilla")
st.caption(f"Equipo: {equipo}")
aviso_pendiente()

puede_editar = puede_aqui("jugadores", equipo_id)
puede_disp = puede_aqui("disponibilidad", equipo_id)
es_personal_club = usuario().rol in ("entrenador", "directivo", "presidente")
pestanas = st.tabs(["Plantilla"] + (["Importar desde Excel", "Añadir uno"] if puede_editar else []))
pestana_lista = pestanas[0]

# ----------------------------------------------------------------------------
with pestana_lista:
    jugadores = leer(repo.listar_jugadores, equipo_id)
    if not jugadores:
        st.info("Este equipo aún no tiene jugadores. Impórtalos desde Excel o añádelos uno a uno.")
    else:
        df = pd.DataFrame(jugadores)
        for col in ("altura_cm", "peso_kg"):       # vacío (no «None») cuando el dato es desconocido
            df[col] = pd.to_numeric(df[col], errors="coerce")
        if not es_personal_club:      # los datos personales solo los ve el personal del club
            df = df.drop(columns=["dni", "telefono", "email", "fecha_nacimiento"])
        disponibles = int((df["disponibilidad"] == "disponible").sum())
        st.caption(f"{len(df)} jugadores · {disponibles} disponibles. Las celdas vacías son datos desconocidos.")
        config = {
            "id": None, "dorsal": st.column_config.NumberColumn("Nº", width="small"),
            "nombre": "Nombre", "apellidos": "Apellidos", "posicion": "Posición", "dni": "DNI",
            "fecha_nacimiento": st.column_config.DateColumn("Nacimiento", format="DD/MM/YYYY"),
            "altura_cm": "Altura (cm)", "peso_kg": "Peso (kg)", "telefono": "Teléfono",
            "email": "Email", "estado_ficha": "Ficha",
            "disponibilidad": st.column_config.SelectboxColumn("Disponibilidad", options=DISPONIBILIDAD,
                                                               required=True),
        }
        if puede_disp:
            editado = st.data_editor(df, hide_index=True, width="stretch", column_config=config,
                                     disabled=[c for c in df.columns if c != "disponibilidad"],
                                     key=f"plantilla_{equipo_id}")
            cambios = [(int(i), d) for i, d, antes in zip(editado["id"], editado["disponibilidad"],
                                                          df["disponibilidad"]) if d != antes]
            if st.button(f"Guardar disponibilidad ({len(cambios)} cambios)", type="primary",
                         disabled=not cambios):
                def _guardar(conn):
                    return sum(repo.cambiar_disponibilidad(conn, j, equipo_id, d) for j, d in cambios)
                ok, r = escribir(_guardar, permiso="disponibilidad", equipo_id=equipo_id)
                if ok:
                    st.session_state["aviso"] = f"Disponibilidad actualizada ({r} jugadores)."
                    st.rerun()
                st.error(r)
        else:
            st.dataframe(df, hide_index=True, width="stretch", column_config=config)
            solo_lectura("Para cambiar la disponibilidad entra como entrenador de este equipo, directivo o presidente.")

# ----------------------------------------------------------------------------
def _tabla(filas: list[FilaImportada], detalle: str) -> pd.DataFrame:
    return pd.DataFrame([{
        "Fila": f.fila, "Jugador": f.descripcion, "Dorsal": f.datos.get("dorsal"),
        detalle: "; ".join(f.errores) if detalle == "Errores" else f.motivo,
    } for f in filas])


if not puede_editar:
    st.stop()          # el resto (importar / añadir) solo para quien puede editar jugadores
pestana_importar, pestana_uno = pestanas[1], pestanas[2]

with pestana_importar:
    st.markdown("Sube un **.xlsx** o **.csv** con una fila por jugador. Solo **Nombre** es obligatorio; "
                "lo que no sepas, déjalo vacío.")
    st.download_button("Descargar plantilla de Excel", plantilla_excel(),
                       file_name="plantilla_jugadores.xlsx",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    clave_subida = f"subida_{st.session_state.get('reinicio_subida', 0)}"
    archivo = st.file_uploader("Archivo de jugadores", type=["xlsx", "csv"], key=clave_subida)

    if archivo is not None:
        try:
            df_bruto = leer_archivo(archivo.getvalue(), archivo.name)
            df_cols, ignoradas = normalizar_columnas(df_bruto)
        except Exception as exc:
            st.error(f"No se pudo leer el archivo: {exc}")
            st.stop()

        if "nombre" not in df_cols.columns:
            st.error("No encuentro la columna **Nombre**. Usa la plantilla o revisa los encabezados.")
            st.stop()
        if ignoradas:
            st.warning("Columnas que no se usarán: " + ", ".join(ignoradas))

        filas = clasificar(validar(df_cols), equipo_id, leer(repo.jugadores_para_comparar))
        grupos = {e: [f for f in filas if f.estado == e] for e in ("nuevo", "ya_existe", "dudoso", "error")}

        st.subheader("Vista previa")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Nuevos", len(grupos["nuevo"]))
        c2.metric("Ya guardados (se omiten)", len(grupos["ya_existe"]))
        c3.metric("Dudosos (revisar)", len(grupos["dudoso"]))
        c4.metric("Con errores", len(grupos["error"]))

        if grupos["nuevo"]:
            with st.expander(f"Nuevos ({len(grupos['nuevo'])})", expanded=True):
                st.dataframe(pd.DataFrame([{"Fila": f.fila, **f.datos} for f in grupos["nuevo"]]),
                             hide_index=True, width="stretch")
                avisos = [f"Fila {f.fila}: {a}" for f in grupos["nuevo"] for a in f.avisos]
                if avisos:
                    st.info("\n\n".join(avisos))
        if grupos["ya_existe"]:
            with st.expander(f"Ya guardados ({len(grupos['ya_existe'])}) — no se duplicarán"):
                st.dataframe(_tabla(grupos["ya_existe"], "Motivo"), hide_index=True, width="stretch")
        if grupos["error"]:
            with st.expander(f"Con errores ({len(grupos['error'])}) — corrígelos en el archivo y vuelve a subirlo",
                             expanded=True):
                st.dataframe(_tabla(grupos["error"], "Errores"), hide_index=True, width="stretch")

        # Revisión individual: solo los parecidos por nombre se pueden añadir como persona distinta
        elegidos_dudosos = []
        if grupos["dudoso"]:
            with st.expander(f"Dudosos ({len(grupos['dudoso'])}) — decide uno a uno", expanded=True):
                for f in grupos["dudoso"]:
                    permitido = f.motivo.startswith("Ya hay un jugador con el mismo nombre")
                    texto = f"Fila {f.fila} · {f.descripcion}: {f.motivo}"
                    if permitido:
                        if st.checkbox(texto + " → **añadir como jugador distinto**", key=f"dudoso_{f.fila}"):
                            elegidos_dudosos.append(f)
                    else:
                        st.write("⛔ " + texto + " (no se guardará; corrígelo en el archivo)")

        a_guardar = grupos["nuevo"] + elegidos_dudosos
        if st.button(f"Guardar {len(a_guardar)} jugadores", type="primary", disabled=not a_guardar):
            with st.spinner("Guardando…"):
                ok, resultado = escribir(repo.crear_jugadores, equipo_id, [f.datos for f in a_guardar],
                                      permiso="jugadores", equipo_id=equipo_id)
            if ok:
                omitidos = len(filas) - len(a_guardar)
                st.session_state["aviso"] = (f"Guardados {len(resultado)} jugadores en {equipo}. "
                                             f"No guardadas: {omitidos} filas (ya existentes, dudosas o con errores).")
                st.session_state["reinicio_subida"] = st.session_state.get("reinicio_subida", 0) + 1
                st.rerun()
            else:
                st.error(f"{resultado} No se ha guardado ningún jugador del archivo.")

# ----------------------------------------------------------------------------
with pestana_uno:
    with st.form("nuevo_jugador", clear_on_submit=False):
        c1, c2 = st.columns(2)
        nombre = c1.text_input("Nombre *")
        apellidos = c2.text_input("Apellidos")
        c1, c2, c3 = st.columns(3)
        dorsal = c1.number_input("Dorsal", min_value=1, max_value=99, value=None, step=1)
        posicion = c2.selectbox("Posición", POSICIONES, index=None, placeholder="Desconocida")
        disponibilidad = c3.selectbox("Disponibilidad", DISPONIBILIDAD)
        c1, c2, c3 = st.columns(3)
        nacimiento = c1.date_input("Fecha de nacimiento", value=None, format="DD/MM/YYYY",
                                   min_value=pd.Timestamp("1920-01-02").date())
        dni = c2.text_input("DNI/NIE")
        altura = c3.number_input("Altura (cm)", min_value=80.0, max_value=250.0, value=None)
        c1, c2, c3 = st.columns(3)
        peso = c1.number_input("Peso (kg)", min_value=15.0, max_value=200.0, value=None)
        telefono = c2.text_input("Teléfono")
        email = c3.text_input("Email")
        enviado = st.form_submit_button("Guardar jugador", type="primary")

    if enviado:
        datos, errores, _ = validar_fila(dict(
            nombre=nombre, apellidos=apellidos, dorsal=dorsal, posicion=posicion,
            disponibilidad=disponibilidad, fecha_nacimiento=nacimiento, dni=dni,
            altura_cm=altura, peso_kg=peso, telefono=telefono, email=email))
        if errores:
            st.error("No se ha guardado:\n\n- " + "\n- ".join(errores))
        else:
            fila = clasificar([FilaImportada(fila=0, datos=datos)], equipo_id,
                              leer(repo.jugadores_para_comparar))[0]
            if fila.estado != "nuevo":
                st.warning(f"No se ha guardado: {fila.motivo}.")
            else:
                ok, resultado = escribir(repo.crear_jugadores, equipo_id, [datos],
                                         permiso="jugadores", equipo_id=equipo_id)
                if ok:
                    st.session_state["aviso"] = f"Jugador {fila.descripcion} guardado en {equipo}."
                    st.rerun()
                else:
                    st.error(resultado)
