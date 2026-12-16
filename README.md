# StokKu | Inventori Toko Sembako Berkah

UAS Project-Based Programming (Python) · Prog6 Reguler · PY-1 · NIM 26111600002

[Repositori GitHub](https://github.com/Giorfm/uas-pbp-26111600002-py1)

## Hasil impor data awal

Jalankan `main.py` untuk membuat ulang lima file impor dan tiga laporan di `output/`.
File asli di `data/` tetap utuh. Jumlah diterima dan ditolak berasal dari impor dataset PY-1.

| Data | Diterima | Ditolak | File hasil |
|---|---:|---:|---|
| Produk | 43 | 7 | `products_clean.csv`, `products_rejected.csv` |
| Mutasi | 242 | 58 | `movements_clean.csv`, `movements_rejected.csv` |

`import_summary.json` memuat jumlah per alasan serta peringatan. CSV penolakan menyimpan
nomor baris (header dihitung sebagai baris 1), nilai asal, dan alasan pertama.
Kolom stok_akhir di produk bersih dihitung setelah seluruh mutasi yang diterima.

## Cara menjalankan

Gunakan Python 3.10 atau lebih baru dari folder utama proyek. Jika belum ada lingkungan virtual,
jalankan `py -3 -m venv .venv`. Pemeriksaan awal dan tes bawaan tidak membutuhkan paket tambahan.

```powershell
.\.venv\Scripts\python.exe main.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Untuk menjalankan API dan pemeriksaan kode, pasang dependensi terlebih dahulu.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m flask --app app run
```

Respons yang diharapkan dari [GET /api/data-awal](http://127.0.0.1:5000/api/data-awal)
adalah `{"produk":50,"mutasi":300,"pemasok":8}`. Angka ini menunjukkan jumlah sebelum validasi.

## Temuan data dan keputusan validasi

| Temuan | Keputusan |
|---|---|
| 50 baris produk, 48 SKU unik | Simpan kemunculan valid pertama. Catat duplikat BRK-013 dan BRK-027. |
| Stok negatif BRK-023, stok teks BRK-034, harga jual kosong BRK-010 dan BRK-041 | Tolak dan catat kolom bermasalah. |
| SUP15 pada BRK-045 tidak ada di daftar pemasok | Tolak referensi yang tidak ditemukan. |
| Harga jual BRK-006, BRK-018 dan BRK-031 di bawah harga beli | Beri peringatan tanpa mengganti harga. |
| Kode brk-012 dan jenis keluar | Rapikan spasi dan ubah ke huruf kapital. |
| Tanggal 2025-11-31, kemarin atau format ambigu | Terima tanggal kalender valid dalam format YYYY-MM-DD. Catat penolakan lainnya. |
| Jenis RETUR, jumlah kosong atau lima, SKU tak terdaftar | Tolak sebelum saldo berubah. |

## Desain

- `main.py` mengatur impor dan pembuatan ringkasan. `storage.py` membaca CSV dan JSON dari `data/`.
- `cleaning.py` menyeragamkan kode. Validasi per baris menangkap kesalahan dan menyimpan alasannya.
- `models.py` berisi Product dengan SKU, stok dan batas minimum. Metode needs_restock memeriksa stok < minimum.
- `services.py` berisi Inventory. Metode add mencegah SKU ganda. Metode move menerima MASUK atau KELUAR dalam jumlah bulat positif. StockError di `exceptions.py` menjaga saldo tetap sama saat mutasi ditolak.
- `app.py` menyediakan API JSON. `tests/` memeriksa normalisasi dan logika stok.

List mempertahankan urutan baris. Tuple mengembalikan tiga kelompok data dalam urutan tetap.
Dict menghubungkan SKU dengan produk. Set membatasi pilihan jenis mutasi.

## Urutan pemrosesan

Produk divalidasi sebelum mutasi. Sebanyak 37 mutasi merujuk ke SKU yang tidak ada
dalam inventori valid, termasuk produk yang ditolak saat impor. Mutasi diproses
menurut tanggal, lalu urutan baris pada tanggal yang sama. Hanya ID mutasi yang
berhasil diterapkan yang dicatat dalam set untuk mencegah penghitungan ganda.

StockError mewarisi ValueError sehingga penanganan kesalahan per baris juga menangkap
pelanggaran aturan stok. Sebanyak 15 mutasi ditolak karena stok tidak mencukupi.
Kolom jenis menentukan arah mutasi. MV0005 dan MV0134 memiliki keterangan pembelian
meski jenisnya KELUAR. Keduanya diberi peringatan. MV0005 diterima dan MV0134 ditolak
karena saldo tidak cukup. Tanggal 11/05/2025 ditolak karena ambigu.

## Laporan inventori

| File CSV | Perhitungan di services.py | Hasil data awal |
|---|---|---|
| `inventory_value.csv` | Inventory.category_values menjumlahkan stok akhir × harga beli per kategori dalam rupiah. | Rp55.789.000 dari 9 kategori |
| `restock.csv` | Inventory.restock_list menggunakan Product.needs_restock untuk memilih stok di bawah minimum. | BRK-014 kurang 19 bungkus dan BRK-017 kurang 14 kaleng |
| `top_sales.csv` | top_sales menjumlahkan unit KELUAR dengan keterangan Penjualan per SKU menggunakan Counter. | Sarden Kaleng 155g memimpin dengan 23 kaleng |

Kekurangan adalah jumlah untuk mencapai batas minimum. Tanggal pesan diasumsikan
sama dengan tanggal lokal saat program dijalankan. Estimasi tiba menambahkan
lead time pemasok dalam hari kalender. Jalankan ulang program untuk memperbarui tanggal.
Peringkat penjualan mengabaikan barang rusak dan mutasi yang ditolak. Jika jumlah
terjual sama, SKU yang lebih kecil secara alfabetis didahulukan.

## Penggunaan AI

ChatGPT (Codex) membantu membaca panduan, memeriksa data, menyusun desain, menulis
kode impor, laporan, dokumentasi dan tes. Ketiga laporan diperiksa ulang dengan
kueri SQLite terpisah atas CSV bersih. Verifikasi mencakup penghitungan ulang saldo tiap SKU,
perbandingan file hasil dua impor, pemeriksaan Ruff dan uji endpoint data awal dengan
Flask test client. Jalankan `python -m pytest -q` dalam lingkungan virtual untuk mengulang tes.
