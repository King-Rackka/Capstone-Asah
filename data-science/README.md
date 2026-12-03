# Data Science (DS) — Madani Fried Chicken

Dokumentasi dan artefak Data Science untuk web app Madani Fried Chicken.

## Struktur Direktori
- `datasets/`: Data bersih tanpa identitas (`transactions_20261122.csv`, `stock_movements_20261122.csv`, intent, dan sentimen). Data mentah dari UMKM tidak masuk ke repositori.
- `scripts/`: Generator data seed (`generate_seed_20261122.py`), script pipeline, dan job prediksi stok.
- `notebooks/`: Data wrangling, EDA (`DS-07`), dan model prediksi (`DS-08`).
- `dashboard/`: Dasbor analitik Streamlit (`DS-09`).

---

## Data Seed Transaksi & Mutasi Stok (DS-03)

Dataset seed disimulasikan untuk tanggal **22 November 2026 (Minggu)** sesuai catatan rekapitulasi primer fisik UMKM Madani Fried Chicken dan telah disesuaikan dengan **Review Ketua (27 Nov 2026)**.

### 1. File Dataset
- `datasets/transactions_20261122.csv`: 823 baris item transaksi mencakup penjualan eceran dan 20 transaksi paket (`parent_item_kode`) untuk menguji integrasi POS kasir FS-07.
- `datasets/stock_movements_20261122.csv`: 812 baris mutasi stok kronologis (`masuk`, `goreng`, `jual`, `alokasi_perkedel`, `produksi_perkedel`, `sisa_ke_perkedel`).

### 2. Logika Operasional & Penyempurnaan Seed (Review 27 Nov)
- **Rekonsiliasi Penjualan Rekap:**
  - Tepat **796 potong ayam** terjual (Dada Atas 125, Paha Atas 133, Sayap 94, Paha Bawah 226, Dada Bawah 218).
  - Tepat **51 minuman** terjual (Es Teh 20, Es Rasa 10, Thai Tea 6, Lemon Tea 5, Prima Cup 5, TBL Pet 5).
- **Pengalihan Sisa Etalase:** Seluruh sisa ayam goreng di etalase saat tutup toko (total 19 potong: Dada Atas 5, Paha Bawah 4, Sayap 5, Dada Bawah 5) dialihkan seluruhnya ke `sisa_ke_perkedel` pada pukul 20:30 WIB, sehingga saldo etalase bersih menjadi 0.
- **Alur Perkedel Lengkap:** Mencakup `alokasi_perkedel` pagi (15 potong mentah), `produksi_perkedel` pagi (25 buah ke gudang), `produksi_perkedel` malam (30 buah ke gudang dari 19 sisa ayam matang), dan transaksi penjualan 15 perkedel (`v_perkedel_ratio` dapat dihitung untuk pertanyaan bisnis Q3).
- **Stok Awal Produk Lain:** Diberikan mutasi `masuk` supplier pagi hari untuk seluruh produk `track_stock = true` (Nasi, Lauk pendamping, Es Krim, Kemasan), sehingga tidak ada produk yang bersaldo 0 dan aman saat demo FS/AI.
- **Kloter Goreng:** Kloter 1 dimulai pukul 07:30 WIB sesuai PRD dan catatan DS.

### 3. Validasi & Rekonsiliasi (100% Lolos)
- **Saldo Non-Negatif:** Saldo di `freezer`, `etalase`, dan `gudang` terbukti `>= 0` di setiap detik operasional (07:15–20:35 WIB).
- **Konsistensi ledger di simulasi generator:** Selisih saldo akhir simulasi dengan akumulasi `total_movement_in - total_movement_out` adalah 0 untuk setiap produk dan lokasi. Ini syarat yang sama dengan `v_stock_reconciliation = 0`, tetapi angka di database baru bisa dicek setelah impor: impor langsung ke tabel tidak mengubah `stock_balances` (`docs/database-schema.md` §8), jadi hasilnya bergantung pada strategi impor (open-questions Q2).

### 4. Label dan Keterbatasan Data Dummy
- Semua baris memiliki kolom `is_dummy = TRUE`.
- **Keterbatasan & Catatan Simulasi:** Sesuai catatan review, yang disamakan dengan rekap primer Mas Fawad adalah **angka total penjualan (796 ayam + 51 minuman)**. Stok masuk awal supplier (160/170/120/280/280), rincian pembagian varian 51 minuman, dan 20 sampel menu paket adalah simulasi dummy yang disepakati untuk keperluan demo dan integrasi sistem.
- **Data satu hari:** Seed ini hanya mencakup 1 hari (22 Nov 2026). DS-08 (prediksi stok) membutuhkan data beberapa hari untuk pembagian latih/uji berbasis waktu — dataset multi-hari akan dibuat terpisah.
- **Rasio perkedel (simulasi):** 15 potong mentah → 25 buah perkedel (pagi); 19 potong matang sisa etalase → 30 buah perkedel (malam). Angka ini adalah simulasi yang akan dipakai untuk menjawab pertanyaan bisnis Q3 (EDA DS-07).

