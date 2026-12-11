"""Consultas y escrituras en la base de datos.

Todas las consultas son parametrizadas (:nombre) y cada escritura se hace en una
transacción: o se guarda todo, o no se guarda nada.
Las tablas se nombran con su esquema (club.) para no depender de search_path.
"""
from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.engine import Connection

from club.consultas import SQL


def _filas(conn: Connection, clave: str, **params) -> list[dict]:
    return [dict(r) for r in conn.execute(text(SQL[clave]), params).mappings()]


# --------------------------------------------------------------------------
# Lecturas
# --------------------------------------------------------------------------
def listar_equipos(conn):                 return _filas(conn, "equipos")
def listar_espacios(conn):                return _filas(conn, "espacios")
def listar_tecnicos(conn, equipo_id):     return _filas(conn, "tecnicos", equipo_id=equipo_id)
def listar_jugadores(conn, equipo_id):    return _filas(conn, "jugadores", equipo_id=equipo_id)
def jugadores_para_comparar(conn):        return _filas(conn, "jugadores_para_comparar")
def listar_sesiones(conn, equipo_id):     return _filas(conn, "sesiones", equipo_id=equipo_id)
def lista_asistencia(conn, sesion_id):    return _filas(conn, "lista_asistencia", sesion_id=sesion_id)
def resumen_asistencia(conn, equipo_id):  return _filas(conn, "resumen_asistencia", equipo_id=equipo_id)
def asistencia_por_sesion(conn, equipo_id): return _filas(conn, "asistencia_por_sesion", equipo_id=equipo_id)
def contadores(conn):                     return _filas(conn, "contadores")[0]
def equipos_resumen(conn):                return _filas(conn, "equipos_resumen")
def listar_usuarios(conn):                return _filas(conn, "usuarios")


def acceso(conn, dni: str, rol: str) -> dict | None:
    filas = _filas(conn, "acceso", dni=dni, rol=rol)
    return filas[0] if filas else None


def proxima_sesion(conn, equipo_id, hoy):
    filas = _filas(conn, "proxima_sesion", equipo_id=equipo_id, hoy=hoy)
    return filas[0] if filas else None


def resumen_club(conn, desde, hasta):     return _filas(conn, "resumen_club", desde=desde, hasta=hasta)[0]


def ficha_asistencia(conn, jugador_id):
    filas = _filas(conn, "ficha_asistencia", jugador_id=jugador_id)
    return filas[0] if filas else None


# --------------------------------------------------------------------------
# Escrituras (llamar dentro de engine.begin(): transacción única)
# --------------------------------------------------------------------------
def crear_equipo(conn, categoria, temporada, nombre=None) -> int:
    return conn.execute(text(SQL["crear_equipo"]),
                        dict(categoria=categoria, temporada=temporada, nombre=nombre)).scalar_one()


def crear_espacio(conn, nombre, capacidad=None, ubicacion=None) -> int:
    return conn.execute(text(SQL["crear_espacio"]),
                        dict(nombre=nombre, capacidad=capacidad, ubicacion=ubicacion)).scalar_one()


def crear_tecnico(conn, equipo_id, nombre, apellidos=None, cargo=None, telefono=None, email=None) -> int:
    return conn.execute(text(SQL["crear_tecnico"]), dict(
        equipo_id=equipo_id, nombre=nombre, apellidos=apellidos, cargo=cargo,
        telefono=telefono, email=email)).scalar_one()


CAMPOS_JUGADOR = ("dorsal", "posicion", "nombre", "apellidos", "dni", "fecha_nacimiento",
                  "altura_cm", "peso_kg", "telefono", "email", "disponibilidad")


def crear_jugadores(conn, equipo_id: int, jugadores: list[dict]) -> list[int]:
    """Inserta varios jugadores en la misma transacción."""
    ids = []
    for j in jugadores:
        params = {c: j.get(c) for c in CAMPOS_JUGADOR}
        params["disponibilidad"] = params["disponibilidad"] or "disponible"
        params["equipo_id"] = equipo_id
        ids.append(conn.execute(text(SQL["crear_jugador"]), params).scalar_one())
    return ids


