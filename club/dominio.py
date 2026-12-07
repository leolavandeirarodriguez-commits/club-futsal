"""Valores permitidos y reglas de negocio compartidas (deben coincidir con db/schema.sql)."""

POSICIONES = ["portero", "cierre", "ala", "pivot", "universal"]

TIPOS_ASISTENCIA = ["asiste", "retraso", "falta justificada", "falta injustificada", "lesionado"]
TIPOS_PRESENTE = {"asiste", "retraso"}

DISPONIBILIDAD = ["disponible", "lesionado", "enfermo", "sancionado", "baja"]

CARGOS = ["primer entrenador", "segundo entrenador", "preparador físico",
          "entrenador de porteros", "delegado", "otro"]

# Columnas que acepta la importación de jugadores. La clave es el nombre interno;
# los valores son los encabezados equivalentes que puede traer un Excel.
COLUMNAS_JUGADOR = {
    "nombre": ["nombre", "name"],
    "apellidos": ["apellidos", "apellido", "apellido(s)"],
    "dni": ["dni", "nie", "dni/nie", "documento"],
    "fecha_nacimiento": ["fecha nacimiento", "fecha de nacimiento", "nacimiento", "f. nacimiento", "fecha_nacimiento"],
    "dorsal": ["dorsal", "numero", "número", "nº", "n.º"],
    "posicion": ["posicion", "posición", "demarcacion", "demarcación"],
    "altura_cm": ["altura", "altura (cm)", "altura cm", "altura_cm", "estatura"],
    "peso_kg": ["peso", "peso (kg)", "peso kg", "peso_kg"],
    "telefono": ["telefono", "teléfono", "movil", "móvil", "tlf"],
    "email": ["email", "e-mail", "correo", "correo electronico", "correo electrónico"],
    "disponibilidad": ["disponibilidad", "estado"],
}

SINONIMOS_POSICION = {
    "portero": "portero", "porteros": "portero", "guardameta": "portero", "pt": "portero",
    "cierre": "cierre", "defensa": "cierre",
    "ala": "ala", "alas": "ala", "ala izquierdo": "ala", "ala derecho": "ala",
    "pivot": "pivot", "pivote": "pivot",
    "universal": "universal",
}
