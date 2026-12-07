-- Pruebas de restricciones: cada sentencia DEBE fallar (10 errores esperados).
SET search_path TO club;

-- 1. Asistencia de un jugador de otro equipo (jugador 4 es del Senior)
INSERT INTO asistencias VALUES (1, 4, 'asiste');
-- 2. Estadística de partido de un jugador de otro equipo
INSERT INTO participaciones (partido_id, jugador_id) VALUES (1, 4);
-- 3. Dorsal repetido en el mismo equipo
INSERT INTO jugadores (equipo_id, dorsal, nombre) VALUES (1, 7, 'X (ficticio)');
-- 4. Misma sesión duplicada (reintento de importación)
INSERT INTO sesiones (equipo_id, fecha, hora) VALUES (1, '2026-12-01', '18:00');
-- 5. Resultado a medias (goles a favor sin goles en contra)
INSERT INTO partidos (equipo_id, fecha, rival, local_visitante, goles_favor) VALUES (1, '2026-12-13', 'Otro', 'local', 3);
-- 6. DNI con formato inválido
INSERT INTO jugadores (equipo_id, nombre, dni) VALUES (1, 'Y (ficticio)', '1234');
-- 7. Tipo de asistencia no permitido
INSERT INTO asistencias VALUES (2, 1, 'quizás');
-- 8. Borrar un jugador con historial
DELETE FROM jugadores WHERE id = 1;
-- 9. Jugador sin equipo
INSERT INTO jugadores (nombre) VALUES ('Z (ficticio)');
-- 10. Ejercicio sin tarea
INSERT INTO ejercicios (nombre) VALUES ('Suelto (ficticio)');
