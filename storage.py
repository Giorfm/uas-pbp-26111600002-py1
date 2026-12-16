"""Pembacaan data sumber StokKu."""

import csv
import json
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"


def read_csv(path: Path) -> list[dict]:
    """Baca semua baris tanpa mengubah nilai mentah."""
    with path.open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))


def load_data() -> tuple[list, list, list]:
    """Baca produk, mutasi, dan pemasok dalam urutan tetap."""
    with (DATA / "suppliers.json").open(encoding="utf-8-sig") as source:
        suppliers = json.load(source)["suppliers"]
    return (
        read_csv(DATA / "products.csv"),
        read_csv(DATA / "stock_movements_seed.csv"),
        suppliers,
    )
