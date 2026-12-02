"""Operaciones CRUD para la colección de ubicaciones de la IPS."""
import validacion


def ingresar(colecciones):
    """Registra una ubicación con código, nombre, piso numérico y teléfono."""
    datos = {
        "codigo_ubicacion": validacion.leer_entero("Código de ubicación: "),
        "nombre_ubicacion": validacion.leer_texto("Nombre de la ubicación: "),
        "piso": validacion.leer_entero("Piso: ", minimo=0),
        "telefono": validacion.leer_telefono("Teléfono: "),
    }
    try:
        colecciones["ubicaciones"].insert_one(datos)
        print("Ubicación registrada correctamente.")
    except Exception as error:
        if error.__class__.__name__ == "DuplicateKeyError":
            print("Ya existe una ubicación con ese código.")
        else:
            raise


def consultar(colecciones):
    """Muestra todas las ubicaciones ordenadas por su código."""
    datos = list(colecciones["ubicaciones"].find({}, {"_id": 0}).sort("codigo_ubicacion", 1))
    if not datos:
        print("No hay ubicaciones registradas.")
        return
    for u in datos:
        print(f"{u['codigo_ubicacion']} | {u['nombre_ubicacion']} | Piso: {u['piso']} | Teléfono: {u['telefono']}")


def actualizar(colecciones):
    """Actualiza los datos de una ubicación identificada por su código."""
    codigo = validacion.leer_entero("Código de ubicación que deseas actualizar: ")
    actual = colecciones["ubicaciones"].find_one({"codigo_ubicacion": codigo})
    if not actual:
        print("No se encontró esa ubicación.")
        return
    cambios = {}
    nombre = input(f"Nombre [{actual['nombre_ubicacion']}]: ").strip()
    piso = input(f"Piso [{actual['piso']}]: ").strip()
    telefono = input(f"Teléfono [{actual['telefono']}]: ").strip()
    if nombre:
        cambios["nombre_ubicacion"] = nombre
    if piso:
        try:
            cambios["piso"] = int(piso)
            if cambios["piso"] < 0:
                raise ValueError
        except ValueError:
            print("El piso debe ser un entero mayor o igual a cero. No se aplicaron cambios.")
            return
    if telefono:
        if not telefono.isdigit() or len(telefono) < 7:
            print("Teléfono inválido. No se aplicaron cambios.")
            return
        cambios["telefono"] = telefono
    if cambios:
        colecciones["ubicaciones"].update_one({"codigo_ubicacion": codigo}, {"$set": cambios})
    print("Ubicación actualizada.")


def eliminar(colecciones):
    """Elimina una ubicación por código si ningún equipo está asociado a ella."""
    codigo = validacion.leer_entero("Código de ubicación que deseas eliminar: ")
    if colecciones["equipos"].count_documents({"codigo_ubicacion": codigo}):
        print("No se puede eliminar: hay equipos asociados a esta ubicación.")
        return
    if validacion.confirmar(f"¿Eliminar ubicación {codigo}?"):
        resultado = colecciones["ubicaciones"].delete_one({"codigo_ubicacion": codigo})
        print("Ubicación eliminada." if resultado.deleted_count else "No se encontró esa ubicación.")
