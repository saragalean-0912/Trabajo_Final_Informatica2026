"""Funciones de entrada y validación de datos para el sistema de la IPS."""


def leer_texto(mensaje):
    """Solicita texto no vacío y repite la pregunta si el usuario no escribe nada."""
    while True:
        valor = input(mensaje).strip()
        if valor:
            return valor
        print("El dato no puede quedar vacío.")


def leer_entero(mensaje, minimo=1):
    """Solicita un número entero mediante try/except y valida su límite inferior."""
    while True:
        try:
            valor = int(input(mensaje).strip())
            if valor < minimo:
                print(f"El número debe ser mayor o igual a {minimo}.")
                continue
            return valor
        except ValueError:
            print("Entrada inválida: debes escribir un número entero.")


def leer_telefono(mensaje):
    """Solicita un teléfono compuesto únicamente por dígitos (se guarda como texto)."""
    while True:
        valor = input(mensaje).strip()
        if valor.isdigit() and len(valor) >= 7:
            return valor
        print("Escribe un teléfono válido de al menos 7 dígitos.")


def confirmar(mensaje):
    """Devuelve True si el usuario confirma con S; en otro caso devuelve False."""
    return input(f"{mensaje} (S/N): ").strip().lower() == "s"
