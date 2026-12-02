"""Operaciones CRUD para la colección de responsables de la IPS."""
import validacion


def ingresar(colecciones):
    """Registra un responsable con código numérico único y sus datos personales/laborales."""
    datos = {
        "codigo_responsable": validacion.leer_entero("Código del responsable: "),
        "nombre": validacion.leer_texto("Nombre: "),
        "apellido": validacion.leer_texto("Apellido: "),
        "documento": validacion.leer_texto("Número de documento: "),
        "cargo": validacion.leer_texto("Cargo: "),
    }
    try:
        colecciones["responsables"].insert_one(datos)
        print("Responsable registrado correctamente.")
    except Exception as error:
        if error.__class__.__name__ == "DuplicateKeyError":
            print("Ya existe un responsable con ese código.")
        else:
            raise


def consultar(colecciones):
    """Muestra todos los responsables ordenados por su código."""
    datos = list(colecciones["responsables"].find({}, {"_id": 0}).sort("codigo_responsable", 1))
    if not datos:
        print("No hay responsables registrados.")
        return
    for r in datos:
        print(f"{r['codigo_responsable']} | {r['nombre']} {r['apellido']} | Documento: {r['documento']} | Cargo: {r['cargo']}")


def actualizar(colecciones):
    """Actualiza nombre, apellido, documento o cargo buscando por código de responsable."""
    codigo = validacion.leer_entero("Código del responsable que deseas actualizar: ")
    actual = colecciones["responsables"].find_one({"codigo_responsable": codigo})
    if not actual:
        print("No se encontró ese responsable.")
        return
    cambios = {}
    for campo in ("nombre", "apellido", "documento", "cargo"):
        valor = input(f"{campo.capitalize()} [{actual[campo]}]: ").strip()
        if valor:
            cambios[campo] = valor
    if cambios:
        colecciones["responsables"].update_one({"codigo_responsable": codigo}, {"$set": cambios})
    print("Responsable actualizado.")


def eliminar(colecciones):
    """Elimina un responsable por código si ningún equipo lo tiene asignado."""
    codigo = validacion.leer_entero("Código del responsable que deseas eliminar: ")
    if colecciones["equipos"].count_documents({"codigo_responsable": codigo}):
        print("No se puede eliminar: hay equipos asociados a este responsable.")
        return
    if validacion.confirmar(f"¿Eliminar responsable {codigo}?"):
        resultado = colecciones["responsables"].delete_one({"codigo_responsable": codigo})
        print("Responsable eliminado." if resultado.deleted_count else "No se encontró ese responsable.")
