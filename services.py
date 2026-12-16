"""Layanan mutasi inventori."""

from collections import Counter
from datetime import date, timedelta

from exceptions import StockError
from models import Product


class Inventory:
    """Kelola saldo produk berdasarkan SKU."""

    def __init__(self):
        self.products: dict[str, Product] = {}

    def add(self, product: Product):
        """Daftarkan satu SKU unik."""
        if product.sku in self.products:
            raise StockError("SKU sudah terdaftar.")
        self.products[product.sku] = product

    def move(self, sku: str, kind: str, quantity: int):
        """Ubah stok hanya jika seluruh syarat mutasi terpenuhi."""
        if sku not in self.products:
            raise StockError("SKU tidak ditemukan.")
        if kind not in {"MASUK", "KELUAR"}:
            raise StockError("Jenis mutasi tidak dikenal.")
        if type(quantity) is not int or quantity <= 0:
            raise StockError("Jumlah harus berupa bilangan bulat positif.")
        product = self.products[sku]
        balance = product.stock + (quantity if kind == "MASUK" else -quantity)
        if balance < 0:
            raise StockError("Stok tidak mencukupi.")
        product.stock = balance

    def category_values(self, products):
        """Jumlahkan nilai stok akhir dalam rupiah per kategori."""
        totals = Counter()
        for row in products:
            product = self.products[row["sku"]]
            totals[row["kategori"]] += product.stock * row["harga_beli"]
        return [
            {"kategori": category, "nilai_persediaan": value}
            for category, value in sorted(totals.items())
        ]

    def restock_list(self, products, suppliers, today: date):
        """Hitung kekurangan terhadap stok minimum dan tanggal tiba."""
        by_id = {s["supplier_id"].strip().upper(): s for s in suppliers}
        rows = []
        for row in products:
            product = self.products[row["sku"]]
            if not product.needs_restock():
                continue
            supplier = by_id[row["supplier_id"]]
            arrival = today + timedelta(days=supplier["lead_time_hari"])
            rows.append(
                {
                    "sku": product.sku,
                    "nama_produk": row["nama_produk"],
                    "stok_akhir": product.stock,
                    "stok_minimum": product.minimum,
                    "kekurangan": product.minimum - product.stock,
                    "satuan": row["satuan"],
                    "supplier": supplier["nama"],
                    "tanggal_pesan": today.isoformat(),
                    "estimasi_tiba": arrival.isoformat(),
                }
            )
        return rows


def top_sales(products, movements):
    """Urutkan penjualan berdasarkan unit, lalu SKU jika seri."""
    by_sku = {row["sku"]: row for row in products}
    sold = Counter()
    for row in movements:
        if row["jenis"] == "KELUAR" and row["keterangan"].casefold() == "penjualan":
            sold[row["sku"]] += row["jumlah"]
    ranking = sorted(sold, key=lambda sku: (-sold[sku], sku))
    return [
        {
            "peringkat": rank,
            "sku": sku,
            "nama_produk": by_sku[sku]["nama_produk"],
            "jumlah_terjual": sold[sku],
            "satuan": by_sku[sku]["satuan"],
        }
        for rank, sku in enumerate(ranking[:5], 1)
    ]
