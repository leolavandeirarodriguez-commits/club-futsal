"""Dibujo orientativo de la pista para un ejercicio sin imagen (como el prototipo).

Siempre sale el mismo dibujo para el mismo ejercicio (semilla = id). Se adapta al ejercicio:
- Si el nombre contiene «NxM» (p. ej. «Rondo 4x1», «Salida 3x2», «4x4+2») dibuja N atacantes,
  M defensores y los comodines.
- Si no, según el tipo: calentamiento/técnica con conos, táctica con superioridad, juego real 5x5.
Naranja = atacantes, azul = defensores, amarillo = comodines; flecha discontinua = pase,
flecha continua = movimiento. Sin dependencias.
"""
from __future__ import annotations

import base64
import random
import re

ANCHO, ALTO = 200, 120
MADERA, LINEA = "#e8c9a2", "#ffffff"
ATAQUE, DEFENSA, COMODIN, CONO, TINTA = "#ff6a1a", "#1c4a9c", "#f2c200", "#ff6a1a", "#0e1a2e"


def _sin_acentos(t: str) -> str:
    return t.lower().translate(str.maketrans("áéíóú", "aeiou"))


def composicion(nombre: str | None, tipo: str | None) -> dict:
    """Cuántos atacantes, defensores, comodines, porteros y conos dibujar."""
    texto = _sin_acentos(f"{nombre or ''} {tipo or ''}")
    m = re.search(r"(\d)\s*[x×]\s*(\d)(?:\s*\+\s*(\d))?", texto)
    if m:
        return {"atacantes": min(int(m.group(1)), 6), "defensores": min(int(m.group(2)), 6),
                "comodines": min(int(m.group(3) or 0), 3), "porteros": 0, "conos": 4}
    if "juego" in texto or "partido" in texto:
        return {"atacantes": 4, "defensores": 4, "comodines": 0, "porteros": 2, "conos": 0}
    if "tact" in texto or "defens" in texto or "presion" in texto:
        return {"atacantes": 4, "defensores": 3, "comodines": 0, "porteros": 1, "conos": 0}
    if "calma" in texto or "estira" in texto:
        return {"atacantes": 4, "defensores": 0, "comodines": 0, "porteros": 0, "conos": 0}
    if "tecni" in texto or "conduc" in texto or "pase" in texto:
        return {"atacantes": 3, "defensores": 0, "comodines": 0, "porteros": 0, "conos": 6}
    return {"atacantes": 4, "defensores": 1, "comodines": 0, "porteros": 0, "conos": 3}  # calentamiento


def _pista() -> str:
    return (f'<rect width="{ANCHO}" height="{ALTO}" fill="{MADERA}"/>'
            f'<g fill="none" stroke="{LINEA}" stroke-width="1.6">'
            '<rect x="6" y="6" width="188" height="108" rx="2"/><path d="M100 6v108"/>'
            '<circle cx="100" cy="60" r="15"/>'
            '<path d="M6 32q30 0 30 28t-30 28M194 32q-30 0 -30 28t30 28"/></g>'
            f'<rect x="2" y="50" width="4" height="20" fill="{LINEA}"/>'
            f'<rect x="194" y="50" width="4" height="20" fill="{LINEA}"/>')


def _flecha(x1, y1, x2, y2, discontinua: bool, uid: int) -> str:
    estilo = ' stroke-dasharray="3 3"' if discontinua else ""
    return (f'<path d="M{x1:.1f} {y1:.1f}L{x2:.1f} {y2:.1f}" stroke="{TINTA}" stroke-width="1.4"{estilo} '
            f'fill="none" marker-end="url(#fl{uid})"/>')


def _jugador(x, y, color) -> str:
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{color}" stroke="#ffffff" stroke-width="1.5"/>'


def _posicion(r: random.Random, ocupadas: list, xs: tuple, ys: tuple, distancia: float = 16.0):
    """Punto al azar que no se pisa con los ya colocados (hasta 60 intentos)."""
    for _ in range(60):
        x, y = r.uniform(*xs), r.uniform(*ys)
        if all((x - a) ** 2 + (y - b) ** 2 >= distancia ** 2 for a, b in ocupadas):
            break
    ocupadas.append((x, y))
    return x, y


def dibujo_svg(ejercicio_id: int, nombre: str | None = None, tipo: str | None = None) -> str:
    r = random.Random(int(ejercicio_id) * 9973 + 17)
    c = composicion(nombre, tipo)
    uid = int(ejercicio_id)
    partes = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {ANCHO} {ALTO}">',
              f'<defs><marker id="fl{uid}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" '
              f'markerHeight="5" orient="auto"><path d="M0 0L10 5L0 10z" fill="{TINTA}"/></marker></defs>',
              _pista()]

    ocupadas = [(12, 60), (188, 60)]          # zona de los porteros
    atacantes = [_posicion(r, ocupadas, (30, 120), (18, 102)) for _ in range(c["atacantes"])]
    defensores = [_posicion(r, ocupadas, (90, 170), (18, 102)) for _ in range(c["defensores"])]
    comodines = [_posicion(r, ocupadas, (20, 180), (13, 15) if i % 2 == 0 else (105, 107))
                 for i in range(c["comodines"])]
    for _ in range(c["conos"]):
        x, y = _posicion(r, ocupadas, (40, 170), (20, 100), distancia=12)
        partes.append(f'<path d="M{x:.1f} {y - 5:.1f}l4 8h-8z" fill="{CONO}"/>')

    # Flechas: pases entre atacantes (discontinuas) y desmarques (continuas)
    for i, (x, y) in enumerate(atacantes):
        if len(atacantes) > 1 and i < len(atacantes) - 1:
            x2, y2 = atacantes[i + 1]
            partes.append(_flecha(x, y, x + (x2 - x) * 0.8, y + (y2 - y) * 0.8, True, uid))
        elif atacantes:
            partes.append(_flecha(x, y, min(185, x + r.uniform(20, 45)),
                                  max(14, min(106, y + r.uniform(-25, 25))), False, uid))

    if c["porteros"] >= 1:
        partes.append(_jugador(12, 60, DEFENSA))
    if c["porteros"] >= 2:
        partes.append(_jugador(188, 60, ATAQUE))
    partes += [_jugador(x, y, ATAQUE) for x, y in atacantes]
    partes += [_jugador(x, y, DEFENSA) for x, y in defensores]
    partes += [_jugador(x, y, COMODIN) for x, y in comodines]
    partes.append("</svg>")
    return "".join(partes)


def dibujo_html(ejercicio_id: int, nombre: str | None = None, tipo: str | None = None) -> str:
    """<img> con el SVG incrustado, para mostrarlo en Streamlit."""
    datos = base64.b64encode(dibujo_svg(ejercicio_id, nombre, tipo).encode("utf-8")).decode("ascii")
    return (f'<img src="data:image/svg+xml;base64,{datos}" alt="Dibujo orientativo del ejercicio" '
            'style="width:100%;border-radius:10px;display:block"/>')
