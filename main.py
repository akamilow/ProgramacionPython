"""
main.py
Sistema de Control de Inventario para tienda o supermercado (versión de consola).

Ejecutar:  python main.py
"""

from database import configurar_bd
from inventario import Inventario, InventarioError
from utils import (confirmar, formatear_moneda, imprimir_tabla, leer_decimal, leer_entero,
                   leer_texto, pausar, titulo)


# ===================================================================== AYUDANTES
def mostrar_productos(productos: list) -> None:
    if not productos:
        print("  No hay productos para mostrar.")
        return
    filas = []
    for p in productos:
        categoria = p.categoria.nombre if p.categoria else "-"
        filas.append([p.codigo, p.nombre, categoria, formatear_moneda(p.precio),
                      p.cantidad, p.stock_minimo, p.estado_stock()])
    imprimir_tabla(["Código", "Nombre", "Categoría", "Precio", "Cant.", "Mín.", "Estado"], filas)


def mostrar_detalle(producto) -> None:
    categoria = producto.categoria.nombre if producto.categoria else "Sin categoría"
    print(f"\n  Código       : {producto.codigo}")
    print(f"  Nombre       : {producto.nombre}")
    print(f"  Categoría    : {categoria}")
    print(f"  Precio       : {formatear_moneda(producto.precio)}")
    print(f"  Existencias  : {producto.cantidad} (mínimo {producto.stock_minimo})")
    print(f"  Estado       : {producto.estado_stock()}")
    print(f"  Valor total  : {formatear_moneda(producto.valor_total())}")


def seleccionar_categoria(inv: Inventario, mensaje: str = "  ID de la categoría (Enter = ninguna): "):
    categorias = inv.listar_categorias()
    if not categorias:
        print("  (No hay categorías registradas; el producto quedará sin categoría.)")
        return None
    print("  Categorías disponibles:")
    for c in categorias:
        print(f"    {c.id}. {c.nombre}")
    while True:
        categoria_id = leer_entero(mensaje, minimo=1, permitir_vacio=True)
        if categoria_id is None or inv.obtener_categoria(categoria_id) is not None:
            return categoria_id
        print("  [!] Esa categoría no existe.")


def avisar_stock_bajo(producto) -> None:
    if producto.cantidad == 0:
        print(f"  [ALERTA] '{producto.nombre}' está AGOTADO. Debe reabastecerse.")
    elif producto.tiene_stock_bajo():
        print(f"  [ALERTA] '{producto.nombre}' tiene pocas unidades "
              f"({producto.cantidad}, mínimo {producto.stock_minimo}).")


# ================================================================ OPCIONES MENÚ
def opcion_registrar_producto(inv: Inventario) -> None:
    titulo("REGISTRAR PRODUCTO")
    codigo = leer_texto("  Código del producto: ").upper()
    if inv.buscar_por_codigo(codigo) is not None:
        print(f"  [!] Ya existe un producto con el código {codigo}.")
        return
    nombre = leer_texto("  Nombre: ")
    precio = leer_decimal("  Precio de venta: ", minimo=0)
    cantidad = leer_entero("  Cantidad inicial: ", minimo=0)
    stock_minimo = leer_entero("  Stock mínimo para alerta: ", minimo=0)
    categoria_id = seleccionar_categoria(inv)

    producto = inv.registrar_producto(codigo, nombre, precio, cantidad, stock_minimo, categoria_id)
    print(f"\n  [OK] Producto '{producto.nombre}' registrado correctamente.")
    avisar_stock_bajo(producto)


def opcion_listar_productos(inv: Inventario) -> None:
    titulo("PRODUCTOS REGISTRADOS")
    categoria_id = None
    if inv.listar_categorias() and confirmar("  ¿Desea filtrar por categoría?"):
        categoria_id = seleccionar_categoria(inv, "  ID de la categoría (Enter = todas): ")
    productos = inv.listar_productos(categoria_id)
    mostrar_productos(productos)
    print(f"  Total: {len(productos)} producto(s).")


def opcion_buscar_producto(inv: Inventario) -> None:
    titulo("BUSCAR PRODUCTO")
    print("  1. Buscar por código")
    print("  2. Buscar por nombre")
    tipo = leer_texto("  Opción: ")
    if tipo == "1":
        producto = inv.obtener_producto(leer_texto("  Código: "))
        mostrar_detalle(producto)
    elif tipo == "2":
        resultados = inv.buscar_por_nombre(leer_texto("  Texto a buscar: "))
        mostrar_productos(resultados)
    else:
        print("  [!] Opción no válida.")


