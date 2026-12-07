import pandas as pd
import streamlit as st

from club import repositorio as repo
from vistas.comun import leer, selector_equipo

equipo_id, equipo = selector_equipo()
st.title("Informe de asistencia")
st.caption(f"Equipo: {equipo}")

resumen = pd.DataFrame(leer(repo.resumen_asistencia, equipo_id))
if resumen.empty or resumen["sesiones_registradas"].sum() == 0:
    st.info("Aún no hay asistencia registrada en este equipo.")
    st.stop()

resumen["porcentaje_asistencia"] = resumen["porcentaje_asistencia"].astype(float)
media = resumen["porcentaje_asistencia"].mean()
c1, c2 = st.columns(2)
c1.metric("Asistencia media", f"{media:.0f} %")
c2.metric("Jugadores por debajo del 75 %", int((resumen["porcentaje_asistencia"] < 75).sum()))

st.subheader("Por jugador")
st.dataframe(
    resumen.drop(columns=["jugador_id"]), hide_index=True, width="stretch",
    column_config={
        "dorsal": "Dorsal", "jugador": "Jugador",
        "sesiones_registradas": "Sesiones registradas", "presentes": "Presente",
        "porcentaje_asistencia": st.column_config.ProgressColumn(
            "% asistencia", min_value=0, max_value=100, format="%.0f %%"),
    })

st.subheader("Por sesión")
por_sesion = pd.DataFrame(leer(repo.asistencia_por_sesion, equipo_id))
if not por_sesion.empty:
    por_sesion["Sesión"] = [f"{f:%d/%m} {h:%H:%M}" for f, h in zip(por_sesion["fecha"], por_sesion["hora"])]
    por_sesion["Ausentes"] = por_sesion["registrados"] - por_sesion["presentes"]
    st.bar_chart(por_sesion.rename(columns={"presentes": "Presentes"}), x="Sesión",
                 y=["Presentes", "Ausentes"], color=["#2e7d32", "#c62828"])

st.download_button("Descargar informe (CSV)",
                   resumen.drop(columns=["jugador_id"]).to_csv(index=False, sep=";").encode("utf-8-sig"),
                   file_name=f"asistencia_{equipo_id}.csv", mime="text/csv")
