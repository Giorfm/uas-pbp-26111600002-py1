"""Validasi data per baris dan penerapan mutasi secara kronologis."""

import re
from datetime import date

from models import Product
from services import Inventory

PRODUCT_FIELDS = (
    "sku",
    "nama_produk",
    "kategori",
    "satuan",
    "harga_beli",
    "harga_jual",
    "stok_awal",
    "stok_minimum",
    "supplier_id",
)
MOVEMENT_FIELDS = ("movement_id", "tanggal", "sku", "jenis", "jumlah", "keterangan")


def normalize_code(value: str) -> str:
    """Hilangkan spasi tepi dan seragamkan kapitalisasi kode."""
    return value.strip().upper()


def required_fields(raw, fields):
    """Bersihkan spasi dan laporkan kolom yang hilang."""
    if None in raw:
        raise ValueError("Jumlah kolom berlebih.")
    row = {}
    for field in fields:
        value = (raw.get(field) or "").strip()
        if not value:
            raise ValueError(f"{field} kosong.")
        row[field] = value
    row["sku"] = normalize_code(row["sku"])
    return row


def number(row, key, minimum):
    """Baca bilangan bulat sesuai batas bawah kolom."""
    if not re.fullmatch(r"[+-]?[0-9]+", row[key]):
        raise ValueError(f"{key} harus berupa bilangan bulat.")
    value = int(row[key])
    if value < minimum:
        raise ValueError(f"{key} minimal {minimum}.")
    return value


def rejection(line, raw, error):
    """Pertahankan data asli dan catat kesalahan pertama."""
    row = dict(raw)
    extra = row.pop(None, [])
    return {"baris": line, **row, "kolom_tambahan": extra or "", "alasan": str(error)}


def clean_products(rows, suppliers):
    """Bangun inventori hanya dari produk valid dan unik."""
    supplier_ids = {normalize_code(s["supplier_id"]) for s in suppliers}
    inventory = Inventory()
    accepted, rejected, warnings = [], [], []
    for line, raw in enumerate(rows, 2):
        try:
            row = required_fields(raw, PRODUCT_FIELDS)
            row["supplier_id"] = normalize_code(row["supplier_id"])
            if row["supplier_id"] not in supplier_ids:
                raise ValueError("Supplier tidak terdaftar.")
            for key in ("harga_beli", "harga_jual", "stok_awal", "stok_minimum"):
                row[key] = number(row, key, 0)
            inventory.add(Product(row["sku"], row["stok_awal"], row["stok_minimum"]))
        except ValueError as error:
            rejected.append(rejection(line, raw, error))
            continue
        if row["harga_jual"] < row["harga_beli"]:
            warnings.append(f"{row['sku']}: harga jual di bawah harga beli.")
        accepted.append(row)
    return inventory, accepted, rejected, warnings


def clean_movements(rows, inventory):
    """Urutkan tanggal valid, lalu terapkan mutasi yang lolos aturan stok."""
    pending, accepted, rejected, warnings = [], [], [], []
    for line, raw in enumerate(rows, 2):
        try:
            row = required_fields(raw, MOVEMENT_FIELDS)
            try:
                day = date.fromisoformat(row["tanggal"])
                if day.isoformat() != row["tanggal"]:
                    raise ValueError
            except ValueError:
                raise ValueError("Tanggal tidak valid, gunakan YYYY-MM-DD.") from None
            row["movement_id"] = normalize_code(row["movement_id"])
            row["jenis"] = normalize_code(row["jenis"])
            row["jumlah"] = number(row, "jumlah", 1)
            pending.append((day, line, raw, row))
        except ValueError as error:
            rejected.append(rejection(line, raw, error))

    seen = set()
    for day, line, raw, row in sorted(pending):
        code = row["movement_id"]
        if (
            row["jenis"] == "KELUAR"
            and row["keterangan"].lower() == "pembelian dari supplier"
        ):
            warnings.append(f"{code}: jenis KELUAR dengan keterangan pembelian.")
        try:
            if code in seen:
                raise ValueError("ID mutasi duplikat.")
            inventory.move(row["sku"], row["jenis"], row["jumlah"])
        except ValueError as error:
            rejected.append(rejection(line, raw, error))
            continue
        seen.add(code)
        accepted.append(row)
    rejected.sort(key=lambda item: item["baris"])
    return accepted, rejected, warnings
