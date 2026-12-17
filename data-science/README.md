# Data Science (DS) — Madani Fried Chicken

Dokumentasi dan artefak Data Science untuk web app Madani Fried Chicken.

## Struktur Direktori
- `datasets/`: Data bersih tanpa identitas (`transactions_20261122.csv`, `stock_movements_20261122.csv`, intent, dan sentimen). Data mentah dari UMKM tidak masuk ke repositori.
- `scripts/`: Generator data seed (`generate_seed_20261122.py`), script pipeline, dan job prediksi stok.
- `notebooks/`: Data wrangling, EDA (`DS-07`), model prediksi (`DS-08`), dan evaluasi guardrail out-of-scope chatbot (`DS-11`).
- `dashboard/`: Dasbor analitik Streamlit (`DS-09`).

---

## Data Seed Transaksi & Mutasi Stok (DS-03)

Dataset seed disimulasikan untuk tanggal **22 November 2026 (Minggu)** sesuai catatan rekapitulasi primer fisik UMKM Madani Fried Chicken dan telah disesuaikan dengan **Review Ketua (27 Nov 2026)**.

### 1. File Dataset
- `datasets/transactions_20261122.csv`: 823 baris item transaksi mencakup penjualan eceran dan 20 transaksi paket (`parent_item_kode`) untuk menguji integrasi POS kasir FS-07.
- `datasets/stock_movements_20261122.csv`: 811 baris mutasi stok kronologis (`masuk`, `goreng`, `jual`, `alokasi_perkedel`, `produksi_perkedel`, `sisa_ke_perkedel`).

### 2. Logika Operasional & Penyempurnaan Seed (Review 27 Nov)
- **Rekonsiliasi Penjualan Rekap:**
  - Tepat **796 potong ayam** terjual (Dada Atas 125, Paha Atas 133, Sayap 94, Paha Bawah 226, Dada Bawah 218).
  - Tepat **51 minuman** terjual (Es Teh 20, Es Rasa 10, Thai Tea 6, Lemon Tea 5, Prima Cup 5, TBL Pet 5).
- **Pengalihan Sisa Etalase:** Seluruh sisa ayam goreng di etalase saat tutup toko (total 19 potong: Dada Atas 5, Paha Bawah 4, Sayap 5, Dada Bawah 5) dialihkan seluruhnya ke `sisa_ke_perkedel` pada pukul 20:30 WIB, sehingga saldo etalase bersih menjadi 0.
- **Alur Perkedel Lengkap:** Mencakup `alokasi_perkedel` pagi (15 potong mentah), `produksi_perkedel` pagi oleh staf dapur (25 buah ke gudang), `sisa_ke_perkedel` saat tutup toko (19 sisa ayam matang masuk saldo bahan perkedel untuk produksi pagi berikutnya), dan transaksi penjualan 15 perkedel. Tutup toko tidak mencatat produksi dan kasir tidak mencatat `produksi_perkedel`, sesuai migrasi 0018 dan aturan role `fn_move_stock` (`v_perkedel_ratio` dapat dihitung untuk pertanyaan bisnis Q3).
- **Stok Awal Produk Lain:** Diberikan mutasi `masuk` supplier pagi hari untuk seluruh produk `track_stock = true` (Nasi, Lauk pendamping, Es Krim, Kemasan), sehingga tidak ada produk yang bersaldo 0 dan aman saat demo FS/AI.
- **Kloter Goreng:** Kloter 1 dimulai pukul 07:30 WIB sesuai PRD dan catatan DS.

### 3. Validasi & Rekonsiliasi (100% Lolos)
- **Saldo Non-Negatif:** Saldo di `freezer`, `etalase`, dan `gudang` terbukti `>= 0` di setiap detik operasional (07:15–20:30 WIB).
- **Konsistensi ledger di simulasi generator:** Selisih saldo akhir simulasi dengan akumulasi `total_movement_in - total_movement_out` adalah 0 untuk setiap produk dan lokasi. Ini syarat yang sama dengan `v_stock_reconciliation = 0`, tetapi angka di database baru bisa dicek setelah impor: impor langsung ke tabel tidak mengubah `stock_balances` (`docs/database-schema.md` §8), jadi hasilnya bergantung pada strategi impor (open-questions Q2).