def crear_sesion(conn, equipo_id, fecha, hora, tecnico_id=None, espacio_id=None,
                 duracion_min=None, observaciones=None) -> int | None:
    """Devuelve el id nuevo, o None si ya existía una sesión de ese equipo a esa fecha y hora."""
    return conn.execute(text(SQL["crear_sesion"]), dict(
        equipo_id=equipo_id, fecha=fecha, hora=hora, tecnico_id=tecnico_id, espacio_id=espacio_id,
        duracion_min=duracion_min, observaciones=observaciones)).scalar_one_or_none()


def guardar_asistencia(conn, sesion_id: int, registros: list[tuple[int, str]]) -> int:
    """Guarda (jugador_id, tipo) de una sesión. Repetirlo no duplica."""
    filas = [dict(sesion_id=sesion_id, jugador_id=j, tipo=t) for j, t in registros if t]
    if filas:
        conn.execute(text(SQL["guardar_asistencia"]), filas)
    return len(filas)


def crear_usuario(conn, dni, nombre, rol, tecnico_id=None, jugador_id=None) -> int:
    return conn.execute(text(SQL["crear_usuario"]), dict(
        dni=dni, nombre=nombre, rol=rol, tecnico_id=tecnico_id, jugador_id=jugador_id)).scalar_one()


def cambiar_disponibilidad(conn, jugador_id: int, equipo_id: int, disponibilidad: str) -> bool:
    """Solo cambia jugadores del equipo indicado (refuerza el permiso del entrenador)."""
    return conn.execute(text(SQL["cambiar_disponibilidad"]), dict(
        jugador_id=jugador_id, equipo_id=equipo_id, disponibilidad=disponibilidad)).scalar_one_or_none() is not None


# ---------------------------------------------------------------- partidos
def listar_partidos(conn, equipo_id):        return _filas(conn, "partidos", equipo_id=equipo_id)
def hoja_partido(conn, partido_id):          return _filas(conn, "hoja_partido", partido_id=partido_id)
def estadisticas_temporada(conn, equipo_id): return _filas(conn, "estadisticas_temporada", equipo_id=equipo_id)
def balance_partidos(conn, equipo_id):       return _filas(conn, "balance_partidos", equipo_id=equipo_id)[0]
def ultimos_resultados(conn, equipo_id):     return _filas(conn, "ultimos_resultados", equipo_id=equipo_id)
def ficha_partidos(conn, jugador_id):        return _filas(conn, "ficha_partidos", jugador_id=jugador_id)[0]


def proximo_partido(conn, equipo_id, hoy):
    filas = _filas(conn, "proximo_partido", equipo_id=equipo_id, hoy=hoy)
    return filas[0] if filas else None


def crear_partido(conn, equipo_id, fecha, hora, rival, competicion, local_visitante) -> int | None:
    """Devuelve el id, o None si ya había un partido de ese equipo, ese día y contra ese rival."""
    return conn.execute(text(SQL["crear_partido"]), dict(
        equipo_id=equipo_id, fecha=fecha, hora=hora, rival=rival, competicion=competicion,
        local_visitante=local_visitante)).scalar_one_or_none()


def guardar_hoja(conn, partido_id: int, equipo_id: int, goles_favor, goles_contra, filas: list[dict]) -> int:
    """Guarda resultado y estadísticas en la misma transacción. Devuelve cuántos jugaron.

    `filas` debe venir de club.partidos.validar_hoja (sin errores).
    """
    if conn.execute(text(SQL["guardar_resultado"]), dict(
            partido_id=partido_id, equipo_id=equipo_id,
            goles_favor=goles_favor, goles_contra=goles_contra)).scalar_one_or_none() is None:
        raise ValueError("El partido no pertenece a este equipo.")
    jugaron = 0
    for f in filas:
        if f["jugo"]:
            conn.execute(text(SQL["guardar_participacion"]), dict(
                partido_id=partido_id, **{k: f[k] for k in (
                    "jugador_id", "goles", "asistencias", "minutos",
                    "tarjetas_amarillas", "tarjetas_rojas", "faltas")}))
            jugaron += 1
        else:
            conn.execute(text(SQL["quitar_participacion"]),
                         dict(partido_id=partido_id, jugador_id=f["jugador_id"]))
    return jugaron


