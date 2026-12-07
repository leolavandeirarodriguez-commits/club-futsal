"""Datos de conexión a Supabase, leídos de forma tolerante y sin mostrar nunca la contraseña.

Dos formas de configurar los secretos (basta una):
  1) Solo la contraseña (recomendado):      DB_PASSWORD = "..."
     El resto (usuario, servidor del Session pooler, puerto) se deduce del proyecto.
  2) La dirección completa:                 DATABASE_URL = "postgresql://usuario:contraseña@servidor:5432/postgres"
Sin dependencias, para poder probarlo aparte.
"""
from __future__ import annotations

import re

# Datos del proyecto de Supabase (no son secretos)
PROYECTO_REF = "qbivwvgijhpocipokeha"
REGION = "eu-west-3"
USUARIO_POOLER = f"postgres.{PROYECTO_REF}"
SERVIDORES_POOLER = [f"aws-0-{REGION}.pooler.supabase.com", f"aws-1-{REGION}.pooler.supabase.com"]
PUERTO_SESSION = 5432
BASE = "postgres"


class ConfiguracionInvalida(ValueError):
    """Error de configuración con un mensaje que se puede mostrar (no contiene la contraseña)."""


def limpiar_contrasena(valor: str) -> str:
    pw = valor.strip()
    if pw.startswith("[") and pw.endswith("]"):
        pw = pw[1:-1]
    if not pw or pw.upper() in {"YOUR-PASSWORD", "TU_CONTRASEÑA", "TU-CONTRASEÑA", "CONTRASEÑA"}:
        raise ConfiguracionInvalida("Falta poner la contraseña real de la base de datos "
                                    "(aún pone el texto de ejemplo).")
    return pw


def partes_desde_url(url: str) -> dict:
    """Separa una dirección postgresql://… aunque la contraseña tenga símbolos (@, /, #, ?…)."""
    texto = url.strip().strip('"').strip("'")
    if texto.upper().startswith("DATABASE_URL"):
        texto = texto.split("=", 1)[-1].strip().strip('"').strip("'")
    m = re.match(r"^(postgres(?:ql)?(?:\+\w+)?)://(.*)$", texto)
    if not m:
        raise ConfiguracionInvalida("La dirección no empieza por postgresql:// "
                                    "(copia la de Supabase → Connect → Session pooler).")
    resto = m.group(2)
    if "@" not in resto:
        raise ConfiguracionInvalida("A la dirección le falta la parte usuario:contraseña@ "
                                    "(debe haber una @ antes del servidor).")
    credenciales, servidor_y_base = resto.rsplit("@", 1)       # la ÚLTIMA @ separa el servidor
    if ":" not in credenciales:
        raise ConfiguracionInvalida("A la dirección le falta la contraseña (después de los dos puntos).")
    usuario, contrasena = credenciales.split(":", 1)
    m2 = re.match(r"^([^/:?\s]+)(?::(\d+))?(?:/([^?\s]*))?", servidor_y_base.strip())
    if not m2:
        raise ConfiguracionInvalida("El nombre del servidor de la dirección no es válido.")
    return {
        "usuario": usuario.strip(), "contrasena": limpiar_contrasena(contrasena),
        "servidor": m2.group(1), "puerto": int(m2.group(2) or PUERTO_SESSION),
        "base": m2.group(3) or BASE,
    }


def partes_desde_secretos(leer) -> dict:
    """`leer(nombre)` devuelve el secreto o None. Devuelve las partes; servidor None = probar candidatos."""
    if leer("DB_PASSWORD"):
        return {
            "usuario": (leer("DB_USER") or USUARIO_POOLER).strip(),
            "contrasena": limpiar_contrasena(leer("DB_PASSWORD")),
            "servidor": (leer("DB_HOST") or "").strip() or None,
            "puerto": int(leer("DB_PORT") or PUERTO_SESSION),
            "base": (leer("DB_NAME") or BASE).strip(),
        }
    if leer("DATABASE_URL"):
        partes = partes_desde_url(leer("DATABASE_URL"))
        if partes["servidor"].startswith("db.") and partes["servidor"].endswith(".supabase.co"):
            # «Direct connection» no funciona desde Streamlit: se usa el Session pooler equivalente
            partes.update(servidor=None, usuario=USUARIO_POOLER, puerto=PUERTO_SESSION)
        return partes
    raise ConfiguracionInvalida("Falta la contraseña de la base de datos en los Secrets: "
                                'añade una línea DB_PASSWORD = "tu-contraseña".')


def describir(partes: dict) -> str:
    """Descripción segura (sin contraseña)."""
    return (f"servidor {partes.get('servidor') or 'Session pooler (automático)'}, "
            f"puerto {partes.get('puerto')}, usuario {partes.get('usuario')}")