### 4. Label dan Keterbatasan Data Dummy
- Semua baris memiliki kolom `is_dummy = TRUE`.
- **Keterbatasan & Catatan Simulasi:** Sesuai catatan review, yang disamakan dengan rekap primer Mas Fawad adalah **angka total penjualan (796 ayam + 51 minuman)**. Stok masuk awal supplier (160/170/120/280/280), rincian pembagian varian 51 minuman, dan 20 sampel menu paket adalah simulasi dummy yang disepakati untuk keperluan demo dan integrasi sistem.
- **Data satu hari:** Seed `20261122` hanya mencakup 1 hari (22 Nov 2026). Untuk kebutuhan EDA (DS-07) dan prediksi berbasis waktu (DS-08), dataset multi-hari 1 bulan penuh dibuat terpisah di bagian di bawah.
- **Rasio perkedel (simulasi):** 15 potong mentah → 25 buah perkedel (pagi); 19 potong matang sisa etalase → 30 buah perkedel (malam). Angka ini adalah simulasi yang akan dipakai untuk menjawab pertanyaan bisnis Q3 (EDA DS-07).

---

## Dataset Bulanan (1–30 Nov 2026) & EDA Operasional (DS-07)

### 1. Generator & File Dataset Bulanan
- Script: `scripts/generate_dataset_month.py` (`random.seed(42)`).
- `datasets/transactions_202611_month.csv`: **20.130 baris** item transaksi (**10.541 transaksi unik**), jam penjualan 08:00–20:00 WIB, total omzet dummy Rp206.933.250 selama 30 hari (rata-rata Rp6.897.775/hari). Hari Minggu 22 Nov 2026 mempertahankan angka rekonsiliasi DS-03 (796 ayam + 51 minuman + 20 paket).
- `datasets/stock_movements_202611_month.csv`: **19.780 baris** mutasi stok kronologis (belanja ayam berkala tiap 2–3 hari ke freezer, 5 kloter goreng mulai 07:30 WIB, penjualan, alokasi perkedel, produksi perkedel pagi oleh staf dapur dari potongan mentah hari itu + sisa goreng kemarin, `koreksi` sisa perkedel harian tidak terjual, serta pengalihan sisa etalase pukul 20:30 WIB sehingga saldo etalase akhir hari bersih 0).
- **Catatan impor ke project demo:** Untuk impor multi-hari ke project demo, file bulanan (`*_202611_month.csv`) **menggantikan** file seed 1 hari (`*_20261122.csv`) — jangan diimpor bersamaan karena keduanya memakai rentang `TRX-20261122-*` sehingga akan bentrok.
- Validasi lolos 100%: 0 missing value, 0 duplikat kode, semua `is_dummy = TRUE`, seluruh transaksi di jam buka (08:00–20:00 WIB), saldo non-negatif di setiap detik selama 30 hari, produksi perkedel hanya oleh staf dapur dengan saldo bahan tidak pernah minus (sisa goreng 30 Nov: 12 potong tersimpan sebagai saldo bahan), saldo akhir perkedel jadi 30 Nov 0 buah, dan selisih ledger 0 untuk setiap produk dan lokasi.

