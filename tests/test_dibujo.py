import xml.etree.ElementTree as ET

from club.dibujo import ATAQUE, COMODIN, DEFENSA, composicion, dibujo_html, dibujo_svg


def _colores(svg: str) -> list[str]:
    raiz = ET.fromstring(svg)
    return [c.get("fill") for c in raiz.iter("{http://www.w3.org/2000/svg}circle") if c.get("r") == "5"]


def test_es_svg_valido_y_siempre_igual():
    svg = dibujo_svg(7, "Rondo 4x1 (ficticio)", "técnico-táctico")
    ET.fromstring(svg)                                   # no lanza: XML válido
    assert svg == dibujo_svg(7, "Rondo 4x1 (ficticio)", "técnico-táctico")
    assert svg != dibujo_svg(8, "Rondo 4x1 (ficticio)", "técnico-táctico")


def test_lee_la_superioridad_del_nombre():
    colores = _colores(dibujo_svg(3, "Salida 3x2 (ficticio)"))
    assert colores.count(ATAQUE) == 3 and colores.count(DEFENSA) == 2


def test_comodines():
    colores = _colores(dibujo_svg(4, "Posesión 4x4+2"))
    assert colores.count(COMODIN) == 2 and colores.count(DEFENSA) == 4


def test_segun_tipo_sin_numeros():
    assert composicion("Partido condicionado", "Juego real")["porteros"] == 2
    assert composicion("Conducción en zigzag", "Técnica")["conos"] == 6
    assert composicion("Estiramientos", "Vuelta a la calma")["defensores"] == 0


def test_html_incrustado():
    assert dibujo_html(1, "x").startswith('<img src="data:image/svg+xml;base64,')
