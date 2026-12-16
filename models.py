"""Model inventori StokKu."""

from dataclasses import dataclass

from exceptions import StockError


@dataclass
class Product:
    """Produk dengan saldo stok dalam satuan produk."""

    sku: str
    stock: int
    minimum: int

    def __post_init__(self):
        if self.stock < 0 or self.minimum < 0:
            raise StockError("Stok dan batas minimum harus nonnegatif.")

    def needs_restock(self) -> bool:
        """Periksa apakah stok berada di bawah batas minimum."""
        return self.stock < self.minimum