### 2. Notebook & Temuan EDA (`notebooks/DS-07_eda_operasional_madani.ipynb`)
- **Q1 (Jam Sibuk & Rekomendasi Jadwal Goreng):** Puncak penjualan berada pada pukul 11:00–12:30 WIB (rata-rata 103,2 potong/jam di pukul 11:00) dan 18:15–20:00 WIB (74,9 potong/jam di pukul 19:00), dengan 0 penjualan di jam 07:xx. Direkomendasikan 5 kloter goreng terjadwal (07:30, 10:30–10:45 [terbesar ~28%], 12:45, 16:15, dan 18:15 WIB dengan pengurangan porsi kloter 5 di Senin–Kamis). Rekomendasi ini mencerminkan asumsi simulasi generator (`base_fry_hm` & `SLOT_WEIGHTS`) sehingga perlu dikalibrasi ulang dengan data kasir asli.
- **Q2 (Tren Potongan & Paket Besar):** Senin menjadi hari paling sepi (rata-rata 452 potong/hari) dan akhir pekan Sabtu–Minggu paling ramai (762–785 potong/hari). Paha Bawah (28,4%) dan Dada Bawah (27,4%) paling laris; total menu paket terjual 537 paket (~2,9% dari 18.416 potong ayam terjual), dengan Paket Besar menyumbang 49,7% (267 dari 537 paket).
- **Q3 (Rasio Perkedel):** Sisa etalase malam rata-rata 2,62% dari total goreng (496 dari 18.912 potong), masuk saldo bahan dan diproduksi staf dapur pagi berikutnya; 776 potong bahan terpakai (292 mentah + 484 sisa goreng) menjadi 1.232 buah perkedel (rasio konversi 1,59 buah/potong), sisa goreng 30 Nov (12 potong) masih menjadi saldo bahan; 730 buah (59,3%) terjual dan 502 buah (40,7%) dihapus via `koreksi` sisa harian agar stok gudang tidak menumpuk.
- Grafik tersimpan di `notebooks/figures/` (`fig1_jam_sibuk_goreng_vs_jual.png` s.d. `fig4_rasio_perkedel.png`).

---

## Prediksi Kebutuhan Stok Harian (DS-08)

### 1. Script, Dependensi, & Notebook
- Dependensi Python: `requirements.txt` (`pandas`, `numpy`, `matplotlib`, `seaborn`, `scikit-learn >= 1.4`).
- Pipeline & job prediksi: `scripts/predict_stock_daily.py`
- Notebook eksperimen & evaluasi: `notebooks/DS-08_prediksi_stok_harian.ipynb` (eksekusi lengkap sel 1–3, menghasilkan `fig5_perbandingan_model_ds08.png` & `fig6_prediksi_vs_aktual_ds08.png` di `notebooks/figures/`).
- Output prediksi 31 hari ke depan (1–31 Des 2026, mencakup periode demo, **155 baris**): `datasets/stock_forecasts_202612_w1.csv` (`model_version = ridge-v1`, kolom sesuai `0009_forecasts.sql`: `forecast_date`, `product_kode` → `product_id`, `predicted_qty`, `model_version`; tanpa `is_dummy`, hanya diimpor ke **project demo** lewat `backend/supabase/seed/seed_forecasts_desember.mjs`).
- **Catatan akurasi horizon jauh:** Karena proyeksi 1–31 Des menggunakan prediksi rekursif (nilai prediksi sebelumnya dipakai kembali sebagai `lag_1`, `lag_7`, dan `rolling_mean`), **makin jauh tanggal prediksi dari data latih November, akurasinya makin menurun**.

### 2. Pembagian Data & Ringkasan Evaluasi (Test Set 24–30 Nov 2026)
- **Split berbasis waktu:** 1–7 Nov dipakai untuk warm-up `lag_7`/`rolling_mean_7`; **Train** = 8–23 Nov (80 baris); **Test** = 24–30 Nov (35 baris, 1 minggu penuh).
- **Dampak Feature Engineering:** Menambahkan `lag_1`, `lag_7`, `rolling_mean_3`, `rolling_mean_7` (via `shift(1)`) menurunkan MAE Ridge dari **6,59** (fitur kalender saja) menjadi **3,26** potong/hari (turun 50,5%).
- **Perbandingan Model (evaluasi 1 hari):** `Baseline (Lag-7)` MAE 2,97 | `Ridge (Fitur Lengkap)` **MAE 3,26 / RMSE 4,15 / MAPE 2,97%** | `Gradient Boosting` MAE 3,42 | `Random Forest` MAE 3,51 | `Ridge (Kalender saja)` MAE 6,59.
- **Evaluasi Berantai 7 Hari (`Ridge Fitur Lengkap` pada minggu test):** MAE **3,24**, RMSE **4,15**, MAPE **2,97%** (konsisten dengan evaluasi 1 hari).
- **Model Terpilih:** `Ridge (Fitur Lengkap)` (`ridge-v1`) dipilih berdasarkan skor MAE terendah di test set di antara model ML terlatih (wajar pada 80 baris latih), tahan overfitting, dan siap menyerap tren/kalender pada data riil (sedangkan `Lag-7` unggul tipis di simulasi karena periodisitas mingguan generator).

