"""Partidos (entidad PARTIDOS) y estadísticas por jugador (relación JUEGAN)."""
from datetime import date, time

import pandas as pd
import streamlit as st

from club import repositorio as repo
from club.partidos import MAX_MINUTOS, validar_hoja
from vistas.comun import aviso_pendiente, escribir, leer, puede_aqui, selector_equipo, solo_lectura

equipo_id, equipo = selector_equipo()
st.title("Partidos")
st.caption(f"Equipo: {equipo}")
aviso_pendiente()

puede_editar = puede_aqui("partidos", equipo_id)
partidos = leer(repo.listar_partidos, equipo_id)
bal = leer(repo.balance_partidos, equipo_id)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Ganados", bal["ganados"])
c2.metric("Empatados", bal["empatados"])
c3.metric("Perdidos", bal["perdidos"])
c4.metric("Goles", f"{bal['goles_favor']} – {bal['goles_contra']}", help="A favor – en contra")

nombres = ["Calendario", "Resultado y estadísticas", "Temporada"] + (["Nuevo partido"] if puede_editar else [])
pestanas = st.tabs(nombres)

ICONO = {"G": "🟢 Ganado", "E": "🔵 Empate", "P": "🔴 Perdido", None: "⏳ Por jugar"}


def _marcador(p: dict) -> str:
    if p["goles_favor"] is None:
        return "–"
    # Se escribe como en el prototipo: primero el equipo local
    return (f"{p['goles_favor']} – {p['goles_contra']}" if p["local_visitante"] != "visitante"
            else f"{p['goles_contra']} – {p['goles_favor']}")


def _etiqueta(p: dict) -> str:
    return (f"{p['fecha']:%d/%m/%Y} · {'vs' if p['local_visitante'] != 'visitante' else 'en'} "
            f"{p['rival']} · {_marcador(p)}")


# ------------------------------------------------------------------ calendario
with pestanas[0]:
    if not partidos:
        st.info("Este equipo aún no tiene partidos." + (" Créalos en **Nuevo partido**." if puede_editar else ""))
    else:
        df = pd.DataFrame(partidos)
        df["estado"] = df["resultado"].map(lambda r: ICONO.get(r))
        df["marcador"] = [_marcador(p) for p in partidos]
        st.dataframe(df, hide_index=True, width="stretch",
                     column_order=["fecha", "hora", "rival", "local_visitante", "competicion", "marcador",
                                   "estado", "jugadores"],
                     column_config={
                         "fecha": st.column_config.DateColumn("Fecha", format="DD/MM/YYYY"),
                         "hora": st.column_config.TimeColumn("Hora", format="HH:mm"),
                         "rival": "Rival", "local_visitante": "Campo", "competicion": "Competición",
                         "marcador": "Marcador", "estado": "Resultado", "jugadores": "Jugaron"})

# ------------------------------------------------------------------ hoja del partido
with pestanas[1]:
    if not partidos:
        st.info("No hay partidos.")
    else:
        ids = [p["id"] for p in partidos]
        actual = st.session_state.get("partido_actual")
        partido_id = st.selectbox("Partido", ids, index=ids.index(actual) if actual in ids else 0,
                                  format_func=lambda i: _etiqueta(next(p for p in partidos if p["id"] == i)))
        st.session_state["partido_actual"] = partido_id
        partido = next(p for p in partidos if p["id"] == partido_id)
        hoja = pd.DataFrame(leer(repo.hoja_partido, partido_id))
        config = {
            "jugador_id": None,
            "dorsal": st.column_config.NumberColumn("Nº", width="small"),
            "jugador": st.column_config.TextColumn("Jugador", width="medium"),
            "jugo": st.column_config.CheckboxColumn("Jugó"),
            "goles": st.column_config.NumberColumn("Goles", min_value=0, step=1),
            "asistencias": st.column_config.NumberColumn("Asist.", min_value=0, step=1),
            "minutos": st.column_config.NumberColumn("Min.", min_value=0, max_value=MAX_MINUTOS, step=1,
                                                     help="Vacío si no se sabe"),
            "tarjetas_amarillas": st.column_config.NumberColumn("🟨", min_value=0, max_value=2, step=1),
            "tarjetas_rojas": st.column_config.NumberColumn("🟥", min_value=0, max_value=1, step=1),
            "faltas": st.column_config.NumberColumn("Faltas", min_value=0, step=1),
        }

        if not puede_editar:
            st.markdown(f"**Resultado:** {ICONO[partido['resultado']]} · {_marcador(partido)}")
            jugaron = hoja[hoja["jugo"]]
            if jugaron.empty:
                st.caption("Todavía no hay estadísticas de este partido.")
            else:
                st.dataframe(jugaron.drop(columns=["jugo"]), hide_index=True, width="stretch",
                             column_config=config)
            solo_lectura("Para apuntar resultados y estadísticas entra como entrenador de este equipo o presidente.")
        elif hoja.empty:
            st.info("Este equipo no tiene jugadores. Añádelos en **Plantilla**.")
        else:
            st.caption("1) Pon el resultado. 2) Marca «Jugó» y rellena solo lo que tengas: lo vacío cuenta como 0 "
                       "(los minutos vacíos quedan como desconocidos). 3) Guarda.")
            c1, c2 = st.columns(2)
            gf = c1.number_input(f"Goles de {equipo.split(' · ')[0]}", min_value=0, step=1,
                                 value=partido["goles_favor"], placeholder="Sin jugar",
                                 key=f"gf_{partido_id}")
            gc = c2.number_input(f"Goles de {partido['rival']}", min_value=0, step=1,
                                 value=partido["goles_contra"], placeholder="Sin jugar",
                                 key=f"gc_{partido_id}")
            editado = st.data_editor(hoja, hide_index=True, width="stretch", key=f"hoja_{partido_id}",
                                     disabled=["dorsal", "jugador"], column_config=config)
            if st.button("Guardar resultado y estadísticas", type="primary"):
                filas, errores = validar_hoja(gf, gc, editado.to_dict("records"))
                if errores:
                    st.error("No se ha guardado nada:\n\n- " + "\n- ".join(errores))
                else:
                    ok, r = escribir(repo.guardar_hoja, partido_id, equipo_id, gf, gc, filas,
                                     permiso="partidos", equipo_id=equipo_id)
                    if ok:
                        texto = "sin resultado" if gf is None else f"{gf} – {gc}"
                        st.session_state["aviso"] = (f"Partido contra {partido['rival']} guardado ({texto}); "
                                                     f"{r} jugadores con estadísticas.")
                        st.rerun()
                    st.error(r)

