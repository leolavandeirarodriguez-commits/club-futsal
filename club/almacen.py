"""Imágenes de ejercicios en el bucket PRIVADO «ejercicios» de Supabase Storage.

La clave secreta NO está en la app: vive dentro de Supabase. La app, con su conexión a la
base de datos, crea un permiso de un solo uso (club.tokens_almacen) para una acción y unas
rutas concretas, y se lo entrega a la Edge Function «imagenes-ejercicios», que hace la
operación. Las imágenes se descargan en el servidor y se muestran en la página: nunca se
publica una dirección pública del archivo.
"""
from __future__ import annotations

import base64
import secrets

import requests
from sqlalchemy import text

from club.conexion import PROYECTO_REF
from club.plan import ruta_valida

FUNCION = f"https://{PROYECTO_REF}.supabase.co/functions/v1/imagenes-ejercicios"
TIEMPO = 20


class ErrorAlmacen(RuntimeError):
    """Mensaje que se puede mostrar (sin claves ni rutas internas)."""


def configurado() -> bool:
    return True


def _permiso(motor, accion: str, rutas: list[str]) -> str:
    if not rutas or not all(ruta_valida(r) for r in rutas):
        raise ErrorAlmacen("Ruta de imagen no válida.")
    token = secrets.token_urlsafe(48)
    with motor.begin() as conn:
        conn.execute(text("INSERT INTO club.tokens_almacen (token, accion, rutas) VALUES (:t, :a, :r)"),
                     dict(t=token, a=accion, r=list(rutas)))
    return token


def _llamar(cuerpo: dict, accion: str) -> requests.Response:
    try:
        r = requests.post(FUNCION, json=cuerpo, timeout=TIEMPO)
    except requests.RequestException:
        raise ErrorAlmacen(f"No se pudo {accion} la imagen: el almacén no responde.") from None
    if r.status_code >= 400:
        raise ErrorAlmacen(f"No se pudo {accion} la imagen (código {r.status_code}).")
    return r


def subir(motor, ruta: str, contenido: bytes, content_type: str) -> None:
    token = _permiso(motor, "subir", [ruta])
    _llamar({"token": token, "content_type": content_type,
             "data_base64": base64.b64encode(contenido).decode("ascii")}, "subir")


def descargar(motor, ruta: str) -> bytes:
    token = _permiso(motor, "descargar", [ruta])
    return _llamar({"token": token}, "descargar").content


def borrar(motor, rutas: list[str]) -> None:
    rutas = [r for r in rutas if r and ruta_valida(r)]
    if rutas:
        _llamar({"token": _permiso(motor, "borrar", rutas)}, "borrar")
