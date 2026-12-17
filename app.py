"""API JSON StokKu untuk mengelola stok dan laporan."""

import csv
import io
import json
from datetime import date

from flask import Flask, Response, abort, g, jsonify, request
from werkzeug.exceptions import HTTPException

from storage import OUTPUT, load_data
from transactions import LOCK, InputError, active_folder, load_rows, update_inventory

app = Flask(__name__, static_folder=None)
app.config["OUTPUT"] = OUTPUT
app.json.sort_keys = False

REPORTS = {
    "restock": ("restock.csv", ("stok_akhir", "stok_minimum", "kekurangan")),
    "persediaan": ("inventory_value.csv", ("nilai_persediaan",)),
    "terlaris": ("top_sales.csv", ("peringkat", "jumlah_terjual")),
}


@app.errorhandler(HTTPException)
def http_error(error):
    """Pertahankan kode dan header HTTP sambil mengembalikan pesan JSON."""
    message = error.description
    if error.code == 404 and request.url_rule is None:
        message = "Endpoint tidak ditemukan."
    if error.code == 405:
        message = "Metode HTTP tidak diizinkan."
    response = error.get_response()
    response.data = app.json.dumps({"error": message})
    response.content_type = "application/json"
    return response


@app.errorhandler(OSError)
@app.errorhandler(ValueError)
@app.errorhandler(csv.Error)
def data_error(error):
    """Jangan tampilkan lokasi file atau traceback kepada pengguna."""
    app.logger.warning("Data tidak tersedia: %s", error)
    return jsonify(error="Data tidak dapat dibaca. Jalankan ulang main.py."), 503


@app.before_request
def validate_query():
    """Tolak parameter kosong, berulang, atau di luar daftar filter."""
    LOCK.acquire()
    g.locked = True
    if request.url_rule is None:
        return
    filters = {"products": {"q", "kategori"}, "movements": {"sku", "jenis"}}
    for key, values in request.args.lists():
        if key not in filters.get(request.endpoint, set()):
            abort(400, description=f"Parameter {key} tidak dikenal.")
        if len(values) != 1 or not values[0].strip():
            abort(
                400, description=f"Isi {key} satu kali dengan nilai yang tidak kosong."
            )


@app.teardown_request
def release_lock(error):
    """Lepaskan kunci setelah respons selesai, termasuk ketika terjadi error."""
    if g.pop("locked", False):
        LOCK.release()


def output_rows(filename, numbers):
    """Baca snapshot aktif dengan tipe bilangan yang sesuai."""
    return load_rows(active_folder(app.config["OUTPUT"]), filename, numbers)


@app.post("/api/produk")
@app.patch("/api/produk/<sku>")
@app.post("/api/mutasi")
def change(sku=None):
    """Tambah produk, ubah atribut atau catat mutasi hari ini."""
    if not request.is_json:
        abort(415, description="Gunakan Content-Type application/json.")
    data = request.get_json(silent=True)
    action = (
        "edit"
        if sku is not None
        else "move"
        if request.path == "/api/mutasi"
        else "add"
    )
    try:
        result = update_inventory(app.config["OUTPUT"], action, data, sku)
    except InputError as error:
        return jsonify(error=str(error)), error.status
    return jsonify(result), 200 if action == "edit" else 201


@app.get("/")
def index():
    """Tampilkan alamat yang dapat dibuka saat demonstrasi."""
    return jsonify(
        aplikasi="StokKu",
        operasi=["POST /api/produk", "PATCH /api/produk/<sku>", "POST /api/mutasi"],
        endpoint=[
            "/api/data-awal",
            "/api/impor",
            "/api/produk",
            "/api/produk/BRK-001",
            "/api/mutasi",
            *[f"/api/{key}" for key in REPORTS],
            *[f"/api/{key}.csv" for key in REPORTS],
        ],
    )


@app.get("/api/data-awal")
def raw_summary():
    """Tampilkan jumlah baris sebelum validasi."""
    products, movements, suppliers = load_data()
    return jsonify(produk=len(products), mutasi=len(movements), pemasok=len(suppliers))


@app.get("/api/impor")
def summary():
    """Tampilkan jumlah, alasan penolakan, dan peringatan."""
    path = app.config["OUTPUT"] / "import_summary.json"
    return jsonify(json.loads(path.read_text(encoding="utf-8")))


def product_rows():
    """Baca harga dan stok dari daftar produk valid."""
    return output_rows(
        "products_clean.csv",
        ("harga_beli", "harga_jual", "stok_awal", "stok_minimum", "stok_akhir"),
    )


@app.get("/api/produk")
def products():
    """Cari potongan SKU atau nama dan cocokkan kategori lengkap."""
    query = request.args.get("q", "").strip().casefold()
    category = request.args.get("kategori", "").strip().casefold()
    rows = [
        row
        for row in product_rows()
        if (not category or row["kategori"].casefold() == category)
        and (query in row["sku"].casefold() or query in row["nama_produk"].casefold())
    ]
    if not rows and request.args:
        abort(404, description="Produk tidak ditemukan.")
    return jsonify(jumlah=len(rows), data=rows)


@app.get("/api/produk/<sku>")
def detail(sku):
    """Ambil satu produk berdasarkan SKU."""
    for row in product_rows():
        if row["sku"] == sku.strip().upper():
            return jsonify(row)
    abort(404, description="Produk tidak ditemukan.")


@app.get("/api/mutasi")
def movements():
    """Saring transaksi valid berdasarkan SKU dan arah mutasi."""
    sku = request.args.get("sku", "").strip().upper()
    kind = request.args.get("jenis", "").strip().upper()
    if kind and kind not in {"MASUK", "KELUAR"}:
        abort(400, description="Jenis harus MASUK atau KELUAR.")
    rows = [
        row
        for row in output_rows("movements_clean.csv", ("jumlah",))
        if (not sku or row["sku"] == sku) and (not kind or row["jenis"] == kind)
    ]
    if not rows and request.args:
        abort(404, description="Mutasi tidak ditemukan.")
    return jsonify(jumlah=len(rows), data=rows)


@app.get("/api/<name>")
@app.get("/api/<name>.csv")
def report(name):
    """Sajikan laporan dalam JSON atau unduh CSV dengan tanggal terkini."""
    if name not in REPORTS:
        abort(404, description="Laporan tidak ditemukan.")
    filename, numbers = REPORTS[name]
    rows = output_rows(filename, numbers)
    if name == "restock":
        today = date.today()
        for row in rows:
            lead = date.fromisoformat(row["estimasi_tiba"]) - date.fromisoformat(
                row["tanggal_pesan"]
            )
            row["tanggal_pesan"] = today.isoformat()
            row["estimasi_tiba"] = (today + lead).isoformat()
    if request.path.endswith(".csv"):
        buffer = io.StringIO()
        with (active_folder(app.config["OUTPUT"]) / filename).open(
            encoding="utf-8-sig", newline=""
        ) as source:
            fields = next(csv.reader(source), [])
        writer = csv.DictWriter(buffer, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
        return Response(
            buffer.getvalue(),
            mimetype="text/csv",
            headers={"Content-Disposition": f"attachment; filename={filename}"},
        )
    if name == "persediaan":
        return jsonify(total=sum(r["nilai_persediaan"] for r in rows), data=rows)
    return jsonify(jumlah=len(rows), data=rows)


if __name__ == "__main__":
    import sys

    from local_server import serve

    serve(app, open_browser="--open" in sys.argv)
