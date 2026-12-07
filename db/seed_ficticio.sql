-- =====================================================================
-- DATOS FICTICIOS DE PRUEBA — no corresponden a personas reales.
-- Úsalos solo en una base de pruebas. Nombres marcados con "(ficticio)".
-- =====================================================================
SET search_path TO club;

INSERT INTO equipos (categoria, temporada, nombre) VALUES
  ('Juvenil', '2026-2027', 'Juvenil A (ficticio)'),
  ('Senior',  '2026-2027', 'Senior (ficticio)');

INSERT INTO espacios (nombre, capacidad, ubicacion) VALUES
  ('Pabellón Prueba 1', 40, 'Calle Ficticia 1'),
  ('Pista exterior Prueba', 20, 'Calle Ficticia 2');

INSERT INTO tecnicos (nombre, apellidos, email) VALUES
  ('Ana (ficticio)',  'Pérez Prueba', 'ana@example.com'),
  ('Luis (ficticio)', 'Gómez Prueba', NULL);

INSERT INTO cuerpo_tecnico VALUES
  (1, 1, 'primer entrenador'),
  (1, 2, 'preparador físico'),
  (2, 2, 'primer entrenador');

INSERT INTO jugadores (nombre, apellidos, dni, fecha_nacimiento, altura_cm, peso_kg) VALUES
  ('Jugador1 (ficticio)', 'Prueba Uno',    NULL,        '2008-03-01', 175, 68),
  ('Jugador2 (ficticio)', 'Prueba Dos',    NULL,        '2008-07-15', NULL, NULL),
  ('Jugador3 (ficticio)', 'Prueba Tres',   NULL,        '2009-01-20', 170, 63),
  ('Jugador4 (ficticio)', 'Prueba Cuatro', '00000000T', '1999-05-05', 182, 80);

INSERT INTO plantilla (equipo_id, jugador_id, dorsal, posicion) VALUES
  (1, 1, 1,  'portero'),
  (1, 2, 7,  'ala'),
  (1, 3, 10, 'pivot'),
  (2, 4, 5,  'cierre');

INSERT INTO sesiones (equipo_id, tecnico_id, espacio_id, fecha, hora, duracion_min, observaciones) VALUES
  (1, 1, 1, '2026-12-01', '18:00', 90, 'Sesión de prueba'),
  (1, 1, 1, '2026-12-03', '18:00', 90, NULL);

INSERT INTO asistencias (sesion_id, equipo_id, jugador_id, tipo) VALUES
  (1, 1, 1, 'asiste'), (1, 1, 2, 'asiste'), (1, 1, 3, 'falta justificada'),
  (2, 1, 1, 'asiste'), (2, 1, 2, 'retraso'), (2, 1, 3, 'asiste');

INSERT INTO ejercicios (nombre, tipo, dificultad, duracion_min) VALUES
  ('Rondo 4x1 (ficticio)', 'técnico-táctico', 2, 10),
  ('Rueda de pases (ficticio)', 'técnico', 1, 8);

INSERT INTO tareas (sesion_id, orden, tipo, duracion_min, objetivo) VALUES
  (1, 1, 'calentamiento', 15, 'Activación'),
  (1, 2, 'principal', 40, 'Conservación del balón');

INSERT INTO tarea_ejercicios VALUES (1, 2, 1), (2, 1, 1);

INSERT INTO partidos (equipo_id, fecha, hora, rival, competicion, local_visitante, goles_favor, goles_contra) VALUES
  (1, '2026-12-06', '12:00', 'Rival Prueba FS', 'Liga (ficticia)', 'local', 4, 2);

INSERT INTO participaciones (partido_id, equipo_id, jugador_id, goles, asistencias, minutos) VALUES
  (1, 1, 2, 2, 1, 30),
  (1, 1, 3, 2, 0, 35);
