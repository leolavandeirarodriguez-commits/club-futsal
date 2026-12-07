import pytest

from club.permisos import INVITADO, SinPermiso, Usuario, exigir, puede, usuario_desde_fila

ENTRENADOR = Usuario("entrenador", "Ana (ficticio)", equipo_id=1)
PRESIDENTE = Usuario("presidente", "Presidencia (ficticio)")
DIRECTIVO = Usuario("directivo", "Directiva (ficticio)")
JUGADOR = Usuario("jugador", "Jugador2 (ficticio)", equipo_id=1, jugador_id=2)


def test_invitado_y_jugador_no_escriben():
    for u in (INVITADO, JUGADOR, None):
        for p in ("sesiones", "asistencia", "jugadores", "disponibilidad", "configuracion"):
            assert not puede(u, p, 1)


def test_entrenador_solo_su_equipo():
    assert puede(ENTRENADOR, "asistencia", 1)
    assert not puede(ENTRENADOR, "asistencia", 2)
    assert not puede(ENTRENADOR, "configuracion")
    with pytest.raises(SinPermiso, match="tu equipo"):
        exigir(ENTRENADOR, "sesiones", 2)


def test_directivo_disponibilidad_y_resumen():
    assert puede(DIRECTIVO, "disponibilidad", 2) and puede(DIRECTIVO, "resumen")
    assert not puede(DIRECTIVO, "asistencia", 1)


def test_presidente_todo():
    for p in ("sesiones", "asistencia", "jugadores", "disponibilidad", "partidos", "resumen", "configuracion"):
        assert puede(PRESIDENTE, p, 2)


def test_partidos_entrenador_su_equipo():
    assert puede(ENTRENADOR, "partidos", 1) and not puede(ENTRENADOR, "partidos", 2)
    assert not puede(DIRECTIVO, "partidos", 1) and not puede(INVITADO, "partidos", 1)


def test_mensaje_dice_quien_puede():
    with pytest.raises(SinPermiso, match="entrenador o presidente"):
        exigir(INVITADO, "asistencia", 1)


def test_usuario_inactivo_no_entra():
    assert usuario_desde_fila({"rol": "presidente", "nombre": "X", "activo": False}) is None
    assert usuario_desde_fila(None) is None
    u = usuario_desde_fila({"rol": "entrenador", "nombre": "Ana", "activo": True, "equipo_id": 1, "jugador_id": None})
    assert u.equipo_id == 1 and u.cargo == "Entrenador"
