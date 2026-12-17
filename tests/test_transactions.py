"""Uji tulis API tanpa menyentuh keluaran proyek."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from app import app
from main import run_import


class TransactionTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        run_import(self.root)
        config = patch.dict(app.config, OUTPUT=self.root, TESTING=True)
        config.start()
        self.addCleanup(config.stop)
        self.client = app.test_client()
        self.product = self.client.get("/api/produk/BRK-001").json
        self.product.pop("stok_akhir")
        self.product.update(
            sku="tes-1", stok_awal=30, stok_minimum=5, harga_beli=100, harga_jual=90
        )
        self.sale = {
            "sku": "tes-1",
            "jenis": "keluar",
            "jumlah": 27,
            "keterangan": "Penjualan",
        }

    def test_full_cycle(self):
        response = self.client.post("/api/produk", json=self.product)
        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.json["peringatan"])
        sale = self.client.post("/api/mutasi", json=self.sale)
        self.assertEqual(sale.status_code, 201)
        self.assertEqual(sale.json["stok_akhir"], 3)
        edit = self.client.patch(
            "/api/produk/tes-1", json={"harga_beli": 200, "nama_produk": "Contoh"}
        )
        self.assertEqual(edit.status_code, 200)
        self.assertEqual(edit.json["data"]["stok_akhir"], 3)
        run_import(self.root)
        client = app.test_client()
        self.assertEqual(client.get("/api/persediaan").json["total"], 55789600)
        self.assertEqual(client.get("/api/terlaris").json["data"][0]["sku"], "TES-1")
        self.assertIn("Contoh", client.get("/api/terlaris.csv").get_data(as_text=True))
        self.assertEqual(client.get("/api/restock").json["data"][-1]["kekurangan"], 2)
        self.assertEqual(client.get("/api/impor").json["produk"]["total"], 50)
        self.assertEqual(client.get("/api/mutasi?sku=tes-1").json["jumlah"], 1)
        self.sale.update(jenis="MASUK", jumlah=2, keterangan="Pembelian")
        self.assertEqual(
            client.post("/api/mutasi", json=self.sale).json["stok_akhir"], 5
        )
        self.assertEqual(client.get("/api/restock").json["jumlah"], 2)

    def test_invalid_writes(self):
        for path, payload, code in [
            ("produk", {}, 400),
            ("produk", dict(self.product, supplier_id="SUP99"), 400),
            ("produk", dict(self.product, sku="brk-001"), 409),
            ("mutasi", self.sale, 404),
            ("mutasi", dict(self.sale, sku="BRK-014"), 400),
            ("mutasi", dict(self.sale, sku="BRK-001", jumlah=True), 400),
            ("mutasi", dict(self.sale, sku="BRK-001", jumlah=0), 400),
        ]:
            with self.subTest(payload=payload):
                result = self.client.post("/api/" + path, json=payload)
                self.assertEqual(result.status_code, code)
                self.assertTrue(result.json["error"])
        for field in ("stok_awal", "stok_akhir", "sku"):
            self.assertEqual(
                self.client.patch("/api/produk/BRK-001", json={field: 1}).status_code,
                400,
            )
        self.assertFalse((self.root / "lokal").exists())

    def test_failed_report_preserves_previous_data(self):
        self.client.post("/api/produk", json=self.product)
        with patch("transactions.save_reports", side_effect=OSError("Gagal menulis")):
            self.assertEqual(
                self.client.post("/api/mutasi", json=self.sale).status_code, 503
            )
        self.assertEqual(self.client.get("/api/produk/tes-1").json["stok_akhir"], 30)
