"""Pembacaan data sumber StokKu."""

import csv
import json
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"


def read_csv(path: Path, required=()) -> list[dict]:
    """Baca semua baris tanpa mengubah nilai mentah."""
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source, strict=bool(required))
        if required:
            header = reader.fieldnames or []
            if len(set(header)) != len(header) or not set(required).issubset(header):
                raise ValueError(f"Header {path.name} tidak lengkap atau berulang.")
        rows = list(reader)
        if required and any(None in row or None in row.values() for row in rows):
            raise ValueError(f"Jumlah kolom {path.name} tidak konsisten.")
        return rows


def load_data() -> tuple[list, list, list]:
    """Baca produk, mutasi, dan pemasok dalam urutan tetap."""
    with (DATA / "suppliers.json").open(encoding="utf-8-sig") as source:
        suppliers = json.load(source)["suppliers"]
    return (
        read_csv(DATA / "products.csv"),
        read_csv(DATA / "stock_movements_seed.csv"),
        suppliers,
    )


OUTPUT = DATA.parent / "output"


def write_csv(path, fields, rows):
    """Tulis header meski tidak ada baris data."""
    with path.open("w", encoding="utf-8", newline="") as target:
        writer = csv.DictWriter(target, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_json(path, data):
    """Simpan ringkasan impor dengan indentasi."""
    with path.open("w", encoding="utf-8", newline="") as target:
        json.dump(data, target, ensure_ascii=False, indent=2)
        target.write("\n")
