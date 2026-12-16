"""Kesalahan aturan bisnis StokKu."""


class StockError(ValueError):
    """Mutasi tidak dapat diterapkan pada stok saat ini."""
