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
