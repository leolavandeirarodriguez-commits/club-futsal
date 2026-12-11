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
    # ---------------------------------------------------------------- fase 3: partidos
    "partidos": """
        SELECT p.id, p.fecha, p.hora, p.rival, p.competicion, p.local_visitante,
               p.goles_favor, p.goles_contra,
               CASE WHEN p.goles_favor IS NULL THEN NULL
                    WHEN p.goles_favor > p.goles_contra THEN 'G'
                    WHEN p.goles_favor = p.goles_contra THEN 'E' ELSE 'P' END AS resultado,
               (SELECT count(*) FROM club.participaciones x WHERE x.partido_id = p.id) AS jugadores
        FROM club.partidos p WHERE p.equipo_id = :equipo_id
        ORDER BY p.fecha DESC, p.hora DESC NULLS LAST""",
    "crear_partido": """
        INSERT INTO club.partidos (equipo_id, fecha, hora, rival, competicion, local_visitante)
        VALUES (:equipo_id, :fecha, :hora, :rival, :competicion, :local_visitante)
        ON CONFLICT (equipo_id, fecha, rival) DO NOTHING
        RETURNING id""",
    "guardar_resultado": """
        UPDATE club.partidos SET goles_favor = :goles_favor, goles_contra = :goles_contra
        WHERE id = :partido_id AND equipo_id = :equipo_id RETURNING id""",
    # Hoja del partido: todos los jugadores del equipo, con lo ya apuntado
    "hoja_partido": """
        SELECT j.id AS jugador_id, j.dorsal,
               j.nombre || coalesce(' ' || j.apellidos, '') AS jugador,
               (x.partido_id IS NOT NULL) AS jugo,
               coalesce(x.goles, 0) AS goles, coalesce(x.asistencias, 0) AS asistencias, x.minutos,
               coalesce(x.tarjetas_amarillas, 0) AS tarjetas_amarillas,
               coalesce(x.tarjetas_rojas, 0) AS tarjetas_rojas, coalesce(x.faltas, 0) AS faltas
        FROM club.partidos p
        JOIN club.jugadores j ON j.equipo_id = p.equipo_id
        LEFT JOIN club.participaciones x ON x.partido_id = p.id AND x.jugador_id = j.id
        WHERE p.id = :partido_id
        ORDER BY j.dorsal NULLS LAST, j.apellidos, j.nombre""",
    "guardar_participacion": """
        INSERT INTO club.participaciones (partido_id, jugador_id, goles, asistencias, minutos,
                                          tarjetas_amarillas, tarjetas_rojas, faltas)
        VALUES (:partido_id, :jugador_id, :goles, :asistencias, :minutos,
                :tarjetas_amarillas, :tarjetas_rojas, :faltas)
        ON CONFLICT (partido_id, jugador_id) DO UPDATE SET
            goles = EXCLUDED.goles, asistencias = EXCLUDED.asistencias, minutos = EXCLUDED.minutos,
            tarjetas_amarillas = EXCLUDED.tarjetas_amarillas,
            tarjetas_rojas = EXCLUDED.tarjetas_rojas, faltas = EXCLUDED.faltas""",
    # Desmarcar «Jugó» quita a ese jugador de la hoja de ESE partido
    "quitar_participacion": """
        DELETE FROM club.participaciones WHERE partido_id = :partido_id AND jugador_id = :jugador_id""",
    "estadisticas_temporada": """
        SELECT j.id AS jugador_id, j.dorsal,
               j.nombre || coalesce(' ' || j.apellidos, '') AS jugador,
               count(x.partido_id) AS partidos,
               coalesce(sum(x.goles), 0) AS goles, coalesce(sum(x.asistencias), 0) AS asistencias,
               coalesce(sum(x.minutos), 0) AS minutos,
               coalesce(sum(x.tarjetas_amarillas), 0) AS amarillas,
               coalesce(sum(x.tarjetas_rojas), 0) AS rojas, coalesce(sum(x.faltas), 0) AS faltas
        FROM club.jugadores j
        LEFT JOIN club.participaciones x ON x.jugador_id = j.id
        WHERE j.equipo_id = :equipo_id
        GROUP BY j.id, j.dorsal, j.nombre, j.apellidos
        ORDER BY goles DESC, asistencias DESC, j.dorsal NULLS LAST""",
    "balance_partidos": """
        SELECT count(*) FILTER (WHERE goles_favor > goles_contra) AS ganados,
               count(*) FILTER (WHERE goles_favor = goles_contra) AS empatados,
               count(*) FILTER (WHERE goles_favor < goles_contra) AS perdidos,
               coalesce(sum(goles_favor), 0) AS goles_favor, coalesce(sum(goles_contra), 0) AS goles_contra
        FROM club.partidos WHERE equipo_id = :equipo_id AND goles_favor IS NOT NULL""",
    "proximo_partido": """
        SELECT id, fecha, hora, rival, competicion, local_visitante FROM club.partidos
        WHERE equipo_id = :equipo_id AND goles_favor IS NULL AND fecha >= :hoy
        ORDER BY fecha, hora NULLS LAST LIMIT 1""",
    "ultimos_resultados": """
        SELECT fecha, rival, local_visitante, goles_favor, goles_contra FROM club.partidos
        WHERE equipo_id = :equipo_id AND goles_favor IS NOT NULL
        ORDER BY fecha DESC LIMIT 3""",
    "ficha_partidos": """
        SELECT count(*) AS partidos, coalesce(sum(goles), 0) AS goles,
               coalesce(sum(asistencias), 0) AS asistencias, coalesce(sum(minutos), 0) AS minutos
        FROM club.participaciones WHERE jugador_id = :jugador_id""",
    # ---------------------------------------------------------------- fase 4: plan de sesión
    "sesion_detalle": """
        SELECT s.id, s.equipo_id, s.fecha, s.hora, s.duracion_min, s.observaciones,
               t.nombre || coalesce(' ' || t.apellidos, '') AS tecnico, t.cargo,
               e.nombre AS espacio, e.ubicacion, e.capacidad
        FROM club.sesiones s
        LEFT JOIN club.tecnicos t ON t.id = s.tecnico_id
        LEFT JOIN club.espacios e ON e.id = s.espacio_id
        WHERE s.id = :sesion_id""",
    "tareas_sesion": """
        SELECT id, orden, tipo, duracion_min, objetivo FROM club.tareas
        WHERE sesion_id = :sesion_id ORDER BY orden""",
    "ejercicios_sesion": """
        SELECT e.id, e.tarea_id, e.orden, e.nombre, e.tipo, e.descripcion, e.duracion_min,
               e.dificultad, e.material, e.objetivo, e.imagen_path
        FROM club.ejercicios e JOIN club.tareas t ON t.id = e.tarea_id
        WHERE t.sesion_id = :sesion_id ORDER BY t.orden, e.orden""",
    # Las escrituras comprueban en SQL que la sesión es del equipo indicado
    "crear_tarea": """
        INSERT INTO club.tareas (sesion_id, orden, tipo, duracion_min, objetivo)
        SELECT s.id, coalesce((SELECT max(orden) FROM club.tareas WHERE sesion_id = s.id), 0) + 1,
               :tipo, :duracion_min, :objetivo
        FROM club.sesiones s WHERE s.id = :sesion_id AND s.equipo_id = :equipo_id
        RETURNING id""",
    "crear_ejercicio": """
        INSERT INTO club.ejercicios (tarea_id, orden, nombre, tipo, descripcion, duracion_min,
                                     dificultad, material, objetivo)
        SELECT t.id, coalesce((SELECT max(orden) FROM club.ejercicios WHERE tarea_id = t.id), 0) + 1,
               :nombre, :tipo, :descripcion, :duracion_min, :dificultad, :material, :objetivo
        FROM club.tareas t JOIN club.sesiones s ON s.id = t.sesion_id
        WHERE t.id = :tarea_id AND s.equipo_id = :equipo_id
        RETURNING id""",
    "imagen_actual": """
        SELECT e.imagen_path FROM club.ejercicios e
        JOIN club.tareas t ON t.id = e.tarea_id JOIN club.sesiones s ON s.id = t.sesion_id
        WHERE e.id = :ejercicio_id AND s.equipo_id = :equipo_id""",
    "poner_imagen": """
        UPDATE club.ejercicios e SET imagen_path = :imagen_path
        FROM club.tareas t JOIN club.sesiones s ON s.id = t.sesion_id
        WHERE e.id = :ejercicio_id AND t.id = e.tarea_id AND s.equipo_id = :equipo_id
        RETURNING e.id""",
    "borrar_ejercicio": """
        DELETE FROM club.ejercicios e USING club.tareas t, club.sesiones s
        WHERE e.id = :ejercicio_id AND t.id = e.tarea_id AND s.id = t.sesion_id
          AND s.equipo_id = :equipo_id
        RETURNING e.imagen_path""",
    "imagenes_tarea": """
        SELECT e.imagen_path FROM club.ejercicios e WHERE e.tarea_id = :tarea_id AND e.imagen_path IS NOT NULL""",
    "aparcar_orden_tareas": """
        UPDATE club.tareas t SET orden = t.orden + 1000 FROM club.sesiones s
        WHERE t.sesion_id = :sesion_id AND s.id = t.sesion_id AND s.equipo_id = :equipo_id""",
    "poner_orden_tarea": """
        UPDATE club.tareas SET orden = :orden WHERE id = :tarea_id AND sesion_id = :sesion_id
        RETURNING id""",
    "borrar_tarea": """
        DELETE FROM club.tareas t USING club.sesiones s
        WHERE t.id = :tarea_id AND s.id = t.sesion_id AND s.equipo_id = :equipo_id
        RETURNING t.id""",
}
