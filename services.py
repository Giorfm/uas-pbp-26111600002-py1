"""Layanan mutasi inventori."""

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
