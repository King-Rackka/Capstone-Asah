# Data Dictionary & Format Data Antar-Tim (H-03)

Kode tugas: DS-04 & DS-01 · Penanggung jawab: Anggun Ramadayanti, Abdur Rachman (DS)
Versi 1.2.3 · 7 Des 2026 · **Berlaku** — dipakai seed DS-03 (PR #16) dan dataset bulanan DS-07; butir yang belum final ada di §6
Acuan skema: [`docs/database-schema.md`](database-schema.md) · Rujukan dataset teks AI: [`docs/intent-definition.md`](intent-definition.md) (AI-01)

Dokumen ini mendefinisikan master produk, format CSV seed, dan aturan impor ke database Supabase. Semua nama kolom, enum, dan constraint mengikuti `docs/database-schema.md`; kalau ada yang berbeda, skema yang menang dan dokumen ini yang diperbaiki.

Kode revisi di kolom keterangan (V1–V7, F1–F2, N1–N6) merujuk ke review H-03 tanggal 25 Nov.

---

## 1. Pertanyaan bisnis & peran data (DS-01)

| No | Pertanyaan bisnis UMKM | Kebutuhan data | Sumber data | Output analisis |
| --- | --- | --- | --- | --- |
| Q1 | Kapan jam sibuk penggorengan ayam? Kapan waktu optimal staf dapur menggoreng agar ayam selalu hangat di etalase tanpa membuat pelanggan menunggu? | Waktu dan jumlah mutasi ayam dari freezer ke etalase bertipe `goreng` | `stock_movements` (`type = 'goreng'`) | Jadwal rekomendasi kloter goreng per jam (`v_hourly_frying`, EDA DS-07) |
| Q2 | Bagaimana tren penjualan per potongan ayam dan menu paket? Potongan mana yang paling laku dan kapan jam ramainya? | Setiap transaksi kasir per item, termasuk komponen potongan di dalam paket | `transactions` + `transaction_items` (`v_hourly_sales`) | Grafik tren per potongan dan jam paling laku (EDA DS-07, prediksi DS-08) |
| Q3 | Berapa rasio sisa ayam untuk perkedel? Berapa proporsi potongan kecil / sisa etalase yang dialokasikan dan diproduksi jadi perkedel? | Pemisahan potongan kecil saat masuk freezer, sisa etalase saat tutup, dan produksi perkedel | `stock_movements` (`alokasi_perkedel`, `sisa_ke_perkedel`, `produksi_perkedel`) | Rasio konversi sisa ayam menjadi perkedel (`v_perkedel_ratio`) untuk mencegah waste (N2) |

---

## 2. Master produk (`products`)

Sesuai enum `product_category` di skema H-02, lauk pendamping dan saus dipetakan ke kategori `lainnya` (V2). `product_kode` hanya dipakai di CSV; di database `products.id` adalah UUID yang dicari dari kode ini saat impor (V1).

Lokasi stok diturunkan dari kategori: `potongan_ayam` → `freezer` + `etalase`; kategori lain → `gudang`; `paket` tidak punya saldo sendiri.

### 2A. Potongan ayam & lauk pendamping

| product_kode | Nama standar | Nama di catatan UMKM | Kategori | Unit | Harga (Rp) | track_stock* |
| --- | --- | --- | --- | --- | --- | --- |
| `ayam-dada-atas` | Dada Atas | Dada Atas / Dada | `potongan_ayam` | `potong` | 12.000 | true (V7) |
| `ayam-paha-atas` | Paha Atas | Paha Atas / Paha | `potongan_ayam` | `potong` | 11.000 | true (V7) |
| `ayam-sayap` | Sayap | Sayap | `potongan_ayam` | `potong` | 10.000 | true |
| `ayam-paha-bwh` | Paha Bawah | Paha Bawah | `potongan_ayam` | `potong` | 10.500 | true |
| `ayam-dada-bwh` | Dada Bawah | Dada Bawah | `potongan_ayam` | `potong` | 9.000 | true |
| `side-nasi` | Nasi | Nasi | `nasi` | `porsi` | 5.000 | true |
| `side-perkedel` | Perkedel | Perkedel | `perkedel` | `buah` | 4.000 | true |
| `side-fries` | French Fries | French Fries / Kentang | `lainnya` | `porsi` | 8.000 | true (V2) |
| `side-nugget` | Nugget | Nugget | `lainnya` | `porsi` | 7.000 | true (V2) |
| `side-sosis` | Sosis | Sosis | `lainnya` | `porsi` | 7.000 | true (V2) |

Nugget, French fries, dan sosis memakai kategori `lainnya`, sehingga hanya punya satu tahap stok (`gudang`) dan tidak bisa melalui mutasi `goreng`. Ketiganya digoreng saat dibutuhkan dan penggorengannya tidak dicatat sebagai movement (O4, **diputuskan ketua 28 Nov**).

### 2B. Menu paket (resep tetap di `paket_items`)

Semua paket: `kategori = paket`, `unit = paket`, tanpa saldo sendiri. Paket yang di brosur punya pilihan potongan dipecah menjadi produk terpisah karena skema hanya menerima resep tetap (V5). Aturan "minimal 2 paket" dari brosur adalah aturan tampilan kasir (FS-07), bukan constraint database.

| product_kode | Nama paket | Harga (Rp) | Resep (`paket_items`) | Keterangan |
| --- | --- | --- | --- | --- |
| `pkt-besar-dada` | Paket Besar Dada Atas | 16.500 | `side-nasi` ×1 + `ayam-dada-atas` ×1 | Dipecah per pilihan (V5) |
| `pkt-besar-paha` | Paket Besar Paha Atas | 16.500 | `side-nasi` ×1 + `ayam-paha-atas` ×1 | Dipecah per pilihan (V5) |
| `pkt-hemat-pahabwh` | Paket Hemat Paha Bawah | 14.750 | `side-nasi` ×1 + `ayam-paha-bwh` ×1 | Dipecah per pilihan (V5) |
| `pkt-hemat-dadabwh` | Paket Hemat Dada Bawah | 14.750 | `side-nasi` ×1 + `ayam-dada-bwh` ×1 | Dipecah per pilihan (V5) |
| `pkt-sayap` | Paket Sayap | 15.000 | `side-nasi` ×1 + `ayam-sayap` ×1 | Resep tetap (V5) |
| `pkt-mixplatter` | Mix Platter | 18.000 | `side-fries` ×1 + `side-sosis` ×1 + `side-nugget` ×1 | Dijadikan paket (V6). Porsi 1:1:1 estimasi tim, menunggu konfirmasi Mas Fawad |

### 2C. Saus tambahan

| product_kode | Nama standar | Nama di catatan UMKM | Kategori | Unit | Harga (Rp) | track_stock* |
| --- | --- | --- | --- | --- | --- | --- |
| `saus-hotlava` | Hot Lava | Hot Lava | `lainnya` | `porsi` | 5.000 | false (F2) |
| `saus-cheese` | Cheese | Keju | `lainnya` | `porsi` | 5.000 | false (F2) |

### 2D. Minuman racikan, kemasan & es krim

| product_kode | Nama standar | Kategori | Unit | Harga (Rp) | track_stock* |
| --- | --- | --- | --- | --- | --- |
| `min-esteh` | Es Teh | `minuman` | `gelas` | 4.000 | false (F2) |
| `min-esrasa` | Es Rasa | `minuman` | `gelas` | 4.000 | false (F2) |
| `min-kopi2002` | Kopi 2002 | `minuman` | `gelas` | 10.000 | false (F2) |
| `min-kopilegend` | Kopi Legend | `minuman` | `gelas` | 12.000 | false (F2) |
| `min-thaitea` | Thai Tea | `minuman` | `gelas` | 9.000 | false (F2) |
| `min-greentea` | Green Tea | `minuman` | `gelas` | 9.000 | false (F2) |
| `min-choc-ori` | Chocolate Original | `minuman` | `gelas` | 9.000 | false (F2) |
| `min-choc-alm` | Choco Almond | `minuman` | `gelas` | 9.000 | false (F2) |
| `min-choc-chs` | Choco Cheese | `minuman` | `gelas` | 9.000 | false (F2) |
| `min-choc-hzl` | Choco Hazelnut | `minuman` | `gelas` | 9.000 | false (F2) |
| `min-hazelnut` | Hazelnut | `minuman` | `gelas` | 9.000 | false (F2) |
| `min-bubblegum` | Bubble Gum | `minuman` | `gelas` | 9.000 | false (F2) |
| `min-taro` | Taro | `minuman` | `gelas` | 9.000 | false (F2) |
| `min-lemontea` | Lemon Tea | `minuman` | `gelas` | 9.000 | false (F2) |
| `min-lycheetea` | Lychee Tea | `minuman` | `gelas` | 9.000 | false (F2) |
| `min-lych-yklt` | Lychee Yakult | `minuman` | `gelas` | 10.000 | false (F2) |
| `min-mng-yklt` | Mango Yakult | `minuman` | `gelas` | 10.000 | false (F2) |
| `eskrim-cup` | Ice Cream | `es_krim` | `buah` | 4.000 | true |
| `kms-primacup` | Prima Cup | `minuman` | `buah` | 1.000 | true |
| `kms-primapet` | Prima Pet | `minuman` | `botol` | 4.000 | true |
| `kms-tblpet` | TBL Pet | `minuman` | `botol` | 6.000 | true |
| `kms-tblpack` | TBL Pack | `minuman` | `buah` | 4.000 | true |
| `kms-tblkaca` | TBL Kaca | `minuman` | `botol` | 4.000 | true |
| `kms-ftpet` | FT Pet | `minuman` | `botol` | 6.000 | true |
| `kms-ftpack` | FT Pack | `minuman` | `buah` | 4.000 | true |
| `kms-ftkaca` | FT Kaca | `minuman` | `botol` | 4.000 | true |

\* **`track_stock` sudah masuk skema H-02 (25 Nov) dan disetujui DS di PR #12.** Produk dengan `track_stock = false` (minuman racikan dan saus) dibuat saat dipesan, sehingga tidak punya saldo stok fisik: tidak dibuatkan baris `stock_balances`/`stock_thresholds` dan tidak menulis baris `jual` di ledger. Definisi kolomnya ada di `docs/database-schema.md` §5.2; daftar nilai per produk tetap di tabel-tabel bagian ini.

### 2E. Ambang minimum stok (`stock_thresholds`) (F1)

Satu baris per produk per lokasi. Semua angka adalah estimasi tim dan menunggu konfirmasi Mas Fawad.

| product_kode | location | min_stock | Sumber angka |
| --- | --- | --- | --- |
| `ayam-dada-atas` | `freezer` | 20 | Estimasi tim (menunggu konfirmasi Mas Fawad) |
| `ayam-dada-atas` | `etalase` | 5 | Estimasi tim (menunggu konfirmasi Mas Fawad) |
| `ayam-paha-atas` | `freezer` | 20 | Estimasi tim (menunggu konfirmasi Mas Fawad) |
| `ayam-paha-atas` | `etalase` | 5 | Estimasi tim (menunggu konfirmasi Mas Fawad) |
| `ayam-sayap` | `freezer` | 15 | Estimasi tim (menunggu konfirmasi Mas Fawad) |
| `ayam-sayap` | `etalase` | 5 | Estimasi tim (menunggu konfirmasi Mas Fawad) |
| `ayam-paha-bwh` | `freezer` | 20 | Estimasi tim (menunggu konfirmasi Mas Fawad) |
| `ayam-paha-bwh` | `etalase` | 5 | Estimasi tim (menunggu konfirmasi Mas Fawad) |
| `ayam-dada-bwh` | `freezer` | 20 | Estimasi tim (menunggu konfirmasi Mas Fawad) |
| `ayam-dada-bwh` | `etalase` | 5 | Estimasi tim (menunggu konfirmasi Mas Fawad) |
| `side-nasi` | `gudang` | 10 | Estimasi tim (menunggu konfirmasi Mas Fawad) |

---

## 3. Dataset transaksi penjualan (`transactions` & `transaction_items`)

File: `transactions_20261122.csv` (seed 1 hari DS-03) dan `transactions_202611_month.csv` (simulasi 30 hari 1–30 Nov 2026 untuk EDA DS-07 & prediksi DS-08; **menggantikan** file 22 Nov bila diimpor ke project demo multi-hari karena memakai rentang kode `TRX-20261122-*` yang sama). Format baris: 1 baris = 1 item dalam 1 transaksi. Paket dicatat sebagai baris induk dengan harga paket, lalu baris anak per komponen resep dengan harga 0 yang menunjuk induknya lewat `parent_item_kode`.

Seed 22 Nov **hanya** berisi transaksi `confirmed`. Status `cancelled` butuh kolom pembatalan (`cancel_reason_code`, `cancel_reason`, `cancelled_by`, `cancelled_at`, `loss_amount`, `loss_bearer`) yang tidak ada di CSV ini.

### 3A. Aturan pengisian header `transactions` saat impor (V3)

| Kolom `transactions` | Nilai / aturan saat impor |
| --- | --- |
| `id` | UUID dibuat saat impor; satu UUID per `transaction_kode` |
| `kasir_id` | Akun kasir seed (`kasir-seed`), dibuat FS lebih dulu di Supabase Auth + `profiles` |
| `client_ref` | UUID baru unik per transaksi (`gen_random_uuid()`), dibuat script impor |
| `channel`, `payment_method`, `status`, `is_dummy` | Diambil dari baris item (sama untuk semua baris dalam satu `transaction_kode`) |
| `payment_status` | `paid` (semua seed `confirmed` sudah lunas) |
| `paid_at` | Sama dengan `waktu` transaksi (WIB, `+07`) |
| `total` | Jumlah `subtotal` semua baris item transaksi itu (baris anak paket bernilai 0) |
| `total_verified` | `true` |
| `created_at` | Sama dengan `waktu` transaksi (WIB, `+07`) |

### 3B. Kolom CSV

| Kolom CSV | Tipe | Null? | Contoh | Pemetaan ke skema H-02 |
| --- | --- | --- | --- | --- |
| `transaction_kode` | varchar(32) | Tidak | `TRX-20261122-001` | → `transactions.id` (UUID) saat impor (V1) |
| `waktu` | timestamptz | Tidak | `2026-11-22 10:15:00+07` | → `created_at` dan `paid_at`; jam operasional 08.00–20.00 (sampai 20.30) (N4) |
| `item_kode` | varchar(32) | Tidak | `TRX-20261122-001-1` | → `transaction_items.id` (UUID) (V1) |
| `product_kode` | varchar(32) | Tidak | `ayam-dada-atas` | Dicari untuk mengisi `transaction_items.product_id` |
| `produk` | varchar(100) | Tidak | `Dada Atas` | Nama produk untuk dibaca manusia; tidak diimpor (V7) |
| `qty` | integer | Tidak | `2` | `qty > 0` |
| `harga_satuan` | numeric(10,2) | Tidak | `12000.00` | → `unit_price`; harga master, anak paket `0.00` |
| `subtotal` | numeric(10,2) | Tidak | `24000.00` | `qty × harga_satuan` |
| `channel` | varchar(20) | Tidak | `offline` | Enum: `offline`, `whatsapp`, `ojol` (V4) |
| `payment_method` | varchar(20) | Tidak | `tunai` | Enum: `tunai`, `qr` (V4) |
| `status` | varchar(20) | Tidak | `confirmed` | Seed 22 Nov hanya `confirmed` |
| `is_dummy` | boolean | Tidak | `TRUE` | Wajib `TRUE` untuk seed |
| `parent_item_kode` | varchar(32) | Ya | `TRX-20261122-002-1` | → `parent_item_id`; menunjuk `item_kode` induk paket, kosong untuk item satuan (V1). Baris anak juga diisi `is_from_paket = true` |

---

## 4. Dataset mutasi stok (`stock_movements`)

File: `stock_movements_20261122.csv` (seed 1 hari DS-03) dan `stock_movements_202611_month.csv` (simulasi 30 hari 1–30 Nov 2026 untuk EDA DS-07 & prediksi DS-08; **menggantikan** file 22 Nov bila diimpor ke project demo multi-hari). Ledger pergerakan stok untuk produk ber-stok fisik (`track_stock = true`). `stock_movements.id` (bigserial) diisi database otomatis; `movement_kode` hanya untuk penelusuran di CSV (V1).

### 4A. Kolom CSV (V1, V3, V4)

| Kolom CSV | Tipe | Null? | Contoh | Aturan & pemetaan |
| --- | --- | --- | --- | --- |
| `movement_kode` | varchar(32) | Tidak | `MOV-20261122-0001` | Kode CSV; tidak diimpor (V1) |
| `waktu` | timestamptz | Tidak | `2026-11-22 07:30:00+07` | → `created_at` (WIB) |
| `product_kode` | varchar(32) | Tidak | `ayam-dada-atas` | Produk dengan `track_stock = true` |
| `type` | varchar(30) | Tidak | `goreng` | Enum `movement_type`; bentuk sah di 4B (V4) |
| `from_location` | varchar(20) | Ya | `freezer` | `freezer`, `etalase`, `gudang`; pihak luar (supplier, pelanggan) dikosongkan |
| `to_location` | varchar(20) | Ya | `etalase` | `freezer`, `etalase`, `gudang`; pihak luar dikosongkan |
| `qty` | integer | Tidak | `25` | `qty > 0`, selalu nilai mutlak |
| `transaction_kode` | varchar(32) | Ya | `TRX-20261122-001` | Wajib bila `type = 'jual'`; kosong untuk tipe lain |
| `created_by` | varchar(50) | Tidak | `staf_dapur-seed` | Akun seed: `staf_dapur-seed` (masuk, goreng, alokasi perkedel, **produksi_perkedel pagi** dari potongan mentah hari itu + sisa goreng tutup toko kemarin; catatan `note` memuat `used_cut` dan `used_left` sesuai `POST /stock/perkedel-production`), `kasir-seed` (jual, sisa_ke_perkedel saat tutup toko; **tidak** mencatat `produksi_perkedel` karena tutup toko menolak hasil produksi sejak migrasi 0018 dan `fn_move_stock` membatasi produksi ke staf dapur/owner), atau `owner-seed` (**koreksi**, karena `fn_correct_stock` hanya untuk owner). Ketiganya dibuat FS di Supabase Auth + `profiles` lewat `backend/supabase/seed/seed_users.mjs` (V3) |
| `reason` | text | Ya | `Selisih fisik opname` | Wajib bila `type = 'koreksi'` (V3) |
| `closing_session_date` | date | Ya | `2026-11-22` | Wajib bila `type = 'sisa_ke_perkedel'`; bersama `closing_session_no` menunjuk satu baris `closing_sessions` (V3) |
| `closing_session_no` | integer | Ya | `1` | Urutan siklus buka–tutup di tanggal itu (`closing_sessions.session_no`); wajib bila `closing_session_date` terisi |
| `note` | text | Ya | `Kloter goreng 1` | Catatan operasional |
| `is_dummy` | boolean | Tidak | `TRUE` | Wajib `TRUE` untuk seed |

### 4B. Bentuk sah tiap tipe (`stock_movements_shape`) (V4)

| type | from_location | to_location | Kolom wajib tambahan | Keterangan |
| --- | --- | --- | --- | --- |
| `masuk` | kosong | `freezer` / `gudang` | — | Barang masuk dari supplier |
| `goreng` | `freezer` | `etalase` | — | Staf dapur menggoreng ayam ke etalase |
| `jual` | `etalase` (ayam) / `gudang` (lainnya) | kosong | `transaction_kode` | Satu baris per produk daun per transaksi (item satuan + anak paket), hanya untuk `track_stock = true` |
| `alokasi_perkedel` | kosong | kosong | — | Pemisahan potongan kecil; tidak mengubah saldo |
| `sisa_ke_perkedel` | `etalase` | kosong | `closing_session_date` + `closing_session_no` | Sisa etalase saat tutup dialihkan ke perkedel |
| `produksi_perkedel` | kosong | `gudang` | — | Perkedel matang masuk stok gudang (N2). Hanya staf dapur/owner; tutup toko tidak mencatat produksi (migrasi 0018). Bahan diambil dari saldo bahan lintas hari: potongan mentah (`alokasi_perkedel`) dan sisa goreng (`sisa_ke_perkedel`) |
| `koreksi` | tepat salah satu terisi | tepat salah satu terisi | `reason` | Koreksi selisih wajib beralasan |

### 4C. Sesi tutup toko untuk seed

Script impor membuat baris `closing_sessions` untuk setiap tanggal seed **sebelum** mengimpor `stock_movements`. Seed memakai satu siklus per hari:

| Kolom `closing_sessions` | Nilai seed |
| --- | --- |
| `business_date` | Tanggal seed |
| `session_no` | `1` |
| `status` | `closed` |
| `opened_by` / `closed_by` | `kasir-seed` |
| `opened_at` | 08.00 WIB tanggal itu |
| `closed_at` | Setelah transaksi dan mutasi terakhir hari itu |
| `total_omzet` / `total_transaksi` | Dihitung dari transaksi `confirmed` tanggal itu |

---

## 5. Validasi, rekonsiliasi & privasi

1. **Rekonsiliasi 22 Nov (796 potong ayam + 51 minuman).** Angka total penjualan disamakan dengan rekap Mas Fawad 22 Nov. Dihitung dari baris daun (item satuan + anak paket), bukan baris induk paket:
   - Ayam 796 potong: Dada Atas 125, Paha Atas 133, Sayap 94, Paha Bawah 226, Dada Bawah 218.
   - Minuman 51: Es Teh 20, Es Rasa 10, Thai Tea 6, Lemon Tea 5, Prima Cup 5, TBL Pet 5 (simulasi varian minuman). Minuman racikan (`track_stock = false`) tidak tercatat di ledger, jadi dicocokkan lewat `transaction_items`, bukan `stock_movements`.
   - Nasi, lauk, dan saus **diputuskan** tidak termasuk dalam angka rekap penjualan ayam.
   - **Catatan simulasi:** Sesuai review Ketua (27 Nov), yang disamakan dengan rekap primer hanya angka total terjual (796 ayam + 51 minuman); alokasi stok masuk supplier, rincian varian minuman, dan sampel paket adalah simulasi dummy yang disetujui.
   - Syarat tambahan: `v_stock_reconciliation` = 0 untuk data seed (N1). Generator sudah memvalidasi syarat ini di simulasinya, tetapi angka di database baru bisa dipastikan setelah impor: impor langsung ke tabel tidak mengubah `stock_balances` (`database-schema.md` §8), jadi hasilnya bergantung pada strategi impor Q2.
2. **Saldo non-negatif.** Saldo di `freezer`, `etalase`, dan `gudang` tidak boleh minus pada waktu mana pun (`CHECK qty >= 0`). Seed harus diawali mutasi `masuk` yang cukup sebelum `goreng` dan `jual`.
3. **Kronologis.** Mutasi `goreng` untuk suatu potongan selalu terjadi sebelum `jual` yang memakai saldo etalase hasil goreng itu.
4. **Dataset teks AI.** Format dataset intent dan sentimen mengikuti [`docs/intent-definition.md`](intent-definition.md) (AI-01); tidak ditulis ulang di sini (N6).
5. **Dataset prediksi stok (`stock_forecasts_202612_w1.csv`).** Output job prediksi DS-08 (`scripts/predict_stock_daily.py`, periode 1–31 Des 2026 / 155 baris untuk mencakup tanggal demo) memiliki kolom `forecast_date`, `product_kode` (dipetakan ke `products.id` saat impor ke tabel `stock_forecasts`), `predicted_qty` (`>= 0`), dan `model_version` (`0009_forecasts.sql`). Karena tabel `stock_forecasts` tidak memiliki kolom `is_dummy`, file prediksi berbasis data simulasi ini hanya diimpor ke **project demo**, dan makin jauh tanggal prediksi dari data latih November maka akurasinya makin menurun.
6. **Keamanan & privasi.** Data seed dan simulasi tidak memuat resep marinasi, HPP, data finansial keluarga, maupun identitas pribadi pelanggan atau staf. Data mentah dari Mas Fawad tidak di-commit ke repo.

---

## 6. Butir yang masih terbuka

| # | Butir | Pemilik |
| --- | --- | --- |
| F2 | ~~Kolom `products.track_stock`~~ → **selesai:** diputuskan FS 25 Nov, masuk H-02 §5.2, disetujui DS di PR #12 | DS + FS (Fawwaz, Raditya) |
| O4 | ~~Lokasi dan alur goreng nugget, French fries, sosis~~ → **diputuskan ketua 28 Nov:** tetap `lainnya` + satu tahap `gudang`, digoreng saat dibutuhkan, tanpa movement `goreng` | Ketua |
| — | Angka `min_stock` dan porsi komponen Mix Platter | Ketua → Mas Fawad |
| — | Konfirmasi harga: TBL Pet (kamus: Rp6.000, menu: Rp4.000), Es Rasa, TBL Kaca, FT Kaca belum pasti → menunggu konfirmasi ke Mas Fawad | DS (Anggun) → Mas Fawad |
| — | ~~Rincian 51 minuman per varian di rekap 22 Nov, dan konfirmasi bahwa nasi tidak ikut dihitung di angka 847~~ → **Diputuskan Anggun 26 Nov**: rincian 51 minuman ditetapkan (Es Teh 20, Es Rasa 10, Thai Tea 6, Lemon Tea 5, Prima Cup 5, TBL Pet 5); nasi & lauk diposisikan di luar 847 | DS (Anggun) |
| Q2 | ~~Seed di project Supabase terpisah atau impor lewat fungsi~~ → **diputuskan 28 Nov:** project demo terpisah, backend demo `INCLUDE_DUMMY_DATA=true`, saldo dibangun sesuai ledger (cara dari FS, `database-schema.md` §8) | Ketua + FS + DS |
