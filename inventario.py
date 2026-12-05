"""
inventario.py
Clase Inventario: concentra la lógica de negocio del sistema.

La clase Inventario se relaciona por composición con una sesión del ORM
y por agregación con los objetos Producto, Categoria y Movimiento que administra.
"""

from sqlalchemy import func, select

from models import TIPO_ENTRADA, TIPO_SALIDA, Categoria, Movimiento, Producto

# Diccionario con los campos que se permiten modificar y su tipo esperado.
CAMPOS_EDITABLES = {
    "nombre": str,
    "precio": float,
    "stock_minimo": int,
    "categoria_id": int,
}

# Datos de prueba claramente identificados (supermercado de barrio).
CATEGORIAS_EJEMPLO = {
    "Granos": "Arroz, fríjol, lentejas y similares",
    "Lácteos": "Leche, queso, yogur",
    "Bebidas": "Gaseosas, jugos y agua",
    "Aseo": "Productos de limpieza personal y del hogar",
    "Panadería": "Pan y productos horneados",
}

PRODUCTOS_EJEMPLO = [
    {"codigo": "P001", "nombre": "Arroz blanco 500 g", "categoria": "Granos", "precio": 2800, "cantidad": 40, "stock_minimo": 10},
    {"codigo": "P002", "nombre": "Fríjol cargamanto 500 g", "categoria": "Granos", "precio": 6500, "cantidad": 8, "stock_minimo": 10},
    {"codigo": "P003", "nombre": "Lentejas 500 g", "categoria": "Granos", "precio": 3900, "cantidad": 25, "stock_minimo": 8},
    {"codigo": "P004", "nombre": "Leche entera 1 L", "categoria": "Lácteos", "precio": 4200, "cantidad": 30, "stock_minimo": 12},
    {"codigo": "P005", "nombre": "Queso costeño 500 g", "categoria": "Lácteos", "precio": 9800, "cantidad": 4, "stock_minimo": 5},
    {"codigo": "P006", "nombre": "Gaseosa 1.5 L", "categoria": "Bebidas", "precio": 5500, "cantidad": 24, "stock_minimo": 6},
    {"codigo": "P007", "nombre": "Agua en botella 600 ml", "categoria": "Bebidas", "precio": 1800, "cantidad": 0, "stock_minimo": 10},
    {"codigo": "P008", "nombre": "Jabón de baño en barra", "categoria": "Aseo", "precio": 3200, "cantidad": 15, "stock_minimo": 5},
    {"codigo": "P009", "nombre": "Detergente en polvo 1 kg", "categoria": "Aseo", "precio": 12500, "cantidad": 6, "stock_minimo": 4},
    {"codigo": "P010", "nombre": "Pan tajado 600 g", "categoria": "Panadería", "precio": 6900, "cantidad": 3, "stock_minimo": 5},
]


class InventarioError(Exception):
    """Error de negocio que se muestra al usuario (código repetido, stock insuficiente...)."""


