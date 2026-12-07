"""Pruebas de lectura, validación y clasificación de jugadores (datos ficticios)."""
import io
from datetime import date

import pandas as pd
import pytest

from club.importacion import (clasificar, leer_archivo, normalizar_columnas, normalizar_dni,
                              plantilla_excel, validar, validar_fila)


def _df(filas):
    return normalizar_columnas(pd.DataFrame(filas))[0]


# ---------------------------------------------------------------- campos
@pytest.mark.parametrize("entrada,esperado", [
    ("00000000T", "00000000T"), ("00000000-t", "00000000T"), ("X0000000T", "X0000000T"),
    ("Y0000000Z", "Y0000000Z"), (None, None), ("", None)])
def test_dni_valido(entrada, esperado):
    assert normalizar_dni(entrada) == (esperado, None)


@pytest.mark.parametrize("entrada", ["00000000A", "1234", "ABCDEFGHI"])
def test_dni_invalido(entrada):
    dni, error = normalizar_dni(entrada)
    assert dni is None and error


def test_fila_completa_y_conversiones():
    datos, errores, avisos = validar_fila({
        "nombre": "  Ana   (ficticio) ", "apellidos": "Prueba", "dorsal": "7.0", "posicion": "Pívot",
        "fecha_nacimiento": "15/03/2009", "altura_cm": "1,72", "peso_kg": "64", "email": "A@Example.com",
        "disponibilidad": "Lesionado"})
    assert errores == []
    assert datos["nombre"] == "Ana (ficticio)"
    assert datos["dorsal"] == 7 and datos["posicion"] == "pivot"
    assert datos["fecha_nacimiento"] == date(2009, 3, 15)
    assert datos["altura_cm"] == 172.0 and avisos          # metros -> cm, con aviso
    assert datos["email"] == "a@example.com" and datos["disponibilidad"] == "lesionado"


def test_datos_desconocidos_quedan_vacios_no_se_inventan():
    datos, errores, _ = validar_fila({"nombre": "Solo nombre (ficticio)"})
    assert errores == []
    assert all(datos[c] is None for c in ("apellidos", "dni", "fecha_nacimiento", "dorsal",
                                          "posicion", "altura_cm", "peso_kg", "email"))


def test_errores_identifican_el_problema():
    _, errores, _ = validar_fila({"nombre": "", "dorsal": "120", "posicion": "delantero",
                                  "fecha_nacimiento": "31/02/2009", "email": "x@", "peso_kg": "abc"})
    texto = " ".join(errores)
    for pista in ("nombre", "Dorsal", "Posición", "Fecha", "Email", "Peso"):
        assert pista in texto


# ---------------------------------------------------------------- archivo
def test_encabezados_equivalentes_y_columnas_ignoradas():
    df, ignoradas = normalizar_columnas(pd.DataFrame(columns=["Nombre", "APELLIDOS", "Fecha de nacimiento",
                                                              "Nº", "Club anterior"]))
    assert list(df.columns) == ["nombre", "apellidos", "fecha_nacimiento", "dorsal"]
    assert ignoradas == ["Club anterior"]


def test_repetidos_en_el_archivo():
    filas = validar(_df([{"Nombre": "A (ficticio)", "Dorsal": 7}, {"Nombre": "B (ficticio)", "Dorsal": 7},
                         {"Nombre": "C (ficticio)", "Dorsal": 8}]))
    assert [f.estado for f in filas] == ["error", "error", ""]
    assert "filas 3" in filas[0].errores[0] and filas[0].fila == 2


def test_csv_con_punto_y_coma_y_latin1():
    contenido = "Nombre;Dorsal;Fecha nacimiento\nJosé (ficticio);5;01/02/2008\n".encode("latin-1")
    df = leer_archivo(contenido, "jugadores.csv")
    filas = validar(normalizar_columnas(df)[0])
    assert filas[0].datos["nombre"] == "José (ficticio)" and filas[0].datos["dorsal"] == 5


def test_plantilla_se_puede_reimportar():
    df = leer_archivo(plantilla_excel(), "plantilla.xlsx")
    filas = validar(normalizar_columnas(df)[0])
    assert len(filas) == 1 and filas[0].errores == []


def test_formato_no_admitido():
    with pytest.raises(ValueError):
        leer_archivo(b"x", "datos.pdf")


# ---------------------------------------------------------------- clasificación
EXISTENTES = [
    {"id": 1, "equipo_id": 1, "nombre": "Jugador1 (ficticio)", "apellidos": "Prueba Uno",
     "dni": None, "fecha_nacimiento": date(2008, 3, 1), "dorsal": 1},
    {"id": 2, "equipo_id": 1, "nombre": "Jugador2 (ficticio)", "apellidos": "Prueba Dos",
     "dni": None, "fecha_nacimiento": None, "dorsal": 7},
    {"id": 4, "equipo_id": 2, "nombre": "Jugador4 (ficticio)", "apellidos": "Prueba Cuatro",
     "dni": "00000000T", "fecha_nacimiento": date(1999, 5, 5), "dorsal": 5},
]


def _clasificar(filas_excel, equipo_id=1):
    return clasificar(validar(_df(filas_excel)), equipo_id, EXISTENTES)


def test_reimportar_no_duplica():
    f = _clasificar([{"Nombre": "jugador1 (FICTICIO)", "Apellidos": "Prueba  Uno",
                      "Fecha nacimiento": "01/03/2008", "Dorsal": 1}])[0]
    assert f.estado == "ya_existe" and f.jugador_existente_id == 1


def test_mismo_nombre_sin_fecha_es_dudoso_no_se_fusiona():
    f = _clasificar([{"Nombre": "Jugador2 (ficticio)", "Apellidos": "Prueba Dos", "Dorsal": 14}])[0]
    assert f.estado == "dudoso"


def test_solo_coincide_apellido_es_nuevo():
    f = _clasificar([{"Nombre": "Otro (ficticio)", "Apellidos": "Prueba Uno", "Dorsal": 20}])[0]
    assert f.estado == "nuevo"


def test_dni_en_otro_equipo_es_dudoso():
    f = _clasificar([{"Nombre": "Cualquiera (ficticio)", "DNI": "00000000T"}])[0]
    assert f.estado == "dudoso" and "otro equipo" in f.motivo


def test_dorsal_ocupado_es_dudoso():
    f = _clasificar([{"Nombre": "Nuevo (ficticio)", "Dorsal": 7}])[0]
    assert f.estado == "dudoso" and "dorsal 7" in f.motivo


def test_mismo_nombre_en_otro_equipo_es_nuevo():
    f = _clasificar([{"Nombre": "Jugador1 (ficticio)", "Apellidos": "Prueba Uno"}], equipo_id=2)[0]
    assert f.estado == "nuevo"