---

## Dasbor Analisis Interaktif Streamlit (DS-09)

### 1. File & Cara Menjalankan
- Aplikasi Streamlit: `dashboard/app.py` dan modul pemuat/validasi `dashboard/data_loader.py`.
- Dependensi: `dashboard/requirements.txt` (termasuk `psycopg[binary]` untuk mode database; jalankan `cd data-science/dashboard && pip install -r requirements.txt && streamlit run app.py` → port `8501`).
- Unit test validasi & filter: `python -m unittest discover -s data-science/dashboard/tests -v` (6/6 lolos) + uji headless `AppTest`.

### 2. Fitur Utama
- **3 Sumber Data:** Dataset demo 1 bulan (`DS-07`/`DS-08`), unggah file CSV kustom, serta koneksi database opsional lewat `DS_DATABASE_URL` (membaca view `v_daily_sales`, `v_hourly_sales`, `v_hourly_frying`, `v_perkedel_ratio` dengan kolom `tanggal`, `jam`, `jumlah_transaksi` sesuai migrasi `0011_views.sql`; prediksi stok tetap dari CSV karena role `ds_reader` hanya membaca view `v_*`).
- **Validasi Ketat Unggahan CSV:** Menolak file kosong, file tanpa baris data, kolom wajib hilang/salah, nilai non-numerik, serta `qty <= 0` atau `subtotal < 0` dengan pesan error spesifik.
- **Filter Interaktif & KPI:** Filter rentang tanggal, jenis potongan ayam (ikut menyaring induk paket yang relevan), kanal transaksi (`offline`/`ojol`/`whatsapp` — memengaruhi KPI, tren penjualan, dan penjualan per jam transaksi; mutasi stok `goreng`/`perkedel` bersifat lintas kanal), dan toggle data dummy (`is_dummy`).

---

## Dataset Intent Chatbot & Out-of-Scope (DS-05 / H-06)

Dataset teks intent disusun untuk melatih dan mengevaluasi model klasifikasi pesan owner chatbot (`AI-04`, Meiza) serta tuning guardrail out-of-scope (`AI-09`), sesuai ketentuan `docs/intent-definition.md` §5–§7.

