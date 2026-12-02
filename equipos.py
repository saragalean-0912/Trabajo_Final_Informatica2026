"""Operaciones CRUD e ingreso automático (TXT, JSON, CSV) para la colección de equipos."""
import csv
import json
import re
from pathlib import Path
from pymongo.errors import DuplicateKeyError, PyMongoError
import validacion
import mongo_db

CARPETA_EQUIPOS = Path(__file__).resolve().parent / "equipos"


def listar_responsables(colecciones):
    """Muestra los responsables disponibles para asociarlos a un equipo."""
    datos = list(colecciones["responsables"].find({}, {"_id": 0}).sort("codigo_responsable", 1))
    for r in datos:
        print(f"{r['codigo_responsable']} - {r['nombre']} {r['apellido']}")
    return datos


def listar_ubicaciones(colecciones):
    """Muestra las ubicaciones disponibles para asociarlas a un equipo."""
    datos = list(colecciones["ubicaciones"].find({}, {"_id": 0}).sort("codigo_ubicacion", 1))
    for u in datos:
        print(f"{u['codigo_ubicacion']} - {u['nombre_ubicacion']}")
    return datos


def ingresar(colecciones):
    """Solicita los seis campos del equipo y lo registra si las relaciones existen."""
    print("\n--- REGISTRAR EQUIPO ---")
    equipo = {
        "serial": validacion.leer_texto("Serial: "),
        "numero_activo": validacion.leer_entero("Número de activo: "),
        "nombre_equipo": validacion.leer_texto("Nombre del equipo: "),
        "marca": validacion.leer_texto("Marca: "),
    }
    print("Responsables disponibles:")
    responsables = listar_responsables(colecciones)
    if not responsables:
        print("Primero debes registrar un responsable.")
        return
    equipo["codigo_responsable"] = validacion.leer_entero("Código del responsable: ")
    print("Ubicaciones disponibles:")
    ubicaciones = listar_ubicaciones(colecciones)
    if not ubicaciones:
        print("Primero debes registrar una ubicación.")
        return
    equipo["codigo_ubicacion"] = validacion.leer_entero("Código de ubicación: ")
    if not mongo_db.verificar_relaciones(colecciones, equipo["codigo_responsable"], equipo["codigo_ubicacion"]):
        print("No se registró: el responsable o la ubicación no existen.")
        return
    try:
        colecciones["equipos"].insert_one(equipo)
        print("Equipo registrado correctamente.")
    except DuplicateKeyError:
        print("Error: el serial o el número de activo ya está registrado.")


def buscar(colecciones):
    """Busca un equipo por número de activo y muestra responsable y ubicación."""
    numero = validacion.leer_entero("Número de activo que deseas buscar: ")
    datos = mongo_db.equipo_con_relaciones(colecciones, {"numero_activo": numero})
    mostrar(datos)


def mostrar(colecciones_o_datos):
    """Muestra equipos ordenados y, cuando recibe colecciones, incluye sus relaciones."""
    if isinstance(colecciones_o_datos, dict) and "equipos" in colecciones_o_datos:
        datos = mongo_db.equipo_con_relaciones(colecciones_o_datos)
    else:
        datos = colecciones_o_datos
    if not datos:
        print("No hay equipos para mostrar.")
        return
    print("\n" + "=" * 110)
    for e in datos:
        print(f"Activo: {e['numero_activo']} | Serial: {e['serial']} | Equipo: {e['nombre_equipo']} | Marca: {e['marca']}")
        print(f"Ubicación: {e.get('ubicacion', e.get('codigo_ubicacion'))} | Responsable: {e.get('responsable', e.get('codigo_responsable'))}")
        print("-" * 110)
    print(f"Total de equipos: {len(datos)}")


