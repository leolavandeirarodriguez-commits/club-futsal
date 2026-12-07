-- Pruebas de restricciones: cada bloque DEBE fallar. Se ejecuta con
-- ON_ERROR_STOP desactivado y se cuentan los errores esperados.
SET search_path TO club;

-- 1. Asistencia de un jugador que no es de la plantilla del equipo (jugador 4 es del Senior)
INSERT INTO asistencias VALUES (1, 1, 4, 'asiste');
-- 2. Asistencia indicando un equipo distinto al de la sesión
INSERT INTO asistencias VALUES (1, 2, 4, 'asiste');
-- 3. Dorsal repetido en el mismo equipo
INSERT INTO jugadores (nombre) VALUES ('X (ficticio)');
INSERT INTO plantilla VALUES (1, 5, 7, 'ala');
-- 4. Misma sesión duplicada (reintento de importación)
INSERT INTO sesiones (equipo_id, fecha, hora) VALUES (1, '2026-12-01', '18:00');
-- 5. Resultado a medias (goles a favor sin goles en contra)
INSERT INTO partidos (equipo_id, fecha, rival, local_visitante, goles_favor) VALUES (1, '2026-12-13', 'Otro', 'local', 3);
-- 6. DNI con formato inválido
INSERT INTO jugadores (nombre, dni) VALUES ('Y (ficticio)', '1234');
-- 7. Tipo de asistencia no permitido
INSERT INTO asistencias VALUES (2, 1, 1, 'quizás');
-- 8. Borrar un jugador con historial
DELETE FROM jugadores WHERE id = 1;
-- 9. Temporada mal escrita
INSERT INTO equipos (categoria, temporada) VALUES ('Cadete', '26/27');
-- 10. Dos rojas
INSERT INTO participaciones (partido_id, equipo_id, jugador_id, tarjetas_rojas) VALUES (1, 1, 1, 2);
