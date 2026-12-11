"""Pestaña «Plan de sesión», como el prototipo: datos de la sesión, tareas y ejercicios (con imagen)."""
from __future__ import annotations

import streamlit as st

from club import almacen
from club.dibujo import dibujo_html
from club import repositorio as repo
from club.plan import (DIFICULTAD, IMAGEN_MAX_BYTES, TIPOS_TAREA, avisos_duracion, ruta_imagen,
                       validar_ejercicio, validar_imagen, validar_tarea)
from vistas.comun import escribir, leer, motor, solo_lectura


@st.cache_data(ttl=600, show_spinner=False, max_entries=200)
def _imagen(ruta: str) -> bytes | None:
    """Descarga la imagen desde el bucket privado (en el servidor). None si no se puede."""
    try:
        return almacen.descargar(motor(), ruta)
    except Exception:
        return None


def _borrar_del_almacen(rutas: list[str]) -> str:
    """Borra imágenes tras borrar en la base. Si falla, se avisa pero los datos ya están bien."""
    if not rutas:
        return ""
    try:
        almacen.borrar(motor(), rutas)
        return ""
    except Exception:
        return " (la imagen se quitó del ejercicio, pero no se pudo borrar del almacén)"


def _subir_imagen(archivo, ejercicio_id: int, equipo_id: int) -> tuple[bool, str]:
    tipo, error = validar_imagen(archivo.name, archivo.size)
    if error:
        return False, error
    ruta = ruta_imagen(equipo_id, ejercicio_id, archivo.name)
    try:
        almacen.subir(motor(), ruta, archivo.getvalue(), tipo)
    except Exception as exc:
        return False, str(exc)

    def _guardar(conn):
        anterior = repo.imagen_actual(conn, ejercicio_id, equipo_id)
        repo.poner_imagen(conn, ejercicio_id, equipo_id, ruta)
        return anterior

    ok, r = escribir(_guardar, permiso="sesiones", equipo_id=equipo_id)
    if not ok:                     # la base no aceptó el cambio: se quita lo subido
        _borrar_del_almacen([ruta])
        return False, r
    extra = _borrar_del_almacen([r]) if r else ""
    return True, "Imagen guardada" + extra + "."


def _ficha_ejercicio(e: dict, equipo_id: int, puede_editar: bool, hay_almacen: bool) -> None:
    with st.container(border=True):
        izq, der = st.columns([1, 2])
        with izq:
            contenido = _imagen(e["imagen_path"]) if e["imagen_path"] and hay_almacen else None
            if contenido:
                st.image(contenido, width="stretch")
            else:
                # Sin foto (o no se pudo cargar): dibujo de la pista, como en el prototipo
                st.markdown(dibujo_html(e["id"], e["nombre"], e["tipo"]), unsafe_allow_html=True)
                st.caption("Dibujo orientativo" + (" (no se pudo cargar la foto)" if e["imagen_path"] else ""))
        with der:
            st.markdown(f"**{e['orden']}. {e['nombre']}**" + (f" · {e['tipo']}" if e["tipo"] else ""))
            datos = []
            if e["duracion_min"]:
                datos.append(f"⏱ {e['duracion_min']} min")
            if e["dificultad"]:
                datos.append(f"Dificultad: {'●' * e['dificultad']}{'○' * (5 - e['dificultad'])} "
                             f"({DIFICULTAD[e['dificultad']].lower()})")
            if datos:
                st.caption(" · ".join(datos))
            if e["descripcion"]:
                st.write(e["descripcion"])
            if e["material"]:
                st.markdown(f"**Material:** {e['material']}")
            if e["objetivo"]:
                st.markdown(f"**Objetivo:** {e['objetivo']}")
        if puede_editar:
            c1, c2 = st.columns(2)
            if hay_almacen:
                with c1.popover("🖼️ " + ("Cambiar imagen" if e["imagen_path"] else "Añadir imagen")):
                    archivo = st.file_uploader("Imagen (PNG, JPG o WEBP, máx. 2 MB)", type=["png", "jpg", "jpeg", "webp"],
                                               key=f"img_{e['id']}")
                    if archivo and st.button("Guardar imagen", key=f"guardar_img_{e['id']}", type="primary"):
                        with st.spinner("Subiendo…"):
                            ok, msg = _subir_imagen(archivo, e["id"], equipo_id)
                        if ok:
                            st.session_state["aviso"] = f"{e['nombre']}: {msg}"
                            st.rerun()
                        st.error(msg)
            with c2.popover("🗑️ Borrar ejercicio"):
                st.write(f"¿Borrar «{e['nombre']}»" + (" y su imagen" if e["imagen_path"] else "") + "?")
                if st.button("Sí, borrar", key=f"borrar_e_{e['id']}", type="primary"):
                    ok, r = escribir(repo.borrar_ejercicio, e["id"], equipo_id,
                                     permiso="sesiones", equipo_id=equipo_id)
                    if ok:
                        st.session_state["aviso"] = f"Ejercicio «{e['nombre']}» borrado{_borrar_del_almacen(r)}."
                        st.rerun()
                    st.error(r)