# ------------------------------------------------------------------ temporada
with pestanas[2]:
    est = pd.DataFrame(leer(repo.estadisticas_temporada, equipo_id))
    if est.empty or est["partidos"].sum() == 0:
        st.info("Aún no hay estadísticas de partidos en este equipo.")
    else:
        top = est.iloc[0]
        asis = est.sort_values("asistencias", ascending=False).iloc[0]
        mins = est.sort_values("minutos", ascending=False).iloc[0]
        c1, c2, c3 = st.columns(3)
        c1.metric("Máximo goleador", int(top["goles"]), help=top["jugador"])
        c1.caption(top["jugador"] if top["goles"] else "Sin goles")
        c2.metric("Más asistencias", int(asis["asistencias"]))
        c2.caption(asis["jugador"] if asis["asistencias"] else "Sin asistencias")
        c3.metric("Más minutos", int(mins["minutos"]))
        c3.caption(mins["jugador"] if mins["minutos"] else "Sin minutos registrados")
        st.dataframe(est.drop(columns=["jugador_id"]), hide_index=True, width="stretch", column_config={
            "dorsal": st.column_config.NumberColumn("Nº", width="small"), "jugador": "Jugador",
            "partidos": "PJ", "goles": "Goles", "asistencias": "Asist.", "minutos": "Min.",
            "amarillas": "🟨", "rojas": "🟥", "faltas": "Faltas"})
        st.download_button("Descargar estadísticas (CSV)",
                           est.drop(columns=["jugador_id"]).to_csv(index=False, sep=";").encode("utf-8-sig"),
                           file_name=f"estadisticas_{equipo_id}.csv", mime="text/csv")

# ------------------------------------------------------------------ nuevo partido
if puede_editar:
    with pestanas[3]:
        with st.form("nuevo_partido"):
            c1, c2 = st.columns(2)
            fecha = c1.date_input("Fecha *", value=date.today(), format="DD/MM/YYYY")
            hora = c2.time_input("Hora", value=time(12, 0), step=900)
            rival = st.text_input("Rival *")
            c1, c2 = st.columns(2)
            ultima_comp = next((p["competicion"] for p in partidos if p["competicion"]), "")
            competicion = c1.text_input("Competición", value=ultima_comp)
            campo = c2.radio("Campo", ["local", "visitante", "neutral"], horizontal=True,
                             format_func=str.capitalize)
            crear = st.form_submit_button("Crear partido", type="primary")
        if crear:
            if not rival.strip():
                st.error("Escribe el nombre del rival.")
            else:
                ok, r = escribir(repo.crear_partido, equipo_id, fecha, hora, rival.strip(),
                                 competicion.strip() or None, campo, permiso="partidos", equipo_id=equipo_id)
                if not ok:
                    st.error(r)
                elif r is None:
                    st.warning(f"Ya existe un partido contra {rival.strip()} el {fecha:%d/%m/%Y}. No se ha creado otro.")
                else:
                    st.session_state["partido_actual"] = r
                    st.session_state["aviso"] = (f"Partido contra {rival.strip()} el {fecha:%d/%m/%Y} creado. "
                                                 "Cuando se juegue, apunta el resultado en «Resultado y estadísticas».")
                    st.rerun()
