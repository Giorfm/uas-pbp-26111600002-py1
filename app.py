"""API awal untuk memeriksa jumlah data sumber."""

from flask import Flask, jsonify

from storage import load_data

app = Flask(__name__)


@app.get("/api/data-awal")
def raw_summary():
    """Tampilkan jumlah baris sebelum validasi."""
    products, movements, suppliers = load_data()
    return jsonify(produk=len(products), mutasi=len(movements), pemasok=len(suppliers))