def _form_ejercicio(tarea: dict, equipo_id: int, hay_almacen: bool) -> None:
    with st.form(f"nuevo_ej_{tarea['id']}", clear_on_submit=True):
        st.markdown("**Añadir ejercicio**")
        c1, c2 = st.columns([2, 1])
        nombre = c1.text_input("Nombre *", placeholder="Rondo 4x1")
        tipo = c2.text_input("Tipo", value=tarea["tipo"])
        descripcion = st.text_area("Descripción", height=80)
        c1, c2 = st.columns(2)
        duracion = c1.number_input("Duración (min)", min_value=1, max_value=300, value=None, step=1)
        dificultad = c2.select_slider("Dificultad", options=list(DIFICULTAD), value=2,
                                      format_func=lambda d: f"{d} · {DIFICULTAD[d]}")
        material = st.text_input("Material", placeholder="Balones, conos, petos")
        objetivo = st.text_input("Objetivo")
        imagen = (st.file_uploader("Imagen (opcional, máx. 2 MB)", type=["png", "jpg", "jpeg", "webp"]) if hay_almacen else None)
        enviar = st.form_submit_button("Añadir ejercicio", type="primary")
    if not enviar:
        return
    datos, errores = validar_ejercicio(dict(nombre=nombre, tipo=tipo, descripcion=descripcion,
                                            duracion_min=duracion, dificultad=dificultad,
                                            material=material, objetivo=objetivo))
    if imagen is not None:
        _, err = validar_imagen(imagen.name, imagen.size)
        if err:
            errores.append(err)
    if errores:
        st.error("No se ha guardado:\n\n- " + "\n- ".join(errores))
        return
    ok, r = escribir(repo.crear_ejercicio, tarea["id"], equipo_id, datos, permiso="sesiones", equipo_id=equipo_id)
    if not ok:
        st.error(r)
        return
    mensaje = f"Ejercicio «{datos['nombre']}» añadido a la tarea {tarea['orden']}."
    if imagen is not None:
        ok_img, msg = _subir_imagen(imagen, r, equipo_id)
        mensaje += (" " + msg) if ok_img else f" El ejercicio se guardó, pero la imagen no: {msg}"
    st.session_state["aviso"] = mensaje
    st.rerun()


def _guardar_orden(sesion_id: int, equipo_id: int, ids: list[int], tareas: list[dict]) -> None:
    ok, resultado = escribir(repo.reordenar_tareas, sesion_id, equipo_id, ids, permiso="sesiones", equipo_id=equipo_id)
    if ok:
        tipos = {t["id"]: t["tipo"] for t in tareas}
        st.session_state["aviso"] = "Nuevo orden de tareas: " + " → ".join(tipos[i] for i in ids) + "."
        st.rerun()
    else:
        st.error(resultado)


def _reordenar_tareas(tareas: list[dict], sesion_id: int, equipo_id: int) -> None:
    """Cambiar el orden de las tareas arrastrándolas (o con flechas si el componente no está)."""
    etiquetas = {f"{t['orden']}. {t['tipo']}" + (f" · {t['duracion_min']} min" if t["duracion_min"] else ""): t["id"]
                 for t in tareas}
    with st.container(border=True):
        st.markdown("**↕️ Orden de las tareas**")
        try:
            from streamlit_sortables import sort_items
        except ImportError:
            sort_items = None
        if sort_items:
            st.caption("Arrastra una tarea a otra posición; el nuevo orden se guarda solo.")
            # La clave cambia con el orden guardado: así el componente se reinicia tras guardar
            clave = f"orden_tareas_{sesion_id}_" + "-".join(str(t["id"]) for t in tareas)
            nuevo = sort_items(list(etiquetas), direction="vertical", key=clave)
            if nuevo and all(e in etiquetas for e in nuevo) and list(nuevo) != list(etiquetas):
                _guardar_orden(sesion_id, equipo_id, [etiquetas[e] for e in nuevo], tareas)
        else:
            st.caption("Usa las flechas para subir o bajar una tarea.")
            ids = [t["id"] for t in tareas]
            for i, (etq, tid) in enumerate(etiquetas.items()):
                c1, c2, c3 = st.columns([6, 1, 1])
                c1.write(etq)
                if c2.button("↑", key=f"sube_{tid}", disabled=i == 0):
                    ids[i - 1], ids[i] = ids[i], ids[i - 1]
                    _guardar_orden(sesion_id, equipo_id, ids, tareas)
                if c3.button("↓", key=f"baja_{tid}", disabled=i == len(ids) - 1):
                    ids[i + 1], ids[i] = ids[i], ids[i + 1]
                    _guardar_orden(sesion_id, equipo_id, ids, tareas)


