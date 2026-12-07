"""Lectura, validación y clasificación de archivos de jugadores.

Funciones puras (sin base de datos ni Streamlit) para poder probarlas.

Flujo:  leer_archivo -> normalizar_columnas -> validar -> clasificar
Resultado: filas nuevas (se pueden guardar), coincidencias claras (ya están; se
omiten, así reintentar no duplica), dudosas (revisión individual) y errores.
"""
from __future__ import annotations

import io
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime

import pandas as pd

from club.dominio import COLUMNAS_JUGADOR, DISPONIBILIDAD, SINONIMOS_POSICION

LETRAS_DNI = "TRWAGMYFPDXBNJZSQVHLCKE"
RE_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


# --------------------------------------------------------------------------
# Utilidades de texto
# --------------------------------------------------------------------------
def sin_acentos(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")


def clave_texto(texto) -> str:
    """Forma comparable de un nombre: minúsculas, sin acentos ni espacios extra."""
    if texto is None:
        return ""
    return " ".join(sin_acentos(str(texto)).lower().split())


def _vacio(valor) -> bool:
    if valor is None:
        return True
    if isinstance(valor, float) and pd.isna(valor):
        return True
    try:
        if pd.isna(valor) is True:
            return True
    except (TypeError, ValueError):
        pass
    return isinstance(valor, str) and valor.strip() == ""


# --------------------------------------------------------------------------
# Lectura
# --------------------------------------------------------------------------
def leer_archivo(contenido: bytes, nombre_archivo: str) -> pd.DataFrame:
    """Lee un .xlsx o .csv. Todo como texto para no perder ceros ni formatos."""
    nombre = nombre_archivo.lower()
    if nombre.endswith((".xlsx", ".xlsm")):
        df = pd.read_excel(io.BytesIO(contenido), dtype=object)
    elif nombre.endswith(".csv"):
        texto = None
        for codificacion in ("utf-8-sig", "latin-1"):
            try:
                texto = contenido.decode(codificacion)
                break
            except UnicodeDecodeError:
                continue
        df = pd.read_csv(io.StringIO(texto), sep=None, engine="python", dtype=str)
    else:
        raise ValueError("Formato no admitido. Usa un archivo .xlsx o .csv.")
    return df.dropna(how="all")


def normalizar_columnas(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """Renombra encabezados a los nombres internos. Devuelve (df, columnas_ignoradas)."""
    equivalencias = {clave_texto(alias): interno
                     for interno, alias_lista in COLUMNAS_JUGADOR.items()
                     for alias in alias_lista}
    renombrar, ignoradas = {}, []
    for col in df.columns:
        interno = equivalencias.get(clave_texto(col))
        if interno and interno not in renombrar.values():
            renombrar[col] = interno
        else:
            ignoradas.append(str(col))
    return df.rename(columns=renombrar)[list(renombrar.values())], ignoradas


# --------------------------------------------------------------------------
# Validación de cada campo
# --------------------------------------------------------------------------
def normalizar_dni(valor) -> tuple[str | None, str | None]:
    """Devuelve (dni_normalizado, error)."""
    if _vacio(valor):
        return None, None
    dni = re.sub(r"[\s.\-]", "", str(valor)).upper()
    if not re.fullmatch(r"[0-9XYZ][0-9]{7}[A-Z]", dni):
        return None, f"DNI/NIE «{valor}» no tiene formato válido (8 cifras y letra, o X/Y/Z + 7 cifras y letra)"
    cifras = str("XYZ".index(dni[0])) + dni[1:8] if dni[0] in "XYZ" else dni[:8]
    numero = int(cifras)
    if LETRAS_DNI[numero % 23] != dni[8]:
        return None, f"DNI/NIE «{valor}»: la letra no corresponde al número"
    return dni, None


def normalizar_fecha(valor) -> tuple[date | None, str | None]:
    if _vacio(valor):
        return None, None
    if isinstance(valor, datetime):
        resultado = valor.date()
    elif isinstance(valor, date):
        resultado = valor
    else:
        texto = str(valor).strip()
        resultado = None
        for formato in ("%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d", "%d/%m/%y", "%Y-%m-%d %H:%M:%S"):
            try:
                resultado = datetime.strptime(texto, formato).date()
                break
            except ValueError:
                continue
        if resultado is None:
            return None, f"Fecha de nacimiento «{valor}» no reconocida (usa dd/mm/aaaa)"
    if not (date(1920, 1, 2) <= resultado <= date.today()):
        return None, f"Fecha de nacimiento {resultado:%d/%m/%Y} fuera de rango"
    return resultado, None


def _numero(valor):
    if _vacio(valor):
        return None
    return float(str(valor).replace(",", ".").strip())


def validar_fila(datos: dict) -> tuple[dict, list[str], list[str]]:
    """Valida una fila. Devuelve (datos_limpios, errores, avisos)."""
    limpio, errores, avisos = {}, [], []

    nombre = None if _vacio(datos.get("nombre")) else " ".join(str(datos["nombre"]).split())
    if not nombre:
        errores.append("Falta el nombre (obligatorio)")
    limpio["nombre"] = nombre
    limpio["apellidos"] = None if _vacio(datos.get("apellidos")) else " ".join(str(datos["apellidos"]).split())

    limpio["dni"], err = normalizar_dni(datos.get("dni"))
    if err:
        errores.append(err)

    limpio["fecha_nacimiento"], err = normalizar_fecha(datos.get("fecha_nacimiento"))
    if err:
        errores.append(err)

    # Dorsal
    limpio["dorsal"] = None
    if not _vacio(datos.get("dorsal")):
        try:
            d = _numero(datos["dorsal"])
            if d != int(d) or not 1 <= d <= 99:
                raise ValueError
            limpio["dorsal"] = int(d)
        except ValueError:
            errores.append(f"Dorsal «{datos['dorsal']}» no válido (número entero de 1 a 99)")

    # Posición
    limpio["posicion"] = None
    if not _vacio(datos.get("posicion")):
        pos = SINONIMOS_POSICION.get(clave_texto(datos["posicion"]))
        if pos:
            limpio["posicion"] = pos
        else:
            errores.append(f"Posición «{datos['posicion']}» no reconocida (portero, cierre, ala, pívot o universal)")

    # Altura y peso
    limpio["altura_cm"] = None
    if not _vacio(datos.get("altura_cm")):
        try:
            a = _numero(datos["altura_cm"])
            if 1.0 <= a <= 2.5:
                avisos.append(f"Altura {a} interpretada como metros → {round(a * 100, 1)} cm")
                a = round(a * 100, 1)
            if not 80 <= a <= 250:
                raise ValueError
            limpio["altura_cm"] = a
        except ValueError:
            errores.append(f"Altura «{datos['altura_cm']}» no válida (en cm, entre 80 y 250)")

    limpio["peso_kg"] = None
    if not _vacio(datos.get("peso_kg")):
        try:
            p = _numero(datos["peso_kg"])
            if not 15 <= p <= 200:
                raise ValueError
            limpio["peso_kg"] = p
        except ValueError:
            errores.append(f"Peso «{datos['peso_kg']}» no válido (en kg, entre 15 y 200)")

    limpio["telefono"] = None if _vacio(datos.get("telefono")) else str(datos["telefono"]).strip()

    limpio["email"] = None
    if not _vacio(datos.get("email")):
        email = str(datos["email"]).strip().lower()
        if RE_EMAIL.match(email):
            limpio["email"] = email
        else:
            errores.append(f"Email «{datos['email']}» no válido")

    limpio["disponibilidad"] = "disponible"
    if not _vacio(datos.get("disponibilidad")):
        disp = clave_texto(datos["disponibilidad"])
        if disp in DISPONIBILIDAD:
            limpio["disponibilidad"] = disp
        else:
            errores.append(f"Disponibilidad «{datos['disponibilidad']}» no válida ({', '.join(DISPONIBILIDAD)})")

    return limpio, errores, avisos


# --------------------------------------------------------------------------
# Validación del archivo completo
# --------------------------------------------------------------------------
@dataclass
class FilaImportada:
    fila: int                     # número de fila tal como se ve en Excel
    datos: dict
    errores: list[str] = field(default_factory=list)
    avisos: list[str] = field(default_factory=list)
    estado: str = ""              # nuevo | ya_existe | dudoso | error
    motivo: str = ""
    jugador_existente_id: int | None = None

    @property
    def descripcion(self) -> str:
        return " ".join(x for x in (self.datos.get("nombre"), self.datos.get("apellidos")) if x) or "(sin nombre)"


def validar(df: pd.DataFrame) -> list[FilaImportada]:
    filas = []
    for posicion, (_, registro) in enumerate(df.iterrows()):
        datos, errores, avisos = validar_fila(registro.to_dict())
        filas.append(FilaImportada(fila=posicion + 2, datos=datos, errores=errores, avisos=avisos))

    # Repetidos dentro del propio archivo
    for campo, etiqueta in (("dorsal", "dorsal"), ("dni", "DNI")):
        vistos: dict = {}
        for f in filas:
            valor = f.datos.get(campo)
            if valor is not None:
                vistos.setdefault(valor, []).append(f.fila)
        for valor, lista in vistos.items():
            if len(lista) > 1:
                for f in filas:
                    if f.datos.get(campo) == valor:
                        otras = ", ".join(str(n) for n in lista if n != f.fila)
                        f.errores.append(f"{etiqueta} {valor} repetido en el archivo (filas {otras})")
    for f in filas:
        if f.errores:
            f.estado = "error"
    return filas


# --------------------------------------------------------------------------
# Comparación con los jugadores ya guardados
# --------------------------------------------------------------------------
def clasificar(filas: list[FilaImportada], equipo_id: int, existentes: list[dict]) -> list[FilaImportada]:
    """Marca cada fila sin errores como nuevo, ya_existe o dudoso.

    `existentes`: jugadores de la base (todos los equipos) con id, equipo_id,
    nombre, apellidos, dni, fecha_nacimiento y dorsal.
    Nunca fusiona por parecido: solo es «ya_existe» con DNI igual, o con nombre,
    apellidos y fecha de nacimiento idénticos en el mismo equipo.
    """
    por_dni = {e["dni"]: e for e in existentes if e.get("dni")}
    del_equipo = [e for e in existentes if e["equipo_id"] == equipo_id]
    dorsales = {e["dorsal"]: e for e in del_equipo if e.get("dorsal") is not None}

    for f in filas:
        if f.estado == "error":
            continue
        d = f.datos
        nombre_completo = clave_texto(f"{d['nombre']} {d.get('apellidos') or ''}")

        # 1) Mismo DNI = misma persona
        if d.get("dni") and d["dni"] in por_dni:
            e = por_dni[d["dni"]]
            f.jugador_existente_id = e["id"]
            if e["equipo_id"] == equipo_id:
                f.estado, f.motivo = "ya_existe", "Mismo DNI que un jugador ya guardado en este equipo"
            else:
                f.estado, f.motivo = "dudoso", "Ese DNI ya está en otro equipo (un jugador solo puede estar en uno)"
            continue

        mismos_nombre = [e for e in del_equipo
                         if clave_texto(f"{e['nombre']} {e.get('apellidos') or ''}") == nombre_completo]

        # 2) Mismo nombre completo y fecha de nacimiento en el mismo equipo
        exacto = [e for e in mismos_nombre
                  if d.get("fecha_nacimiento") and e.get("fecha_nacimiento") == d["fecha_nacimiento"]]
        if exacto:
            f.estado, f.motivo = "ya_existe", "Mismo nombre, apellidos y fecha de nacimiento"
            f.jugador_existente_id = exacto[0]["id"]
            continue

        # 3) Parecidos que requieren decisión humana
        if mismos_nombre:
            f.estado = "dudoso"
            f.motivo = "Ya hay un jugador con el mismo nombre en este equipo, sin fecha de nacimiento que lo confirme"
            f.jugador_existente_id = mismos_nombre[0]["id"]
            continue
        if d.get("dorsal") is not None and d["dorsal"] in dorsales:
            otro = dorsales[d["dorsal"]]
            f.estado = "dudoso"
            f.motivo = (f"El dorsal {d['dorsal']} ya lo tiene "
                        f"{otro['nombre']} {otro.get('apellidos') or ''}".strip())
            continue

        f.estado = "nuevo"
    return filas


def plantilla_excel() -> bytes:
    """Excel de ejemplo con los encabezados admitidos y una fila ficticia."""
    df = pd.DataFrame([{
        "Nombre": "Ejemplo (ficticio)", "Apellidos": "Pérez Prueba", "DNI": "",
        "Fecha nacimiento": "15/03/2009", "Dorsal": 7, "Posición": "ala",
        "Altura (cm)": 172, "Peso (kg)": 64, "Teléfono": "", "Email": "", "Disponibilidad": "disponible",
    }])
    salida = io.BytesIO()
    df.to_excel(salida, index=False)
    return salida.getvalue()
