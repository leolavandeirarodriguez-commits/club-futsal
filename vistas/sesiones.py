from datetime import date, time

import pandas as pd
import streamlit as st

from club import repositorio as repo
from club.dominio import TIPOS_ASISTENCIA
from vistas.comun import aviso_pendiente, escribir, leer, puede_aqui, selector_equipo, solo_lectura
from vistas.plan_sesion import mostrar_plan

equipo_id, equipo = selector_equipo()
st.title("Sesiones")
st.caption(f"Equipo: {equipo}")
aviso_pendiente()

puede_lista = puede_aqui("asistencia", equipo_id)
puede_crear = puede_aqui("sesiones", equipo_id)
sesiones = leer(repo.listar_sesiones, equipo_id)

# La sesión se elige una vez y la comparten «Pasar lista» y «Plan de sesión»
sesion_id = None
if sesiones:
    ids = [s["id"] for s in sesiones]
    etiquetas = {s["id"]: f"{s['fecha']:%d/%m/%Y} · {s['hora']:%H:%M}"
                          + (f" · {s['espacio']}" if s["espacio"] else "")
                          + ("" if s["registrados"] else " · sin pasar lista")
                 for s in sesiones}
    actual = st.session_state.get("sesion_actual")
    sesion_id = st.selectbox("Sesión", ids, index=ids.index(actual) if actual in ids else 0,
                             format_func=etiquetas.get)
    st.session_state["sesion_actual"] = sesion_id

pestanas = st.tabs(["Pasar lista" if puede_lista else "Asistencia", "Plan de sesión"]
                   + (["Nueva sesión"] if puede_crear else []))
pestana_lista = pestanas[0]


def _propuesta(disponibilidad: str) -> str:
    """Valor inicial cuando aún no hay asistencia registrada."""
    return {"lesionado": "lesionado", "enfermo": "falta justificada",
            "sancionado": "falta justificada", "baja": "falta justificada"}.get(disponibilidad, "asiste")


# ----------------------------------------------------------------------------
with pestana_lista:
    if not sesiones:
        st.info("No hay sesiones de este equipo."
                + (" Crea una en la pestaña **Nueva sesión**." if puede_crear else ""))
    else:
        lista = leer(repo.lista_asistencia, sesion_id)
        if not lista:
            st.info("Este equipo no tiene jugadores. Añádelos en **Plantilla**.")
        elif not puede_lista:
            df = pd.DataFrame(lista)
            df["tipo"] = df["tipo"].fillna("sin registrar")
            st.dataframe(df, hide_index=True, width="stretch",
                         column_order=["dorsal", "jugador", "tipo", "disponibilidad"],
                         column_config={"dorsal": st.column_config.NumberColumn("Nº", width="small"),
                                        "jugador": "Jugador", "tipo": "Asistencia",
                                        "disponibilidad": "Disponibilidad"})
            solo_lectura("Para pasar lista entra como entrenador de este equipo o presidente.")
        else:
            df = pd.DataFrame(lista)
            pendientes = int(df["tipo"].isna().sum())
            if pendientes:
                st.caption(f"{pendientes} jugadores sin registrar: se proponen valores según su "
                           "disponibilidad. Cambia solo las excepciones y guarda.")
            df["tipo"] = [t if isinstance(t, str) else _propuesta(d)
                          for t, d in zip(df["tipo"], df["disponibilidad"])]

            c_todos, c_reset = st.columns(2)
            if c_todos.button("✅ Todos asisten", width="stretch",
                              help="Marca a todos como «asiste»; luego cambia solo a los que falten."):
                st.session_state[f"todos_asiste_{sesion_id}"] = True
                st.session_state.pop(f"editor_{sesion_id}", None)
            if c_reset.button("↺ Volver a la propuesta", width="stretch",
                              help="Deshace los cambios sin guardar."):
                st.session_state.pop(f"todos_asiste_{sesion_id}", None)
                st.session_state.pop(f"editor_{sesion_id}", None)
            if st.session_state.get(f"todos_asiste_{sesion_id}"):
                df["tipo"] = "asiste"

            editado = st.data_editor(
                df, hide_index=True, width="stretch", key=f"editor_{sesion_id}",
                column_order=["dorsal", "jugador", "tipo", "disponibilidad"],
                disabled=["dorsal", "jugador", "disponibilidad"],
                column_config={
                    "dorsal": st.column_config.NumberColumn("Nº", width="small"),
                    "jugador": st.column_config.TextColumn("Jugador", width="medium"),
                    "tipo": st.column_config.SelectboxColumn("Asistencia", options=TIPOS_ASISTENCIA,
                                                             required=True, width="medium"),
                    "disponibilidad": "Disponibilidad",
                })

            # Resumen en vivo: se actualiza con cada cambio en la tabla
            cuenta = editado["tipo"].value_counts()
            iconos = {"asiste": "✅", "retraso": "⏱️", "falta justificada": "🟡",
                      "falta injustificada": "🔴", "lesionado": "🩹"}
            st.markdown("  ·  ".join(f"{iconos[t]} **{int(cuenta.get(t, 0))}** {t}"
                                     for t in TIPOS_ASISTENCIA))

            if st.button("Guardar asistencia", type="primary"):
                registros = list(zip(editado["jugador_id"].astype(int), editado["tipo"]))
                ok, resultado = escribir(repo.guardar_asistencia, sesion_id, registros,
                                         permiso="asistencia", equipo_id=equipo_id)
                if ok:
                    presentes = sum(1 for _, t in registros if t in ("asiste", "retraso"))
                    st.session_state.pop(f"todos_asiste_{sesion_id}", None)
                    st.session_state["aviso"] = (f"Asistencia guardada ({etiquetas[sesion_id].split(' · sin')[0]}): "
                                                 f"{presentes} presentes de {resultado} jugadores.")
                    st.rerun()
                else:
                    st.error(resultado)