def actualizar(colecciones):
    """Actualiza los campos de un equipo identificado por su número de activo."""
    numero = validacion.leer_entero("Número de activo del equipo que deseas actualizar: ")
    actual = colecciones["equipos"].find_one({"numero_activo": numero})
    if not actual:
        print("No existe un equipo con ese número de activo.")
        return
    print("Presiona Enter para conservar el valor actual.")
    cambios = {}
    for campo, etiqueta in (("serial", "Serial"), ("nombre_equipo", "Nombre"), ("marca", "Marca")):
        valor = input(f"{etiqueta} [{actual[campo]}]: ").strip()
        if valor:
            cambios[campo] = valor
    for campo, etiqueta in (("codigo_responsable", "Código responsable"), ("codigo_ubicacion", "Código ubicación")):
        valor = input(f"{etiqueta} [{actual[campo]}]: ").strip()
        if valor:
            try:
                cambios[campo] = int(valor)
            except ValueError:
                print(f"{etiqueta} debe ser numérico. No se aplicaron cambios.")
                return
    responsable = cambios.get("codigo_responsable", actual["codigo_responsable"])
    ubicacion = cambios.get("codigo_ubicacion", actual["codigo_ubicacion"])
    if not mongo_db.verificar_relaciones(colecciones, responsable, ubicacion):
        print("No se actualizó: el responsable o la ubicación no existen.")
        return
    try:
        if cambios:
            colecciones["equipos"].update_one({"numero_activo": numero}, {"$set": cambios})
        print("Equipo actualizado correctamente.")
    except DuplicateKeyError:
        print("El serial ingresado ya pertenece a otro equipo.")


def eliminar(colecciones):
    """Elimina un equipo mediante su número de activo."""
    numero = validacion.leer_entero("Número de activo que deseas eliminar: ")
    if validacion.confirmar(f"¿Eliminar el equipo {numero}?"):
        resultado = colecciones["equipos"].delete_one({"numero_activo": numero})
        print("Equipo eliminado." if resultado.deleted_count else "No se encontró ese equipo.")


# Nombres alternativos de cada campo (los archivos modelo usan activo, equipo, ubicacion, responsable).
_ALIAS = {
    "serial": ("serial",),
    "numero_activo": ("numero_activo", "activo"),
    "nombre_equipo": ("nombre_equipo", "equipo", "nombre"),
    "marca": ("marca",),
    "codigo_ubicacion": ("codigo_ubicacion", "ubicacion"),
    "codigo_responsable": ("codigo_responsable", "responsable"),
}


def _normalizar_registro(registro):
    """Convierte un registro leído de un archivo a los nombres de campo usados en la base de datos."""
    registro = {str(k).strip().lower(): v for k, v in registro.items()}
    resultado = {}
    for campo, alias in _ALIAS.items():
        for nombre in alias:
            if nombre in registro:
                resultado[campo] = registro[nombre]
                break
    return resultado


def _leer_txt_astm(texto):
    """Lee el TXT de los equipos (campos separados por '|', un equipo por bloque que inicia con 'H').

    Extrae: nombre del equipo (línea H), serial y activo (línea O), y marca,
    ubicación y responsable (líneas R). Devuelve una lista de diccionarios.
    """
    equipos, actual = [], None
    for linea in re.split(r"[\r\n]+", texto):
        campos = linea.split("|")
        if len(campos) < 3:
            continue
        tipo = campos[0][1:] if campos[0][:1].isdigit() else campos[0]
        if tipo == "H":
            if actual:
                equipos.append(actual)
            actual = {}
            for campo in campos[2:]:
                partes = campo.split("^")
                if len(partes) >= 2 and partes[1]:
                    actual["equipo"] = partes[1]
                    break
        elif actual is None:
            continue
        elif tipo == "O":
            for campo in campos[1:]:
                if campo.upper().startswith("SERIAL:"):
                    actual["serial"] = campo.split(":", 1)[1]
                elif campo.startswith("^NUMERO^ACTIVO^"):
                    actual["activo"] = campo.split("^")[-1]
        elif tipo == "R":
            etiqueta = campos[2].split("^")[-1].lower()
            if etiqueta in ("marca", "ubicacion", "responsable"):
                actual[etiqueta] = campos[3]
    if actual:
        equipos.append(actual)
    return equipos


