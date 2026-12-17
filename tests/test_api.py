"""Pengujian API dengan hasil impor sementara."""

import csv
import io
import unittest
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from app import app
from main import run_import


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        folder = Path(cls.temp.name)
        run_import(folder, today=date(2025, 1, 1))
        config = patch.dict(app.config, OUTPUT=folder, TESTING=True)
        config.start()
        cls.addClassCleanup(config.stop)
        cls.client = app.test_client()

    def test_index(self):
        for path in self.client.get("/").json["endpoint"]:
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.is_json, not path.endswith(".csv"))
                if path.endswith(".csv"):
                    self.assertIn("attachment", response.headers["Content-Disposition"])

    def test_import(self):
        self.assertEqual(self.client.get("/api/data-awal").json["produk"], 50)
        self.assertEqual(self.client.get("/api/impor").json["mutasi"]["ditolak"], 58)

    def test_combined_filters(self):
        result = self.client.get("/api/produk?q=PREMIUM&kategori=sembako").json
        self.assertEqual(result["jumlah"], 1)
        self.assertEqual(result["data"][0], self.client.get("/api/produk/brk-001").json)
        self.assertEqual(result["data"][0]["stok_akhir"], 101)
        self.assertEqual(self.client.get("/api/produk?q=brk-001").json["jumlah"], 1)

    def test_movements(self):
        rows = self.client.get("/api/mutasi?sku=brk-032&jenis=masuk").json["data"]
        self.assertTrue(rows)
        for row in rows:
            self.assertEqual((row["sku"], row["jenis"]), ("BRK-032", "MASUK"))

    def test_reports(self):
        self.assertEqual(self.client.get("/api/persediaan").json["total"], 55789000)
        self.assertEqual(
            self.client.get("/api/terlaris").json["data"][0]["jumlah_terjual"], 23
        )
        row = self.client.get("/api/restock").json["data"][0]
        self.assertEqual(
            row["estimasi_tiba"], (date.today() + timedelta(days=4)).isoformat()
        )
        download = self.client.get("/api/restock.csv").get_data(as_text=True)
        self.assertEqual(
            next(csv.DictReader(io.StringIO(download)))["estimasi_tiba"],
            row["estimasi_tiba"],
        )

    def test_errors(self):
        for path, code in [
            ("/api/produk?q=", 400),
            ("/api/produk?q=A&q=B", 400),
            ("/api/produk?harga=1", 400),
            ("/api/mutasi?jenis=retur", 400),
            ("/api/produk/BRK-999", 404),
            ("/api/produk?kategori=xyz", 404),
            ("/api/xyz", 404),
            ("/tidak/ada", 404),
        ]:
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, code)
                self.assertTrue(response.json["error"])
        response = self.client.delete("/api/produk")
        self.assertEqual(response.status_code, 405)
        self.assertTrue(response.is_json)

    def test_invalid_report_returns_json(self):
        with TemporaryDirectory() as temp, patch.dict(app.config, OUTPUT=Path(temp)):
            path = Path(temp) / "restock.csv"
            path.write_text("sku,stok_akhir\nBRK-001,0\n", encoding="utf-8")
            response = self.client.get("/api/restock")
            self.assertEqual(response.status_code, 503)
            self.assertIn("error", response.json)

    def test_missing_output(self):
        with TemporaryDirectory() as temp, patch.dict(app.config, OUTPUT=Path(temp)):
            response = self.client.get("/api/impor")
            self.assertEqual(response.status_code, 503)
            self.assertIn("main.py", response.json["error"])
