"""Pantalla «Club» del prototipo: equipos, mi ficha, resumen del club, próxima sesión y cuerpo técnico."""
from datetime import date, timedelta

import streamlit as st

from club import repositorio as repo
from vistas.comun import leer, puede_aqui, selector_equipo, usuario
from vistas.estilo import pill_disponibilidad

yo = usuario()
equipo_id, equipo = selector_equipo()
hoy = date.today()

st.title("Club Fútbol Sala")
equipos = leer(repo.equipos_resumen)
st.caption(f"{len(equipos)} equipos")

# ------------------------------------------------------------------ mi ficha (jugador)
if puede_aqui("perfil") and yo.jugador_id:
    st.subheader("Mi ficha")
    mio = next((j for j in leer(repo.listar_jugadores, yo.equipo_id) if j["id"] == yo.jugador_id), None)
    if mio:
        asis = leer(repo.ficha_asistencia, yo.jugador_id) or {}
        mi_equipo = next(e["etiqueta"] for e in equipos if e["id"] == yo.equipo_id)
        prox = leer(repo.proxima_sesion, yo.equipo_id, hoy)
        fp = leer(repo.ficha_partidos, yo.jugador_id)
        st.markdown(
            f'<div class="tarjeta activa"><span class="dorsal">{mio["dorsal"] or "–"}</span> '
            f'<b>{mio["nombre"]} {mio["apellidos"] or ""}</b> {pill_disponibilidad(mio["disponibilidad"])}'
            f'<div class="sub">{(mio["posicion"] or "posición desconocida").capitalize()} · {mi_equipo}</div>'
            f'<div class="nums"><div><b>{asis.get("porcentaje_asistencia") or 0:.0f}%</b><span>asistencia</span></div>'
            f'<div><b>{asis.get("presentes", 0)}</b><span>entrenos</span></div>'
            f'<div><b>{fp["goles"]}</b><span>goles</span></div><div><b>{fp["asistencias"]}</b><span>asist.</span></div>'
            f'<div><b>{fp["minutos"]}\'</b><span>minutos</span></div></div>'
            + (f'<div class="sub" style="margin-top:8px">Próximo entreno: {prox["fecha"]:%d/%m} a las '
               f'{prox["hora"]:%H:%M}{" en " + prox["espacio"] if prox["espacio"] else ""}</div>' if prox else "")
            + "</div>", unsafe_allow_html=True)

# ------------------------------------------------------------------ resumen (directivo/presidente)
if puede_aqui("resumen"):
    lunes = hoy - timedelta(days=hoy.weekday())
    r = leer(repo.resumen_club, lunes, lunes + timedelta(days=6))
    st.subheader("Resumen del club")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Jugadores", r["jugadores"], help=f"En {r['equipos']} equipos")
    c2.metric("Sesiones esta semana", r["sesiones_semana"])
    c3.metric("Asistencia media", f"{r['asistencia_media'] or 0:.0f} %")
    c4.metric("De baja", r["bajas"], help="Lesionados, enfermos, sancionados o de baja")

# ------------------------------------------------------------------ equipos
st.subheader("Equipos")
st.caption("Pulsa «Ver equipo» en una tarjeta (o usa el selector de la barra lateral).")
columnas = st.columns(min(len(equipos), 4) or 1)
for i, e in enumerate(equipos):
    col = columnas[i % len(columnas)]
    col.markdown(
        f'<div class="tarjeta {"activa" if e["id"] == equipo_id else ""}"><div class="cat">{e["nombre"] or e["categoria"]}</div>'
        f'<div class="sub">{e["categoria"]} · Temporada {e["temporada"]}</div>'
        f'<div class="nums"><div><b>{e["jugadores"]}</b><span>jugadores</span></div>'
        f'<div><b>{e["disponibles"]}</b><span>disponibles</span></div>'
        f'<div><b>{e["tecnicos"]}</b><span>técnicos</span></div></div></div>', unsafe_allow_html=True)
    if e["id"] == equipo_id:
        col.caption("✔ Equipo seleccionado")
    elif col.button("Ver equipo", key=f"ver_equipo_{e['id']}", width="stretch"):
        st.session_state["equipo_actual"] = e["id"]
        st.rerun()

# ------------------------------------------------------------------ esta semana
st.subheader(f"Próxima sesión · {equipo}")
prox = leer(repo.proxima_sesion, equipo_id, hoy)
if prox:
    dia = "Hoy" if prox["fecha"] == hoy else f"{prox['fecha']:%d/%m/%Y}"
    st.markdown(f'<div class="tarjeta"><div class="cat">{dia} · {prox["hora"]:%H:%M}</div>'
                f'<div class="sub">{prox["duracion_min"] or "?"} min'
                f'{" · " + prox["espacio"] if prox["espacio"] else ""} · {prox["tareas"]} tareas</div></div>',
                unsafe_allow_html=True)
    st.page_link("vistas/sesiones.py", label="Ir a Sesiones", icon=":material/arrow_forward:")
else:
    st.info("No hay sesiones programadas para este equipo.")

# ------------------------------------------------------------------ partidos
pp = leer(repo.proximo_partido, equipo_id, hoy)
st.subheader("Próximo partido")
if pp:
    donde = "vs" if pp["local_visitante"] != "visitante" else "en casa de"
    st.markdown(f'<div class="tarjeta"><div class="sub">{pp["competicion"] or "Partido"}</div>'
                f'<div class="cat">{donde} {pp["rival"]}</div>'
                f'<div class="sub">{pp["fecha"]:%d/%m/%Y}{" · " + format(pp["hora"], "%H:%M") if pp["hora"] else ""}'
                f' · {pp["local_visitante"].capitalize()}</div></div>', unsafe_allow_html=True)
else:
    st.caption("No hay partidos programados.")
ultimos = leer(repo.ultimos_resultados, equipo_id)
if ultimos:
    st.subheader("Últimos resultados")
    for u in ultimos:
        letra = "G" if u["goles_favor"] > u["goles_contra"] else "E" if u["goles_favor"] == u["goles_contra"] else "P"
        clase = {"G": "p-ok", "E": "p-warn", "P": "p-bad"}[letra]
        marcador = (f'{u["goles_favor"]} – {u["goles_contra"]}' if u["local_visitante"] != "visitante"
                    else f'{u["goles_contra"]} – {u["goles_favor"]}')
        st.markdown(f'<div class="tarjeta"><span class="pill {clase}">{letra}</span> <b>{u["rival"]}</b> '
                    f'<span style="float:right;font-family:Barlow Condensed;font-size:22px;font-weight:800">{marcador}</span>'
                    f'<div class="sub">{u["fecha"]:%d/%m/%Y} · {u["local_visitante"].capitalize()}</div></div>',
                    unsafe_allow_html=True)
st.page_link("vistas/partidos.py", label="Ir a Partidos", icon=":material/arrow_forward:")

# ------------------------------------------------------------------ cuerpo técnico
st.subheader("Cuerpo técnico")
tecnicos = leer(repo.listar_tecnicos, equipo_id)
if not tecnicos:
    st.caption("Sin técnicos registrados en este equipo.")
for t in tecnicos:
    st.markdown(f'<div class="tarjeta"><b>{t["nombre_completo"]}</b>'
                f'<div class="sub">{(t["cargo"] or "cargo desconocido").capitalize()}</div></div>',
                unsafe_allow_html=True)
