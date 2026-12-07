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

INSERT INTO tecnicos (equipo_id, cargo, nombre, apellidos, email) VALUES
  (1, 'primer entrenador', 'Ana (ficticio)',  'Pérez Prueba', 'ana@example.com'),
  (2, 'primer entrenador', 'Luis (ficticio)', 'Gómez Prueba', NULL);

INSERT INTO jugadores (equipo_id, dorsal, posicion, nombre, apellidos, dni, fecha_nacimiento, altura_cm, peso_kg) VALUES
  (1, 1,  'portero', 'Jugador1 (ficticio)', 'Prueba Uno',    NULL,        '2008-03-01', 175, 68),
  (1, 7,  'ala',     'Jugador2 (ficticio)', 'Prueba Dos',    NULL,        '2008-07-15', NULL, NULL),
  (1, 10, 'pivot',   'Jugador3 (ficticio)', 'Prueba Tres',   NULL,        '2009-01-20', 170, 63),
  (2, 5,  'cierre',  'Jugador4 (ficticio)', 'Prueba Cuatro', '00000000T', '1999-05-05', 182, 80);

INSERT INTO sesiones (equipo_id, tecnico_id, espacio_id, fecha, hora, duracion_min, observaciones) VALUES
  (1, 1, 1, '2026-12-01', '18:00', 90, 'Sesión de prueba'),
  (1, 1, 1, '2026-12-03', '18:00', 90, NULL);

INSERT INTO asistencias (sesion_id, jugador_id, tipo) VALUES
  (1, 1, 'asiste'), (1, 2, 'asiste'), (1, 3, 'falta justificada'),
  (2, 1, 'asiste'), (2, 2, 'retraso'), (2, 3, 'asiste');

INSERT INTO tareas (sesion_id, orden, tipo, duracion_min, objetivo) VALUES
  (1, 1, 'calentamiento', 15, 'Activación'),
  (1, 2, 'principal', 40, 'Conservación del balón');

INSERT INTO ejercicios (tarea_id, orden, nombre, tipo, dificultad, duracion_min) VALUES
  (1, 1, 'Rueda de pases (ficticio)', 'técnico', 1, 8),
  (2, 1, 'Rondo 4x1 (ficticio)', 'técnico-táctico', 2, 10);

INSERT INTO partidos (equipo_id, fecha, hora, rival, competicion, local_visitante, goles_favor, goles_contra) VALUES
  (1, '2026-12-06', '12:00', 'Rival Prueba FS', 'Liga (ficticia)', 'local', 4, 2);

INSERT INTO participaciones (partido_id, jugador_id, goles, asistencias, minutos) VALUES
  (1, 2, 2, 1, 30),
  (1, 3, 2, 0, 35);

-- Usuarios de demostración (DNI ficticios con letra válida)
INSERT INTO usuarios_app (dni, nombre, rol, tecnico_id, jugador_id) VALUES
  ('76290154M', 'Presidencia (ficticio)', 'presidente', NULL, NULL),
  ('53418209L', 'Directiva (ficticio)',   'directivo',  NULL, NULL),
  ('32145876H', 'Ana (ficticio) Pérez Prueba', 'entrenador', 1, NULL),
  ('45126378X', 'Jugador2 (ficticio) Prueba Dos', 'jugador', NULL, 2);
