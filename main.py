"""Pemeriksaan awal data inventori."""

from collections import Counter

from cleaning import normalize_code
from storage import load_data


def main():
    """Tampilkan jumlah data mentah dan kode produk berulang."""
    products, movements, suppliers = load_data()
    counts = Counter(normalize_code(row["sku"]) for row in products)
    duplicates = sorted(sku for sku, count in counts.items() if count > 1)
    print(f"Produk mentah: {len(products)} baris, {len(counts)} SKU unik")
    print(f"Mutasi: {len(movements)} | Pemasok: {len(suppliers)}")
    print("SKU berulang:", ", ".join(duplicates) or "tidak ada")


if __name__ == "__main__":
    main()
