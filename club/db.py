"""Conexión a PostgreSQL (Supabase) y traducción de errores a mensajes claros."""
from __future__ import annotations

import re  # noqa: F401  (usado en mensaje_error)

from sqlalchemy import create_engine
from sqlalchemy.engine import URL, Engine
from sqlalchemy.exc import DBAPIError, IntegrityError, OperationalError

from club.conexion import (SERVIDORES_POOLER, USUARIO_POOLER, ConfiguracionInvalida, describir,
                           partes_desde_secretos)
from club.config import leer_secreto

# Mensajes comprensibles para las restricciones de db/schema.sql
MENSAJES_RESTRICCION = {
    "jugadores_equipo_id_dorsal_key": "Ese dorsal ya lo tiene otro jugador del equipo.",
    "jugadores_dni_key": "Ya existe un jugador con ese DNI.",
    "sesiones_equipo_id_fecha_hora_key": "Ya hay una sesión de este equipo en esa fecha y hora.",
    "equipos_categoria_temporada_nombre_key": "Ya existe un equipo con esa categoría, temporada y nombre.",
    "espacios_nombre_key": "Ya existe un espacio con ese nombre.",
    "asistencias_jugador_id_fkey": "No se puede borrar: el jugador tiene asistencias registradas.",
    "usuarios_app_dni_key": "Ya existe un usuario con ese DNI.",
    "participaciones_minutos_check": "Los minutos deben estar entre 0 y 60.",
    "partidos_rival_check": "Escribe el nombre del rival.",
}


_destino = {"texto": "sin configurar"}     # descripción segura de la última conexión


def _probar(partes: dict, servidor: str):
    """Intenta una conexión corta. Devuelve None si va bien, o el texto del error."""
    import psycopg2
    try:
        psycopg2.connect(host=servidor, port=partes["puerto"], user=partes["usuario"],
                         password=partes["contrasena"], dbname=partes["base"],
                         connect_timeout=8, sslmode="require").close()
        return None
    except psycopg2.OperationalError as exc:
        return str(exc).lower()


def elegir_servidor(partes: dict) -> str:
    """Si no se indicó servidor, prueba los del Session pooler de la región y usa el que responde."""
    if partes["servidor"]:
        return partes["servidor"]
    ultimo_error = None
    for servidor in SERVIDORES_POOLER:
        error = _probar(partes, servidor)
        if error is None or "password authentication failed" in error:
            return servidor          # servidor correcto (si la contraseña falla, se explicará después)
        ultimo_error = error
    return SERVIDORES_POOLER[0] if ultimo_error else partes["servidor"]


def crear_motor() -> Engine:
    partes = partes_desde_secretos(leer_secreto)          # ConfiguracionInvalida si falta algo
    partes["servidor"] = elegir_servidor(partes)
    _destino["texto"] = describir(partes)
    url = URL.create("postgresql+psycopg2", username=partes["usuario"], password=partes["contrasena"],
                     host=partes["servidor"], port=partes["puerto"], database=partes["base"])
    return create_engine(
        url,
        pool_pre_ping=True,      # detecta conexiones caídas (p. ej. tras pausar Supabase)
        pool_size=2, max_overflow=2, pool_recycle=300,
        connect_args={"connect_timeout": 10, "sslmode": "require",
                      "application_name": "club-futsal-streamlit"},
    )


def diagnostico_conexion(exc: Exception) -> str:
    """Explica por qué falla la conexión, sin mostrar nunca la contraseña."""
    texto = str(getattr(exc, "orig", exc)).lower()
    if "password authentication failed" in texto or "28p01" in texto:
        causa = ("La contraseña no es correcta. Usa la contraseña de la BASE DE DATOS (no la de tu cuenta). "
                 "Si acabas de cambiarla en Supabase, espera un minuto y recarga.")
    elif "tenant or user not found" in texto:
        causa = (f"El usuario o el servidor no corresponden al proyecto. Deja solo la línea DB_PASSWORD "
                 f"en los Secrets (el usuario correcto es {USUARIO_POOLER}).")
    elif "could not translate host name" in texto or "name or service not known" in texto:
        causa = "El nombre del servidor no existe. Deja solo la línea DB_PASSWORD en los Secrets."
    elif "timeout" in texto or "timed out" in texto or "network is unreachable" in texto:
        causa = "No hay respuesta del servidor. Comprueba en Supabase que el proyecto no está en pausa."
    else:
        causa = "Si el proyecto de Supabase estaba en pausa, reactívalo desde su panel y vuelve a intentarlo."
    return f"No se puede conectar con la base de datos ({_destino['texto']}). {causa}"


def mensaje_error(exc: Exception) -> str:
    """Mensaje para el usuario, sin datos de conexión ni contraseñas."""
    if isinstance(exc, IntegrityError):
        texto = str(getattr(exc, "orig", exc))
        for restriccion, mensaje in MENSAJES_RESTRICCION.items():
            if restriccion in texto:
                return mensaje
        m = re.search(r"El jugador \d+ no pertenece al equipo[^\n]*", texto)
        if m:
            return "Ese jugador no pertenece al equipo de la sesión."
        if "violates check constraint" in texto:
            return "Algún valor está fuera de lo permitido (revisa números, fechas y listas)."
        if "violates not-null constraint" in texto:
            return "Falta un dato obligatorio."
        return "Los datos no cumplen las reglas de la base de datos. No se ha guardado nada."
    if isinstance(exc, ConfiguracionInvalida):
        return f"Configuración de la base de datos: {exc}"
    if isinstance(exc, OperationalError):
        return diagnostico_conexion(exc)
    if isinstance(exc, DBAPIError):
        return "Error de la base de datos. No se ha guardado nada."
    return "Error inesperado. No se ha guardado nada."