def _leer_archivo(ruta):
    """Lee un archivo TXT, JSON o CSV y devuelve registros con los nombres de campo de la base de datos."""
    return [_normalizar_registro(r) for r in _leer_crudo(ruta)]


def _leer_crudo(ruta):
    """Lee un archivo TXT, JSON o CSV y devuelve una lista de diccionarios sin normalizar."""
    extension = ruta.suffix.lower()
    if extension == ".json":
        with ruta.open("r", encoding="utf-8-sig") as archivo:
            datos = json.load(archivo)
        return datos if isinstance(datos, list) else [datos]
    if extension == ".csv":
        with ruta.open("r", encoding="utf-8-sig", newline="") as archivo:
            return list(csv.DictReader(archivo))
    if extension == ".txt":
        texto = ruta.read_text(encoding="utf-8-sig", errors="ignore")
        if "SERIAL:" in texto:
            return _leer_txt_astm(texto)
        lineas = [linea.strip() for linea in texto.splitlines() if linea.strip()]
        if not lineas:
            return []
        if "|" in lineas[0]:
            campos = [c.strip() for c in lineas[0].split("|")]
            return [dict(zip(campos, [v.strip() for v in linea.split("|")])) for linea in lineas[1:]]
        return [json.loads(linea) for linea in lineas]
    raise ValueError(f"Formato no soportado: {extension}")


def ingreso_automatico(colecciones):
    """Recorre equipos/<marca>/, importa TXT, JSON y CSV y verifica códigos relacionados."""
    if not CARPETA_EQUIPOS.exists():
        print(f"No existe la carpeta {CARPETA_EQUIPOS}.")
        return
    insertados = 0
    rechazados = 0
    for ruta in CARPETA_EQUIPOS.rglob("*"):
        if not ruta.is_file() or ruta.suffix.lower() not in (".txt", ".json", ".csv"):
            continue
        marca_carpeta = ruta.parent.name
        try:
            registros = _leer_archivo(ruta)
            for registro in registros:
                try:
                    equipo = {
                        "serial": str(registro["serial"]).strip(),
                        "numero_activo": int(registro["numero_activo"]),
                        "nombre_equipo": str(registro["nombre_equipo"]).strip(),
                        "marca": str(registro.get("marca", marca_carpeta)).strip(),
                        "codigo_ubicacion": int(registro["codigo_ubicacion"]),
                        "codigo_responsable": int(registro["codigo_responsable"]),
                    }
                    if not all((equipo["serial"], equipo["nombre_equipo"], equipo["marca"])):
                        raise ValueError("Hay campos de texto vacíos")
                    if not mongo_db.verificar_relaciones(colecciones, equipo["codigo_responsable"], equipo["codigo_ubicacion"]):
                        print(f"Omitido {equipo['serial']}: código de responsable o ubicación inexistente.")
                        rechazados += 1
                        continue
                    resultado = colecciones["equipos"].update_one(
                        {"numero_activo": equipo["numero_activo"]},
                        {"$setOnInsert": equipo},
                        upsert=True,
                    )
                    if resultado.upserted_id is not None:
                        insertados += 1
                    else:
                        print(f"Omitido {equipo['serial']}: el número de activo ya existe.")
                except (KeyError, TypeError, ValueError):
                    rechazados += 1
                    print(f"Registro incompleto o incorrecto en {ruta.name}: {registro}")
        except (OSError, ValueError, json.JSONDecodeError, csv.Error) as error:
            rechazados += 1
            print(f"No se pudo leer {ruta}: {error}")
    print(f"Importación terminada. Procesados correctamente: {insertados}. Rechazados: {rechazados}.")
