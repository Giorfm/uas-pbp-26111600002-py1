"""Uji validasi dan rekonsiliasi saldo data awal."""

import unittest
from collections import Counter
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

from cleaning import clean_movements, clean_products
from main import run_import
from models import Product
from services import Inventory
from storage import load_data, read_csv


class ImportTests(unittest.TestCase):
    def setUp(self):
        self.products, self.movements, self.suppliers = load_data()

    def test_invalid_before_valid(self):
        row = self.products[0]
        _, valid, rejected, _ = clean_products(
            [dict(row, harga_jual=""), row, row], self.suppliers
        )
        self.assertEqual(len(valid), 1)
        self.assertEqual([r["baris"] for r in rejected], [2, 4])

    def test_price_warning_keeps_product(self):
        row = dict(self.products[0], harga_jual="1")
        _, valid, rejected, warnings = clean_products([row], self.suppliers)
        self.assertEqual((len(valid), len(rejected), len(warnings)), (1, 0, 1))

    def test_date_order_and_duplicate(self):
        inventory = Inventory()
        inventory.add(Product("X", 0, 1))
        sale = dict(
            self.movements[0],
            sku=" x ",
            jenis="keluar",
            jumlah="2",
            tanggal="2025-11-02",
            keterangan="Penjualan",
        )
        supply = dict(sale, movement_id="A", tanggal="2025-11-01", jenis="MASUK")
        valid, rejected, _ = clean_movements([sale, supply, supply], inventory)
        self.assertEqual([r["jenis"] for r in valid], ["MASUK", "KELUAR"])
        self.assertEqual(rejected[0]["baris"], 4)
        self.assertEqual(inventory.products["X"].stock, 0)

    def test_invalid_date_and_quantity(self):
        row = self.movements[0]
        invalid = [dict(row, tanggal="2025-11-31"), dict(row, jumlah="0")]
        _, rejected, _ = clean_movements(invalid, Inventory())
        self.assertIn("Tanggal", rejected[0]["alasan"])
        self.assertIn("jumlah", rejected[1]["alasan"])

    def test_rejected_rows_match_sources(self):
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            summary = run_import(folder)
            for key, name, source, count in [
                ("produk", "products", self.products, 7),
                ("mutasi", "movements", self.movements, 58),
            ]:
                rejected = read_csv(folder / f"{name}_rejected.csv")
                accepted = read_csv(folder / f"{name}_clean.csv")
                self.assertEqual(len(rejected), count)
                self.assertEqual(len({row["baris"] for row in rejected}), count)
                self.assertEqual(len(rejected) + len(accepted), len(source))
                reasons = Counter(row["alasan"] for row in rejected)
                self.assertEqual(reasons, summary[key]["alasan"])
                for row in rejected:
                    original = source[int(row["baris"]) - 2]
                    self.assertTrue(row["alasan"].strip())
                    self.assertEqual(original, {k: row[k] for k in original})

    def test_repeated_import_and_balances(self):
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            today = date(2026, 12, 17)
            summary = run_import(folder, today)
            before = {p.name: p.read_bytes() for p in folder.iterdir()}
            run_import(folder, today)
            self.assertEqual(before, {p.name: p.read_bytes() for p in folder.iterdir()})
            self.assertEqual(summary["produk"]["total"], len(self.products))
            self.assertEqual(summary["mutasi"]["total"], len(self.movements))
            products = read_csv(folder / "products_clean.csv")
            balance = {p["sku"]: int(p["stok_awal"]) for p in products}
            for move in read_csv(folder / "movements_clean.csv"):
                sign = {"MASUK": 1, "KELUAR": -1}[move["jenis"]]
                balance[move["sku"]] += sign * int(move["jumlah"])
                self.assertGreaterEqual(balance[move["sku"]], 0)
            self.assertEqual(
                balance, {p["sku"]: int(p["stok_akhir"]) for p in products}
            )
