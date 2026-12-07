"""Lectura de secretos: primero Secrets de Streamlit, después variables de entorno / .env."""
from __future__ import annotations

import os
from pathlib import Path


def _cargar_env_local() -> None:
    """Carga .env (si existe) sin dependencias extra. No sobrescribe variables ya definidas."""
    ruta = Path(__file__).resolve().parent.parent / ".env"
    if not ruta.exists():
        return
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        clave, valor = linea.split("=", 1)
        os.environ.setdefault(clave.strip(), valor.strip().strip('"').strip("'"))


def leer_secreto(nombre: str) -> str | None:
    try:
        import streamlit as st
        if nombre in st.secrets:
            return str(st.secrets[nombre])
    except Exception:        # sin Streamlit o sin secrets.toml: seguimos con el entorno
        pass
    _cargar_env_local()
    return os.environ.get(nombre)
