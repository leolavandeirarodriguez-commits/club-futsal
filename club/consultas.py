"""Texto SQL de la aplicación (sin dependencias, para poder probarlo aparte).

Parámetros con la forma :nombre. Tablas siempre con su esquema (club.).
"""

SQL = {
    "equipos": """
        SELECT id, categoria, temporada, nombre,
               coalesce(nombre, categoria) || ' · ' || temporada AS etiqueta
        FROM club.equipos ORDER BY temporada DESC, categoria, nombre""",
    "crear_equipo": """
        INSERT INTO club.equipos (categoria, temporada, nombre)
        VALUES (:categoria, :temporada, :nombre) RETURNING id""",
    "espacios": "SELECT id, nombre, capacidad, ubicacion FROM club.espacios ORDER BY nombre",
    "crear_espacio": """
        INSERT INTO club.espacios (nombre, capacidad, ubicacion)
        VALUES (:nombre, :capacidad, :ubicacion) RETURNING id""",
    "tecnicos": """
        SELECT id, nombre, apellidos, cargo,
               nombre || coalesce(' ' || apellidos, '') AS nombre_completo
        FROM club.tecnicos WHERE equipo_id = :equipo_id
        ORDER BY (cargo = 'primer entrenador') DESC NULLS LAST, nombre""",
    "crear_tecnico": """
        INSERT INTO club.tecnicos (equipo_id, cargo, nombre, apellidos, telefono, email)
        VALUES (:equipo_id, :cargo, :nombre, :apellidos, :telefono, :email) RETURNING id""",
    "jugadores": """
        SELECT id, dorsal, nombre, apellidos, posicion, fecha_nacimiento, dni,
               altura_cm, peso_kg, telefono, email, disponibilidad, estado_ficha
        FROM club.jugadores WHERE equipo_id = :equipo_id
        ORDER BY dorsal NULLS LAST, apellidos, nombre""",
    "jugadores_para_comparar": """
        SELECT id, equipo_id, nombre, apellidos, dni, fecha_nacimiento, dorsal
        FROM club.jugadores""",
    "crear_jugador": """
        INSERT INTO club.jugadores (equipo_id, dorsal, posicion, nombre, apellidos, dni,
            fecha_nacimiento, altura_cm, peso_kg, telefono, email, disponibilidad)
        VALUES (:equipo_id, :dorsal, :posicion, :nombre, :apellidos, :dni,
            :fecha_nacimiento, :altura_cm, :peso_kg, :telefono, :email, :disponibilidad)
        RETURNING id""",
    "sesiones": """
        SELECT s.id, s.fecha, s.hora, s.duracion_min, s.observaciones,
               t.nombre || coalesce(' ' || t.apellidos, '') AS tecnico,
               e.nombre AS espacio,
               (SELECT count(*) FROM club.asistencias a WHERE a.sesion_id = s.id) AS registrados
        FROM club.sesiones s
        LEFT JOIN club.tecnicos t ON t.id = s.tecnico_id
        LEFT JOIN club.espacios e ON e.id = s.espacio_id
        WHERE s.equipo_id = :equipo_id
        ORDER BY s.fecha DESC, s.hora DESC""",
    "crear_sesion": """
        INSERT INTO club.sesiones (equipo_id, tecnico_id, espacio_id, fecha, hora, duracion_min, observaciones)
        VALUES (:equipo_id, :tecnico_id, :espacio_id, :fecha, :hora, :duracion_min, :observaciones)
        ON CONFLICT (equipo_id, fecha, hora) DO NOTHING
        RETURNING id""",
    # Lista para pasar asistencia: todos los jugadores del equipo de la sesión,
    # con lo ya registrado (o NULL si aún no se ha registrado).
    "lista_asistencia": """
        SELECT j.id AS jugador_id, j.dorsal,
               j.nombre || coalesce(' ' || j.apellidos, '') AS jugador,
               j.disponibilidad, a.tipo
        FROM club.sesiones s
        JOIN club.jugadores j ON j.equipo_id = s.equipo_id
        LEFT JOIN club.asistencias a ON a.sesion_id = s.id AND a.jugador_id = j.id
        WHERE s.id = :sesion_id
        ORDER BY j.dorsal NULLS LAST, j.apellidos, j.nombre""",
    # Guardar es idempotente: repetir el guardado actualiza, no duplica.
    "guardar_asistencia": """
        INSERT INTO club.asistencias (sesion_id, jugador_id, tipo)
        VALUES (:sesion_id, :jugador_id, :tipo)
        ON CONFLICT (sesion_id, jugador_id) DO UPDATE SET tipo = EXCLUDED.tipo""",
    "resumen_asistencia": """
        SELECT jugador_id, dorsal, jugador, sesiones_registradas, presentes, porcentaje_asistencia
        FROM club.v_asistencia_jugador WHERE equipo_id = :equipo_id
        ORDER BY dorsal NULLS LAST, jugador""",
    "asistencia_por_sesion": """
        SELECT s.fecha, s.hora,
               count(a.jugador_id) AS registrados,
               count(*) FILTER (WHERE a.tipo IN ('asiste','retraso')) AS presentes
        FROM club.sesiones s
        LEFT JOIN club.asistencias a ON a.sesion_id = s.id
        WHERE s.equipo_id = :equipo_id
        GROUP BY s.id, s.fecha, s.hora
        ORDER BY s.fecha, s.hora""",
    "contadores": """
        SELECT (SELECT count(*) FROM club.equipos)   AS equipos,
               (SELECT count(*) FROM club.jugadores) AS jugadores,
               (SELECT count(*) FROM club.sesiones)  AS sesiones,
               (SELECT count(*) FROM club.asistencias) AS asistencias""",
    # ---------------------------------------------------------------- fase 2
    # Acceso: el cargo elegido debe coincidir con el del DNI
    "acceso": """
        SELECT u.rol, u.nombre, u.activo, u.jugador_id,
               coalesce(t.equipo_id, j.equipo_id) AS equipo_id
        FROM club.usuarios_app u
        LEFT JOIN club.tecnicos t ON t.id = u.tecnico_id
        LEFT JOIN club.jugadores j ON j.id = u.jugador_id
        WHERE u.dni = :dni AND u.rol = :rol""",
    "usuarios": """
        SELECT u.id, u.dni, u.nombre, u.rol, u.activo,
               t.nombre || coalesce(' ' || t.apellidos, '') AS tecnico,
               j.nombre || coalesce(' ' || j.apellidos, '') AS jugador
        FROM club.usuarios_app u
        LEFT JOIN club.tecnicos t ON t.id = u.tecnico_id
        LEFT JOIN club.jugadores j ON j.id = u.jugador_id
        ORDER BY u.rol, u.nombre""",
    "crear_usuario": """
        INSERT INTO club.usuarios_app (dni, nombre, rol, tecnico_id, jugador_id)
        VALUES (:dni, :nombre, :rol, :tecnico_id, :jugador_id) RETURNING id""",
    "cambiar_disponibilidad": """
        UPDATE club.jugadores SET disponibilidad = :disponibilidad
        WHERE id = :jugador_id AND equipo_id = :equipo_id RETURNING id""",
    "equipos_resumen": """
        SELECT e.id, e.categoria, e.temporada, e.nombre,
               coalesce(e.nombre, e.categoria) || ' · ' || e.temporada AS etiqueta,
               (SELECT count(*) FROM club.jugadores j WHERE j.equipo_id = e.id) AS jugadores,
               (SELECT count(*) FROM club.jugadores j WHERE j.equipo_id = e.id
                  AND j.disponibilidad = 'disponible') AS disponibles,
               (SELECT count(*) FROM club.tecnicos t WHERE t.equipo_id = e.id) AS tecnicos
        FROM club.equipos e ORDER BY e.temporada DESC, e.categoria, e.nombre""",
    "proxima_sesion": """
        SELECT s.id, s.fecha, s.hora, s.duracion_min, e.nombre AS espacio,
               (SELECT count(*) FROM club.tareas ta WHERE ta.sesion_id = s.id) AS tareas
        FROM club.sesiones s LEFT JOIN club.espacios e ON e.id = s.espacio_id
        WHERE s.equipo_id = :equipo_id AND s.fecha >= :hoy
        ORDER BY s.fecha, s.hora LIMIT 1""",
    "resumen_club": """
        SELECT (SELECT count(*) FROM club.equipos)   AS equipos,
               (SELECT count(*) FROM club.jugadores) AS jugadores,
               (SELECT count(*) FROM club.tecnicos)  AS tecnicos,
               (SELECT count(*) FROM club.jugadores WHERE disponibilidad <> 'disponible') AS bajas,
               (SELECT count(*) FROM club.sesiones WHERE fecha BETWEEN :desde AND :hasta) AS sesiones_semana,
               (SELECT round(100.0 * count(*) FILTER (WHERE tipo IN ('asiste','retraso'))
                       / nullif(count(*), 0), 0) FROM club.asistencias) AS asistencia_media""",
    "ficha_asistencia": """
        SELECT sesiones_registradas, presentes, porcentaje_asistencia
        FROM club.v_asistencia_jugador WHERE jugador_id = :jugador_id""",
}
