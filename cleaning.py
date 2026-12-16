"""Normalisasi data inventori."""


def normalize_code(value: str) -> str:
    """Hilangkan spasi tepi dan seragamkan kapitalisasi kode."""
    return value.strip().upper()
