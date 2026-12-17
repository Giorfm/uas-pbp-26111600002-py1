# StokKu | Inventori Toko Sembako Berkah

UAS Project-Based Programming (Python) · Prog6 Reguler · PY-1 · NIM 26111600002

[Repositori GitHub](https://github.com/Giorfm/uas-pbp-26111600002-py1)

StokKu membantu Toko Sembako Berkah memeriksa stok, mencatat barang masuk dan keluar, serta menentukan produk yang perlu dipesan kembali. Program mengolah data CSV dan JSON melalui Python dan menyajikan hasilnya lewat API Flask lokal.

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
jalankan `py -3 -m venv .venv`. Pasang dependensi sebelum menguji Flask.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe app.py
```

## API Flask

Di Windows, klik dua kali `Jalankan-StokKu.cmd` untuk memeriksa koneksi dan membuka browser otomatis. Gunakan salah satu cara saja. Biarkan terminal tetap berjalan. Buka [daftar endpoint](http://127.0.0.1:8765/) di browser. Gunakan GET untuk membaca
hasil impor. Semua alamat berikut relatif terhadap `http://127.0.0.1:8765`.
Kolom terakhir menampilkan cuplikan respons, termasuk beberapa kolom dari baris pertama.

| Alamat | Kegunaan | Cuplikan JSON |
|---|---|---|
| `/` | Daftar alamat | `{"aplikasi":"StokKu"}` |
| `/api/data-awal` | Jumlah sebelum validasi | `{"produk":50,"mutasi":300,"pemasok":8}` |
| `/api/impor` | Hasil validasi dan peringatan | `{"produk":{"total":50,"diterima":43,"ditolak":7}}` |
| `/api/produk` | Produk valid | `{"jumlah":43}` |
| `/api/produk?q=premium&kategori=Sembako` | Cari sebagian nama atau SKU dan kategori lengkap | `{"jumlah":1,"data":[{"sku":"BRK-001"}]}` |
| `/api/produk/BRK-001` | Detail berdasarkan SKU | `{"sku":"BRK-001","stok_akhir":101}` |
| `/api/mutasi?sku=BRK-032&jenis=MASUK` | Riwayat per SKU dan arah | `{"jumlah":5}` |
| `/api/restock` | Kebutuhan dan estimasi tiba | `{"jumlah":2,"data":[{"sku":"BRK-014","kekurangan":19}]}` |
| `/api/persediaan` | Nilai per kategori dan total rupiah | `{"total":55789000}` |
| `/api/terlaris` | Peringkat penjualan | `{"jumlah":5,"data":[{"sku":"BRK-015","jumlah_terjual":23}]}` |

Filter opsional dapat dikombinasikan dan mengabaikan kapitalisasi. Tanpa filter,
`/api/mutasi` menampilkan 242 mutasi. Unduh laporan dengan membuka
`/api/restock.csv`, `/api/persediaan.csv` atau `/api/terlaris.csv`.
API menghitung tanggal tiba dari tanggal akses dan selisih hari pada laporan restock.
File di folder output tetap mencatat tanggal saat impor terakhir.

Parameter kosong, berulang, tidak dikenal atau jenis mutasi salah menghasilkan HTTP 400.
Contoh `/api/mutasi?jenis=RETUR` menghasilkan `{"error":"Jenis harus MASUK atau KELUAR."}`.
SKU yang tidak tersedia seperti `/api/produk/BRK-999` menghasilkan HTTP 404
dengan `{"error":"Produk tidak ditemukan."}`. Metode yang tidak didukung menghasilkan
HTTP 405. Jika hasil impor belum tersedia, API mengembalikan HTTP 503. Jalankan ulang
`main.py` untuk membuat hasil impor.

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
- `schemas.py` menyatukan definisi kolom untuk pembacaan dan penulisan CSV.
- `app.py` menangani permintaan JSON dan ekspor CSV. `local_server.py` memeriksa koneksi saat server dimulai.
- `transactions.py` memvalidasi perubahan dan menyimpan versi lokal beserta laporannya.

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

## Menulis data lewat API

Jalankan satu server lokal. Di terminal PowerShell kedua, sesuaikan alamat dengan
port yang muncul di terminal server. Contoh berikut menyimpan data sungguhan.
Jalankan satu kali agar transaksi tidak tercatat dua kali.

```powershell
$api = 'http://127.0.0.1:8765/api'
$produk = @{
    sku = 'DEMO-01'
    nama_produk = 'Kopi Bubuk 100g'
    kategori = 'Minuman'
    satuan = 'pak'
    harga_beli = 12000
    harga_jual = 15000
    stok_awal = 10
    stok_minimum = 5
    supplier_id = 'SUP01'
}
Invoke-RestMethod -Method Post -Uri "$api/produk" -ContentType 'application/json' -Body ($produk | ConvertTo-Json)
Invoke-RestMethod -Method Patch -Uri "$api/produk/DEMO-01" -ContentType 'application/json' -Body '{"harga_jual":16000}'
Invoke-RestMethod -Method Post -Uri "$api/mutasi" -ContentType 'application/json' -Body '{"sku":"DEMO-01","jenis":"KELUAR","jumlah":7,"keterangan":"Penjualan"}'
Invoke-RestMethod -Uri "$api/produk/DEMO-01"
```

| Metode dan alamat | Hasil contoh | Cuplikan respons |
|---|---|---|
| POST /api/produk | 201, produk baru | `{"data":{"sku":"DEMO-01"},"stok_akhir":10}` |
| PATCH /api/produk/DEMO-01 | 200, harga berubah | `{"data":{"harga_jual":16000},"stok_akhir":10}` |
| POST /api/mutasi | 201, perlu restock dua pak | `{"data":{"jenis":"KELUAR","jumlah":7},"stok_akhir":3}` |

Harga dan jumlah memakai bilangan bulat JSON. Harga jual di bawah harga beli
menghasilkan pesan di `peringatan`. SKU ganda menghasilkan HTTP 409. PATCH hanya
mengubah atribut produk selain SKU dan stok awal atau akhir. Gunakan MASUK atau
KELUAR untuk mengubah stok. Server menentukan ID dan tanggal mutasi. Jika jumlah
keluar melebihi stok, respons HTTP 400 berisi `{"error":"Stok tidak mencukupi."}`.

### Penyimpanan lokal

`transactions.py` menyiapkan dua CSV data dan tiga laporan di folder sementara
sebelum mengganti `output/lokal/`. API dan ekspor CSV membaca versi ini setelah
perubahan pertama. Versi sebelumnya disimpan di `output/.stokku-backup/`.
Kedua folder diabaikan Git. Salin folder lokal secara terpisah jika pindah komputer.
Impor ulang dengan `main.py` hanya membuat ulang hasil awal. Endpoint
`/api/impor` dan `/api/data-awal` selalu menggambarkan dataset awal.

Jalankan hanya satu proses server karena kunci transaksi hanya berlaku di dalam
proses tersebut. Jalankan impor saat server berhenti. Gunakan API di komputer
lokal karena belum ada autentikasi.

## Pengujian dan verifikasi

Jalankan tes dari folder utama setelah memasang dependensi. Tes impor dan transaksi
menggunakan direktori sementara sehingga transaksi contoh tidak masuk ke data toko.

| Modul pengujian | Hal yang diperiksa |
|---|---|
| `tests/test_cleaning.py` | Normalisasi spasi dan kapitalisasi SKU |
| `tests/test_import.py` | Duplikat, tanggal, urutan mutasi, saldo akhir serta kecocokan baris dan alasan penolakan dengan data asli |
| `tests/test_services.py` | Batas restock, barang masuk dan penolakan stok negatif |
| `tests/test_reports.py` | Nilai persediaan, pergantian tahun, urutan penjualan seri dan pengecualian barang rusak |
| `tests/test_api.py` | Filter, unduhan CSV serta respons JSON saat laporan hilang atau kolomnya tidak lengkap |
| `tests/test_transactions.py` | Perubahan produk, pembaruan laporan, input salah dan kegagalan menulis file |

Untuk memeriksa hasil secara manual, buka `output/products_rejected.csv`.
Baris 24 dari `data/products.csv` berisi BRK-023 dengan stok awal -4.
Produk itu ditolak dan tidak ikut dihitung dalam laporan persediaan.
Pada data awal, harga beli BRK-001 adalah Rp68.000 dan stok akhirnya 101 karung,
sehingga kontribusinya pada kategori Sembako adalah Rp6.868.000.

## Penggunaan AI

ChatGPT (Codex) membantu membaca panduan, memeriksa data, menyusun desain, menulis
kode impor, laporan, API Flask, dokumentasi dan tes. Ketiga laporan diperiksa ulang dengan
kueri SQLite terpisah atas CSV bersih. Verifikasi mencakup penghitungan ulang saldo tiap SKU,
perbandingan file hasil dua impor, pemeriksaan Ruff dan uji filter, respons error dan ekspor CSV dengan
Flask test client. Codex juga membantu mengaudit README dan menguji pelacakan baris ditolak serta validasi kolom laporan. Codex membantu menambahkan transaksi lokal yang diuji di folder
sementara, termasuk pembacaan ulang dari proses Python baru dan simulasi kegagalan
penulisan laporan. Jalankan `python -m pytest -q` dalam lingkungan virtual untuk mengulang tes.
