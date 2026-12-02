"""Conexión a MongoDB Atlas, datos iniciales y consultas relacionadas."""
import os
from pymongo import MongoClient
from pymongo.errors import PyMongoError

# Cadena de conexión de MongoDB Atlas. Se deja en el código para que el trabajo
# funcione al ejecutarlo desde los archivos entregados (sin archivo .env).
MONGO_URI = "mongodb+srv://USUARIO:CONTRASENA@cluster0.xxxxx.mongodb.net/?retryWrites=true&w=majority"
NOMBRE_DB = "infraestructura_ips"


def conectar():
    """Conecta con MongoDB Atlas y devuelve la base de datos del proyecto."""
    uri = os.getenv("MONGO_URI", MONGO_URI)
    if "USUARIO:CONTRASENA" in uri:
        raise RuntimeError("Falta configurar MONGO_URI en mongo_db.py con la cadena de conexión de Atlas.")
    cliente = MongoClient(uri, serverSelectionTimeoutMS=8000)
    cliente.admin.command("ping")
    return cliente[NOMBRE_DB]


def obtener_colecciones(db):
    """Devuelve un diccionario con las colecciones equipos, responsables y ubicaciones."""
    return {
        "equipos": db["equipos"],
        "responsables": db["responsables"],
        "ubicaciones": db["ubicaciones"],
    }


def crear_indices(colecciones):
    """Crea índices únicos para evitar códigos y números de activo repetidos."""
    colecciones["equipos"].create_index("numero_activo", unique=True)
    colecciones["responsables"].create_index("codigo_responsable", unique=True)
    colecciones["ubicaciones"].create_index("codigo_ubicacion", unique=True)
    colecciones["equipos"].create_index("serial", unique=True)


def cargar_datos_iniciales(colecciones):
    """Carga datos ficticios coherentes únicamente si cada colección está vacía."""
    responsables = [
        {"codigo_responsable": 101, "nombre": "Jorge Andrés", "apellido": "Camacho Pérez", "documento": "1032456789", "cargo": "Ingeniero biomédico"},
        {"codigo_responsable": 203, "nombre": "María Camila", "apellido": "Arias Restrepo", "documento": "1029384756", "cargo": "Tecnóloga en mantenimiento"},
        {"codigo_responsable": 345, "nombre": "Laura Constanza", "apellido": "Duque Marín", "documento": "1002345678", "cargo": "Coordinadora de equipos"},
    ]
    ubicaciones = [
        {"codigo_ubicacion": 1234, "nombre_ubicacion": "Unidad de Cuidados Intensivos", "piso": 2, "telefono": "6044441234"},
        {"codigo_ubicacion": 1203, "nombre_ubicacion": "Urgencias", "piso": 1, "telefono": "6044442345"},
        {"codigo_ubicacion": 5588, "nombre_ubicacion": "Quirófanos", "piso": 3, "telefono": "6044443456"},
    ]
    equipos = [
        {"serial": "PH-MON-001", "numero_activo": 5001, "nombre_equipo": "Monitor de signos vitales", "marca": "Philips", "codigo_ubicacion": 1234, "codigo_responsable": 101},
        {"serial": "SI-VENT-002", "numero_activo": 5002, "nombre_equipo": "Ventilador mecánico", "marca": "Siemens", "codigo_ubicacion": 1203, "codigo_responsable": 203},
        {"serial": "GE-ECG-003", "numero_activo": 5003, "nombre_equipo": "Electrocardiógrafo", "marca": "GE Healthcare", "codigo_ubicacion": 5588, "codigo_responsable": 345},
    ]
    for nombre, datos in (("responsables", responsables), ("ubicaciones", ubicaciones), ("equipos", equipos)):
        coleccion = colecciones[nombre]
        if coleccion.count_documents({}) == 0:
            coleccion.insert_many(datos)
    asegurar_codigos_de_archivos(colecciones)


def asegurar_codigos_de_archivos(colecciones):
    """Garantiza que existan los responsables y ubicaciones que referencian los archivos
    de la carpeta equipos/ (el ingreso automático exige que los códigos ya estén registrados)."""
    responsables = [
        {"codigo_responsable": 200, "nombre": "Carlos Andrés", "apellido": "Londoño Ruiz", "documento": "71234567", "cargo": "Ingeniero biomédico"},
        {"codigo_responsable": 201, "nombre": "Luisa Fernanda", "apellido": "Gómez Arango", "documento": "43876210", "cargo": "Jefe de laboratorio clínico"},
        {"codigo_responsable": 210, "nombre": "Santiago", "apellido": "Restrepo Cano", "documento": "1037654321", "cargo": "Tecnólogo en laboratorio clínico"},
    ]
    ubicaciones = [
        {"codigo_ubicacion": 100, "nombre_ubicacion": "Imágenes Diagnósticas", "piso": 1, "telefono": "6044451100"},
        {"codigo_ubicacion": 101, "nombre_ubicacion": "Laboratorio Clínico", "piso": 2, "telefono": "6044451101"},
        {"codigo_ubicacion": 300, "nombre_ubicacion": "Laboratorio de Química Clínica", "piso": 2, "telefono": "6044451300"},
    ]
    for r in responsables:
        colecciones["responsables"].update_one({"codigo_responsable": r["codigo_responsable"]}, {"$setOnInsert": r}, upsert=True)
    for u in ubicaciones:
        colecciones["ubicaciones"].update_one({"codigo_ubicacion": u["codigo_ubicacion"]}, {"$setOnInsert": u}, upsert=True)


def equipo_con_relaciones(colecciones, filtro=None):
    """Consulta equipos y reemplaza los códigos relacionados por nombres legibles."""
    documentos = list(colecciones["equipos"].find(filtro or {}, {"_id": 0}).sort("numero_activo", 1))
    resultado = []
    for equipo in documentos:
        responsable = colecciones["responsables"].find_one(
            {"codigo_responsable": equipo["codigo_responsable"]}, {"_id": 0})
        ubicacion = colecciones["ubicaciones"].find_one(
            {"codigo_ubicacion": equipo["codigo_ubicacion"]}, {"_id": 0})
        fila = dict(equipo)
        fila["responsable"] = (f"{responsable['nombre']} {responsable['apellido']}" if responsable else "No encontrado")
        fila["ubicacion"] = ubicacion["nombre_ubicacion"] if ubicacion else "No encontrada"
        resultado.append(fila)
    return resultado


def verificar_relaciones(colecciones, codigo_responsable, codigo_ubicacion):
    """Comprueba que existan el responsable y la ubicación asociados al equipo."""
    responsable = colecciones["responsables"].find_one({"codigo_responsable": codigo_responsable})
    ubicacion = colecciones["ubicaciones"].find_one({"codigo_ubicacion": codigo_ubicacion})
    return responsable is not None and ubicacion is not None