def mostrar_plan(sesion_id: int, equipo_id: int, puede_editar: bool) -> None:
    s = leer(repo.sesion_detalle, sesion_id)
    if not s:
        st.warning("La sesión ya no existe.")
        return
    tareas = leer(repo.tareas_sesion, sesion_id)
    ejercicios = leer(repo.ejercicios_sesion, sesion_id)
    hay_almacen = almacen.configurado()

    # Datos de la sesión (SESIONES · ESPACIOS · TÉCNICOS)
    c1, c2, c3 = st.columns(3)
    c1.metric("Hora", f"{s['hora']:%H:%M}")
    c2.metric("Duración", f"{s['duracion_min']} min" if s["duracion_min"] else "–")
    c3.metric("Tareas", len(tareas))
    if s["espacio"]:
        st.markdown(f"**Se realiza en:** {s['espacio']}"
                    + (f" · {s['ubicacion']}" if s["ubicacion"] else "")
                    + (f" · capacidad {s['capacidad']}" if s["capacidad"] else ""))
    if s["tecnico"]:
        st.markdown(f"**Dirige:** {s['tecnico']}" + (f" ({s['cargo']})" if s["cargo"] else ""))
    if s["observaciones"]:
        st.info(s["observaciones"])
    for aviso in avisos_duracion(s["duracion_min"], tareas, ejercicios):
        st.warning(aviso)

    # Tareas y ejercicios
    st.subheader("Tareas")
    if not tareas:
        st.caption("Esta sesión aún no tiene tareas.")
    if puede_editar and len(tareas) > 1:
        _reordenar_tareas(tareas, sesion_id, equipo_id)
    for t in tareas:
        ej_t = [e for e in ejercicios if e["tarea_id"] == t["id"]]
        titulo = (f"{t['orden']}. {t['tipo']}" + (f" · {t['duracion_min']} min" if t["duracion_min"] else "")
                  + f" · {len(ej_t)} ejercicio{'s' if len(ej_t) != 1 else ''}")
        with st.expander(titulo, expanded=len(tareas) <= 2):
            if puede_editar and len(tareas) > 1:
                ids = [x["id"] for x in tareas]
                i = ids.index(t["id"])
                b1, b2, _ = st.columns([1, 1, 3])
                if b1.button("⬆️ Subir", key=f"subir_tarea_{t['id']}", disabled=i == 0, width="stretch"):
                    ids[i - 1], ids[i] = ids[i], ids[i - 1]
                    _guardar_orden(sesion_id, equipo_id, ids, tareas)
                if b2.button("⬇️ Bajar", key=f"bajar_tarea_{t['id']}", disabled=i == len(ids) - 1, width="stretch"):
                    ids[i + 1], ids[i] = ids[i], ids[i + 1]
                    _guardar_orden(sesion_id, equipo_id, ids, tareas)
            if t["objetivo"]:
                st.markdown(f"**Objetivo:** {t['objetivo']}")
            for e in ej_t:
                _ficha_ejercicio(e, equipo_id, puede_editar, hay_almacen)
            if puede_editar:
                _form_ejercicio(t, equipo_id, hay_almacen)
                with st.popover("🗑️ Borrar tarea"):
                    st.write(f"¿Borrar la tarea {t['orden']} y sus {len(ej_t)} ejercicios?")
                    if st.button("Sí, borrar", key=f"borrar_t_{t['id']}", type="primary"):
                        ok, r = escribir(repo.borrar_tarea, t["id"], equipo_id, permiso="sesiones", equipo_id=equipo_id)
                        if ok:
                            st.session_state["aviso"] = f"Tarea {t['orden']} borrada{_borrar_del_almacen(r)}."
                            st.rerun()
                        st.error(r)

    if not puede_editar:
        solo_lectura("Para preparar el plan entra como entrenador de este equipo o presidente.")
        return

    with st.form(f"nueva_tarea_{sesion_id}", clear_on_submit=True):
        st.markdown("**Añadir tarea**")
        c1, c2 = st.columns([2, 1])
        tipo = c1.selectbox("Tipo *", TIPOS_TAREA)
        duracion = c2.number_input("Duración (min)", min_value=1, max_value=300, value=None, step=1)
        objetivo = st.text_input("Objetivo")
        if st.form_submit_button("Añadir tarea", type="primary"):
            datos, errores = validar_tarea(tipo, duracion, objetivo)
            if errores:
                st.error("\n".join(errores))
            else:
                ok, r = escribir(repo.crear_tarea, sesion_id, equipo_id, datos["tipo"], datos["duracion_min"],
                                 datos["objetivo"], permiso="sesiones", equipo_id=equipo_id)
                if ok:
                    st.session_state["aviso"] = f"Tarea «{datos['tipo']}» añadida."
                    st.rerun()
                st.error(r)


__all__ = ["mostrar_plan", "IMAGEN_MAX_BYTES"]
