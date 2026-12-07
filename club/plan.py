"""Reglas del plan de sesión (TAREAS e EJERCICIOS) y de las imágenes de ejercicios. Sin dependencias."""
from __future__ import annotations

import re
import uuid

TIPOS_TAREA = ["Calentamiento", "Técnica", "Táctica", "Juego real", "Vuelta a la calma"]
DIFICULTAD = {1: "Muy fácil", 2: "Fácil", 3: "Media", 4: "Difícil", 5: "Muy difícil"}

IMAGEN_MAX_BYTES = 2 * 1024 * 1024
IMAGEN_TIPOS = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp"}
BUCKET = "ejercicios"


def _texto(v) -> str | None:
    return None if v is None or str(v).strip() == "" else " ".join(str(v).split())


def validar_tarea(tipo, duracion_min, objetivo) -> tuple[dict, list[str]]:
    errores = []
    tipo = _texto(tipo)
    if not tipo:
        errores.append("Elige el tipo de tarea.")
    if duracion_min is not None and not 1 <= int(duracion_min) <= 300:
        errores.append("La duración debe estar entre 1 y 300 minutos.")
    return {"tipo": tipo, "duracion_min": None if duracion_min is None else int(duracion_min),
            "objetivo": _texto(objetivo)}, errores


def validar_ejercicio(datos: dict) -> tuple[dict, list[str]]:
    errores = []
    limpio = {c: _texto(datos.get(c)) for c in ("nombre", "tipo", "descripcion", "material", "objetivo")}
    if not limpio["nombre"]:
        errores.append("El ejercicio necesita un nombre.")
    dur = datos.get("duracion_min")
    limpio["duracion_min"] = None if dur is None else int(dur)
    if limpio["duracion_min"] is not None and not 1 <= limpio["duracion_min"] <= 300:
        errores.append("La duración debe estar entre 1 y 300 minutos.")
    dif = datos.get("dificultad")
    limpio["dificultad"] = None if dif is None else int(dif)
    if limpio["dificultad"] is not None and limpio["dificultad"] not in DIFICULTAD:
        errores.append("La dificultad va de 1 a 5.")
    return limpio, errores


def avisos_duracion(duracion_sesion, tareas: list[dict], ejercicios: list[dict]) -> list[str]:
    """Avisos (no bloquean): tiempos que no cuadran."""
    avisos = []
    total = sum(t["duracion_min"] or 0 for t in tareas)
    if duracion_sesion and total > duracion_sesion:
        avisos.append(f"Las tareas suman {total} min y la sesión dura {duracion_sesion} min.")
    for t in tareas:
        suma = sum(e["duracion_min"] or 0 for e in ejercicios if e["tarea_id"] == t["id"])
        if t["duracion_min"] and suma > t["duracion_min"]:
            avisos.append(f"Tarea {t['orden']} ({t['tipo']}): los ejercicios suman {suma} min "
                          f"y la tarea dura {t['duracion_min']} min.")
    return avisos


def validar_imagen(nombre_archivo: str, tamano: int) -> tuple[str | None, str | None]:
    """Devuelve (content_type, error)."""
    ext = nombre_archivo.rsplit(".", 1)[-1].lower() if "." in nombre_archivo else ""
    if ext not in IMAGEN_TIPOS:
        return None, "La imagen debe ser PNG, JPG o WEBP."
    if tamano > IMAGEN_MAX_BYTES:
        return None, f"La imagen ocupa {tamano / 1024 / 1024:.1f} MB; el máximo es 2 MB."
    return IMAGEN_TIPOS[ext], None


def ruta_imagen(equipo_id: int, ejercicio_id: int, nombre_archivo: str) -> str:
    """Ruta única dentro del bucket. No usa el nombre original (puede tener datos personales o símbolos)."""
    ext = nombre_archivo.rsplit(".", 1)[-1].lower()
    ext = "jpg" if ext == "jpeg" else ext
    return f"equipo-{int(equipo_id)}/ejercicio-{int(ejercicio_id)}/{uuid.uuid4().hex}.{ext}"


def ruta_valida(ruta: str) -> bool:
    return bool(re.fullmatch(r"equipo-\d+/ejercicio-\d+/[0-9a-f]{32}\.(png|jpg|webp)", ruta or ""))
