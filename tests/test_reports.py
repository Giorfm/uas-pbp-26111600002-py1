"""Uji laporan menggunakan data kecil yang bisa dihitung manual."""

import unittest
from datetime import date

from models import Product
from services import Inventory, top_sales


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.inventory = Inventory()
        self.inventory.add(Product("A", 4, 5))
        self.inventory.add(Product("B", 5, 5))
        self.rows = [
            {
                "sku": sku,
                "nama_produk": sku,
                "satuan": "pak",
                "kategori": "Bumbu",
                "harga_beli": 100,
                "supplier_id": "S",
            }
            for sku in ("A", "B")
        ]

    def test_value_after_movement(self):
        self.inventory.move("B", "MASUK", 2)
        self.assertEqual(
            self.inventory.category_values(self.rows),
            [{"kategori": "Bumbu", "nilai_persediaan": 1100}],
        )

    def test_restock_threshold_and_new_year(self):
        suppliers = [{"supplier_id": "S", "nama": "Toko", "lead_time_hari": 2}]
        rows = self.inventory.restock_list(self.rows, suppliers, date(2026, 12, 31))
        self.assertEqual([row["sku"] for row in rows], ["A"])
        self.assertEqual(rows[0]["kekurangan"], 1)
        self.assertEqual(rows[0]["estimasi_tiba"], "2027-01-02")

    def test_only_sales_count(self):
        sale = {"sku": "A", "jenis": "KELUAR", "jumlah": 3, "keterangan": "Penjualan"}
        moves = [
            sale,
            sale,
            dict(sale, jenis="MASUK"),
            dict(sale, keterangan="Rusak/kadaluarsa"),
        ]
        self.assertEqual(top_sales(self.rows, moves)[0]["jumlah_terjual"], 6)

    def test_tie_and_limit(self):
        products = [{"sku": k, "nama_produk": k, "satuan": "pak"} for k in "FEDCBA"]
        moves = [
            {"sku": k, "jenis": "KELUAR", "jumlah": 4, "keterangan": "Penjualan"}
            for k in "FEDCBA"
        ]
        self.assertEqual([r["sku"] for r in top_sales(products, moves)], list("ABCDE"))
