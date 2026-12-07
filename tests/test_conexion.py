"""La lectura de secretos acepta errores habituales y nunca expone la contraseña."""
import pytest

from club.conexion import (USUARIO_POOLER, ConfiguracionInvalida, describir, partes_desde_secretos,
                           partes_desde_url)

PW = "Ab3$cd@ef/gh#1"   # contraseña ficticia con símbolos conflictivos


def secretos(**valores):
    return lambda nombre: valores.get(nombre)


def test_solo_contrasena():
    p = partes_desde_secretos(secretos(DB_PASSWORD=PW))
    assert p["contrasena"] == PW and p["usuario"] == USUARIO_POOLER and p["servidor"] is None
    assert p["puerto"] == 5432 and p["base"] == "postgres"


def test_url_session_pooler_con_simbolos():
    p = partes_desde_url(f"postgresql://{USUARIO_POOLER}:{PW}@aws-1-eu-west-3.pooler.supabase.com:5432/postgres")
    assert p["contrasena"] == PW and p["servidor"] == "aws-1-eu-west-3.pooler.supabase.com"


def test_url_con_corchetes_y_espacios():
    p = partes_desde_url(f"  postgresql://{USUARIO_POOLER}:[{PW}]@aws-0-eu-west-3.pooler.supabase.com:5432/postgres ")
    assert p["contrasena"] == PW


def test_url_con_nombre_de_variable_pegado_dentro():
    p = partes_desde_url(f'DATABASE_URL="postgresql://{USUARIO_POOLER}:{PW}@aws-0-eu-west-3.pooler.supabase.com:5432/postgres"')
    assert p["servidor"].startswith("aws-0")


def test_direct_connection_se_cambia_a_pooler():
    p = partes_desde_secretos(secretos(DATABASE_URL=f"postgresql://postgres:{PW}@db.qbivwvgijhpocipokeha.supabase.co:5432/postgres"))
    assert p["servidor"] is None and p["usuario"] == USUARIO_POOLER and p["contrasena"] == PW


@pytest.mark.parametrize("url,pista", [
    ("https://supabase.com/dashboard/project/x", "postgresql://"),
    ("postgresql://aws-0-eu-west-3.pooler.supabase.com:5432/postgres", "@"),
    ("postgresql://postgres.x:[YOUR-PASSWORD]@aws-0-eu-west-3.pooler.supabase.com:5432/postgres", "ejemplo"),
])
def test_errores_claros(url, pista):
    with pytest.raises(ConfiguracionInvalida) as e:
        partes_desde_url(url)
    assert pista in str(e.value)


def test_sin_secretos():
    with pytest.raises(ConfiguracionInvalida, match="DB_PASSWORD"):
        partes_desde_secretos(secretos())


def test_descripcion_no_muestra_contrasena():
    p = partes_desde_secretos(secretos(DB_PASSWORD=PW))
    assert PW not in describir(p) and "Session pooler" in describir(p)