### 1. File Dataset
- `datasets/intent_train.csv` (560 baris; `manual`: 291, `llm`: 269): Data latih 4 intent (`cek_stok_potongan`: 160, `cek_omzet`: 144, `tanya_sop`: 112, `keluhan`: 144, rasio 1.43x). Revisi 8 Des 2026 menambah 30 keluhan (6 group, `GRP165`–`GRP170`, `TRN0531`–`TRN0560`) untuk pola selisih stok fisik vs sistem, selisih saat opname, kemasan rusak, tutup kasir, dan kendala void sesuai `intent-definition.md` v1.2 §2.4. Baris lama dan ID-nya tidak berubah.
- `datasets/intent_val.csv` (135 baris; `manual`: 127, `llm`: 8): Data validasi tuning hyperparameter & threshold guardrail (`cek_stok_potongan`: 30, `cek_omzet`: 35, `tanya_sop`: 35, `keluhan`: 35).
- `datasets/intent_test.csv` (136 baris, **100% manual**): Data uji evaluasi performa model classifier (`cek_stok_potongan`: 33, `cek_omzet`: 34, `tanya_sop`: 34, `keluhan`: 35).
- `datasets/oos_val.csv` (25 baris, `manual`: 25): Kalimat out-of-scope untuk tuning threshold penolakan guardrail.
- `datasets/oos_test.csv` (35 baris, `manual`: 35): Kalimat out-of-scope untuk evaluasi akhir guardrail (mencakup skenario uji PRD "Siapa presiden Indonesia saat ini?").
- `datasets/oos_dev.csv` (60 baris, `llm`: 50, `manual`: 10, `GRP_OOS_DEV`): Kalimat out-of-scope untuk **menyusun aturan pemeriksaan domain** (`intent-definition.md` v1.2 §6.2), bukan validation atau test. Isinya didominasi kasus dekat domain (hasil opname, permintaan aksi opname/void, data void, laporan kerugian, kebijakan tanggung jawab kerugian, sanksi/penggajian, prediksi, jam sibuk) ditambah topik umum dan sapaan. 10 baris `manual` ditambahkan ketua/DS pada 10 Des 2026 atas permintaan AI-09 (PR #42): topik umum yang mengandung kata negasi/masalah (tidak, nggak, kurang, belum, teu, ora), supaya aturan bukti `keluhan` tidak lolos hanya karena kata masalah yang umum. Generator memvalidasi tidak ada duplikat dan kemiripan trigram karakter < 0,5 terhadap semua split lain.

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

---

## Dataset Sentimen Ulasan (DS-06 / H-07)

Dataset sentimen ulasan disusun untuk melatih dan mengevaluasi model analisis sentimen (`AI-10`) sesuai ketentuan `docs/intent-definition.md` §7.

### 1. File Dataset & Distribusi
- Script generator: `scripts/generate_sentiment_dataset.py`.
- `datasets/sentiment_train.csv` (**224 baris**, 70%): `positif`: 112, `negatif`: 112 (`manual`: 148, `llm`: 76).
- `datasets/sentiment_val.csv` (**48 baris**, 15%): `positif`: 24, `negatif`: 24 (`manual`: 38, `llm`: 10).
- `datasets/sentiment_test.csv` (**48 baris**, 15%, **100% manual**): `positif`: 24, `negatif`: 24.
- Total: **320 baris** (160 per label `>= 150`, rasio seimbang **1.00x** `<= 1.5x`), kolom `id,text,label,source` (UTF-8, LF).

### 2. Validasi & Keterbatasan (§7.5)
- **Bebas duplikat & identitas pribadi:** 0 duplikat teks lintas `train`/`val`/`test` setelah normalisasi; seluruh kalimat bebas nama orang, nomor telepon, maupun alamat pribadi.
- **Variasi bahasa:** Mencakup ulasan formal, informal/singkatan, serta variasi bahasa Sunda dan Jawa Serang terkait kualitas makanan, paket, pelayanan kasir/ojol, dan kebersihan toko.
- **Kalimat ambigu yang dibuang:** Sebanyak **12 kalimat** ulasan ambigu/campuran/netral (`AMBIGUOUS_EXCLUDED` di script) disisihkan dan tidak dimasukkan ke dataset karena enum database saat ini hanya mendukung `positif` dan `negatif`.
- **Keterbatasan:** Disusun secara kurasi manual & semi-sintetis berbasis operasional toko karena belum ada data ulasan pelanggan produksi.

---

## Spike Evaluasi Guardrail Out-of-Scope untuk AI-09 (DS-11)

Eksperimen evaluasi bersama tim AI (DS-11) untuk memeriksa mengapa guardrail kandidat AI-04 (E13 + Hybrid V4, PR #21) menolak 84% `oos_dev`, tetapi hanya 52% `oos_val`. Notebook: `notebooks/DS-11_spike_guardrail_ai09.ipynb`, dijalankan di Google Colab pada 9 Des 2026.

### 1. Data dan protokol
- Data: `intent_train` (560), `oos_dev` (50), `intent_val` (135), dan `oos_val` (25) dari `main` commit `55850aa`. `intent_test` dan `oos_test` **tidak dipakai**.
- Ambang dan aturan disetel di prediksi OOF train (StratifiedGroupKFold 5 fold, sama dengan AI-04) + `oos_dev`. Kriteria pemilihan dikunci sebelum validation dicek.
- Validation dipakai dua kali (varian A/B, lalu varian C), jadi angka val bersifat eksploratif.

### 2. Hasil

| Konfigurasi | FRR OOF | OOS dev | FRR val | Recall keluhan val | OOS val |
| --- | ---: | ---: | ---: | ---: | ---: |
| B0: E13 + Hybrid V4 (AI-04) | 1,25% | 42/50 | 0% | 100% | 13/25 |
| A: V4 tanpa frasa yang disalin dari `oos_dev` | 1,25% | 31/50 | 0% | 100% | 12/25 |
| B: A + gerbang similarity embedding | 3,93% | 34/50 | 4,44% | 94,3% | 16/25 |
| C1: A + bukti untuk intent yang ditebak | 4,29% | 46/50 | 7,41% | 88,6% | 22/25 |
| **C2: A + bukti untuk intent mana pun, confidence 0,39** | 1,25% | 43/50 | **4,44%** | **94,3%** | **21/25** |

- Frasa yang disalin persis dari `oos_dev` menyumbang 11 penolakan di dev, tetapi hanya 1 di val. Angka dev B0 tidak bisa dipakai sebagai pembanding.
- Gerbang embedding (B) tidak memisahkan pesan valid dan OOS. Kenaikannya berasal dari confidence 0,45.
- C1 gagal syarat FRR ≤ 5% dan recall keluhan ≥ 90% di val.
- C2 lolos dan menolak 8 kalimat OOS val yang lolos di B0, tanpa kebalikannya (McNemar exact p ≈ 0,008). Jarak dev → val hanya 2 poin.

### 3. Keterbatasan
- Kosakata bukti disusun dari `intent_train`. FRR naik dari 1,25% (OOF train) ke 4,44% (val), sudah mendekati batas 5%.
- `oos_dev` ditulis dengan bantuan LLM, dan penyusun spike sempat melihat isi `oos_val`/`oos_test`.
- Katalog produk disimulasikan dengan 44 produk seed (`docs/data-dictionary.md` §2); di produksi diambil dari `/internal/stock-summary`.
- Hasil ini usulan arah untuk AI-09, bukan hasil akhir. Penilaian akhir guardrail tetap di `oos_test` dan skenario PRD 10/10 setelah konfigurasi AI-09 dikunci.

---

## Pengujian Pipeline Data (DS-12)

Suite pengujian terpadu tersedia di `tests/test_ds12_pipeline_validation.py` untuk memverifikasi keandalan seluruh pipeline Data Science terhadap **sampel normal** dan **data bermasalah**:

- **Perintah uji:** `python -m unittest discover -s data-science/tests -v` (**10/10 lolos**).
- **Cara membandingkan:** hitungan manual memakai modul `csv` dan aritmetika biasa (tanpa pandas dan tanpa fungsi pipeline), lalu dibandingkan dengan output `load_and_validate_*` + `filter_transactions`/`filter_movements` (`dashboard/data_loader.py`) yang diagregasi sama seperti KPI di `dashboard/app.py`.
- **Sampel normal:**
  - Seed 22 Nov (`DS-03`) dan data 1 bulan (`DS-07`): omzet, jumlah transaksi, potongan terjual per potongan, jam sibuk goreng dan jual per jam, serta sisa stok per potongan per lokasi sama 100% dengan hitungan manual. Etalase akhir = 0, freezer tidak pernah negatif, anak paket bernilai 0.
  - Angka acuan: 22 Nov 796 potong ayam; 1 bulan omzet Rp206.933.250, 10.541 transaksi, 18.416 potong; kloter goreng terbesar 10:xx dan puncak jual 11:xx WIB; tidak ada penjualan di luar 08.00–20.00.
  - Filter dasbor: kanal `ojol` (Rp52.263.000, 2.700 transaksi) dan filter satu tanggal sama dengan hitungan manual; dummy dimatikan menghasilkan data kosong.
  - Anti-leakage `DS-08`: `max(train) < min(test)`, dan seluruh `lag_1`/`rolling_mean_3` hanya memakai hari sebelumnya.
  - Anti-leakage `group_id`, deduplikasi teks, dan 100% data uji `manual` pada `DS-05` & `DS-06`.
- **Sampel bermasalah (wajib ditolak):**
  - Transaksi & mutasi dengan `qty <= 0`, harga atau `subtotal` negatif, `subtotal` yang tidak sama dengan `qty × harga_satuan`, nilai `null`/kosong, kolom hilang, file kosong, prediksi negatif/tanggal tidak valid, serta deteksi saldo etalase negatif saat penjualan mendahului penggorengan.
