from club.plan import (avisos_duracion, ruta_imagen, ruta_valida, validar_ejercicio, validar_imagen,
                       validar_tarea)


def test_tarea():
    datos, errores = validar_tarea("Táctica", 20, "  Salida  de presión ")
    assert errores == [] and datos["objetivo"] == "Salida de presión"
    _, errores = validar_tarea("", 400, None)
    assert len(errores) == 2


def test_ejercicio_vacios_quedan_desconocidos():
    datos, errores = validar_ejercicio({"nombre": "Rondo 4x1 (ficticio)", "dificultad": 2})
    assert errores == [] and datos["descripcion"] is None and datos["duracion_min"] is None


def test_ejercicio_errores():
    _, errores = validar_ejercicio({"nombre": " ", "dificultad": 7, "duracion_min": 0})
    assert len(errores) == 3


def test_avisos_duracion():
    tareas = [{"id": 1, "orden": 1, "tipo": "Calentamiento", "duracion_min": 15},
              {"id": 2, "orden": 2, "tipo": "Táctica", "duracion_min": 80}]
    ejercicios = [{"tarea_id": 1, "duracion_min": 10}, {"tarea_id": 1, "duracion_min": 10}]
    avisos = avisos_duracion(90, tareas, ejercicios)
    assert any("suman 95 min" in a for a in avisos) and any("ejercicios suman 20" in a for a in avisos)


def test_imagen():
    assert validar_imagen("pizarra.PNG", 1000) == ("image/png", None)
    assert validar_imagen("foto.jpeg", 1000)[0] == "image/jpeg"
    assert validar_imagen("doc.pdf", 10)[1]
    assert "2 MB" in validar_imagen("grande.jpg", 3 * 1024 * 1024)[1]


def test_ruta_imagen_segura():
    ruta = ruta_imagen(1, 7, "Pizarra de Juan Pérez.JPEG")
    assert ruta_valida(ruta) and ruta.startswith("equipo-1/ejercicio-7/") and ruta.endswith(".jpg")
    assert "Juan" not in ruta
    assert not ruta_valida("../otro/archivo.png") and not ruta_valida("equipo-1/x.png")