# ----------------------------------------------------------------------------
# ----------------------------------------------------------------------------
with pestanas[1]:
    if not sesiones:
        st.info("No hay sesiones de este equipo.")
    else:
        mostrar_plan(sesion_id, equipo_id, puede_crear)

if not puede_crear:
    st.stop()
pestana_nueva = pestanas[2]

with pestana_nueva:
    tecnicos = leer(repo.listar_tecnicos, equipo_id)
    espacios = leer(repo.listar_espacios)
    ultima = sesiones[0] if sesiones else None          # para precargar valores habituales

    tec_ids = [t["id"] for t in tecnicos]
    esp_ids = [e["id"] for e in espacios]
    esp_nombre = {e["id"]: e["nombre"] for e in espacios}
    esp_por_nombre = {e["nombre"]: e["id"] for e in espacios}
    esp_defecto = esp_por_nombre.get(ultima["espacio"]) if ultima else None

    with st.form("nueva_sesion"):
        c1, c2, c3 = st.columns(3)
        fecha = c1.date_input("Fecha *", value=date.today(), format="DD/MM/YYYY")
        hora = c2.time_input("Hora *", value=ultima["hora"] if ultima else time(18, 0), step=900)
        duracion = c3.number_input("Duración (min)", min_value=1, max_value=300,
                                   value=int(ultima["duracion_min"]) if ultima and ultima["duracion_min"] else 90)
        c1, c2 = st.columns(2)
        tecnico_id = c1.selectbox("Técnico que dirige", tec_ids, index=0 if tec_ids else None,
                                  format_func=lambda i: next(f"{t['nombre_completo']} ({t['cargo'] or 'sin cargo'})"
                                                             for t in tecnicos if t["id"] == i),
                                  placeholder="Sin técnicos en este equipo")
        espacio_id = c2.selectbox("Espacio", esp_ids,
                                  index=esp_ids.index(esp_defecto) if esp_defecto in esp_ids else (0 if esp_ids else None),
                                  format_func=esp_nombre.get, placeholder="Sin espacios creados")
        observaciones = st.text_area("Observaciones")
        crear = st.form_submit_button("Crear sesión", type="primary")

    if crear:
        ok, resultado = escribir(repo.crear_sesion, equipo_id, fecha, hora, tecnico_id=tecnico_id,
                                 espacio_id=espacio_id, duracion_min=duracion,
                                 observaciones=observaciones.strip() or None,
                                 permiso="sesiones", equipo_id=equipo_id)
        if not ok:
            st.error(resultado)
        elif resultado is None:
            st.warning(f"Ya existe una sesión de {equipo} el {fecha:%d/%m/%Y} a las {hora:%H:%M}. "
                       "No se ha creado otra; búscala en **Pasar lista**.")
        else:
            st.session_state["sesion_actual"] = resultado
            st.session_state["aviso"] = (f"Sesión del {fecha:%d/%m/%Y} a las {hora:%H:%M} creada. "
                                         "Ya puedes pasar lista.")
            st.rerun()
