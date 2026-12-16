# StokKu | Inventori Toko Sembako Berkah

UAS Project-Based Programming (Python) · Prog6 Reguler · PY-1 · NIM 26111600002

[Repositori GitHub](https://github.com/Giorfm/uas-pbp-26111600002-py1)

## Tahap awal

Program membaca data asli tanpa mengubah file, menghitung SKU unik dan menemukan duplikat.
Aturan mutasi sudah diuji secara terpisah. Proses impor lengkap dan laporan masih dalam rancangan.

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

## Temuan data dan rencana validasi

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

- `main.py` mengatur pemeriksaan awal. `storage.py` membaca CSV dan JSON dari `data/`.
- `cleaning.py` menyeragamkan kode. Validasi per baris akan menangkap kesalahan dan menyimpan alasannya.
- `models.py` berisi Product dengan SKU, stok dan batas minimum. Metode needs_restock memeriksa stok < minimum.
- `services.py` berisi Inventory. Metode add mencegah SKU ganda. Metode move menerima MASUK atau KELUAR dalam jumlah bulat positif. StockError di `exceptions.py` menjaga saldo tetap sama saat mutasi ditolak.
- `app.py` menyediakan API JSON. `tests/` memeriksa normalisasi dan logika stok.

List mempertahankan urutan baris. Tuple mengembalikan tiga kelompok data dalam urutan tetap.
Dict menghubungkan SKU dengan produk. Set membatasi pilihan jenis mutasi.

## Rencana keluaran

Proses mutasi menurut tanggal dan urutan baris pada tanggal yang sama. Simpan data bersih,
baris ditolak beserta alasan, ringkasan impor dan laporan di `output/`.
Daftar restock memuat pemasok dan perkiraan kedatangan hari ini ditambah lead time.
Jumlahkan stok akhir dikali harga beli per kategori. Urutkan lima produk berdasarkan
jumlah unit KELUAR karena Penjualan, dengan mengecualikan barang rusak atau kedaluwarsa.

## Penggunaan AI

ChatGPT (Codex) membantu membaca panduan, memeriksa data, menyusun desain, menulis kode awal,
dokumentasi dan tes. Verifikasi awal dilakukan dengan menjalankan main.py dan unittest,
termasuk pemeriksaan bahwa transaksi melebihi stok tidak mengubah saldo. API belum diuji.
