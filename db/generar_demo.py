"""Genera db/seed_demo.sql: datos de DEMOSTRACIÓN ficticios para presentar la app.

Basados en el prototipo (técnicos, pabellones, rivales y ejercicios). Las fechas se calculan
desde el día indicado: sesiones de la semana pasada y de esta (las anteriores a hoy, con
asistencia), 4 partidos jugados y 2 por jugar. Con la misma fecha siempre sale lo mismo.
Uso:  python db/generar_demo.py [AAAA-MM-DD]   →  escribe db/seed_demo.sql (por defecto, hoy)

⚠️ seed_demo.sql VACÍA las tablas del esquema club antes de cargar: solo para la base de la demo.
Las personas son inventadas: sin DNI ni teléfono (no se generan identificadores que pudieran
coincidir con personas reales). Los DNI de los usuarios de la demo son 0000000X, que no se asignan.
"""
from __future__ import annotations

import random
import sys
from datetime import date, timedelta
from pathlib import Path

R = random.Random(20261106)
HOY = date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else date.today()
LUNES = HOY - timedelta(days=HOY.weekday() + 7)          # lunes de la semana pasada
_SABADO = HOY + timedelta(days=(5 - HOY.weekday()) % 7)   # próximo sábado (o hoy si es sábado)
TEMPORADA = "2026-2027"
LETRAS = "TRWAGMYFPDXBNJZSQVHLCKE"


def q(v) -> str:
    if v is None:
        return "NULL"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return str(v)
    return "'" + str(v).replace("'", "''") + "'"


def fila(*valores) -> str:
    return "(" + ", ".join(q(v) for v in valores) + ")"


EQUIPOS = [  # id, categoría, años de nacimiento, altura base, duración sesión
    (1, "Infantil", (2013, 2014), 150, 75),
    (2, "Cadete", (2011, 2012), 165, 90),
    (3, "Juvenil", (2008, 2010), 172, 90),
    (4, "Sénior", (1994, 2007), 175, 90),
]
ESPACIOS = [
    (1, "Pabellón Municipal", 300, "Pista central, zona centro"),
    (2, "Pabellón Norte", 180, "Barrio norte, junto al instituto"),
    (3, "Pabellón del Colegio", 120, "Polideportivo cubierto del colegio"),
    (4, "Sala de fuerza", 25, "Planta baja del Pabellón Municipal"),
]
TECNICOS = [  # id, equipo, cargo, nombre, apellidos
    (1, 1, "primer entrenador", "Marta", "Souto Rey"), (2, 1, "delegado", "Iván", "Pazos Lema"),
    (3, 2, "primer entrenador", "Carlos", "Otero Vidal"), (4, 2, "preparador físico", "Lucía", "Novoa Gil"),
    (5, 3, "primer entrenador", "Andrés", "Varela Castro"), (6, 3, "segundo entrenador", "Brais", "Iglesias Mato"),
    (7, 4, "primer entrenador", "Rosa", "Méndez Lago"), (8, 4, "entrenador de porteros", "Pedro", "Lorenzo Paz"),
]
NOMBRES = ["Hugo", "Martín", "Lucas", "Mateo", "Leo", "Daniel", "Pablo", "Álvaro", "Adrián", "Diego", "Iker",
           "Brais", "Xoel", "Antón", "Nicolás", "Marcos", "Sergio", "Iago", "Óscar", "Rubén", "Manuel", "Javier",
           "Samuel", "Alejandro", "Roi", "Bruno"]
APELLIDOS = ["García", "Fernández", "López", "Rodríguez", "Pérez", "Vázquez", "Castro", "Otero", "Rey", "Souto",
             "Iglesias", "Domínguez", "Sánchez", "Varela", "Lorenzo", "Méndez", "Pazos", "Novoa", "Seoane", "Gómez"]
