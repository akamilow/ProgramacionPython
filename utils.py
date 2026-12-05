"""
utils.py
Funciones auxiliares de consola: lectura validada de datos y formato de salida.
"""


def leer_texto(mensaje: str, obligatorio: bool = True) -> str:
    """Pide un texto; si es obligatorio, repite la pregunta hasta que no esté vacío."""
    while True:
        valor = input(mensaje).strip()
        if valor or not obligatorio:
            return valor
        print("  [!] Este campo es obligatorio.")


def leer_entero(mensaje: str, minimo: int | None = None, permitir_vacio: bool = False):
    """Pide un número entero. Devuelve None si se permite dejarlo vacío."""
    while True:
        valor = input(mensaje).strip()
        if valor == "" and permitir_vacio:
            return None
        try:
            numero = int(valor)
        except ValueError:
            print("  [!] Debe ingresar un número entero.")
            continue
        if minimo is not None and numero < minimo:
            print(f"  [!] El valor debe ser mayor o igual a {minimo}.")
            continue
        return numero


def leer_decimal(mensaje: str, minimo: float | None = None, permitir_vacio: bool = False):
    """Pide un número decimal (acepta punto o coma como separador decimal)."""
    while True:
        valor = input(mensaje).strip().replace(",", ".")
        if valor == "" and permitir_vacio:
            return None
        try:
            numero = float(valor)
        except ValueError:
            print("  [!] Debe ingresar un número válido (ej: 2500 o 2500.50).")
            continue
        if minimo is not None and numero < minimo:
            print(f"  [!] El valor debe ser mayor o igual a {minimo}.")
            continue
        return numero


def confirmar(mensaje: str) -> bool:
    """Pregunta s/n y devuelve True o False."""
    while True:
        respuesta = input(f"{mensaje} (s/n): ").strip().lower()
        if respuesta in ("s", "si", "sí"):
            return True
        elif respuesta in ("n", "no"):
            return False
        print("  [!] Responda 's' o 'n'.")


def formatear_moneda(valor: float) -> str:
    """Formato de pesos colombianos: 1234567.5 -> '$ 1.234.567,50'."""
    texto = f"{valor:,.2f}"  # '1,234,567.50'
    texto = texto.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"$ {texto}"


def imprimir_tabla(encabezados: list, filas: list) -> None:
    """Imprime una tabla de texto calculando el ancho de cada columna."""
    anchos = [len(str(e)) for e in encabezados]
    for fila in filas:  # ciclo anidado: se busca el texto más largo de cada columna
        for i, celda in enumerate(fila):
            anchos[i] = max(anchos[i], len(str(celda)))

    separador = "+" + "+".join("-" * (ancho + 2) for ancho in anchos) + "+"

    def formatear(fila):
        return "| " + " | ".join(str(c).ljust(anchos[i]) for i, c in enumerate(fila)) + " |"

    print(separador)
    print(formatear(encabezados))
    print(separador)
    for fila in filas:
        print(formatear(fila))
    print(separador)


def titulo(texto: str) -> None:
    print("\n" + "=" * 70)
    print(texto.center(70))
    print("=" * 70)


def pausar() -> None:
    input("\nPresione Enter para continuar...")
