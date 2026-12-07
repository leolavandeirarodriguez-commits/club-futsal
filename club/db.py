"""Conexión a PostgreSQL (Supabase) y traducción de errores a mensajes claros."""
from __future__ import annotations

import re

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.exc import DBAPIError, IntegrityError, OperationalError

from club.config import leer_secreto

# Mensajes comprensibles para las restricciones de db/schema.sql
MENSAJES_RESTRICCION = {
    "jugadores_equipo_id_dorsal_key": "Ese dorsal ya lo tiene otro jugador del equipo.",
    "jugadores_dni_key": "Ya existe un jugador con ese DNI.",
    "sesiones_equipo_id_fecha_hora_key": "Ya hay una sesión de este equipo en esa fecha y hora.",
    "equipos_categoria_temporada_nombre_key": "Ya existe un equipo con esa categoría, temporada y nombre.",
    "espacios_nombre_key": "Ya existe un espacio con ese nombre.",
    "asistencias_jugador_id_fkey": "No se puede borrar: el jugador tiene asistencias registradas.",
}


def crear_motor() -> Engine:
    url = leer_secreto("DATABASE_URL")
    if not url:
        raise RuntimeError("Falta DATABASE_URL en los secretos (.env o Secrets de Streamlit).")
    if url.startswith("postgresql://") or url.startswith("postgres://"):
        url = "postgresql+psycopg2://" + url.split("://", 1)[1]
    return create_engine(
        url,
        pool_pre_ping=True,      # detecta conexiones caídas (p. ej. tras pausar Supabase)
        pool_size=2, max_overflow=2, pool_recycle=300,
        connect_args={"connect_timeout": 10, "sslmode": "require",
                      "application_name": "club-futsal-streamlit"},
    )


def destino_conexion() -> str:
    """Servidor, puerto y usuario de DATABASE_URL, SIN la contraseña (seguro de mostrar)."""
    url = leer_secreto("DATABASE_URL") or ""
    m = re.match(r"^[\w+]+://([^:@/]*)(?::[^@]*)?@([^/:?]+)(?::(\d+))?", url.strip())
    if not m:
        return "DATABASE_URL no tiene el formato postgresql://usuario:contraseña@servidor:puerto/postgres"
    usuario, servidor, puerto = m.group(1), m.group(2), m.group(3) or "5432"
    return f"servidor {servidor}, puerto {puerto}, usuario {usuario}"


def diagnostico_conexion(exc: Exception) -> str:
    """Explica por qué falla la conexión, sin mostrar nunca la contraseña."""
    texto = str(getattr(exc, "orig", exc)).lower()
    destino = destino_conexion()
    if "db." in destino and ".supabase.co" in destino:
        causa = ("Estás usando la dirección «Direct connection», que no funciona desde Streamlit. "
                 "En Supabase pulsa Connect → Session pooler y copia esa dirección "
                 "(contiene pooler.supabase.com:5432).")
    elif "password authentication failed" in texto or "28p01" in texto:
        causa = ("La contraseña no es correcta. Usa la contraseña de la BASE DE DATOS (no la de tu cuenta) "
                 "y comprueba que no quedan los corchetes de [YOUR-PASSWORD]. Si acabas de cambiarla, "
                 "espera un minuto y recarga.")
    elif "tenant or user not found" in texto:
        causa = ("El usuario no es correcto: con Session pooler debe ser postgres.qbivwvgijhpocipokeha "
                 "(con el punto y el código del proyecto).")
    elif "could not translate host name" in texto or "name or service not known" in texto:
        causa = "El nombre del servidor está mal escrito. Vuelve a copiar la dirección desde Supabase → Connect."
    elif "timeout" in texto or "timed out" in texto or "network is unreachable" in texto:
        causa = ("No hay respuesta del servidor. Comprueba que usas la dirección «Session pooler» "
                 "y que el proyecto de Supabase no está en pausa.")
    elif "invalid dsn" in texto or "invalid connection option" in texto or "missing" in texto:
        causa = "La dirección DATABASE_URL está incompleta o mal pegada."
    else:
        causa = ("Si el proyecto de Supabase estaba en pausa, reactívalo desde su panel y vuelve a intentarlo.")
    return f"No se puede conectar con la base de datos ({destino}). {causa}"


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
    if isinstance(exc, OperationalError):
        return diagnostico_conexion(exc)
    if isinstance(exc, DBAPIError):
        return "Error de la base de datos. No se ha guardado nada."
    return "Error inesperado. No se ha guardado nada."
