"""
Pruebas automáticas del sistema de inventario.
Usan una base de datos SQLite en memoria, así que no modifican inventario.db.

Ejecutar desde la carpeta del proyecto:  python -m unittest discover -s tests -v
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from database import configurar_bd  # noqa: E402
from inventario import Inventario, InventarioError  # noqa: E402


class PruebasInventario(unittest.TestCase):

    def setUp(self):
        self.inv = Inventario(configurar_bd("sqlite:///:memory:"))
        self.granos = self.inv.registrar_categoria("Granos", "Arroz y similares")
        self.inv.registrar_producto("p001", "Arroz 500 g", 2800, 20, 5, self.granos.id)

    def tearDown(self):
        self.inv.cerrar()

    def test_registrar_producto_normaliza_codigo(self):
        producto = self.inv.buscar_por_codigo("P001")
        self.assertIsNotNone(producto)
        self.assertEqual(producto.categoria.nombre, "Granos")
        self.assertEqual(producto.cantidad, 20)

    def test_codigo_duplicado(self):
        with self.assertRaises(InventarioError):
            self.inv.registrar_producto("P001", "Otro", 1000)

    def test_cantidad_inicial_genera_movimiento(self):
        historial = self.inv.historial_movimientos("P001")
        self.assertEqual(len(historial), 1)
        self.assertEqual(historial[0].tipo, "ENTRADA")

    def test_entrada_y_salida_actualizan_existencias(self):
        self.inv.registrar_entrada("P001", 10, "Compra")
        self.inv.registrar_salida("P001", 25, "Venta")
        self.assertEqual(self.inv.obtener_producto("P001").cantidad, 5)
        self.assertEqual(len(self.inv.historial_movimientos("P001")), 3)

    def test_salida_mayor_a_existencias(self):
        with self.assertRaises(InventarioError):
            self.inv.registrar_salida("P001", 999)
        self.assertEqual(self.inv.obtener_producto("P001").cantidad, 20)

    def test_alerta_stock_bajo(self):
        self.assertEqual(self.inv.productos_con_stock_bajo(), [])
        self.inv.registrar_salida("P001", 15)
        alertas = self.inv.productos_con_stock_bajo()
        self.assertEqual([p.codigo for p in alertas], ["P001"])
        self.assertEqual(alertas[0].estado_stock(), "STOCK BAJO")

    def test_valor_total_y_por_categoria(self):
        self.inv.registrar_producto("P002", "Agua 600 ml", 1800, 10)
        self.assertAlmostEqual(self.inv.valor_total_inventario(), 2800 * 20 + 1800 * 10)
        resumen = self.inv.valor_por_categoria()
        self.assertEqual(resumen["Granos"]["unidades"], 20)
        self.assertEqual(resumen["Sin categoría"]["valor"], 18000)

    def test_actualizar_producto(self):
        self.inv.actualizar_producto("P001", {"precio": 3000, "stock_minimo": 25})
        producto = self.inv.obtener_producto("P001")
        self.assertEqual(producto.precio, 3000)
        self.assertTrue(producto.tiene_stock_bajo())

    def test_actualizar_campo_no_permitido(self):
        with self.assertRaises(InventarioError):
            self.inv.actualizar_producto("P001", {"cantidad": 1000})

    def test_eliminar_producto_borra_movimientos(self):
        self.inv.eliminar_producto("P001")
        self.assertIsNone(self.inv.buscar_por_codigo("P001"))
        self.assertEqual(self.inv.historial_movimientos(), [])

    def test_datos_de_prueba_no_se_duplican(self):
        # P001 y la categoría Granos ya existen (setUp): se crean los 9 restantes.
        self.assertEqual(self.inv.cargar_datos_ejemplo(), 9)
        self.assertEqual(self.inv.cargar_datos_ejemplo(), 0)
        self.assertEqual(len(self.inv.listar_categorias()), 5)


if __name__ == "__main__":
    unittest.main()