def opcion_registrar_entrada(inv: Inventario) -> None:
    titulo("REGISTRAR ENTRADA DE MERCANCÍA")
    producto = inv.obtener_producto(leer_texto("  Código del producto: "))
    print(f"  {producto.nombre} - existencias actuales: {producto.cantidad}")
    cantidad = leer_entero("  Cantidad que ingresa: ", minimo=1)
    observacion = leer_texto("  Observación (ej: compra a proveedor): ", obligatorio=False)
    inv.registrar_entrada(producto.codigo, cantidad, observacion)
    print(f"\n  [OK] Entrada registrada. Nuevas existencias: {producto.cantidad}")


def opcion_registrar_salida(inv: Inventario) -> None:
    titulo("REGISTRAR SALIDA DE MERCANCÍA")
    producto = inv.obtener_producto(leer_texto("  Código del producto: "))
    print(f"  {producto.nombre} - existencias actuales: {producto.cantidad}")
    if producto.cantidad == 0:
        print("  [!] El producto está agotado; no se pueden registrar salidas.")
        return
    cantidad = leer_entero("  Cantidad que sale: ", minimo=1)
    observacion = leer_texto("  Observación (ej: venta, producto vencido): ", obligatorio=False)
    inv.registrar_salida(producto.codigo, cantidad, observacion)
    print(f"\n  [OK] Salida registrada. Nuevas existencias: {producto.cantidad}")
    avisar_stock_bajo(producto)


def opcion_actualizar_producto(inv: Inventario) -> None:
    titulo("ACTUALIZAR PRODUCTO")
    producto = inv.obtener_producto(leer_texto("  Código del producto: "))
    mostrar_detalle(producto)
    print("\n  Deje el campo vacío para conservar el valor actual.")

    cambios = {}
    nombre = leer_texto(f"  Nuevo nombre [{producto.nombre}]: ", obligatorio=False)
    if nombre:
        cambios["nombre"] = nombre
    precio = leer_decimal(f"  Nuevo precio [{producto.precio}]: ", minimo=0, permitir_vacio=True)
    if precio is not None:
        cambios["precio"] = precio
    minimo = leer_entero(f"  Nuevo stock mínimo [{producto.stock_minimo}]: ", minimo=0,
                         permitir_vacio=True)
    if minimo is not None:
        cambios["stock_minimo"] = minimo
    if confirmar("  ¿Desea cambiar la categoría?"):
        cambios["categoria_id"] = seleccionar_categoria(inv)

    if not cambios:
        print("  No se realizaron cambios.")
        return
    inv.actualizar_producto(producto.codigo, cambios)
    print(f"\n  [OK] Producto actualizado ({', '.join(cambios.keys())}).")
    avisar_stock_bajo(producto)


def opcion_alertas(inv: Inventario) -> None:
    titulo("ALERTAS DE STOCK BAJO")
    alertas = inv.productos_con_stock_bajo()
    if not alertas:
        print("  Todos los productos tienen existencias suficientes.")
        return
    filas = []
    for p in alertas:
        faltante = p.stock_minimo - p.cantidad + 1  # unidades para superar el mínimo
        filas.append([p.codigo, p.nombre, p.cantidad, p.stock_minimo, p.estado_stock(), faltante])
    imprimir_tabla(["Código", "Nombre", "Cant.", "Mín.", "Estado", "Pedir al menos"], filas)
    print(f"  {len(alertas)} producto(s) requieren reabastecimiento.")


def opcion_valor_inventario(inv: Inventario) -> None:
    titulo("VALOR DEL INVENTARIO")
    resumen = inv.valor_por_categoria()
    if not resumen:
        print("  No hay productos registrados.")
        return
    filas = []
    for categoria, datos in resumen.items():
        filas.append([categoria, datos["productos"], datos["unidades"],
                      formatear_moneda(datos["valor"])])
    imprimir_tabla(["Categoría", "Productos", "Unidades", "Valor"], filas)

    general = inv.resumen_general()
    print(f"\n  Productos registrados : {general['total_productos']}")
    print(f"  Unidades en bodega    : {general['total_unidades']}")
    print(f"  Productos agotados    : {general['agotados']}")
    print(f"  Productos stock bajo  : {general['stock_bajo']}")
    print(f"  VALOR TOTAL           : {formatear_moneda(general['valor_total'])}")