POSICIONES = ["portero", "portero", "cierre", "cierre", "ala", "ala", "ala", "pivot", "pivot", "universal"]
# Horario semanal (día 0 = lunes), como el prototipo; sin solapes en una misma pista
PLAN = {
    1: [(0, "17:00", 3), (2, "17:00", 3), (4, "17:15", 2)],
    2: [(0, "18:30", 1), (2, "18:30", 2), (4, "18:45", 1)],
    3: [(1, "19:00", 2), (2, "20:15", 1), (3, "19:30", 3)],
    4: [(1, "21:00", 1), (3, "21:00", 1), (4, "20:30", 2)],
}
OBSERVACIONES = ["Recordar traer petos. Revisar cargas de los que vuelven de lesión.",
                 "Sesión previa a partido: intensidad media.",
                 "Incidir en la comunicación entre portero y cierre.",
                 "Grabar el último bloque para analizarlo el próximo día.",
                 "Priorizar el trabajo táctico de cara al fin de semana."]
EJERCICIOS = {  # tipo de tarea → [(nombre, descripción, duración, dificultad, material, objetivo)]
    "Calentamiento": [
        ("Rondo 4x1", "Cuatro jugadores en cuadrado mantienen la posesión a uno o dos toques mientras uno intenta "
                      "robar. Quien pierde el balón pasa al centro.", 8, 1, "1 balón, 4 conos", "Activar y afinar el pase corto"),
        ("Movilidad con balón", "Desplazamientos por la pista con conducción libre combinando movilidad articular "
                                "de tobillo, cadera y hombros.", 7, 1, "1 balón por jugador", "Preparar articulaciones y contacto con balón"),
        ("Activación por parejas", "Por parejas, pases a distancia corta con cambios de ritmo y sprint de 5 metros "
                                   "tras cada señal del técnico.", 8, 1, "1 balón por pareja", "Subir pulsaciones y velocidad de reacción")],
    "Técnica": [
        ("Conducción en zigzag", "Circuito de conos en zigzag con conducción por planta y exterior, terminando con "
                                 "pase a un compañero.", 12, 2, "8 conos, balones", "Mejorar el control con la planta"),
        ("Pase y control orientado", "En triángulos, recibir orientando el control hacia el siguiente compañero y "
                                     "pasar en el menor tiempo posible.", 12, 2, "Conos, balones", "Ganar tiempo en la recepción"),
        ("Finalización tras pared", "El ala combina con el pívot de espaldas, recibe la pared y finaliza a portería "
                                    "ante el portero.", 14, 3, "Porterías, balones, petos", "Precisión en el disparo tras combinación")],
    "Táctica": [
        ("Salida de presión 3x2", "Tres atacantes superan la presión de dos defensores para llegar a la línea de "
                                  "medio campo con el balón controlado.", 14, 2, "Petos, balones", "Superar la presión alta"),
        ("Rotación en 4x0", "Ataque posicional en 4-0 con rotaciones continuas y desmarques de ruptura a la "
                            "espalda del defensor.", 16, 3, "Petos, balones, porterías", "Automatizar movimientos de ataque"),
        ("Defensa en inferioridad 3x4", "Tres defensores contra cuatro atacantes. Se trabaja la basculación y las "
                                        "ayudas para proteger la zona del portero.", 14, 3, "Petos, balones, porterías", "Coordinación defensiva")],
    "Juego real": [
        ("Partido condicionado", "Partido 5x5 en pista completa. El gol solo vale si todos los jugadores del equipo "
                                 "han pasado el medio campo.", 20, 2, "Petos, balón, porterías", "Aplicar lo trabajado en situación real"),
        ("Posesión 4x4+2", "Cuatro contra cuatro con dos comodines que siempre juegan con el equipo en posesión. "
                           "Diez pases seguidos suman un punto.", 15, 2, "Petos de 3 colores, balón", "Mantener la posesión"),
        ("Situaciones de córner", "Ensayo de tres jugadas de estrategia en córner a favor y repliegue defensivo "
                                  "tras el saque.", 15, 3, "Balones, porterías", "Estrategia a balón parado")],
    "Vuelta a la calma": [
        ("Estiramientos guiados", "Estiramientos estáticos de tren inferior y respiración, con charla final del "
                                  "técnico sobre la sesión.", 10, 1, "Esterillas", "Recuperación y reflexión"),
        ("Trote suave y feedback", "Trote suave alrededor de la pista seguido de un breve repaso de objetivos "
                                   "cumplidos.", 10, 1, "Ninguno", "Bajar pulsaciones")],
}
CATALOGO = [(tipo,) + ej for tipo, lista in EJERCICIOS.items() for ej in lista]
OBJETIVO_TAREA = {"Calentamiento": "Preparar el cuerpo y activar el contacto con balón",
                  "Técnica": "Mejorar el control, la conducción y el pase",
                  "Táctica": "Trabajar la salida de balón y la coordinación defensiva",
                  "Juego real": "Aplicar lo trabajado en partido",
                  "Vuelta a la calma": "Recuperar y repasar la sesión"}