---

## Dataset Intent Chatbot & Out-of-Scope (DS-05 / H-06)

Dataset teks intent disusun untuk melatih dan mengevaluasi model klasifikasi pesan owner chatbot (`AI-04`, Meiza) serta tuning guardrail out-of-scope (`AI-09`), sesuai ketentuan `docs/intent-definition.md` §5–§7.

### 1. File Dataset
- `datasets/intent_train.csv` (530 baris; `manual`: 291, `llm`: 239): Data latih 4 intent (`cek_stok_potongan`: 160, `cek_omzet`: 144, `tanya_sop`: 112, `keluhan`: 114, rasio 1.43x).
- `datasets/intent_val.csv` (135 baris; `manual`: 127, `llm`: 8): Data validasi tuning hyperparameter & threshold guardrail (`cek_stok_potongan`: 30, `cek_omzet`: 35, `tanya_sop`: 35, `keluhan`: 35).
- `datasets/intent_test.csv` (136 baris, **100% manual**): Data uji evaluasi performa model classifier (`cek_stok_potongan`: 33, `cek_omzet`: 34, `tanya_sop`: 34, `keluhan`: 35).
- `datasets/oos_val.csv` (25 baris, `manual`: 25): Kalimat out-of-scope untuk tuning threshold penolakan guardrail.
- `datasets/oos_test.csv` (35 baris, `manual`: 35): Kalimat out-of-scope untuk evaluasi akhir guardrail (mencakup skenario uji PRD "Siapa presiden Indonesia saat ini?").

### 2. Karakteristik & Kepatuhan Validasi (100% Lolos)
- **Split Per Group ID:** Pembagian train/val/test sebesar ~66/17/17 secara keseluruhan (~62/19/19 untuk `tanya_sop` dan `keluhan` agar memenuhi minimum 30 baris di val/test) dilakukan strictly berbasis `group_id` (0 data leakage). Kalimat parafrase dari satu kelompok tidak pernah tersebar ke set lain.
- **Stratifikasi Sub-Topik:** Pembagian ke train/val/test dirancang merata per kategori sub-topik sehingga data test dan val mewakili pertanyaan-pertanyaan utama (misal: "omzet hari ini", "omzet kemarin", potongan ayam etalase/freezer, buka/tutup toko, serta keluhan operasional hadir di data test).
- **100% Data Testing Manual (§5.5):** Seluruh baris di `intent_test.csv` (136 baris) berasal dari kalimat tulisan manual (`source = manual`), tanpa penimpaan label di generator, agar evaluasi mengukur performa model pada kalimat manusia murni, bukan pola sintetis.
- **Distribusi Bahasa Daerah Merata (§5.4):** Variasi bahasa Sunda dan Jawa Serang (misal: *"nang freezer isih pira"*, *"dina kien olih pira"*, *"priben carane"*) hadir merata di seluruh split (train, val, dan test).
- **Deduplikasi Teks:** 0 duplikat teks lintas seluruh set (setelah normalisasi huruf kecil, tanpa tanda baca, dan spasi tunggal).
- **Keseimbangan Kelas:** Rasio kelas terbesar terhadap terkecil di data training adalah **1.43x** (memenuhi batas maksimal $\le 1.5\times$, dan setiap kelas memenuhi batas minimum train $\ge 100$, val $\ge 30$, test $\ge 30$).
- **Pengecualian Kalimat Skenario Uji PRD:** Kalimat skenario uji PRD (*"Paha atas di freezer sisa berapa?"*, *"Bagaimana prosedur mencatat transaksi penjualan di toko?"*, dan *"Siapa presiden Indonesia saat ini?"*) **tidak ada di data train** dan dialokasikan khusus ke data test untuk menjaga integritas pengujian model.

### 3. Pemeriksaan Label Dua Orang (§5.5)
Sebanyak 50 sampel acak dari dataset intent disiapkan untuk pemeriksaan silang dua orang pelabel (Anggun - DS dan Ulya - AI) guna memverifikasi konsistensi pelabelan sesuai aturan label dan kasus batas di `docs/intent-definition.md` §2.4. Konfirmasi pemeriksaan dan persetujuan dari Ulya dicatat pada review PR DS-05.

### 4. Keterbatasan
- Data teks disusun secara semi-sintetis dan kurasi manual berbasis skenario operasional Madani Fried Chicken karena chatbot belum dirilis ke produksi (belum tersedia data riil `chat_log`).
- Pertanyaan out-of-scope tidak dilatihkan sebagai kelas kelima pada classifier, melainkan ditangani melalui guardrail threshold terpisah.
