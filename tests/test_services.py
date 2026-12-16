import unittest

from exceptions import StockError
from models import Product
from services import Inventory


class InventoryTest(unittest.TestCase):
    def setUp(self):
        self.inventory = Inventory()
        self.product = Product("BRK-001", 5, 5)
        self.inventory.add(self.product)

    def test_restock_boundary(self):
        self.assertFalse(self.product.needs_restock())
        self.inventory.move("BRK-001", "KELUAR", 1)
        self.assertTrue(self.product.needs_restock())

    def test_excess_keeps_balance(self):
        with self.assertRaises(StockError):
            self.inventory.move("BRK-001", "KELUAR", 6)
        self.assertEqual(self.product.stock, 5)

    def test_incoming(self):
        self.inventory.move("BRK-001", "MASUK", 3)
        self.assertEqual(self.product.stock, 8)