RIVALES = ["FS Atlántida", "Racing Mareas", "CD Os Penedos", "AD Ría Norte", "Sporting Areal",
           "UD Carballeira", "FS Brétema", "CD Faro Vello"]
HORA_PARTIDO = {1: "10:00", 2: "12:00", 3: "17:00", 4: "19:30"}
FECHAS_PARTIDO = [_SABADO + timedelta(weeks=k) for k in (-4, -3, -2, -1, 0, 1)]


def generar() -> str:
    sql = ["-- DATOS DE DEMOSTRACIÓN FICTICIOS (generados por db/generar_demo.py). Vacía el esquema club.",
           "BEGIN;",
           "TRUNCATE club.asistencias, club.participaciones, club.ejercicios, club.tareas, club.sesiones,",
           "         club.partidos, club.usuarios_app, club.jugadores, club.tecnicos, club.espacios,",
           "         club.equipos, club.tokens_almacen RESTART IDENTITY CASCADE;"]
    sql.append("INSERT INTO club.equipos (id, categoria, temporada, nombre) OVERRIDING SYSTEM VALUE VALUES\n  "
               + ",\n  ".join(fila(e[0], e[1], TEMPORADA, None) for e in EQUIPOS) + ";")
    sql.append("INSERT INTO club.espacios (id, nombre, capacidad, ubicacion) OVERRIDING SYSTEM VALUE VALUES\n  "
               + ",\n  ".join(fila(*e) for e in ESPACIOS) + ";")
    sql.append("INSERT INTO club.tecnicos (id, equipo_id, cargo, nombre, apellidos, email) OVERRIDING SYSTEM VALUE VALUES\n  "
               + ",\n  ".join(fila(t[0], t[1], t[2], t[3], t[4],
                                   f"{t[3].lower()}.{t[4].split()[0].lower()}@example.com"
                                   .translate(str.maketrans("áéíóú", "aeiou"))) for t in TECNICOS) + ";")

    # ---------------------------------------------------------------- jugadores
    jugadores, jid = [], 0
    for eq_id, _, anios, alt, _ in EQUIPOS:
        usados = set()
        dorsales_campo = R.sample([2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 14, 15, 17, 19, 21], 8)
        porteros = [1, 13]
        for pos in POSICIONES:
            jid += 1
            nombre = R.choice([n for n in NOMBRES if n not in usados]); usados.add(nombre)
            apellidos = f"{R.choice(APELLIDOS)} {R.choice(APELLIDOS)}"
            altura = alt + R.randint(-6, 14)
            x = R.random()
            disp = "lesionado" if x < 0.08 else "sancionado" if x < 0.12 else "disponible"
            jugadores.append(dict(
                id=jid, equipo=eq_id, dorsal=porteros.pop(0) if pos == "portero" else dorsales_campo.pop(),
                posicion=pos, nombre=nombre, apellidos=apellidos,
                nacimiento=date(R.randint(*anios), R.randint(1, 12), R.randint(1, 28)),
                altura=altura, peso=round((altura - 100) * (0.85 + R.random() * 0.22)),
                email=f"{nombre}.{apellidos.split()[0]}{jid}@example.com".lower().translate(
                    str.maketrans("áéíóú", "aeiou")),
                disponibilidad=disp, ficha="confirmada" if R.random() < 0.85 else "provisional"))
    sql.append("INSERT INTO club.jugadores (id, equipo_id, dorsal, posicion, nombre, apellidos, fecha_nacimiento, "
               "altura_cm, peso_kg, email, disponibilidad, estado_ficha) OVERRIDING SYSTEM VALUE VALUES\n  "
               + ",\n  ".join(fila(j["id"], j["equipo"], j["dorsal"], j["posicion"], j["nombre"], j["apellidos"],
                                   j["nacimiento"].isoformat(), j["altura"], j["peso"], j["email"],
                                   j["disponibilidad"], j["ficha"]) for j in jugadores) + ";")

    # ---------------------------------------------------------------- sesiones, tareas, ejercicios, asistencia
    sesiones, tareas, ejercicios, asistencias = [], [], [], []
    sid = tid = eid = 0
    for semana in range(2):
        for eq_id, _, _, _, duracion in EQUIPOS:
            tecnicos_eq = [t[0] for t in TECNICOS if t[1] == eq_id]
            for dia, hora, espacio in PLAN[eq_id]:
                fecha = LUNES + timedelta(days=7 * semana + dia)
                sid += 1
                sesiones.append(fila(sid, eq_id, tecnicos_eq[0] if R.random() < 0.8 else tecnicos_eq[1], espacio,
                                     fecha.isoformat(), hora, duracion, R.choice(OBSERVACIONES)))
                medio = R.choice(["Técnica", "Táctica"])
                bloques = [("Calentamiento", 15), (medio, round(duracion * 0.35)),
                           ("Juego real", duracion - 25 - round(duracion * 0.35)), ("Vuelta a la calma", 10)]
                for orden, (tipo, dur) in enumerate(bloques, 1):
                    tid += 1
                    tareas.append(fila(tid, sid, orden, tipo, dur, OBJETIVO_TAREA[tipo]))
                    n = 1 if tipo == "Vuelta a la calma" else 2
                    for k, ej in enumerate(R.sample(EJERCICIOS[tipo], n), 1):
                        eid += 1
                        ejercicios.append(fila(eid, tid, k, CATALOGO.index((tipo,) + ej)))
                if fecha < HOY:      # las de hoy y futuras quedan para pasar lista en directo
                    for j in (j for j in jugadores if j["equipo"] == eq_id):
                        x = R.random()
                        tipo_a = ("lesionado" if j["disponibilidad"] == "lesionado" else "falta justificada"
                                  if j["disponibilidad"] != "disponible" else "asiste" if x < 0.80 else
                                  "retraso" if x < 0.88 else "falta justificada" if x < 0.95 else "falta injustificada")
                        asistencias.append(fila(sid, j["id"], tipo_a))
    sql.append("INSERT INTO club.sesiones (id, equipo_id, tecnico_id, espacio_id, fecha, hora, duracion_min, "
               "observaciones) OVERRIDING SYSTEM VALUE VALUES\n  " + ",\n  ".join(sesiones) + ";")
    sql.append("INSERT INTO club.tareas (id, sesion_id, orden, tipo, duracion_min, objetivo) "
               "OVERRIDING SYSTEM VALUE VALUES\n  " + ",\n  ".join(tareas) + ";")
    # Catálogo de textos una sola vez; cada ejercicio (uno por tarea) copia sus datos de él
    sql.append("CREATE TEMP TABLE catalogo_demo (n int, tipo text, nombre text, descripcion text, duracion_min int, "
               "dificultad int, material text, objetivo text) ON COMMIT DROP;")
    sql.append("INSERT INTO catalogo_demo VALUES\n  " + ",\n  ".join(fila(i, *c) for i, c in enumerate(CATALOGO)) + ";")
    sql.append("INSERT INTO club.ejercicios (id, tarea_id, orden, nombre, tipo, descripcion, duracion_min, "
               "dificultad, material, objetivo) OVERRIDING SYSTEM VALUE\n"
               "SELECT v.id, v.tarea_id, v.orden, c.nombre, c.tipo, c.descripcion, c.duracion_min, c.dificultad, "
               "c.material, c.objetivo\nFROM (VALUES " + ", ".join(ejercicios) + ") AS v(id, tarea_id, orden, n)\n"
               "JOIN catalogo_demo c ON c.n = v.n;")
    sql.append("INSERT INTO club.asistencias (sesion_id, jugador_id, tipo) VALUES\n  " + ",\n  ".join(asistencias) + ";")

    # ---------------------------------------------------------------- partidos y estadísticas
    partidos, participaciones, pid = [], [], 0
    for eq_id, *_ in EQUIPOS:
        rivales = R.sample(RIVALES, len(FECHAS_PARTIDO))
        plantilla = [j for j in jugadores if j["equipo"] == eq_id]
        for k, fecha in enumerate(FECHAS_PARTIDO):
            pid += 1
            jugado = fecha < HOY
            gf, gc = (R.randint(0, 6), R.randint(0, 5)) if jugado else (None, None)
            partidos.append(fila(pid, eq_id, fecha.isoformat(), HORA_PARTIDO[eq_id], rivales[k],
                                 "Copa provincial" if k == 2 else "Liga territorial",
                                 "visitante" if k % 2 else "local", gf, gc))
            if not jugado:
                continue
            disponibles = [j for j in plantilla if j["disponibilidad"] == "disponible"]
            porteros = [j for j in disponibles if j["posicion"] == "portero"]
            campo = [j for j in disponibles if j["posicion"] != "portero"]
            stats = {}
            for i, p in enumerate(porteros):
                stats[p["id"]] = dict(min=40 if i == 0 else 0, g=0, a=0)
            for p in campo:
                stats[p["id"]] = dict(min=R.randint(8, 28), g=0, a=0)
            peso = {"pivot": 4, "ala": 3, "universal": 3, "cierre": 1}
            bolsa = [p for p in campo for _ in range(peso[p["posicion"]])]
            for _ in range(gf):                       # todos los goles del equipo, de sus jugadores
                goleador = R.choice(bolsa)
                stats[goleador["id"]]["g"] += 1
                if R.random() < 0.6:
                    asistente = R.choice([p for p in campo if p is not goleador])
                    stats[asistente["id"]]["a"] += 1
            for jid_, s in stats.items():
                if s["min"] == 0:
                    continue
                participaciones.append(fila(pid, jid_, s["g"], s["a"], s["min"],
                                            1 if R.random() < 0.12 else 0, 1 if R.random() < 0.02 else 0,
                                            R.randint(0, 3)))
    sql.append("INSERT INTO club.partidos (id, equipo_id, fecha, hora, rival, competicion, local_visitante, "
               "goles_favor, goles_contra) OVERRIDING SYSTEM VALUE VALUES\n  " + ",\n  ".join(partidos) + ";")
    sql.append("INSERT INTO club.participaciones (partido_id, jugador_id, goles, asistencias, minutos, "
               "tarjetas_amarillas, tarjetas_rojas, faltas) VALUES\n  " + ",\n  ".join(participaciones) + ";")

    # ---------------------------------------------------------------- usuarios de la demo
    yo = next(j for j in jugadores if j["equipo"] == 2 and j["posicion"] == "pivot")
    usuarios = [("00000001" + LETRAS[1], "Presidencia del club", "presidente", None, None),
                ("00000002" + LETRAS[2], "Dirección deportiva", "directivo", None, None),
                ("00000003" + LETRAS[3], "Carlos Otero Vidal", "entrenador", 3, None),
                ("00000004" + LETRAS[4], f"{yo['nombre']} {yo['apellidos']}", "jugador", None, yo["id"])]
    sql.append("INSERT INTO club.usuarios_app (dni, nombre, rol, tecnico_id, jugador_id) VALUES\n  "
               + ",\n  ".join(fila(*u) for u in usuarios) + ";")

    for tabla in ("equipos", "espacios", "tecnicos", "jugadores", "sesiones", "tareas", "ejercicios",
                  "partidos", "usuarios_app"):
        sql.append(f"SELECT setval(pg_get_serial_sequence('club.{tabla}', 'id'), "
                   f"(SELECT max(id) FROM club.{tabla}));")
    sql.append("COMMIT;")
    return "\n".join(sql) + "\n"


if __name__ == "__main__":
    destino = Path(__file__).with_name("seed_demo.sql")
    destino.write_text(generar(), encoding="utf-8")
    print(f"Escrito {destino}")