# ---------------------------------------------------------------- plan de sesión
def sesion_detalle(conn, sesion_id):
    filas = _filas(conn, "sesion_detalle", sesion_id=sesion_id)
    return filas[0] if filas else None


def tareas_sesion(conn, sesion_id):       return _filas(conn, "tareas_sesion", sesion_id=sesion_id)
def ejercicios_sesion(conn, sesion_id):   return _filas(conn, "ejercicios_sesion", sesion_id=sesion_id)


def _uno(conn, clave, **params):
    valor = conn.execute(text(SQL[clave]), params).scalar_one_or_none()
    if valor is None:
        raise ValueError("Ese elemento no existe o no pertenece a este equipo.")
    return valor


def crear_tarea(conn, sesion_id, equipo_id, tipo, duracion_min, objetivo) -> int:
    return _uno(conn, "crear_tarea", sesion_id=sesion_id, equipo_id=equipo_id, tipo=tipo,
                duracion_min=duracion_min, objetivo=objetivo)


def crear_ejercicio(conn, tarea_id, equipo_id, datos: dict) -> int:
    return _uno(conn, "crear_ejercicio", tarea_id=tarea_id, equipo_id=equipo_id, **{k: datos.get(k) for k in (
        "nombre", "tipo", "descripcion", "duracion_min", "dificultad", "material", "objetivo")})


def imagen_actual(conn, ejercicio_id, equipo_id):
    return conn.execute(text(SQL["imagen_actual"]),
                        dict(ejercicio_id=ejercicio_id, equipo_id=equipo_id)).scalar_one_or_none()


def poner_imagen(conn, ejercicio_id, equipo_id, imagen_path) -> int:
    return _uno(conn, "poner_imagen", ejercicio_id=ejercicio_id, equipo_id=equipo_id, imagen_path=imagen_path)


def borrar_ejercicio(conn, ejercicio_id, equipo_id) -> list[str]:
    """Devuelve las rutas de imagen que hay que borrar del almacén."""
    filas = conn.execute(text(SQL["borrar_ejercicio"]),
                         dict(ejercicio_id=ejercicio_id, equipo_id=equipo_id)).all()
    if not filas:
        raise ValueError("Ese ejercicio no existe o no pertenece a este equipo.")
    return [f[0] for f in filas if f[0]]


def reordenar_tareas(conn, sesion_id, equipo_id, ids_en_orden: list[int]) -> int:
    """Pone las tareas de la sesión en el orden indicado (1, 2, 3...) en una sola transacción.

    Primero se apartan los números actuales (+1000) para no chocar con UNIQUE(sesion_id, orden).
    """
    actuales = {f["id"] for f in tareas_sesion(conn, sesion_id)}
    if set(ids_en_orden) != actuales or len(ids_en_orden) != len(actuales):
        raise ValueError("El nuevo orden no coincide con las tareas de la sesión. Recarga la página.")
    if conn.execute(text(SQL["aparcar_orden_tareas"]),
                    dict(sesion_id=sesion_id, equipo_id=equipo_id)).rowcount != len(actuales):
        raise ValueError("Ese elemento no existe o no pertenece a este equipo.")
    for n, tarea_id in enumerate(ids_en_orden, start=1):
        _uno(conn, "poner_orden_tarea", orden=n, tarea_id=tarea_id, sesion_id=sesion_id)
    return len(ids_en_orden)


def borrar_tarea(conn, tarea_id, equipo_id) -> list[str]:
    """Borra la tarea y sus ejercicios. Devuelve las rutas de imagen que hay que borrar."""
    rutas = [f[0] for f in conn.execute(text(SQL["imagenes_tarea"]), dict(tarea_id=tarea_id)).all()]
    _uno(conn, "borrar_tarea", tarea_id=tarea_id, equipo_id=equipo_id)
    return rutas
