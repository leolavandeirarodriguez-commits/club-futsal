"""Ejecuta cada consulta de club/consultas.py contra un PostgreSQL de PRUEBAS con datos ficticios.

Uso:  python tests/db/probar_consultas.py "<cadena psql de la base de pruebas>"
Nunca lo uses contra una base con datos reales: escribe datos y los deshace al final.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from club.consultas import SQL  # noqa: E402


def literal(v):
    if v is None:
        return "NULL"
    if isinstance(v, (int, float)):
        return str(v)
    return "'" + str(v).replace("'", "''") + "'"


def sustituir(sql, params):
    return re.sub(r"(?<!:):([a-z_]+)", lambda m: literal(params[m.group(1)]), sql)


def psql(dsn, sql):
    r = subprocess.run(["psql", dsn, "-X", "-q", "-t", "-A", "-v", "ON_ERROR_STOP=1", "-c", sql],
                       capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr.strip())
    return r.stdout.strip()


def filas(dsn, clave, **params):
    salida = psql(dsn, f"SELECT coalesce(json_agg(t), '[]') FROM ({sustituir(SQL[clave], params)}) t")
    return json.loads(salida)


def main(dsn):
    ok = 0
    def comprobar(cond, texto):
        nonlocal ok
        print(("✔ " if cond else "✘ ") + texto)
        if not cond:
            raise SystemExit(1)
        ok += 1

    eq = filas(dsn, "equipos")
    comprobar(len(eq) == 2 and "·" in eq[0]["etiqueta"], f"equipos: {[e['etiqueta'] for e in eq]}")
    juv = next(e["id"] for e in eq if e["categoria"] == "Juvenil")
    comprobar(len(filas(dsn, "jugadores", equipo_id=juv)) == 3, "jugadores del juvenil = 3")
    tec = filas(dsn, "tecnicos", equipo_id=juv)
    comprobar(tec[0]["cargo"] == "primer entrenador", "el primer entrenador aparece primero (valor precargado)")
    ses = filas(dsn, "sesiones", equipo_id=juv)
    comprobar(len(ses) == 2 and ses[0]["fecha"] > ses[1]["fecha"], "sesiones, la más reciente primero")
    lista = filas(dsn, "lista_asistencia", sesion_id=ses[0]["id"])
    comprobar(len(lista) == 3 and all(x["tipo"] for x in lista), "lista de asistencia con lo ya registrado")
    res = filas(dsn, "resumen_asistencia", equipo_id=juv)
    comprobar([r["porcentaje_asistencia"] for r in res] == [100.0, 100.0, 50.0], "porcentajes 100/100/50")
    comprobar(len(filas(dsn, "asistencia_por_sesion", equipo_id=juv)) == 2, "asistencia por sesión")
    comprobar(filas(dsn, "contadores")[0]["jugadores"] == 4, "contadores")
    comprobar(len(filas(dsn, "jugadores_para_comparar")) == 4, "jugadores para comparar (todos los equipos)")

    # Fase 2: acceso por DNI y cargo
    pres = filas(dsn, "acceso", dni="76290154M", rol="presidente")
    comprobar(len(pres) == 1 and pres[0]["equipo_id"] is None, "acceso presidente por DNI")
    comprobar(filas(dsn, "acceso", dni="76290154M", rol="entrenador") == [], "DNI con cargo equivocado no entra")
    comprobar(filas(dsn, "acceso", dni="99999999R", rol="presidente") == [], "DNI desconocido no entra")
    ent = filas(dsn, "acceso", dni="32145876H", rol="entrenador")
    comprobar(ent[0]["equipo_id"] == juv, "el entrenador queda ligado a su equipo")
    jug = filas(dsn, "acceso", dni="45126378X", rol="jugador")
    comprobar(jug[0]["jugador_id"] is not None and jug[0]["equipo_id"] == juv, "el jugador queda ligado a su ficha")
    res = filas(dsn, "equipos_resumen")
    comprobar(res[0]["jugadores"] + res[1]["jugadores"] == 4, "resumen de equipos")
    rc = filas(dsn, "resumen_club", desde="2026-11-30", hasta="2026-12-06")[0]
    comprobar(rc["sesiones_semana"] == 2 and rc["equipos"] == 2, "resumen del club")
    comprobar(filas(dsn, "proxima_sesion", equipo_id=juv, hoy="2026-12-02")[0]["fecha"] == "2026-12-03",
              "próxima sesión")
    comprobar(len(filas(dsn, "usuarios")) == 4, "lista de usuarios")
    comprobar(filas(dsn, "ficha_asistencia", jugador_id=jug[0]["jugador_id"])[0]["presentes"] == 2, "ficha del jugador")

    # Fase 3: partidos
    par = filas(dsn, "partidos", equipo_id=juv)
    comprobar(len(par) == 1 and par[0]["resultado"] == "G" and par[0]["jugadores"] == 2, "lista de partidos")
    hoja = filas(dsn, "hoja_partido", partido_id=par[0]["id"])
    comprobar(len(hoja) == 3 and sum(h["jugo"] for h in hoja) == 2, "hoja del partido con todos los jugadores")
    est = filas(dsn, "estadisticas_temporada", equipo_id=juv)
    comprobar(sum(e["goles"] for e in est) == 4 and est[0]["goles"] == 2, "estadísticas de la temporada")
    bal = filas(dsn, "balance_partidos", equipo_id=juv)[0]
    comprobar((bal["ganados"], bal["goles_favor"], bal["goles_contra"]) == (1, 4, 2), "balance G/E/P")
    comprobar(len(filas(dsn, "ultimos_resultados", equipo_id=juv)) == 1, "últimos resultados")
    comprobar(filas(dsn, "proximo_partido", equipo_id=juv, hoy="2026-12-01") == [], "sin próximo partido")
    comprobar(filas(dsn, "ficha_partidos", jugador_id=jug[0]["jugador_id"])[0]["goles"] == 2, "goles en la ficha")

    # Escrituras dentro de una transacción que se deshace
    s_nueva = dict(equipo_id=juv, tecnico_id=tec[0]["id"], espacio_id=None, fecha="2026-12-10",
                   hora="18:00", duracion_min=90, observaciones=None)
    j1 = lista[0]["jugador_id"]
    script = f"""
      BEGIN;
      CREATE TEMP TABLE r(paso text, valor text);
      WITH s AS ({sustituir(SQL['crear_sesion'], s_nueva)}) INSERT INTO r SELECT 'sesion_creada', count(*) FROM s;
      WITH s AS ({sustituir(SQL['crear_sesion'], s_nueva)}) INSERT INTO r SELECT 'sesion_repetida', count(*) FROM s;
      {sustituir(SQL['guardar_asistencia'], dict(sesion_id=ses[0]['id'], jugador_id=j1, tipo='lesionado'))};
      {sustituir(SQL['guardar_asistencia'], dict(sesion_id=ses[0]['id'], jugador_id=j1, tipo='lesionado'))};
      INSERT INTO r SELECT 'asistencias_j1', count(*)::text || ':' || max(tipo)
        FROM club.asistencias WHERE sesion_id={ses[0]['id']} AND jugador_id={j1};
      WITH n AS ({sustituir(SQL['crear_jugador'], dict(equipo_id=juv, dorsal=33, posicion=None,
                 nombre='Nuevo (ficticio)', apellidos=None, dni=None, fecha_nacimiento=None, altura_cm=None,
                 peso_kg=None, telefono=None, email=None, disponibilidad='disponible'))})
        INSERT INTO r SELECT 'jugador_creado', count(*) FROM n;
      WITH u AS ({sustituir(SQL['cambiar_disponibilidad'], dict(jugador_id=j1, equipo_id=juv, disponibilidad='lesionado'))})
        INSERT INTO r SELECT 'disp_mismo_equipo', count(*) FROM u;
      WITH u AS ({sustituir(SQL['cambiar_disponibilidad'], dict(jugador_id=j1, equipo_id=juv + 1, disponibilidad='baja'))})
        INSERT INTO r SELECT 'disp_otro_equipo', count(*) FROM u;
      WITH n AS ({sustituir(SQL['crear_partido'], dict(equipo_id=juv, fecha='2026-12-20', hora='12:00',
                 rival='Otro (ficticio)', competicion=None, local_visitante='visitante'))})
        INSERT INTO r SELECT 'partido_creado', count(*) FROM n;
      WITH n AS ({sustituir(SQL['crear_partido'], dict(equipo_id=juv, fecha='2026-12-20', hora='12:00',
                 rival='Otro (ficticio)', competicion=None, local_visitante='visitante'))})
        INSERT INTO r SELECT 'partido_repetido', count(*) FROM n;
      {sustituir(SQL['guardar_participacion'], dict(partido_id=par[0]['id'], jugador_id=j1, goles=0, asistencias=0,
                 minutos=10, tarjetas_amarillas=1, tarjetas_rojas=0, faltas=2))};
      {sustituir(SQL['guardar_participacion'], dict(partido_id=par[0]['id'], jugador_id=j1, goles=0, asistencias=0,
                 minutos=12, tarjetas_amarillas=1, tarjetas_rojas=0, faltas=2))};
      INSERT INTO r SELECT 'participacion_j1', count(*)::text || ':' || max(minutos)
        FROM club.participaciones WHERE partido_id={par[0]['id']} AND jugador_id={j1};
      {sustituir(SQL['quitar_participacion'], dict(partido_id=par[0]['id'], jugador_id=j1))};
      INSERT INTO r SELECT 'tras_quitar', count(*) FROM club.participaciones WHERE partido_id={par[0]['id']};
      WITH u AS ({sustituir(SQL['guardar_resultado'], dict(partido_id=par[0]['id'], equipo_id=juv + 1,
                 goles_favor=9, goles_contra=0))}) INSERT INTO r SELECT 'resultado_otro_equipo', count(*) FROM u;
      SELECT json_agg(r) FROM r;
      ROLLBACK;"""
    r = subprocess.run(["psql", dsn, "-X", "-q", "-t", "-A", "-v", "ON_ERROR_STOP=1"], input=script,
                       capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(r.stderr)
    salida = r.stdout[r.stdout.index("["):r.stdout.rindex("]") + 1]
    pasos = {x["paso"]: x["valor"] for x in json.loads(salida)}
    comprobar(pasos["sesion_creada"] == "1", "crear sesión")
    comprobar(pasos["sesion_repetida"] == "0", "crear la misma sesión otra vez no duplica")
    comprobar(pasos["asistencias_j1"] == "1:lesionado", "guardar asistencia dos veces actualiza sin duplicar")
    comprobar(pasos["jugador_creado"] == "1", "crear jugador")
    comprobar(pasos["disp_mismo_equipo"] == "1", "cambiar disponibilidad en su equipo")
    comprobar(pasos["disp_otro_equipo"] == "0", "no cambia jugadores de otro equipo")
    comprobar(pasos["partido_creado"] == "1", "crear partido")
    comprobar(pasos["partido_repetido"] == "0", "crear el mismo partido otra vez no duplica")
    comprobar(pasos["participacion_j1"] == "1:12", "guardar estadísticas dos veces actualiza sin duplicar")
    comprobar(pasos["tras_quitar"] == "2", "desmarcar «Jugó» quita solo a ese jugador")
    comprobar(pasos["resultado_otro_equipo"] == "0", "no cambia el resultado de otro equipo")
    comprobar(len(filas(dsn, "sesiones", equipo_id=juv)) == 2, "todo deshecho al final (base intacta)")
    print(f"\n{ok} comprobaciones superadas")


if __name__ == "__main__":
    main(sys.argv[1])
