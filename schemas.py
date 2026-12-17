"""Nama dan urutan kolom CSV sumber dan keluaran StokKu."""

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


OUTPUT_FIELDS = {
    "products_clean.csv": (*PRODUCT_FIELDS, "stok_akhir"),
    "movements_clean.csv": MOVEMENT_FIELDS,
    "inventory_value.csv": ("kategori", "nilai_persediaan"),
    "top_sales.csv": ("peringkat", "sku", "nama_produk", "jumlah_terjual", "satuan"),
    "restock.csv": (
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
}
