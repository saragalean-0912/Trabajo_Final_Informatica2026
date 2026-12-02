"""Sistema CRUD para gestionar equipos, responsables y ubicaciones de una IPS.

Autores: Sara Daniela Galeano Rojas, Sofia Arango Monsalve y [NOMBRE DEL TERCER INTEGRANTE]
Asignatura: Informática I - Universidad de Antioquia
Trabajo final 2026-II
"""
import equipos
import responsables
import ubicaciones
import mongo_db


def menu_equipos(colecciones):
    """Presenta el submenú de operaciones CRUD e ingreso automático de equipos."""
    acciones = {
        "1": lambda: equipos.ingresar(colecciones),
        "2": lambda: equipos.ingreso_automatico(colecciones),
        "3": lambda: equipos.actualizar(colecciones),
        "4": lambda: equipos.buscar(colecciones),
        "5": lambda: equipos.mostrar(colecciones),
        "6": lambda: equipos.eliminar(colecciones),
    }
    while True:
        print("""\n===== GESTIÓN DE EQUIPOS =====
1. Ingresar equipo manualmente
2. Ingresar equipos automáticamente desde archivos
3. Actualizar equipo (por número de activo)
4. Buscar equipo (por número de activo)
5. Ver todos los equipos
6. Eliminar equipo (por número de activo)
7. Volver al menú principal""")
        opcion = input("Selecciona una opción: ").strip()
        if opcion == "7":
            return
        if opcion in acciones:
            acciones[opcion]()
        else:
            print("Error: opción no válida. Intenta nuevamente.")


def menu_responsables(colecciones):
    """Presenta el submenú CRUD de responsables."""
    acciones = {"1": responsables.ingresar, "2": responsables.consultar,
                "3": responsables.actualizar, "4": responsables.eliminar}
    while True:
        print("""\n===== GESTIÓN DE RESPONSABLES =====
1. Ingresar responsable
2. Ver responsables
3. Actualizar responsable
4. Eliminar responsable
5. Volver al menú principal""")
        opcion = input("Selecciona una opción: ").strip()
        if opcion == "5":
            return
        if opcion in acciones:
            acciones[opcion](colecciones)
        else:
            print("Error: opción no válida. Intenta nuevamente.")


def menu_ubicaciones(colecciones):
    """Presenta el submenú CRUD de ubicaciones."""
    acciones = {"1": ubicaciones.ingresar, "2": ubicaciones.consultar,
                "3": ubicaciones.actualizar, "4": ubicaciones.eliminar}
    while True:
        print("""\n===== GESTIÓN DE UBICACIONES =====
1. Ingresar ubicación
2. Ver ubicaciones
3. Actualizar ubicación
4. Eliminar ubicación
5. Volver al menú principal""")
        opcion = input("Selecciona una opción: ").strip()
        if opcion == "5":
            return
        if opcion in acciones:
            acciones[opcion](colecciones)
        else:
            print("Error: opción no válida. Intenta nuevamente.")


def menu_principal(colecciones):
    """Controla el menú principal; el programa solo termina al seleccionar Salir."""
    acciones = {"1": menu_equipos, "2": menu_responsables, "3": menu_ubicaciones}
    while True:
        print("""\n========== SISTEMA IPS ==========
1. Gestionar equipos
2. Gestionar responsables
3. Gestionar ubicaciones
4. Salir""")
        opcion = input("Selecciona una opción: ").strip()
        if opcion == "4":
            print("Programa finalizado.")
            break
        if opcion in acciones:
            acciones[opcion](colecciones)
        else:
            print("Error: opción no válida. Intenta nuevamente.")


def main():
    """Conecta Atlas, prepara colecciones, carga datos iniciales y ejecuta los menús."""
    try:
        base = mongo_db.conectar()
        colecciones = mongo_db.obtener_colecciones(base)
        mongo_db.crear_indices(colecciones)
        mongo_db.cargar_datos_iniciales(colecciones)
        print("Conexión con MongoDB Atlas exitosa.")
        menu_principal(colecciones)
    except (RuntimeError, ConnectionError, OSError) as error:
        print(f"No fue posible iniciar el sistema: {error}")
    except Exception as error:
        print(f"Ocurrió un error al ejecutar el sistema: {error}")
        print("Revisa la conexión, las dependencias y los datos de MongoDB.")


if __name__ == "__main__":
    main()
