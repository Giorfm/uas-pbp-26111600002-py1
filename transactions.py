"""Perubahan inventori lokal untuk satu proses server StokKu."""

import re
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import RLock
from uuid import uuid4

from cleaning import (
    clean_products,
    number,
    required_fields,
)
from main import save_reports
from models import Product
from schemas import MOVEMENT_FIELDS, OUTPUT_FIELDS, PRODUCT_FIELDS
from services import Inventory
from storage import load_data, read_csv, write_csv

LOCK = RLock()
NUMBERS = ("harga_beli", "harga_jual", "stok_awal", "stok_minimum", "stok_akhir")


class InputError(ValueError):
    """Permintaan yang harus diperbaiki pengguna API."""

    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def active_folder(root):
    """Baca hasil impor sampai ada perubahan lokal pertama."""
    local = root / "lokal"
    previous = root / ".stokku-backup"
    if previous.exists() and not local.exists():
        previous.rename(local)
    return local if local.exists() else root


def load_rows(folder, filename, numbers):
    """Pulihkan bilangan yang disimpan sebagai teks dalam CSV."""
    rows = read_csv(folder / filename, required=OUTPUT_FIELDS[filename])
    for row in rows:
        for key in numbers:
            row[key] = int(row.get(key) or "")
    return rows


def validate_payload(data, allowed):
    """Batasi tipe, kolom, dan teks yang diekspor ke CSV."""
    if not isinstance(data, dict) or not data:
        raise InputError("Kirim objek JSON berisi data.")
    result = {}
    for key, value in data.items():
        if key not in allowed:
            raise InputError(f"Kolom {key} tidak diizinkan.")
        if key in (*NUMBERS, "jumlah"):
            if type(value) is not int:
                raise InputError(f"{key} harus berupa bilangan bulat.")
        elif not isinstance(value, str) or not value.strip():
            raise InputError(f"{key} harus berupa teks yang tidak kosong.")
        elif (
            value.strip().startswith(("=", "+", "-", "@"))
            or not value.strip().isprintable()
        ):
            raise InputError(f"Teks {key} tidak valid untuk CSV.")
        result[key] = str(value).strip()
    return result


def publish(root, inventory, products, moves, suppliers):
    """Siapkan semua CSV sebelum mengganti versi lokal yang aktif."""
    local = root / "lokal"
    backup = root / ".stokku-backup"
    with TemporaryDirectory(dir=root, prefix=".stokku-") as temp:
        stage = Path(temp) / "baru"
        stage.mkdir()
        write_csv(
            stage / "products_clean.csv", OUTPUT_FIELDS["products_clean.csv"], products
        )
        write_csv(stage / "movements_clean.csv", MOVEMENT_FIELDS, moves)
        save_reports(stage, inventory, products, moves, suppliers)
        if local.exists():
            if backup.exists():
                backup.rename(Path(temp) / "lama")
            local.rename(backup)
        try:
            stage.rename(local)
        except OSError:
            if backup.exists():
                backup.rename(local)
            raise


def update_inventory(root, action, data, sku=None):
    """Validasi satu operasi dan simpan hanya bila semua aturan terpenuhi."""
    folder = active_folder(root)
    products = load_rows(folder, "products_clean.csv", NUMBERS)
    moves = load_rows(folder, "movements_clean.csv", ("jumlah",))
    suppliers = load_data()[2]
    by_sku = {row["sku"]: row for row in products}
    inventory = Inventory()
    for row in products:
        inventory.add(Product(row["sku"], row["stok_akhir"], row["stok_minimum"]))

    warnings = []
    if action == "move":
        fields = ("sku", "jenis", "jumlah", "keterangan")
        raw = validate_payload(data, fields)
        try:
            row = required_fields(raw, fields)
            row["jumlah"] = number(row, "jumlah", 1)
        except ValueError as error:
            raise InputError(str(error)) from error
        sku = row["sku"]
        if sku not in by_sku:
            raise InputError("Produk tidak ditemukan.", 404)
        row["jenis"] = row["jenis"].upper()
        row["movement_id"] = "API-" + uuid4().hex.upper()
        row["tanggal"] = date.today().isoformat()
        try:
            inventory.move(sku, row["jenis"], row["jumlah"])
        except ValueError as error:
            raise InputError(str(error)) from error
        by_sku[sku]["stok_akhir"] = inventory.products[sku].stock
        moves.append(row)
    else:
        if action == "edit":
            sku = sku.strip().upper()
            if sku not in by_sku:
                raise InputError("Produk tidak ditemukan.", 404)
            changes = validate_payload(data, set(PRODUCT_FIELDS) - {"sku", "stok_awal"})
            raw = {key: str(by_sku[sku][key]) for key in PRODUCT_FIELDS}
            raw.update(changes)
        else:
            raw = validate_payload(data, PRODUCT_FIELDS)
        _, valid, errors, warnings = clean_products([raw], suppliers)
        if errors:
            raise InputError(errors[0]["alasan"])
        row = valid[0]
        sku = row["sku"]
        if action == "add":
            if not re.fullmatch(r"[A-Z0-9][A-Z0-9_-]*", sku):
                raise InputError("SKU hanya boleh memuat huruf, angka, - dan _.")
            if sku in by_sku:
                raise InputError("SKU sudah terdaftar.", 409)
            inventory.add(Product(sku, row["stok_awal"], row["stok_minimum"]))
            products.append(row)
        else:
            inventory.products[sku].minimum = row["stok_minimum"]
            by_sku[sku].update(row)
        row["stok_akhir"] = inventory.products[sku].stock

    publish(root, inventory, products, moves, suppliers)
    return {
        "data": row,
        "stok_akhir": inventory.products[sku].stock,
        "peringatan": warnings,
    }