def opcion_historial(inv: Inventario) -> None:
    titulo("HISTORIAL DE MOVIMIENTOS")
    codigo = leer_texto("  Código del producto (Enter = todos): ", obligatorio=False)
    movimientos = inv.historial_movimientos(codigo or None, limite=30)
    if not movimientos:
        print("  No hay movimientos registrados.")
        return
    filas = []
    for m in movimientos:
        signo = "+" if m.tipo == "ENTRADA" else "-"
        filas.append([m.fecha.strftime("%Y-%m-%d %H:%M"), m.producto.codigo, m.producto.nombre,
                      m.tipo, f"{signo}{m.cantidad}", formatear_moneda(m.valor()),
                      m.observacion or ""])
    imprimir_tabla(["Fecha", "Código", "Producto", "Tipo", "Cant.", "Valor", "Observación"], filas)


def opcion_categorias(inv: Inventario) -> None:
    titulo("CATEGORÍAS")
    print("  1. Listar categorías")
    print("  2. Registrar categoría")
    opcion = leer_texto("  Opción: ")
    if opcion == "1":
        categorias = inv.listar_categorias()
        if not categorias:
            print("  No hay categorías registradas.")
            return
        filas = [[c.id, c.nombre, len(c.productos), c.descripcion or ""] for c in categorias]
        imprimir_tabla(["ID", "Nombre", "Productos", "Descripción"], filas)
    elif opcion == "2":
        nombre = leer_texto("  Nombre de la categoría: ")
        descripcion = leer_texto("  Descripción: ", obligatorio=False)
        categoria = inv.registrar_categoria(nombre, descripcion)
        print(f"\n  [OK] Categoría '{categoria.nombre}' registrada con ID {categoria.id}.")
    else:
        print("  [!] Opción no válida.")


def opcion_eliminar_producto(inv: Inventario) -> None:
    titulo("ELIMINAR PRODUCTO")
    producto = inv.obtener_producto(leer_texto("  Código del producto: "))
    mostrar_detalle(producto)
    if confirmar("\n  ¿Seguro que desea eliminarlo junto con su historial?"):
        inv.eliminar_producto(producto.codigo)
        print("  [OK] Producto eliminado.")
    else:
        print("  Operación cancelada.")


def opcion_datos_ejemplo(inv: Inventario) -> None:
    titulo("CARGAR DATOS DE PRUEBA")
    creados = inv.cargar_datos_ejemplo()
    if creados:
        print(f"  [OK] Se cargaron {creados} productos de prueba en 5 categorías.")
    else:
        print("  Los datos de prueba ya estaban cargados.")


# Diccionario que asocia cada opción del menú con su texto y su función.
OPCIONES = {
    "1": ("Registrar producto", opcion_registrar_producto),
    "2": ("Consultar productos", opcion_listar_productos),
    "3": ("Buscar producto", opcion_buscar_producto),
    "4": ("Registrar entrada de mercancía", opcion_registrar_entrada),
    "5": ("Registrar salida de mercancía", opcion_registrar_salida),
    "6": ("Actualizar producto (nombre, precio, mínimo)", opcion_actualizar_producto),
    "7": ("Alertas de stock bajo", opcion_alertas),
    "8": ("Valor total del inventario", opcion_valor_inventario),
    "9": ("Historial de movimientos", opcion_historial),
    "10": ("Categorías", opcion_categorias),
    "11": ("Eliminar producto", opcion_eliminar_producto),
    "12": ("Cargar datos de prueba", opcion_datos_ejemplo),
    "0": ("Salir", None),
}


def mostrar_menu(inv: Inventario) -> None:
    titulo("SISTEMA DE CONTROL DE INVENTARIO - TIENDA / SUPERMERCADO")
    cantidad_alertas = len(inv.productos_con_stock_bajo())
    if cantidad_alertas > 0:
        print(f"  [!] Hay {cantidad_alertas} producto(s) con stock bajo (ver opción 7).\n")
    for clave, (descripcion, _) in OPCIONES.items():
        print(f"  {clave:>2}. {descripcion}")


def main() -> None:
    fabrica_sesiones = configurar_bd()
    inv = Inventario(fabrica_sesiones)
    try:
        while True:  # ciclo principal del programa
            mostrar_menu(inv)
            opcion = input("\n  Seleccione una opción: ").strip()
            if opcion == "0":
                print("\n  Gracias por usar el sistema. ¡Hasta pronto!")
                break
            elif opcion in OPCIONES:
                _, funcion = OPCIONES[opcion]
                try:
                    funcion(inv)
                except InventarioError as error:
                    print(f"\n  [ERROR] {error}")
                pausar()
            else:
                print("  [!] Opción no válida. Intente de nuevo.")
    except (KeyboardInterrupt, EOFError):
        print("\n\n  Programa finalizado por el usuario.")
    finally:
        inv.cerrar()


if __name__ == "__main__":
    main()
