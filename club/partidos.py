"""Reglas de la hoja de un partido (resultado + estadísticas por jugador, relación JUEGAN).

Funciones puras para poder probarlas. Límites de fútbol sala: 40 minutos de juego
más una posible prórroga de 10 → como máximo 50 minutos por jugador.
"""
from __future__ import annotations

MAX_MINUTOS = 50
CAMPOS = ("goles", "asistencias", "minutos", "tarjetas_amarillas", "tarjetas_rojas", "faltas")


def _entero(valor) -> int:
    if valor is None or valor != valor:       # None o NaN → 0
        return 0
    return int(valor)


def resultado(goles_favor, goles_contra) -> str | None:
    """G (ganado), E (empate), P (perdido) o None si el partido no se ha jugado."""
    if goles_favor is None or goles_contra is None:
        return None
    return "G" if goles_favor > goles_contra else "E" if goles_favor == goles_contra else "P"


def limpiar_fila(fila: dict) -> dict:
    limpia = {"jugador_id": int(fila["jugador_id"]), "jugador": fila.get("jugador", ""),
              "jugo": bool(fila.get("jugo"))}
    for campo in CAMPOS:
        limpia[campo] = _entero(fila.get(campo))
    if fila.get("minutos") is None or fila.get("minutos") != fila.get("minutos"):
        limpia["minutos"] = None                 # minutos desconocidos: no se inventan
    return limpia


def validar_hoja(goles_favor, goles_contra, filas: list[dict]) -> tuple[list[dict], list[str]]:
    """Devuelve (filas_limpias, errores). Sin errores, la hoja se puede guardar."""
    errores: list[str] = []
    if (goles_favor is None) != (goles_contra is None):
        errores.append("Indica los goles de los dos equipos, o deja los dos vacíos si aún no se ha jugado.")
    for nombre, valor in (("a favor", goles_favor), ("en contra", goles_contra)):
        if valor is not None and valor < 0:
            errores.append(f"Los goles {nombre} no pueden ser negativos.")

    limpias = [limpiar_fila(f) for f in filas]
    for f in limpias:
        quien = f["jugador"] or f"jugador {f['jugador_id']}"
        if not f["jugo"]:
            if any(f[c] for c in CAMPOS if c != "minutos") or f["minutos"]:
                errores.append(f"{quien}: tiene estadísticas pero no está marcado como «Jugó».")
            continue
        for campo in CAMPOS:
            if f[campo] is not None and f[campo] < 0:
                errores.append(f"{quien}: {campo.replace('_', ' ')} no puede ser negativo.")
        if f["minutos"] is not None and f["minutos"] > MAX_MINUTOS:
            errores.append(f"{quien}: {f['minutos']} minutos es más que un partido (máximo {MAX_MINUTOS}).")
        if f["tarjetas_amarillas"] > 2:
            errores.append(f"{quien}: un jugador no puede tener más de 2 amarillas.")
        if f["tarjetas_rojas"] > 1:
            errores.append(f"{quien}: un jugador no puede tener más de 1 roja.")

    jugaron = [f for f in limpias if f["jugo"]]
    if goles_favor is None and jugaron:
        errores.append("Para apuntar quién jugó, primero indica el resultado del partido.")
    if goles_favor is not None:
        goles = sum(f["goles"] for f in jugaron)
        asist = sum(f["asistencias"] for f in jugaron)
        if goles > goles_favor:
            errores.append(f"Los jugadores suman {goles} goles, pero el equipo marcó {goles_favor}.")
        if asist > goles_favor:
            errores.append(f"Hay {asist} asistencias, pero el equipo marcó {goles_favor} goles.")
    return limpias, errores
