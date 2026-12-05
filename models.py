"""
models.py
Modelos ORM: cada clase representa una tabla de la base de datos SQLite.

Relaciones:
  - Categoria 1 ---- N Producto     (una categoría agrupa muchos productos)
  - Producto  1 ---- N Movimiento   (un producto tiene muchas entradas/salidas)
"""

from datetime import datetime
from typing import Optional

from sqlalchemy import CheckConstraint, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base

TIPO_ENTRADA = "ENTRADA"
TIPO_SALIDA = "SALIDA"


class Categoria(Base):
    """Agrupa los productos (Granos, Lácteos, Bebidas, Aseo, ...)."""

    __tablename__ = "categorias"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nombre: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    descripcion: Mapped[Optional[str]] = mapped_column(String(200))

    # Relación 1:N -> lista de objetos Producto que pertenecen a la categoría.
    productos: Mapped[list["Producto"]] = relationship(back_populates="categoria")

    def __repr__(self) -> str:
        return f"Categoria(id={self.id}, nombre={self.nombre!r})"


class Producto(Base):
    """Producto que se vende en la tienda y cuyas existencias se controlan."""

    __tablename__ = "productos"
    __table_args__ = (
        CheckConstraint("precio >= 0", name="ck_producto_precio"),
        CheckConstraint("cantidad >= 0", name="ck_producto_cantidad"),
        CheckConstraint("stock_minimo >= 0", name="ck_producto_stock_minimo"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    codigo: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    nombre: Mapped[str] = mapped_column(String(100), nullable=False)
    precio: Mapped[float] = mapped_column(Float, nullable=False)
    cantidad: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    stock_minimo: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    categoria_id: Mapped[Optional[int]] = mapped_column(ForeignKey("categorias.id"))
    fecha_registro: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    # Relación N:1 con Categoria y 1:N con Movimiento.
    categoria: Mapped[Optional["Categoria"]] = relationship(back_populates="productos")
    movimientos: Mapped[list["Movimiento"]] = relationship(
        back_populates="producto",
        cascade="all, delete-orphan",  # al borrar el producto se borran sus movimientos
        order_by="Movimiento.fecha",
    )

    # ----------------------------------------------------------- comportamiento
    def valor_total(self) -> float:
        """Valor del producto en inventario = precio x cantidad."""
        return self.precio * self.cantidad

    def tiene_stock_bajo(self) -> bool:
        """True cuando las existencias llegan al mínimo configurado."""
        return self.cantidad <= self.stock_minimo

    def estado_stock(self) -> str:
        """Clasifica el producto según sus existencias."""
        if self.cantidad == 0:
            return "AGOTADO"
        elif self.cantidad <= self.stock_minimo:
            return "STOCK BAJO"
        else:
            return "DISPONIBLE"

    def agregar_unidades(self, cantidad: int) -> None:
        if cantidad <= 0:
            raise ValueError("La cantidad de entrada debe ser mayor que cero.")
        self.cantidad += cantidad

    def retirar_unidades(self, cantidad: int) -> None:
        if cantidad <= 0:
            raise ValueError("La cantidad de salida debe ser mayor que cero.")
        if cantidad > self.cantidad:
            raise ValueError(
                f"Existencias insuficientes: hay {self.cantidad} unidad(es) de '{self.nombre}'."
            )
        self.cantidad -= cantidad

    def __repr__(self) -> str:
        return f"Producto(codigo={self.codigo!r}, nombre={self.nombre!r}, cantidad={self.cantidad})"


class Movimiento(Base):
    """Registro histórico de cada entrada o salida de un producto."""

    __tablename__ = "movimientos"
    __table_args__ = (
        CheckConstraint("cantidad > 0", name="ck_movimiento_cantidad"),
        CheckConstraint("tipo IN ('ENTRADA', 'SALIDA')", name="ck_movimiento_tipo"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    producto_id: Mapped[int] = mapped_column(
        ForeignKey("productos.id", ondelete="CASCADE"), nullable=False
    )
    tipo: Mapped[str] = mapped_column(String(10), nullable=False)
    cantidad: Mapped[int] = mapped_column(Integer, nullable=False)
    precio_unitario: Mapped[float] = mapped_column(Float, nullable=False)
    fecha: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    observacion: Mapped[Optional[str]] = mapped_column(String(200))

    producto: Mapped["Producto"] = relationship(back_populates="movimientos")

    def valor(self) -> float:
        return self.cantidad * self.precio_unitario

    def __repr__(self) -> str:
        return f"Movimiento({self.tipo}, producto_id={self.producto_id}, cantidad={self.cantidad})"
