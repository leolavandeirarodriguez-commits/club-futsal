from club.partidos import resultado, validar_hoja


def fila(jid, jugo=True, **stats):
    return {"jugador_id": jid, "jugador": f"J{jid} (ficticio)", "jugo": jugo, **stats}


def test_resultado():
    assert resultado(4, 2) == "G" and resultado(1, 1) == "E" and resultado(0, 3) == "P"
    assert resultado(None, None) is None


def test_hoja_correcta():
    limpias, errores = validar_hoja(4, 2, [fila(1, goles=2, asistencias=1, minutos=30), fila(2, goles=2),
                                           fila(3, jugo=False)])
    assert errores == []
    assert limpias[1]["minutos"] is None          # minutos desconocidos: no se inventan
    assert limpias[2]["jugo"] is False


def test_mas_goles_que_el_equipo():
    _, errores = validar_hoja(1, 0, [fila(1, goles=2)])
    assert any("suman 2 goles" in e for e in errores)


def test_mas_asistencias_que_goles():
    _, errores = validar_hoja(1, 0, [fila(1, goles=1, asistencias=1), fila(2, asistencias=1)])
    assert any("asistencias" in e for e in errores)


def test_resultado_a_medias():
    _, errores = validar_hoja(3, None, [])
    assert any("dos equipos" in e for e in errores)


def test_estadisticas_sin_jugar():
    _, errores = validar_hoja(2, 0, [fila(1, jugo=False, goles=1)])
    assert any("no está marcado" in e for e in errores)


def test_limites_futsal():
    _, errores = validar_hoja(0, 0, [fila(1, minutos=55, tarjetas_amarillas=3, tarjetas_rojas=2)])
    texto = " ".join(errores)
    assert "55 minutos" in texto and "2 amarillas" in texto and "1 roja" in texto


def test_jugadores_sin_resultado():
    _, errores = validar_hoja(None, None, [fila(1)])
    assert any("primero indica el resultado" in e for e in errores)


def test_valores_vacios_cuentan_como_cero():
    limpias, errores = validar_hoja(1, 0, [fila(1, goles=float("nan"), faltas=None, minutos=20)])
    assert errores == [] and limpias[0]["goles"] == 0 and limpias[0]["faltas"] == 0
