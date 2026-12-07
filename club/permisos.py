"""Cargos y permisos (como el prototipo). Se comprueban en el servidor antes de cada escritura.

- invitado:   solo consulta.
- jugador:    consulta + su propia ficha.
- directivo:  disponibilidad de jugadores + resumen de todo el club.
- entrenador: sesiones, asistencia, jugadores, disponibilidad y partidos de SU equipo.
- presidente: todo, incluida la configuración (equipos, espacios, técnicos, usuarios).
"""
from __future__ import annotations

from dataclasses import dataclass

ROLES = {
    "invitado":   {"nombre": "Invitado",   "desc": "Ver las pantallas sin poder modificar nada."},
    "entrenador": {"nombre": "Entrenador", "desc": "Crea sesiones, pasa lista y apunta partidos y estadísticas de su equipo."},
    "directivo":  {"nombre": "Directivo",  "desc": "Ve el resumen del club y cambia la disponibilidad de los jugadores."},
    "presidente": {"nombre": "Presidente", "desc": "Acceso completo a todo el club."},
    "jugador":    {"nombre": "Jugador",    "desc": "Consulta tu ficha, tu asistencia y tus entrenos."},
}

PERMISOS = {
    "invitado":   set(),
    "jugador":    {"perfil"},
    "directivo":  {"disponibilidad", "resumen"},
    "entrenador": {"sesiones", "asistencia", "jugadores", "disponibilidad", "partidos"},
    "presidente": {"sesiones", "asistencia", "jugadores", "disponibilidad", "partidos", "resumen",
                   "configuracion"},
}

TEXTO_PERMISO = {
    "sesiones": "crear sesiones", "asistencia": "pasar lista", "jugadores": "añadir o importar jugadores",
    "disponibilidad": "cambiar la disponibilidad", "resumen": "ver el resumen del club",
    "configuracion": "cambiar la configuración", "perfil": "ver tu ficha",
    "partidos": "registrar partidos y estadísticas",
}


@dataclass(frozen=True)
class Usuario:
    rol: str
    nombre: str
    equipo_id: int | None = None     # equipo del entrenador o del jugador
    jugador_id: int | None = None

    @property
    def cargo(self) -> str:
        return ROLES[self.rol]["nombre"]


INVITADO = Usuario(rol="invitado", nombre="Invitado")


class SinPermiso(Exception):
    """El usuario no puede hacer esta acción. El mensaje se puede mostrar."""


def puede(usuario: Usuario | None, permiso: str, equipo_id: int | None = None) -> bool:
    if usuario is None or permiso not in PERMISOS.get(usuario.rol, set()):
        return False
    # El entrenador solo actúa sobre su propio equipo
    if usuario.rol == "entrenador" and equipo_id is not None:
        return equipo_id == usuario.equipo_id
    return True


def exigir(usuario: Usuario | None, permiso: str, equipo_id: int | None = None) -> None:
    if puede(usuario, permiso, equipo_id):
        return
    if usuario and usuario.rol == "entrenador" and permiso in PERMISOS["entrenador"]:
        raise SinPermiso(f"Como entrenador solo puedes {TEXTO_PERMISO[permiso]} en tu equipo.")
    quienes = [r["nombre"].lower() for k, r in ROLES.items() if permiso in PERMISOS[k]]
    raise SinPermiso(f"Para {TEXTO_PERMISO.get(permiso, permiso)} entra como {' o '.join(quienes)}.")


def usuario_desde_fila(fila: dict | None) -> Usuario | None:
    """Convierte la fila de la consulta de acceso en un Usuario (None si no existe o está inactivo)."""
    if not fila or not fila.get("activo", True):
        return None
    return Usuario(rol=fila["rol"], nombre=fila["nombre"], equipo_id=fila.get("equipo_id"),
                   jugador_id=fila.get("jugador_id"))