class Inventario:
    """Administra productos, categorías y movimientos usando el ORM."""

    def __init__(self, fabrica_sesiones):
        self.sesion = fabrica_sesiones()

    # ================================================================ CATEGORÍAS
    def registrar_categoria(self, nombre: str, descripcion: str = "") -> Categoria:
        nombre = nombre.strip()
        if not nombre:
            raise InventarioError("El nombre de la categoría es obligatorio.")
        if self.buscar_categoria_por_nombre(nombre) is not None:
            raise InventarioError(f"La categoría '{nombre}' ya existe.")
        categoria = Categoria(nombre=nombre, descripcion=descripcion.strip() or None)
        self.sesion.add(categoria)
        self.sesion.commit()
        return categoria

    def buscar_categoria_por_nombre(self, nombre: str):
        consulta = select(Categoria).where(func.lower(Categoria.nombre) == nombre.strip().lower())
        return self.sesion.scalar(consulta)

    def obtener_categoria(self, categoria_id: int):
        return self.sesion.get(Categoria, categoria_id)

    def listar_categorias(self) -> list[Categoria]:
        return list(self.sesion.scalars(select(Categoria).order_by(Categoria.nombre)))

    # ================================================================= PRODUCTOS
    def registrar_producto(self, codigo: str, nombre: str, precio: float, cantidad: int = 0,
                           stock_minimo: int = 5, categoria_id: int | None = None) -> Producto:
        codigo = codigo.strip().upper()
        nombre = nombre.strip()

        # Validaciones con condicionales
        if not codigo or not nombre:
            raise InventarioError("El código y el nombre del producto son obligatorios.")
        if precio < 0:
            raise InventarioError("El precio no puede ser negativo.")
        if cantidad < 0 or stock_minimo < 0:
            raise InventarioError("La cantidad y el stock mínimo no pueden ser negativos.")
        if self.buscar_por_codigo(codigo) is not None:
            raise InventarioError(f"Ya existe un producto con el código {codigo}.")
        if categoria_id is not None and self.obtener_categoria(categoria_id) is None:
            raise InventarioError(f"No existe la categoría con ID {categoria_id}.")

        producto = Producto(codigo=codigo, nombre=nombre, precio=precio, cantidad=0,
                            stock_minimo=stock_minimo, categoria_id=categoria_id)
        self.sesion.add(producto)

        # La cantidad inicial queda registrada como un movimiento de entrada.
        if cantidad > 0:
            self._aplicar_movimiento(producto, TIPO_ENTRADA, cantidad, "Inventario inicial")

        self.sesion.commit()
        return producto

    def buscar_por_codigo(self, codigo: str):
        consulta = select(Producto).where(Producto.codigo == codigo.strip().upper())
        return self.sesion.scalar(consulta)

    def obtener_producto(self, codigo: str) -> Producto:
        producto = self.buscar_por_codigo(codigo)
        if producto is None:
            raise InventarioError(f"No existe un producto con el código {codigo.strip().upper()}.")
        return producto

    def buscar_por_nombre(self, texto: str) -> list[Producto]:
        consulta = (select(Producto)
                    .where(Producto.nombre.ilike(f"%{texto.strip()}%"))
                    .order_by(Producto.nombre))
        return list(self.sesion.scalars(consulta))

    def listar_productos(self, categoria_id: int | None = None) -> list[Producto]:
        consulta = select(Producto).order_by(Producto.codigo)
        if categoria_id is not None:
            consulta = consulta.where(Producto.categoria_id == categoria_id)
        return list(self.sesion.scalars(consulta))

    def actualizar_producto(self, codigo: str, cambios: dict) -> Producto:
        """Modifica los campos indicados en el diccionario 'cambios'."""
        producto = self.obtener_producto(codigo)

        for campo, valor in cambios.items():  # ciclo sobre el diccionario
            if campo not in CAMPOS_EDITABLES:
                raise InventarioError(f"El campo '{campo}' no se puede modificar.")
            if campo == "nombre" and not str(valor).strip():
                raise InventarioError("El nombre no puede quedar vacío.")
            if campo in ("precio", "stock_minimo") and valor < 0:
                raise InventarioError(f"El campo '{campo}' no puede ser negativo.")
            if campo == "categoria_id" and valor is not None and self.obtener_categoria(valor) is None:
                raise InventarioError(f"No existe la categoría con ID {valor}.")

        for campo, valor in cambios.items():  # se aplican solo si todo es válido
            setattr(producto, campo, valor)

        self.sesion.commit()
        return producto

    def eliminar_producto(self, codigo: str) -> Producto:
        producto = self.obtener_producto(codigo)
        self.sesion.delete(producto)  # el cascade borra también sus movimientos
        self.sesion.commit()
        return producto

    # =============================================================== MOVIMIENTOS
    def _aplicar_movimiento(self, producto: Producto, tipo: str, cantidad: int,
                            observacion: str = "") -> Movimiento:
        """Actualiza las existencias del producto y crea el registro histórico."""
        if tipo == TIPO_ENTRADA:
            producto.agregar_unidades(cantidad)
        elif tipo == TIPO_SALIDA:
            producto.retirar_unidades(cantidad)
        else:
            raise InventarioError(f"Tipo de movimiento no válido: {tipo}")

        movimiento = Movimiento(tipo=tipo, cantidad=cantidad, precio_unitario=producto.precio,
                                observacion=observacion.strip() or None)
        producto.movimientos.append(movimiento)  # relación 1:N gestionada por el ORM
        return movimiento

    def _registrar_movimiento(self, codigo: str, tipo: str, cantidad: int, observacion: str):
        producto = self.obtener_producto(codigo)
        try:
            movimiento = self._aplicar_movimiento(producto, tipo, cantidad, observacion)
        except ValueError as error:
            self.sesion.rollback()
            raise InventarioError(str(error)) from error
        self.sesion.commit()
        return movimiento

    def registrar_entrada(self, codigo: str, cantidad: int, observacion: str = "") -> Movimiento:
        """Ingreso de mercancía (compra a proveedor, devolución de cliente...)."""
        return self._registrar_movimiento(codigo, TIPO_ENTRADA, cantidad, observacion)

    def registrar_salida(self, codigo: str, cantidad: int, observacion: str = "") -> Movimiento:
        """Salida de mercancía (venta, producto dañado o vencido...)."""
        return self._registrar_movimiento(codigo, TIPO_SALIDA, cantidad, observacion)

    def historial_movimientos(self, codigo: str | None = None, limite: int = 20) -> list[Movimiento]:
        consulta = select(Movimiento).order_by(Movimiento.fecha.desc(), Movimiento.id.desc())
        if codigo:
            producto = self.obtener_producto(codigo)
            consulta = consulta.where(Movimiento.producto_id == producto.id)
        return list(self.sesion.scalars(consulta.limit(limite)))

    # ================================================================== REPORTES
    def productos_con_stock_bajo(self) -> list[Producto]:
        """Productos cuya cantidad es menor o igual a su stock mínimo."""
        alertas = []
        for producto in self.listar_productos():
            if producto.tiene_stock_bajo():
                alertas.append(producto)
        alertas.sort(key=lambda p: p.cantidad)  # los más críticos primero
        return alertas

    def valor_total_inventario(self) -> float:
        total = 0.0
        for producto in self.listar_productos():
            total += producto.valor_total()
        return total

    def valor_por_categoria(self) -> dict:
        """Devuelve {categoria: {"productos": n, "unidades": n, "valor": $}}."""
        resumen = {}
        for producto in self.listar_productos():
            nombre = producto.categoria.nombre if producto.categoria else "Sin categoría"
            if nombre not in resumen:
                resumen[nombre] = {"productos": 0, "unidades": 0, "valor": 0.0}
            resumen[nombre]["productos"] += 1
            resumen[nombre]["unidades"] += producto.cantidad
            resumen[nombre]["valor"] += producto.valor_total()
        return resumen

    def resumen_general(self) -> dict:
        productos = self.listar_productos()
        agotados = [p for p in productos if p.cantidad == 0]
        return {
            "total_productos": len(productos),
            "total_unidades": sum(p.cantidad for p in productos),
            "valor_total": self.valor_total_inventario(),
            "agotados": len(agotados),
            "stock_bajo": len(self.productos_con_stock_bajo()),
        }

    # ============================================================ DATOS DE PRUEBA
    def cargar_datos_ejemplo(self) -> int:
        """Carga categorías y productos de prueba. Devuelve cuántos productos se crearon."""
        ids_categorias = {}
        for nombre, descripcion in CATEGORIAS_EJEMPLO.items():
            categoria = self.buscar_categoria_por_nombre(nombre)
            if categoria is None:
                categoria = self.registrar_categoria(nombre, descripcion)
            ids_categorias[nombre] = categoria.id

        creados = 0
        for datos in PRODUCTOS_EJEMPLO:
            if self.buscar_por_codigo(datos["codigo"]) is not None:
                continue  # ya existe: no se duplica
            self.registrar_producto(
                codigo=datos["codigo"],
                nombre=datos["nombre"],
                precio=datos["precio"],
                cantidad=datos["cantidad"],
                stock_minimo=datos["stock_minimo"],
                categoria_id=ids_categorias[datos["categoria"]],
            )
            creados += 1
        return creados

    def cerrar(self) -> None:
        motor = self.sesion.get_bind()
        self.sesion.close()
        motor.dispose()  # libera las conexiones a SQLite
