"""Imágenes de ejercicios en un bucket PRIVADO de Supabase Storage.

Solo el servidor de la app (Streamlit) usa la clave secreta, que se envía en la
cabecera `apikey` (las claves sb_secret_ no son JWT y no van en Authorization).
Las imágenes se descargan desde el servidor y se muestran en la página: nunca se
publica una dirección pública del archivo.
"""
from __future__ import annotations

import requests

from club.conexion import PROYECTO_REF
from club.config import leer_secreto
from club.plan import BUCKET, ruta_valida

TIEMPO = 15


class AlmacenNoConfigurado(RuntimeError):
    pass


class ErrorAlmacen(RuntimeError):
    pass


def _base_y_cabeceras() -> tuple[str, dict]:
    clave = (leer_secreto("SUPABASE_SECRET_KEY") or "").strip()
    if not clave:
        raise AlmacenNoConfigurado("Falta SUPABASE_SECRET_KEY en los Secrets de Streamlit.")
    url = (leer_secreto("SUPABASE_URL") or f"https://{PROYECTO_REF}.supabase.co").rstrip("/")
    return f"{url}/storage/v1", {"apikey": clave}


def configurado() -> bool:
    try:
        _base_y_cabeceras()
        return True
    except AlmacenNoConfigurado:
        return False


def _comprobar(r: requests.Response, accion: str) -> None:
    if r.status_code >= 400:
        # Nunca se incluye la clave; solo el código y un texto corto del servidor
        raise ErrorAlmacen(f"No se pudo {accion} la imagen (código {r.status_code}).")


def subir(ruta: str, contenido: bytes, content_type: str) -> None:
    if not ruta_valida(ruta):
        raise ErrorAlmacen("Ruta de imagen no válida.")
    base, cab = _base_y_cabeceras()
    r = requests.post(f"{base}/object/{BUCKET}/{ruta}", data=contenido, timeout=TIEMPO,
                      headers={**cab, "Content-Type": content_type, "x-upsert": "false"})
    _comprobar(r, "subir")


def descargar(ruta: str) -> bytes:
    if not ruta_valida(ruta):
        raise ErrorAlmacen("Ruta de imagen no válida.")
    base, cab = _base_y_cabeceras()
    r = requests.get(f"{base}/object/authenticated/{BUCKET}/{ruta}", headers=cab, timeout=TIEMPO)
    _comprobar(r, "descargar")
    return r.content


def borrar(rutas: list[str]) -> None:
    rutas = [r for r in rutas if r and ruta_valida(r)]
    if not rutas:
        return
    base, cab = _base_y_cabeceras()
    r = requests.delete(f"{base}/object/{BUCKET}", json={"prefixes": rutas}, headers=cab, timeout=TIEMPO)
    _comprobar(r, "borrar")
