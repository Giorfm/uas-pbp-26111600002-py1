"""Impor dan validasi data StokKu."""

from collections import Counter
from datetime import date

from cleaning import MOVEMENT_FIELDS, PRODUCT_FIELDS, clean_movements, clean_products
from services import top_sales
from storage import OUTPUT, load_data, write_csv, write_json


def save_results(folder, name, fields, accepted, rejected, warnings):
    """Tulis dua CSV dan rangkum hasil untuk satu jenis data."""
    write_csv(folder / f"{name}_clean.csv", fields, accepted)
    columns = ("baris", *fields, "kolom_tambahan", "alasan")
    write_csv(folder / f"{name}_rejected.csv", columns, rejected)
    return {
        "total": len(accepted) + len(rejected),
        "diterima": len(accepted),
        "ditolak": len(rejected),
        "alasan": dict(Counter(row["alasan"] for row in rejected)),
        "peringatan": warnings,
    }


def run_import(folder=OUTPUT, today=None):
    """Hitung ulang semua saldo dari data sumber setiap kali program dijalankan."""
    products, movements, suppliers = load_data()
    inventory, clean, rejected, warnings = clean_products(products, suppliers)
    valid, invalid, notes = clean_movements(movements, inventory)
    for row in clean:
        row["stok_akhir"] = inventory.products[row["sku"]].stock
    folder.mkdir(exist_ok=True, parents=True)
    summary = {
        "produk": save_results(
            folder,
            "products",
            (*PRODUCT_FIELDS, "stok_akhir"),
            clean,
            rejected,
            warnings,
        ),
        "mutasi": save_results(
            folder, "movements", MOVEMENT_FIELDS, valid, invalid, notes
        ),
    }
    write_json(folder / "import_summary.json", summary)
    save_reports(folder, inventory, clean, valid, suppliers, today)
    return summary


def save_reports(folder, inventory, clean, valid, suppliers, today=None):
    """Gunakan perhitungan yang sama untuk impor dan transaksi API."""
    write_csv(
        folder / "inventory_value.csv",
        ("kategori", "nilai_persediaan"),
        inventory.category_values(clean),
    )
    write_csv(
        folder / "restock.csv",
        (
            "sku",
            "nama_produk",
            "stok_akhir",
            "stok_minimum",
            "kekurangan",
            "satuan",
            "supplier",
            "tanggal_pesan",
            "estimasi_tiba",
        ),
        inventory.restock_list(clean, suppliers, today or date.today()),
    )
    write_csv(
        folder / "top_sales.csv",
        ("peringkat", "sku", "nama_produk", "jumlah_terjual", "satuan"),
        top_sales(clean, valid),
    )


if __name__ == "__main__":
    for name, result in run_import().items():
        print(f"{name}: {result['diterima']} diterima, {result['ditolak']} ditolak")
        for message in result["peringatan"]:
            print("Peringatan:", message)
