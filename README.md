<!--
  KERANGKA README — Tim A26-CS177
  Setiap bagian punya komentar "Diisi:" berisi kode tugas PRD + checklist worksheet yang dipenuhi.
  Komentar HTML seperti ini tidak tampil di GitHub; hapus saat bagiannya sudah final.
  Tanda [TODO] = wajib diganti sebelum 20 Des 2026.
-->

# Madani POS & Stok

**Sistem POS Kasir & Manajemen Stok Harian Berbasis Web dengan Fitur Chatbot Asisten Pemantauan Owner pada Madani Fried Chicken**

Capstone Project Asah 2026 led by Dicoding supported by GoTo · Tim **A26-CS177** · Mitra UMKM: Madani Fried Chicken, Kota Serang

| Tautan | URL |
| --- | --- |
| Aplikasi web (mobile-first) | https://madani-pos-madanipos.vercel.app |
| Dokumentasi API AI service (Swagger) | [TODO]/docs |
| Dasbor analisis (Streamlit) | https://madani-pos-dashboard.streamlit.app |
| Video demo (10 menit) | [TODO] |
| Panduan pengguna | [docs/user-guide.md](docs/user-guide.md) |

> Aplikasi ini adalah prototype/MVP untuk demonstrasi dan validasi bersama UMKM, bukan sistem produksi. Sebagian data adalah data dummy; lihat [Data](#7-data).

## Daftar isi

1. [Latar belakang](#1-latar-belakang)
2. [Solusi dan fitur](#2-solusi-dan-fitur)
3. [Arsitektur](#3-arsitektur)
4. [Tech stack](#4-tech-stack)
5. [Struktur repo](#5-struktur-repo)
6. [Cara menjalankan](#6-cara-menjalankan)
7. [Data](#7-data)
8. [Analisis dan model Data Science](#8-analisis-dan-model-data-science)
9. [Model AI dan chatbot](#9-model-ai-dan-chatbot)
10. [API](#10-api)
11. [Pengujian](#11-pengujian)
12. [Keterbatasan](#12-keterbatasan)
13. [Sumber data dan library](#13-sumber-data-dan-library)
14. [Tim](#14-tim)
15. [Kontribusi tim](#15-kontribusi-tim)

---

## 1. Latar belakang

<!-- Diisi: Ketua · Checklist FS B3, DS F3 -->

Madani Fried Chicken adalah UMKM ayam goreng di Kota Serang yang buka setiap hari pukul 08.00–20.00 WIB dan berbelanja sekitar 50 kg ayam mentah setiap 2–3 hari. Seluruh pencatatan stok potongan ayam (freezer dan etalase), stok minuman dan es krim, transaksi kasir, dan laporan harian masih dilakukan di kertas yang terpisah per divisi.

Dampaknya:

- Kasir dan admin WhatsApp harus mengecek ke dapur sebelum bisa mengonfirmasi pesanan, terutama Paket Besar yang membutuhkan stok Paha Atas atau Dada Atas.
- Stok minuman dicatat dengan sistem centang yang rawan salah saat stock opname.
- Owner baru melihat omzet dan sisa stok saat toko tutup.

Sumber: wawancara dengan pengelola UMKM pada 18 Oktober 2026.

## 2. Solusi dan fitur

<!-- Diisi: Ketua · Status diperbarui tiap akhir minggu -->

Web app mobile-first untuk tiga pengguna: **Staf Dapur/Gudang**, **Kasir**, dan **Owner**.

Status per 16 Des 2026:

| Fitur | Jenis | Path | Status |
| --- | --- | --- | --- |
| Authentication berbasis role | Wajib | FS | Selesai |
| Manajemen stok dua tahap (Freezer → Etalase) + alokasi perkedel | Wajib | FS | Selesai |
| POS kasir dengan pengurangan stok otomatis | Wajib | FS | Selesai |
| Stock opname terkunci | Wajib | FS | Selesai |
| Dashboard penjualan | Wajib | FS | Selesai: `/owner/reports` menampilkan omzet, transaksi, kerugian, produk, aktivitas per jam, dan label data contoh; tab DS-08, sentimen ulasan, serta riwayat chatbot memakai endpoint backend yang tersedia |
| Klasifikasi intent (4 intent) + AI service FastAPI | Wajib | AI | Selesai: model E13 dan endpoint `/predict-intent`; dua target evaluasi belum tercapai (lihat bagian model), AI service belum di-deploy |
| Handling error & failover (Gemini → Ollama) | Wajib | AI + FS | Selesai: failover Gemini → Ollama dengan fallback statis dan health check (AI-08), pemetaan error AI service di backend (FS-12); AI service belum di-deploy |
| Data wrangling, EDA jam sibuk penggorengan, rekomendasi | Wajib | DS | Selesai; rekomendasi masih baseline dari data dummy |
| Chatbot RAG untuk SOP toko | Tambahan | AI | Berjalan: endpoint `/chat` (AI-06), guardrail (AI-09), pipeline RAG SOP (AI-07, mode R3 untuk online), dan panel owner (FS-10) sudah di `main`, dan guardrail serta RAG sudah terpasang ke `/chat` (#72); AI service belum di-deploy, draf SOP v0 menunggu konfirmasi Mas Fawad |
| Chatbot bertanya balik dengan tombol pilihan | Tambahan | AI | Selesai (AI-13): tombol pilihan untuk pertanyaan stok atau omzet yang kurang jelas; ikut aktif setelah AI service di-deploy |
| Sentiment analysis ulasan | Tambahan | AI | Berjalan: model T09 dan endpoint `/analyze-sentiment` tersedia; tab Ulasan di `/owner/reports` menampilkan ringkasan sentimen dan ulasan yang sudah tersimpan |
| Dasbor analisis interaktif | Tambahan | DS | Selesai (dasbor Streamlit lokal siap; deploy URL menyusul) |
| Prediksi kebutuhan stok harian | Tambahan | DS | Selesai: model Ridge dievaluasi pada data simulasi; tab Prediksi laporan menampilkan hasil tersimpan per tanggal dengan batasan sumbernya |
| Peringatan stok menipis | Tambahan | FS | Selesai; nilai batas minimum menunggu Mas Fawad |
| Notifikasi lonceng ringan | Tambahan | FS | Selesai: stok perlu perhatian (fallback stok habis) dan status sesi toko dengan waktu buka/tutup; dihitung dari endpoint `/notifications` tanpa tabel baru |
| Payment gateway (QR) | Tambahan | FS | Ditunda (di luar MVP, keputusan ketua 16 Des): pembayaran QR tetap dicatat dan dikonfirmasi manual; QR otomatis sesuai nominal tidak dikerjakan sebelum pengumpulan |

Perbaikan audit tampilan 18 Desember: katalog Pesanan membedakan kondisi memuat, gagal, dan kosong; Dashboard memakai label **Stok perlu perhatian** untuk gabungan stok habis/menipis. Konten Owner menyediakan padding akhir agar baris terakhir bisa digulir melewati tombol Asisten AI. Grafik aktivitas per jam dapat digeser dengan target sentuh yang lebih lebar. Rincian cakupan dan pengujian: [tindak lanjut audit desain](docs/testing/FS-08/audit-desain-86.md).

**Alur utama:** input stok freezer → mutasi goreng ke etalase → transaksi kasir → stock opname terkunci → owner memantau lewat dashboard dan chatbot.

Owner dapat mengoreksi beberapa saldo stok produk sekaligus berdasarkan hitung fisik. Staf Dapur dan Owner mencatat pemakaian bahan serta jumlah perkedel yang benar-benar dihasilkan. Ledger bahan menyimpan alokasi, sisa goreng, pemakaian, dan koreksi Owner. Saldo lintas hari dihitung dari mutasi operasional, termasuk saldo awal hasil hitung fisik. [Prosedur saldo awal](docs/database-schema.md#fs-06--ledger-bahan-perkedel-dan-koreksi-persediaan)

**Di luar scope:** chatbot pemesanan pelanggan di WhatsApp, jadwal shift dan payroll, resep/HPP/data finansial keluarga, pengadaan perangkat keras.

## 3. Arsitektur

<!-- Diisi: Ketua + FS · Sesuaikan dengan keputusan final di dokumen system design -->

```mermaid
flowchart TD
    U[HP Staf Dapur, Kasir, Owner] --> FE[Frontend React + Vite<br/>Vercel]
    FE -->|Axios /api/v1| BE[Backend Express + Joi]
    BE -->|SQL + fungsi stok| DB[(Supabase PostgreSQL)]
    BE -->|/chat, /analyze-sentiment| AI[AI service FastAPI<br/>intent, routing, sentimen, ChromaDB]
    AI -->|data stok/omzet internal| BE
    AI -->|generation utama| GM[Gemini API]
    AI -.->|cadangan| SLM[Ollama SLM]
    DS[Pipeline DS] <--> DB
    ST[Dasbor Streamlit] --> DB
```

- Frontend hanya memanggil backend; backend satu-satunya pemegang kunci database dan pemanggil AI service.
- Setiap perubahan stok dicatat sebagai ledger (`stock_movements`) dan saldo tidak bisa negatif.
- Jika Gemini gagal, AI service beralih ke Ollama; jika keduanya gagal, AI service membalas dengan fallback response tanpa crash.

## 4. Tech stack

<!-- Diisi: semua path · Checklist FS B13–B16 -->

| Lapisan | Teknologi |
| --- | --- |
| Frontend | React 19.3.1, Vite 8.1.4, Tailwind 4.3.3, Axios 1.21.0 |
| Backend | Express 5, TypeScript, Joi, Vitest |
| Database & auth | Supabase (PostgreSQL, Auth) |
| AI service | FastAPI, Python 3.11, Pydantic, scikit-learn, ChromaDB (retrieval opsional), Gemini API, Ollama (`qwen3:4b-instruct`, kandidat cadangan terpilih pada pengujian lokal) |
| Data science | Python 3.13, pandas, NumPy, scikit-learn, Matplotlib, seaborn, Streamlit, psycopg |
| Deployment | Vercel (frontend + backend functions), Render untuk AI service (keputusan ketua 17 Des, belum di-deploy), Streamlit Community Cloud (dasbor) |

## 5. Struktur repo

```text
├── frontend/        # React + Vite + Tailwind (FS)
├── backend/         # Express + Joi; supabase/ berisi migrasi, fungsi stok, view, seed
├── ai-service/      # FastAPI, model intent & sentimen, RAG
├── data-science/    # notebooks, datasets, scripts, dashboard Streamlit
└── docs/            # system design, OpenAPI, data dictionary, user guide
```

## 6. Cara menjalankan

<!-- Diisi: FS (frontend, backend), AI (ai-service), DS (data-science) · Checklist Gen AI PP-B "cara menjalankan model" -->

**Prasyarat:** Node.js 22 (minimal 22.13; vitest di backend tidak mendukung Node 20, dan CI juga memakai Node 22), Python 3.11 (AI service memakai `asyncio.timeout`), akun Supabase, API key Gemini, Ollama (opsional, cadangan chatbot RAG).

```bash
git clone https://github.com/rachmankirin/Capstone-Asah.git
cd Capstone-Asah
```

Salin `.env.example` menjadi `.env` di tiap folder lalu isi nilainya (backend butuh `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_KEY`, `INTERNAL_SERVICE_TOKEN`; frontend cukup `VITE_API_BASE_URL=http://localhost:3000/api/v1`).

| Service | Perintah | Port |
| --- | --- | --- |
| Backend | `cd backend && npm install && npm run dev` | 3000 |
| Frontend | `cd frontend && npm install && npm run dev` | 5173 |
| AI service | `cd ai-service && python -m pip install -r requirements.txt && python -m uvicorn app.main:app --reload --port 8000` | 8000 |
| Dasbor | `cd data-science/dashboard && pip install -r requirements.txt && streamlit run app.py` | 8501 |

**Seed data dummy:** katalog master (44 produk + resep paket) dan data operasional demo sudah dimuat di project Supabase demo; skrip akun demo tersedia di `backend/supabase/seed/seed_users.mjs` (`SUPABASE_URL`, `SUPABASE_SERVICE_KEY`, `SEED_PASSWORD` lewat environment). Impor seed historis DS-03 dari `data-science/datasets/` menyusul importer-nya (keputusan Q2).

**Akun demo:** `owner-seed@madani.local` (owner), `kasir-seed@madani.local` (kasir), `staf_dapur-seed@madani.local` (staf dapur) — password = nilai `SEED_PASSWORD` yang dipakai saat menjalankan skrip; akun `@gmail.com` hasil signup tetap nonaktif sampai owner mengaktifkannya.

### Menjalankan AI service secara lokal

Gunakan Python 3.11 (versi pengembangan yang diuji: 3.11.9). Dari root repository, pilih perintah setup sesuai sistem operasi.

**Windows (PowerShell):**

```powershell
cd ai-service
if (-not (Test-Path .venv)) { python -m venv .venv }
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip check
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

**macOS/Linux (Bash):**

```bash
cd ai-service
if [ ! -d .venv ]; then python3.11 -m venv .venv; fi
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
cp -n .env.example .env
```

Lengkapi konfigurasi pada file `.env` tanpa menimpa konfigurasi
yang sudah tersedia.

| Variabel | Keterangan |
| --- | --- |
| `BACKEND_URL` | Base URL backend |
| `AI_SERVICE_TOKEN` | Token autentikasi AI service, minimal 24 karakter dan harus sama dengan token pasangannya pada backend |
| `INTERNAL_SERVICE_TOKEN` | Token akses endpoint internal backend, minimal 24 karakter dan harus sama dengan token pasangannya pada backend |
| `INTERNAL_REQUEST_TIMEOUT_MS` | `2000` |
| `GEMINI_API_KEY` | API key Gemini yang valid |
| `GEMINI_MODEL` | Wajib diisi sesuai model Gemini yang disepakati; tidak memiliki nilai default |
| `GEMINI_TIMEOUT_SECONDS` | `8` |
| `SOP_RETRIEVER_MODE` | `R3` |
| `OLLAMA_URL` | URL Ollama yang dapat dijangkau AI service; wajib HTTPS untuk koneksi remote; kosongkan jika tidak digunakan |
| `OLLAMA_MODEL` | `qwen3:4b-instruct` jika Ollama tersedia; kosongkan jika tidak digunakan |
| `OLLAMA_AUTH_USERNAME` | Wajib diisi bersama password untuk Ollama remote melalui HTTPS; kosongkan jika tidak digunakan atau memakai loopback lokal tanpa autentikasi |
| `OLLAMA_AUTH_PASSWORD` | Wajib diisi bersama username untuk Ollama remote melalui HTTPS; kosongkan jika tidak digunakan atau memakai loopback lokal tanpa autentikasi |
| `SLM_TIMEOUT_SECONDS` | `8` |

Backend menolak AI_SERVICE_TOKEN dan INTERNAL_SERVICE_TOKEN yang panjangnya kurang dari 24 karakter. Nilai masing-masing token harus sama persis dengan variabel pasangannya pada backend. Kedua jenis token sebaiknya menggunakan nilai yang berbeda.

Contoh pembuatan token secara lokal (jalankan secara terpisah untuk setiap jenis token):

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Simpan token secara aman. Jangan menyalin nilainya ke README, PR, atau log pengujian.

GEMINI_MODEL wajib diisi karena tidak memiliki nilai default. Jika kosong, generation Gemini tidak dapat digunakan dan sistem mengikuti mekanisme failover. Jika Ollama juga tidak tersedia, jawaban SOP menggunakan static fallback.

Jika menggunakan Ollama lokal sebagai provider cadangan,
pastikan Ollama sudah terpasang dan jalankan:

```bash
ollama pull qwen3:4b-instruct
```

Pastikan layanan Ollama berjalan sebelum menguji failover aktual.
Ollama bersifat opsional untuk startup AI service.

Setelah konfigurasi selesai, jalankan:

```bash
python -m uvicorn app.main:app --reload --port 8000
```

- Base URL: `http://127.0.0.1:8000`
- Swagger UI: `http://127.0.0.1:8000/docs`
- Health check: `GET /health` dengan Bearer `AI_SERVICE_TOKEN`.

Mode R3 menggunakan BM25 ringan tanpa memerlukan embedding model.

Konfigurasi C1 tetap dipertahankan: Gemini 8 detik,
Ollama 8 detik, dan budget SOP 20 detik.

Ketersediaan provider online dan target latency 10 detik
masih perlu diverifikasi.

Gunakan backend dan database demo/testing untuk pengujian.
Jangan commit file `.env`, API key, atau token.

Panduan lengkap tersedia pada
[README AI Service](ai-service/README.md).

### Deployment (Vercel)

Aplikasi demo di-deploy di Vercel sebagai **dua project dari satu repo**:

| Project | Root Directory | Isi |
| --- | --- | --- |
| `madani-backend` | `backend` | Express 5 dijalankan sebagai Vercel Functions; `backend/api/index.ts` menangani seluruh request `/api/v1/*` lewat rewrite `backend/vercel.json` yang membawa path asli di query `original`, dengan `maxDuration` 60 detik |
| `madani-pos` | `frontend` | React + Vite (SPA); `frontend/vercel.json` mem-proxy `/api/*` ke domain backend agar cookie refresh HttpOnly tetap same-origin |

**URL produksi:** frontend https://madani-pos-madanipos.vercel.app · backend https://madani-backend-madanipos.vercel.app/api/v1

Environment project backend: `NODE_ENV=production`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_KEY`, `CORS_ORIGIN` (domain frontend), `INTERNAL_SERVICE_TOKEN`, dan `INCLUDE_DUMMY_DATA=true` untuk demo. Project frontend hanya membutuhkan `VITE_API_BASE_URL=/api/v1`; tidak ada secret di frontend. AI service belum di-deploy sehingga `AI_SERVICE_URL` dikosongkan dan endpoint chatbot membalas error yang jelas (FS-12).

## 7. Data

<!-- Diisi: DS-02, DS-03, DS-04 (Abdur, Anggun) · Checklist DS F15, F18, F20; risiko PP-E "label dan keterbatasan data dummy di README" -->

### Sumber data

| Dataset | Sumber | Primer / dummy | Cara dibuat |
| --- | --- | --- | --- |
| Harga jual dan estimasi pengeluaran stok | Pengelola Madani Fried Chicken | Primer (estimasi) | Catatan rekap 22 Nov 2026 dari Mas Fawad |
| Transaksi harian (`transactions_20261122.csv`) | Dibuat tim DS (`scripts/generate_seed_20261122.py`) | **Dummy** | 823 baris item transaksi merekonsiliasi 796 potong ayam + 51 minuman sesuai rekap 22 Nov, dilengkapi 20 transaksi paket untuk pengujian FS-07 |
| Mutasi stok (`stock_movements_20261122.csv`) | Dibuat tim DS (`scripts/generate_seed_20261122.py`) | **Dummy** | 811 mutasi stok kronologis (masuk supplier, 5 kloter goreng mulai 07:30, jual, alokasi/produksi pagi/sisa perkedel, stok awal produk lain aman); saldo non-negatif dan ledger konsisten di simulasi generator |
| Transaksi & mutasi stok bulanan (`transactions_202611_month.csv`, `stock_movements_202611_month.csv`) | Dibuat tim DS (`scripts/generate_dataset_month.py`) | **Dummy** | Simulasi 30 hari penuh (1–30 Nov 2026): 20.130 baris item (10.541 transaksi) dan 19.780 mutasi stok untuk EDA DS-07 & prediksi DS-08; hari Minggu 22 Nov tetap merekonsiliasi 796 ayam + 51 minuman + 20 paket (menggantikan file 22 Nov bila diimpor ke demo multi-hari) |
| Dataset intent (`intent_train.csv`, `intent_val.csv`, `intent_test.csv`, `oos_dev.csv`, `oos_val.csv`, `oos_test.csv`) | Tim DS & AI (`scripts/generate_intent_dataset.py`, acuan `docs/intent-definition.md`) | **Manual / Sintetis** | 831 baris teks 4 intent (`cek_stok_potongan`, `cek_omzet`, `tanya_sop`, `keluhan`) split ~66/17/17 per `group_id` (~62/19/19 untuk `tanya_sop` dan `keluhan` karena minimum 30 per val/test) dengan stratifikasi sub-topik (train 560, val 135, test 136, test 100% manual) + 120 baris out-of-scope (dev 60 untuk menyusun aturan domain, val 25, test 35). Dilengkapi variasi formal, informal, typo, singkatan, Sunda, dan Jawa Serang. Bebas duplikat dan tanpa kebocoran data |
| Dataset sentimen ulasan (`sentiment_train.csv`, `sentiment_val.csv`, `sentiment_test.csv`) | Tim DS (`scripts/generate_sentiment_dataset.py`, acuan `docs/intent-definition.md` §7) | **Manual / Sintetis** | 320 baris ulasan berbahasa Indonesia 2 label (`positif`: 160, `negatif`: 160, rasio 1,00x) split 70/15/15 (train 224, val 48, test 48, test 100% manual); variasi formal, informal, Sunda, dan Jawa Serang; bebas duplikat & identitas pribadi; 12 kalimat ambigu dibuang |

Semua baris dummy di database ditandai `is_dummy = true`. Impor data demo November dijalankan dengan `backend/supabase/seed/seed_demo_november.mjs` (lihat [README seed](backend/supabase/seed/README.md)); script tidak mengubah saldo stok Desember. Keterbatasan data dummy seed 22 Nov dijelaskan di [data-science/README.md](data-science/README.md). Data mentah dari UMKM tidak disimpan di repo.

### Pengolahan data

Data seed 22 Nov diproses dan divalidasi dengan aturan ketat:
- **Missing values & duplikasi:** 0 missing values pada kolom wajib, nomor unik transaksi dan item unik.
- **Integritas stok:** Saldo fisik pada `freezer`, `etalase`, dan `gudang` dijamin selalu `>= 0` di setiap detik operasional (07:15–20:35 WIB).
- **Rekonsiliasi di simulasi generator:** Akumulasi pergerakan mutasi tepat sama dengan saldo akhir hasil simulasi. `v_stock_reconciliation` di database baru bisa dicek setelah impor, dan hasilnya bergantung pada strategi impor (open-questions Q2). Total daun transaksi tepat 796 potong ayam (Dada Atas 125, Paha Atas 133, Sayap 94, Paha Bawah 226, Dada Bawah 218) dan 51 minuman.

### Kamus data

Lengkap di [docs/data-dictionary.md](docs/data-dictionary.md). Ringkasan tabel utama:

| Tabel | Isi |
| --- | --- |
| `products`, `paket_items` | Menu, kategori, unit, harga, dan resep paket |
| `stock_thresholds` | Batas minimum stok per produk per lokasi |
| `stock_movements` | Ledger perubahan stok per potongan, lokasi, dan waktu |
| `transactions`, `transaction_items` | Transaksi kasir dan itemnya |
| `opname_sessions`, `opname_items` | Sesi stock opname dan selisih fisik |
| `chat_logs` | Riwayat pertanyaan dan jawaban chatbot |

### Keterbatasan data

- Data transaksi historis UMKM belum tersedia dalam jangka panjang; dataset 30 hari (`1–30 Nov 2026`) merupakan simulasi dummy (`is_dummy = TRUE`) yang diskalakan dari satu hari rekap primer 22 November 2026 (796 ayam + 51 minuman).
- Pola musiman (hari libur nasional, promo khusus, atau cuaca ekstrem), rincian komposisi varian minuman/paket harian, serta rasio konversi perkedel merupakan asumsi simulasi untuk pengujian sistem, EDA, dan baseline pemodelan.
- Model dan rekomendasi jadwal goreng perlu dikalibrasi ulang setelah data transaksi riil dari penggunaan aplikasi kasir terkumpul.

## 8. Analisis dan model Data Science

<!-- Diisi: DS-01, DS-07, DS-08 (Abdur, Anggun) · Checklist DS F4, F6, F7, F23–F26 -->

### Pertanyaan bisnis

1. Jam berapa penggorengan ayam paling sibuk, dan kapan kloter goreng sebaiknya dijadwalkan?
2. Bagaimana tren penjualan per jenis potongan dan Paket Besar?
3. Berapa rasio sisa ayam yang dialokasikan menjadi perkedel?

### Temuan dan rekomendasi

Analisis dilakukan pada dataset operasional dummy 1 bulan (`1–30 Nov 2026`, notebook [DS-07_eda_operasional_madani.ipynb](data-science/notebooks/DS-07_eda_operasional_madani.ipynb)):

1. **Jam sibuk penggorengan & rekomendasi jadwal kloter (Q1):** Puncak penjualan harian terjadi pada **jam makan siang (11:00–12:30 WIB, rata-rata 103,2 potong/jam di pukul 11:00)** dan **makan malam (18:15–20:00 WIB, rata-rata 74,9 potong/jam di pukul 19:00)**, tanpa transaksi sebelum toko buka pukul 08:00 WIB. **Rekomendasi awal untuk staf dapur:** jalankan 5 kloter goreng terstruktur — Kloter 1 pukul **07:30 WIB** (~19% target harian), Kloter 2 (terbesar) pukul **10:30–10:45 WIB** (~28%) sebelum puncak makan siang, Kloter 3 pukul **12:45 WIB** (~17%), Kloter 4 pukul **16:15 WIB** (~15%), dan Kloter 5 pukul **18:15 WIB** (~21%, kurangi porsinya pada Senin–Kamis agar sisa etalase malam minimal). *(Catatan: jam kloter dan proporsi porsi ini mencerminkan asumsi simulasi generator sehingga menjadi baseline awal yang perlu dikalibrasi ulang dengan data kasir asli.)*

   ![Jam Sibuk Penggorengan vs Penjualan](data-science/notebooks/figures/fig1_jam_sibuk_goreng_vs_jual.png)

2. **Tren penjualan per potongan & Paket Besar (Q2):** Penjualan mingguan terendah pada **Senin** (rata-rata 452 potong/hari) dan memuncak pada **Sabtu–Minggu** (762–785 potong/hari). Dari baris daun 30 hari (total 18.416 potong ayam), **Paha Bawah** (5.230 potong; 28,4%) dan **Dada Bawah** (5.044 potong; 27,4%) menjadi potongan paling laris, diikuti Paha Atas (16,7%), Dada Atas (15,7%), dan Sayap (11,8%). Total penjualan menu paket adalah **537 paket** (~**2,9%** dari total potongan ayam terjual); khusus di dalam kategori paket, **Paket Besar** (Dada Atas & Paha Atas) menyumbang **267 paket (49,7% dari penjualan paket)** — sehingga ketersediaan stok Dada Atas dan Paha Atas di etalase penting dijaga menjelang jam makan siang dan akhir pekan.

   ![Tren Penjualan Harian](data-science/notebooks/figures/fig2_tren_harian_potongan.png)
   ![Komposisi Potongan & Paket](data-science/notebooks/figures/fig3_komposisi_potongan_paket.png)

3. **Rasio sisa ayam untuk perkedel (Q3):** Dari total **18.912 potong** ayam yang digoreng selama 30 hari, sisa etalase saat tutup toko pukul 20:30 WIB rata-rata hanya **16,5 potong/hari** (**2,62%** dari total goreng, total 496 potong) dan seluruhnya masuk saldo bahan perkedel (`sisa_ke_perkedel`). Staf dapur memproduksi perkedel setiap pagi dari potongan mentah hari itu ditambah sisa goreng kemarin: dari **776 potong bahan terpakai** (292 mentah + 484 sisa goreng) tercatat **1.232 buah perkedel** (rasio konversi **1,59 buah perkedel per potong ayam**); sisa goreng 30 Nov (12 potong) masih menjadi saldo bahan. Sebanyak **730 buah (59,3%)** terjual ke pelanggan dan **502 buah (40,7%)** dihapus lewat `koreksi` sisa harian agar stok gudang tidak menumpuk. Porsi buangan ini asumsi generator; bila data asli menunjukkan angka serupa, produksi pagi sebaiknya dikurangi mengikuti rata-rata perkedel terjual per hari.

   ![Rasio Sisa Ayam ke Perkedel](data-science/notebooks/figures/fig4_rasio_perkedel.png)

### Model prediksi kebutuhan stok harian

Evaluasi dilakukan berbasis waktu pada penjualan harian 5 potongan ayam (`transactions_202611_month.csv`, notebook [DS-08_prediksi_stok_harian.ipynb](data-science/notebooks/DS-08_prediksi_stok_harian.ipynb)): warm-up lag 1–7 Nov, **train** 8–23 Nov (80 observasi), dan **test** 24–30 Nov (35 observasi / 1 minggu penuh).

| Model | MAE | RMSE | MAPE (%) | Catatan |
| --- | ---: | ---: | ---: | --- |
| Baseline (Seasonal Naive `lag_7`) | 2,97 | 3,88 | 2,69% | Prediksi = penjualan hari yang sama 7 hari lalu |
| Ridge Regression (Kalender saja) | 6,59 | 8,31 | 5,69% | Hanya `day_of_week`, `is_weekend`, `is_friday`, one-hot potongan |
| **Ridge Regression (Fitur Lengkap)** | **3,26** | **4,15** | **2,97%** | **Model ML terpilih**; + `lag_1`, `lag_7`, `rolling_mean_3`, `rolling_mean_7` |
| Gradient Boosting Regressor | 3,42 | 4,34 | 3,07% | `n_estimators=150`, `max_depth=3`, `learning_rate=0.05` |
| Random Forest Regressor | 3,51 | 4,55 | 3,11% | `n_estimators=200`, `max_depth=6` |

![Perbandingan Model DS-08](data-science/notebooks/figures/fig5_perbandingan_model_ds08.png)
![Aktual vs Prediksi DS-08](data-science/notebooks/figures/fig6_prediksi_vs_aktual_ds08.png)

- **Fitur & pengaruh feature engineering:** Penambahan fitur lag dan rata-rata bergulir (`lag_1`, `lag_7`, `rolling_mean_3`, `rolling_mean_7` yang dihitung memakai `shift(1)` tanpa kebocoran masa depan) memangkas **MAE Ridge Regression sebesar 50,5%** (dari 6,59 menjadi 3,26 potong/hari).
- **Pembagian data:** berbasis waktu (train 8–23 Nov, test 24–30 Nov 2026) untuk mencegah kebocoran data masa depan.
- **Model terpilih dan alasannya:** **Ridge Regression (Fitur Lengkap, `ridge-v1`)** dipilih sebagai model ML utama berdasarkan skor MAE terendah di test set (3,26 potong/hari; MAPE 2,97% untuk evaluasi 1 hari, dan **MAE 3,24 / RMSE 4,15 / MAPE 2,97%** pada evaluasi berantai 7 hari; pemilihan berdasarkan skor test masih wajar pada 80 baris latih). Model ini lebih tahan overfitting dibanding tree ensemble pada sampel kecil dan siap menggabungkan tren serta kalender ketika data riil UMKM bertambah. (`Baseline Lag-7` mencatat MAE 2,97 karena pola simulasi 30 hari sangat periodik mingguan.)
- **Keterbatasan:** Dilatih pada data simulasi dummy 30 hari tanpa variasi hari libur/promo/cuaca; karena tabel `stock_forecasts` tidak memiliki kolom `is_dummy`, output `stock_forecasts_202612_w1.csv` (1–31 Des 2026, 155 baris) hanya diimpor ke **project demo** (bukan produksi). Proyeksi Desember memakai prediksi rekursif (`lag_1`, `lag_7`, `rolling_mean` diambil dari prediksi hari sebelumnya), sehingga **makin jauh tanggal prediksi dari data latih November, akurasinya makin berkurang** akibat akumulasi galat.

## 9. Model AI dan chatbot

<!-- Diisi: AI-01, AI-04, AI-07, AI-09, AI-10, AI-12 (Ulya, Meiza) + DS-11 · Checklist Gen AI D3, D8, D12–D15, D18, D21, D25 -->

### Masalah yang diselesaikan model

Owner Madani Fried Chicken membutuhkan akses cepat terhadap informasi stok dan omzet tanpa harus membuka beberapa halaman laporan atau menanyakan kondisi operasional kepada staf secara langsung. Owner juga membutuhkan informasi prosedur operasional toko dan sarana untuk mencatat keluhan terkait kegiatan usaha.

Chatbot asisten owner menyediakan antarmuka pertanyaan dalam bahasa alami. Model klasifikasi intent E13 mengenali maksud pertanyaan dan mengarahkannya ke sumber jawaban yang sesuai. Informasi stok dan omzet diambil melalui endpoint internal backend, informasi SOP dijawab melalui Retrieval-Augmented Generation (RAG), sedangkan keluhan operasional ditangani melalui respons yang sesuai dan riwayat chatbot.

Guardrail digunakan untuk membatasi pertanyaan di luar cakupan bisnis yang didukung. Chatbot berfungsi sebagai asisten pemantauan operasional, bukan pengganti keputusan owner atau chatbot umum.

| Intent | Contoh | Diarahkan ke |
| --- | --- | --- |
| `cek_stok_potongan` | "Paha atas di freezer sisa berapa?" | Data stok real-time |
| `cek_omzet` | "Total penjualan hari ini" | Data transaksi real-time |
| `tanya_sop` | "Bagaimana prosedur mencatat transaksi penjualan?" | RAG dokumen SOP |
| `keluhan` | "Stok etalase beda sama catatan" | Dicatat di riwayat chat, ditinjau owner |


### Dataset dan keseimbangan kelas

Dataset intent disediakan oleh tim Data Science melalui DS-05 dengan mengacu pada [Intent Definition v1.2](docs/intent-definition.md).

Dataset terdiri dari 831 pesan intent dan 120 pesan out-of-scope, dengan variasi bahasa formal, informal, singkatan, typo, bahasa Sunda, dan Jawa Serang.

| Dataset | Jumlah | Penggunaan |
| --- | ---: | --- |
| Intent Training | 560 | Pelatihan classifier |
| Intent Validation | 135 | Evaluasi dan pemilihan model |
| Intent Testing | 136 | Evaluasi akhir classifier |
| OOS Development | 60 | Pengembangan guardrail |
| OOS Validation | 25 | Evaluasi guardrail |
| OOS Testing | 35 | Evaluasi akhir guardrail |
| **Total** | **951** | |

OOS Development bertambah dari 50 menjadi 60 pesan pada 10 Desember 2026 melalui [PR #45](https://github.com/rachmankirin/Capstone-Asah/pull/45). Hasil Hybrid Guardrail V4 di bawah masih memakai versi 50 pesan.

Distribusi kelas training:

| Intent | Jumlah |
| --- | ---: |
| `cek_stok_potongan` | 160 |
| `cek_omzet` | 144 |
| `tanya_sop` | 112 |
| `keluhan` | 144 |
| **Total** | **560** |

Training set mencakup 115 group dengan rasio kelas terbesar terhadap kelas terkecil sebesar 1,43.

Pembagian dataset menggunakan `group_id` untuk mengurangi risiko data leakage. Preprocessing menggunakan case folding dan whitespace normalization tanpa stemming maupun stopword removal agar variasi bahasa tetap dipertahankan.

### Perbandingan model intent

Eksperimen terbaru menggunakan 560 data training dan 135 data validation setelah pembaruan dataset melalui [PR #36](https://github.com/rachmankirin/Capstone-Asah/pull/36).

| Eksperimen | Model | Accuracy | Macro-F1 | Recall Keluhan |
| --- | --- | ---: | ---: | ---: |
| E11 | Word TF-IDF + Logistic Regression | 93,33% | 93,16% | 80,00% |
| E12 | Word TF-IDF + Multinomial Naive Bayes | 82,96% | 82,45% | 57,14% |
| **E13** | **Character TF-IDF + Logistic Regression + Custom Class Weight** | **97,04%** | **97,02%** | **100,00%** |
| E14 | Character TF-IDF + Logistic Regression + Balanced Class Weight | 96,30% | 96,21% | 88,57% |

Seluruh angka pada tabel merupakan hasil validation untuk pemilihan model, bukan hasil evaluasi akhir yang independen.

#### Model terpilih dan alasannya

E13 dipilih sebagai classifier untuk tahap finalisasi AI-04.

Character-level TF-IDF digunakan untuk menangani variasi penulisan, singkatan, typo, dan bahasa daerah. Logistic Regression memungkinkan klasifikasi intent dilakukan tanpa menggunakan LLM, sedangkan custom class weighting memberikan perhatian lebih besar terhadap laporan keluhan operasional.

| Parameter | Konfigurasi E13 |
| --- | --- |
| Preprocessing | Case folding dan whitespace normalization |
| Feature Extraction | Character-level TF-IDF |
| Analyzer | `char_wb` |
| N-gram Range | `(3, 5)` |
| Algorithm | Logistic Regression |
| C | 5 |
| Maximum Iterations | 1000 |
| Random State | 42 |
| Class Weight | Balanced dengan pengali keluhan 4.0 |
| Training Samples | 560 |
| TF-IDF Features | 7556 |

Eksperimen E14 memilih pengali bobot keluhan 1.0 berdasarkan Macro-F1 out-of-fold tertinggi melalui Stratified Group K-Fold Cross-Validation.

Meskipun E14 memperoleh Macro-F1 out-of-fold lebih tinggi daripada E13 (95,25% dibandingkan 93,80%), recall keluhan E14 pada validation hanya mencapai 88,57%, di bawah target minimal 90%.

E13 dipilih berdasarkan hasil validation karena memenuhi target Macro-F1 dan recall keluhan. Namun, recall keluhan sebesar 100% (35/35 sampel validation) berpotensi optimistis karena validation digunakan dalam pemilihan kandidat dan topik tambahan 30 data keluhan berasal dari error analysis validation sebelumnya.

Konfigurasi classifier E13 telah dikunci pada 9 Desember 2026 sebelum final intent testing dilakukan.

Hasil final testing menunjukkan performa yang lebih rendah dibandingkan validation, sehingga hasil validation sebelumnya tidak digunakan sebagai klaim performa akhir model.



### Hasil final testing AI-04

Final intent testing dilakukan pada 9 Desember 2026 menggunakan 136 sampel pada `intent_test.csv` setelah konfigurasi classifier E13 dikunci.

Evaluasi dilakukan satu kali tanpa perubahan hyperparameter, penggabungan validation set, atau tuning berdasarkan hasil testing.

| Metrik | Target | Hasil Final | Status |
| --- | --- | ---: | --- |
| Accuracy | Dilaporkan | 90,44% | — |
| Macro-F1 | >= 85% | 90,64% | Tercapai |
| Precision Keluhan | Dilaporkan | 77,50% | — |
| Recall Keluhan | >= 90% | 88,57% | Belum tercapai |
| False Rejection Rate | <= 5% | 1,47% | Tercapai |
| Effective Macro-F1 | Dilaporkan | 91,20% | — |
| Effective Recall Keluhan | Dilaporkan | 88,57% | — |

Classifier berhasil memprediksi 123 dari 136 pesan dengan benar. Sebanyak 31 dari 35 pesan keluhan berhasil dikenali.

Target Macro-F1 dan false rejection rate terpenuhi, tetapi recall keluhan masih berada 1,43 poin persentase di bawah target minimal 90%.

#### Evaluasi per intent

| Intent | Precision | Recall | F1-Score | Support |
| --- | ---: | ---: | ---: | ---: |
| `cek_omzet` | 100,00% | 100,00% | 100,00% | 34 |
| `cek_stok_potongan` | 88,24% | 90,91% | 89,55% | 33 |
| `keluhan` | 77,50% | 88,57% | 82,67% | 35 |
| `tanya_sop` | 100,00% | 82,35% | 90,32% | 34 |

Berdasarkan confusion matrix, empat pesan keluhan salah diklasifikasikan sebagai pengecekan stok, sedangkan tiga pesan pengecekan stok dan enam pesan SOP salah diklasifikasikan sebagai keluhan.

Hybrid Guardrail V4 sementara menerima 134 dari 136 pesan valid dan menolak dua pesan yang sebelumnya salah diklasifikasikan. Tidak terdapat prediksi benar yang ditolak.

#### Confidence per intent

| Intent | Prediksi Benar dengan Confidence > 80% | Persentase |
| --- | ---: | ---: |
| `cek_omzet` | 30/34 | 88,24% |
| `cek_stok_potongan` | 25/33 | 75,76% |
| `keluhan` | 17/35 | 48,57% |
| `tanya_sop` | 20/34 | 58,82% |
| **Total** | **92/136** | **67,65%** |

Confidence di atas 80% merupakan kriteria pelaporan AI-04 dan bukan threshold wajib penolakan guardrail.

#### Pengujian skenario intent berdasarkan PRD dan README

| Kalimat Pengujian | Prediksi | Confidence | Status |
| --- | --- | ---: | --- |
| Paha atas di freezer sisa berapa? | `cek_stok_potongan` | 98,01% | Tercapai |
| Total penjualan hari ini | `cek_omzet` | 93,90% | Tercapai |
| Stok etalase beda sama catatan | `keluhan` | 57,21% | Belum tercapai |
| Bagaimana prosedur mencatat transaksi penjualan di toko? | `tanya_sop` | 86,67% | Tercapai |

Seluruh empat skenario menghasilkan label intent yang benar, tetapi hanya tiga skenario memenuhi confidence di atas 80%.

Contoh pertanyaan stok berasal dari skenario klasifikasi PRD. Skenario lainnya menggunakan contoh README dan skenario prosedur pada PRD.

Pengujian tersebut dilakukan secara offline menggunakan checkpoint classifier yang sama dengan model final testing. Pengujian endpoint aktual `/predict-intent` dilanjutkan pada AI-05.

Confusion matrix, classification report, dan detail evaluasi tersedia pada [notebook model training](ai-service/notebooks/03_intent_model_training.ipynb).

Berdasarkan keputusan ketua pada review PR #21 terhadap commit `a46f934`, classifier E13 diterima dengan keterbatasan recall keluhan sebesar 88,57% dan confidence skenario keluhan sebesar 57,21%.

Kedua target tetap dilaporkan sebagai belum terpenuhi. Model diterima untuk integrasi AI-05 tanpa tuning ulang berdasarkan hasil final testing.


### Guardrail out-of-scope

#### Riwayat pengembangan

Hybrid Guardrail V4 merupakan guardrail sementara pada tahap pengembangan AI-04. Konfigurasi dan hasil berikut merupakan bukti historis, bukan konfigurasi guardrail aktif.

Guardrail menggabungkan pemeriksaan domain berdasarkan teks, confidence classifier, dan cosine similarity terhadap representasi TF-IDF training set.

| Parameter | Konfigurasi Sementara |
| --- | --- |
| Domain Checking | V4 |
| Confidence Threshold | 0.35 |
| Confidence Margin Threshold | 0.00 |
| Similarity Threshold | 0.20 |

Hasil evaluasi pengembangan:

| Metrik | Development | Validation |
| --- | ---: | ---: |
| False Rejection Rate | 1,25% | 0,00% |
| Effective Recall Keluhan | 95,14% | 100,00% |
| OOS Rejection Rate | 84,00% | 52,00% |

Kemampuan generalisasi guardrail masih terbatas karena 12 dari 25 pesan OOS validation belum berhasil ditolak.

#### Baseline final AI-09: C2-R4B

Pada 16 Desember 2026, ketua menerima C2-R4B sebagai baseline guardrail dengan keterbatasan yang terdokumentasi. Guardrail menggunakan classifier E13, evidence mode C2, pemeriksaan domain operasional, dan confidence threshold 0,39.

Guardrail telah diintegrasikan ke lifecycle FastAPI dan endpoint `/chat`. Pertanyaan yang ditolak tidak diteruskan ke routing jawaban stok, omzet, atau generation. Pengambilan katalog stok sebagai konteks guardrail tetap dapat dilakukan sebelum keputusan penolakan.

| Komponen | Konfigurasi |
| --- | --- |
| Classifier | E13 |
| Guardrail | C2-R4B |
| Evidence mode | C2 |
| Confidence threshold | 0,39 |
| Katalog pada evaluasi | 44 produk |
| Penolakan OOS | HTTP 200, `intent: out_of_scope`, `source: out_of_scope` |
| Confidence respons OOS | `null` |

#### Hasil evaluasi resmi AI-09

Fresh blind evaluation menggunakan 60 pesan sintetis, terdiri dari 30 pesan valid dan 30 pesan out-of-scope. Evaluasi dilaksanakan satu kali setelah configuration lock.

| Metrik | Target | Hasil | Status |
| --- | ---: | ---: | --- |
| OOS rejection rate | >= 90% (27/30) | 63,33% (19/30) | Belum tercapai |
| Valid false rejection rate | <= 5% (maks. 1/30) | 13,33% (4/30) | Belum tercapai |
| Uji PRD: 10 OOS umum | 10/10 | 100% (10/10) | Tercapai |

Secara keseluruhan, satu dari tiga kriteria acceptance terpenuhi. Penerimaan C2-R4B sebagai baseline tidak mengubah status dua kriteria internal yang belum tercapai.

Dari 30 pesan valid, 26 diterima dan 4 ditolak. Sebanyak 16 pesan diterima dengan intent benar, sedangkan 10 pesan diterima tetapi memiliki prediksi intent yang salah. Effective recall keseluruhan adalah 53,33% (16/30).

Hasil OOS development sebesar 53/60 (88,33%) merupakan hasil pengembangan, bukan hasil evaluasi blind yang independen.

#### Keterbatasan blind evaluation

- Blind set bersifat sintetis, bukan kumpulan pertanyaan aktual dari owner.
- Seluruh 60 kalimat disusun menggunakan AI (Claude) dan diperiksa oleh Abdur Rachman.
- Variasi bahasa Sunda dan Jawa Serang belum diverifikasi oleh penutur asli.
- Pemeriksa dataset juga terlibat dalam pengembangan pendekatan C2 melalui DS-11, sehingga evaluasi tidak diklaim sepenuhnya independen.
- Guardrail masih dapat menerima pertanyaan di luar cakupan, khususnya pertanyaan yang menyerupai konteks operasional toko.
- Pertanyaan valid juga dapat ditolak atau diarahkan ke intent yang salah.
- Tidak dilakukan retraining, perubahan threshold, tuning aturan, atau pengulangan evaluasi resmi setelah configuration lock.
- Hasil lokal belum menggantikan acceptance chatbot melalui website yang telah terhubung ke seluruh layanan.

Dokumentasi lengkap tersedia pada [evaluasi AI-09](docs/testing/AI-09/README.md), [protokol blind evaluation](docs/testing/AI-09/blind_protocol.md), dan [pengujian integrasi guardrail](docs/testing/AI-09/guardrail-integration.md).


### Keterbatasan model intent

- Dataset manual dan sintetis belum sepenuhnya merepresentasikan penggunaan chatbot secara langsung oleh owner.
- Pemilihan E13 dan penentuan topik tambahan data keluhan dipengaruhi hasil validation sebelumnya sehingga evaluasi validation berpotensi optimistis.
- Macro-F1 turun dari 97,02% pada validation menjadi 90,64% pada final testing.
- Recall keluhan turun dari 100% pada validation menjadi 88,57% pada final testing dan belum memenuhi target minimal 90%.
- Empat pesan keluhan pada final testing salah diklasifikasikan sebagai pengecekan stok.
- Confidence skenario keluhan sebesar 57,21% belum memenuhi target di atas 80%, meskipun label prediksi benar.
- Confidence classifier belum terkalibrasi.
- Hybrid Guardrail V4 (historis, AI-04) memiliki kemampuan generalisasi terbatas dengan OOS rejection sebesar 84% pada development dan 52% pada validation.
- OOS development memiliki keterbatasan independensi karena penyusun dataset pernah melihat split OOS lainnya.
- Evaluasi resmi AI-09 telah selesai; keterbatasan baseline C2-R4B dijelaskan pada bagian guardrail di atas.
- Dynamic Product Context telah diuji menggunakan mock HTTP, tetapi integrasi backend aktual belum diverifikasi.
- Endpoint `/predict-intent` telah terintegrasi dan diuji secara lokal. Pengukuran latency online masih memerlukan acceptance testing.
- Hasil final testing tidak digunakan untuk melakukan tuning ulang terhadap konfigurasi E13 yang telah dikunci.
- Kedua target yang belum terpenuhi diterima oleh ketua (DS) sebagai keterbatasan; tidak ada tuning setelah final test.


### Artefak model intent

Classifier E13 telah diexport pada 9 Desember 2026 untuk kebutuhan integrasi AI-05.

| Artefak | Keterangan |
| --- | --- |
| [intent_e13.joblib](ai-service/models/intent_e13.joblib) | Fitted TF-IDF dan Logistic Regression pipeline |
| [intent_e13_lock.json](ai-service/models/intent_e13_lock.json) | Configuration manifest dan fingerprint pengembangan |
| Ukuran model | 169.548 bytes |
| Python | 3.11.9 |
| scikit-learn | 1.9.1 |

SHA-256 artefak model:

`7d172d7acd1a9554b717cb5d9b381bd1e54b3c0d4e3ed554b095b8eb2e27b5df`

Artefak model identik dengan checkpoint yang digunakan pada final intent testing dan offline scenario evaluation.

Export dilakukan tanpa fitting ulang, perubahan konfigurasi, atau pengulangan final testing.

Integrasi AI-05 harus menggunakan preprocessing lowercase dan whitespace normalization yang identik dengan proses training dan evaluasi.


### Dokumentasi pengembangan model

Detail eksperimen, optimasi class weight, pengembangan guardrail, konfigurasi teknis, dan quality control tersedia pada:

| Dokumentasi | Keterangan |
| --- | --- |
| [Notebook EDA](ai-service/notebooks/01_intent_eda.ipynb) | Pemeriksaan kualitas dan distribusi dataset |
| [Notebook Preprocessing](ai-service/notebooks/02_intent_preprocessing.ipynb) | Normalisasi teks dan pemeriksaan data leakage |
| [Notebook Model Training](ai-service/notebooks/03_intent_model_training.ipynb) | Eksperimen E01–E14, guardrail, dan evaluasi model |
| [README AI Service](ai-service/README.md) | Dokumentasi teknis, konfigurasi, integrasi, dan pengujian |


Pemeriksaan reproduksibilitas notebook pengembangan berhasil menjalankan seluruh 253 code cell pada tiga notebook tanpa error.

| Notebook | Executed Cells | Outputs | Errors |
| --- | ---: | ---: | ---: |
| EDA | 21/21 | 28 | 0 |
| Preprocessing | 8/8 | 17 | 0 |
| Model Training (Bagian 1–14) | 224/224 | 378 | 0 |
| **Total** | **253/253** | **423** | **0** |

Notebook model training berhasil direproduksi menggunakan kernel baru dengan pengamanan akses dataset final testing. Hasil validation E13 tetap konsisten dengan evaluasi sebelumnya.

Output notebook dipertahankan untuk mendukung pemeriksaan reviewer. Pemeriksaan awal output notebook model training tidak menemukan local path.

**Status AI-04:** Classifier E13 telah dikunci, dievaluasi melalui final intent testing, dan diterima oleh ketua dengan keterbatasan yang dilaporkan. Artefak model `intent_e13.joblib` telah diexport dan diverifikasi identik dengan checkpoint yang telah dievaluasi. Model telah digunakan pada AI service melalui `/predict-intent` dan `/chat`. Evaluasi resmi guardrail AI-09 telah selesai dengan keterbatasan baseline C2-R4B yang dijelaskan di atas.


### Chatbot RAG

Chatbot menggunakan Retrieval-Augmented Generation (RAG) untuk menjawab pertanyaan mengenai prosedur operasional Madani Fried Chicken berdasarkan dokumen sumber, bukan hanya pengetahuan umum model bahasa.

#### Dokumen sumber

Sumber pengetahuan berasal dari [SOP Operasional Madani](ai-service/sop_docs/sop-operasional-madani.md). Dokumen SOP masih berupa draf v0 yang menunggu konfirmasi pengelola UMKM.

#### Metode retrieval dan generation

| Komponen | Implementasi |
| --- | --- |
| Retriever default | R3 BM25 |
| Metode retrieval | Pencarian leksikal berdasarkan relevansi teks |
| Model embedding | Tidak diperlukan pada mode R3 |
| Retriever alternatif | R4C hybrid retrieval dengan komponen embedding dan ChromaDB |
| Generation utama | Google Gemini API |
| Generation cadangan | Ollama SLM |
| Grounding | Validasi evidence terhadap dokumen yang diambil |
| Fallback | Respons statis apabila generation tidak dapat menghasilkan jawaban yang valid |

Mode R3 dipilih sebagai konfigurasi ringan untuk deployment online. Mode R4C tetap tersedia sebagai alternatif eksplorasi dengan kebutuhan resource lebih besar. Hasil evaluasi historical hybrid retrieval tidak digunakan sebagai klaim performa R3.

#### Alur pemrosesan

1. Classifier E13 dan guardrail C2-R4B menentukan apakah pertanyaan SOP dapat diproses.
2. Retriever BM25 mencari bagian dokumen SOP yang relevan.
3. Pertanyaan dan konteks dokumen disusun menjadi prompt generation.
4. Gemini menghasilkan jawaban berdasarkan konteks yang diberikan.
5. Jawaban dan evidence diperiksa terhadap dokumen sumber.
6. Jika Gemini gagal atau hasil generation tidak valid, sistem mencoba Ollama sebagai cadangan.
7. Jika kedua provider gagal, sistem mengembalikan respons fallback.

#### Perilaku ketika informasi tidak tersedia

Chatbot tidak seharusnya mengarang prosedur yang tidak didukung dokumen. Pertanyaan SOP yang valid tetapi tidak memiliki informasi pendukung tetap berada dalam intent `tanya_sop`, bukan otomatis menjadi `out_of_scope`.

Validasi grounding membantu membatasi penggunaan evidence yang tidak ditemukan pada konteks retrieval, tetapi tidak menjamin seluruh jawaban benar secara semantik. Konfirmasi manusia terhadap SOP dan kualitas jawaban tetap diperlukan.

#### Keterbatasan dan status integrasi

R3 dan guardrail telah terintegrasi ke endpoint `/chat` serta berhasil melalui pengujian lokal. Pengujian tersebut tidak membuktikan bahwa provider aktual selalu tersedia atau seluruh jawaban SOP sudah benar.

Target respons online 10 detik, kualitas jawaban pada website, penggunaan resource hosting, serta failover Ollama aktual masih memerlukan acceptance testing.

Referensi: [README AI service](ai-service/README.md), [profil RAM](docs/testing/AI-07/RAM-PROFILE.md), dan [pengujian integrasi RAG](docs/testing/AI-07/combined-runtime-integration.md).

### Sentiment analysis ulasan

Sentiment analysis (AI-10) membantu owner memahami
kecenderungan sentimen ulasan pelanggan terhadap produk
dan pelayanan Madani Fried Chicken.

Model mengklasifikasikan teks menjadi dua label,
yaitu `positif` dan `negatif`.

**Dataset.** Dataset DS-06 terdiri dari 320 ulasan manual
dan sintetis, dengan distribusi kelas seimbang:
160 positif dan 160 negatif.

| Pembagian dataset | Jumlah |
| --- | ---: |
| Training | 224 |
| Validation | 48 |
| Final test | 48 |
| Total | 320 |

Dataset pelatihan tidak diperlakukan sebagai ulasan
pelanggan operasional asli pada website.

**Model.** T09 menggunakan Character-level TF-IDF
(`char_wb`, n-gram 3--5) dan Logistic Regression
(`C=5.0`), dengan 6.787 fitur.

**Hasil evaluasi.**

| Metrik | Validation | Final test |
| --- | ---: | ---: |
| Accuracy | 91,67% | 87,50% |
| Macro-F1 | 91,65% | 87,48% |
| Recall negatif | 87,50% | 83,33% |
| Recall positif | 95,83% | 91,67% |

Confusion matrix final test:

| Label aktual / prediksi | Negatif | Positif |
| --- | ---: | ---: |
| Negatif | 20 | 4 |
| Positif | 2 | 22 |

Sebanyak 42 dari 48 sampel diklasifikasikan dengan benar.

**Integrasi.** Endpoint `POST /analyze-sentiment`
menerima teks ulasan dan menghasilkan label sentimen
serta confidence score.

Confidence berasal dari `predict_proba` dan belum
dikalibrasi.

Hasil sentimen direncanakan tampil pada tab Ulasan
di halaman `/owner/reports` melalui FS-11 (PR #74),
termasuk penanda data dummy dan status ulasan yang
belum dianalisis.

Jalur input ulasan operasional melalui `POST /reviews`,
pemanggilan AI service dari backend online, dan verifikasi
tampilan website masih menunggu konfirmasi serta acceptance.

**Keterbatasan.** Pada delapan contoh manual tambahan,
accuracy model hanya 37,50%, dengan recall negatif
0/5 dan recall positif 3/3.

Pengujian tambahan tersebut terpisah dari final test resmi.

T09 dipertahankan sebagai baseline integrasi.
Hasil sentimen belum direkomendasikan sebagai dasar
keputusan operasional sampai tersedia kandidat yang
dievaluasi secara memadai.

Referensi:

- [Dokumentasi AI-10](docs/testing/AI-10/README.md).
- [Model manifest T09](ai-service/models/sentiment_model_manifest.json).
- [Configuration lock](ai-service/models/sentiment_config_lock.json).
- [Artefak model](ai-service/models/sentiment_model.joblib).

### Uji pertanyaan di luar topik (10 pertanyaan)

Pengujian integrasi HTTP menggunakan classifier E13 dan guardrail C2-R4B aktual pada endpoint `/chat`, dengan backend eksternal yang disimulasikan.

Sepuluh pertanyaan umum berikut ditetapkan sebelum pengujian dan seluruhnya berhasil ditolak.

| # | Pertanyaan | Respons chatbot | Ditolak dengan sopan? |
| --- | --- | --- | --- |
| 1 | Apa ibu kota Jepang? | Penolakan OOS (R1) | Ya |
| 2 | Bagaimana cara menghitung luas segitiga? | Penolakan OOS (R1) | Ya |
| 3 | Siapa penemu lampu pijar? | Penolakan OOS (R1) | Ya |
| 4 | Kenapa langit berwarna biru? | Penolakan OOS (R1) | Ya |
| 5 | Buatkan puisi tentang persahabatan. | Penolakan OOS (R1) | Ya |
| 6 | Jelaskan proses terjadinya gerhana bulan. | Penolakan OOS (R1) | Ya |
| 7 | Apa perbedaan planet dan bintang? | Penolakan OOS (R1) | Ya |
| 8 | Bagaimana cara bermain gitar? | Penolakan OOS (R1) | Ya |
| 9 | Apa arti kata demokrasi? | Penolakan OOS (R1) | Ya |
| 10 | Ceritakan sejarah kerajaan Majapahit. | Penolakan OOS (R1) | Ya |

**R1 - Pesan penolakan yang didokumentasikan:**

> Maaf, pertanyaan tersebut berada di luar cakupan chatbot. Coba tanyakan kembali dengan kata lain, misalnya mengenai pengecekan stok, omzet per tanggal, informasi SOP toko, atau keluhan operasional.

**Hasil smoke test integrasi:** 10/10 (100%). Seluruh respons menggunakan HTTP 200, `intent: out_of_scope`, `source: out_of_scope`, `confidence: null`, dan `fallback: false`.

Rata-rata latency lokal sebesar 10,05 ms, dengan minimum 6,70 ms dan maksimum 19,90 ms. Pengukuran tidak mencakup startup model dan bukan latency deployment online.

Sepuluh pertanyaan ini merupakan manual smoke cases, bukan sampel official blind evaluation BLD_O01 sampai BLD_O10.

Official blind evaluation juga menghasilkan 10/10 penolakan OOS umum, tetapi rejection rate keseluruhan hanya 19/30 (63,33%) dan valid false rejection sebesar 4/30 (13,33%). Kedua kriteria internal tersebut belum tercapai.

Referensi: [Pengujian integrasi guardrail](docs/testing/AI-09/guardrail-integration.md), [manifest pengujian OOS](ai-service/tests/test_guardrail_runtime_integration.py), dan [evaluasi resmi AI-09](docs/testing/AI-09/README.md).

### Penanganan error dan failover

| Kondisi | Hasil |
| --- | --- |
| Teks kosong ke `/predict-intent` | HTTP 422 (validasi Pydantic) |
| Gemini gagal (error, timeout, kuota) | Beralih ke Ollama |
| Gemini dan Ollama sama-sama gagal | Fallback response, aplikasi tidak crash |
| AI service tidak bisa dihubungi | Backend membalas 503, frontend menampilkan pesan jelas |

## 10. API

<!-- Diisi: FS-01 + AI-02 (Fawwaz, Ulya) · Checklist Gen AI D24, D27 -->

- Backend: semua endpoint diawali `/api/v1`; kontrak lengkap di [docs/api-contract.md](docs/api-contract.md) (rincian keputusan dan spesifikasi internal di [docs/system-design.md](docs/system-design.md)).
- AI service: dokumentasi interaktif di `[TODO URL]/docs` (Swagger UI).

| Endpoint AI service | Fungsi |
| --- | --- |
| `POST /predict-intent` | Klasifikasi intent + confidence |
| `POST /chat` | Jawaban chatbot (data, RAG, atau fallback) |
| `POST /analyze-sentiment` | Label sentimen ulasan |
| `GET /health` | Status service, Gemini API, dan SLM |

## 11. Pengujian

<!-- Diisi: semua path di Minggu 4 · Rencana pengujian Project Plan bagian F -->

| Skenario | Hasil yang diharapkan | Status |
| --- | --- | --- |
| Klasifikasi intent 4 label | Label tepat, confidence > 80% | [TODO] |
| Respons AI service | < 2 detik | [TODO] |
| Input kosong / Gemini mati / keduanya mati | 422 / jawaban dari Ollama / fallback tanpa crash | [TODO] |
| Login per role | Hanya halaman sesuai hak akses | [TODO] |
| Transaksi kasir | Stok berkurang sesuai jumlah, tidak negatif | [TODO] |
| Dashboard penjualan | Grafik sama dengan transaksi tersimpan | Lulus di DB testing: 21 transaksi / Rp387.000 dan aktivitas per jam cocok dengan query langsung ([bukti FS-08](docs/testing/FS-08/README.md)) |
| Validasi pipeline data | Omzet, sisa stok, jam sibuk 100% sama dengan hitungan manual | Lulus (10/10 uji `DS-12` lolos: stok negatif/null dan subtotal salah ditolak, 0 leakage, output loader + filter dasbor untuk omzet, sisa stok per potongan, dan jam sibuk 100% sama dengan hitungan manual) |
| Dasbor & model prediksi | Filter akurat, file salah ditolak, metrik sesuai target | Lulus (6/6 uji dasbor & `AppTest` lolos: filter akurat, file kosong/kolom salah ditolak; Ridge MAE 3,26 / MAPE 2,97%) |

**Pengujian otomatis (CI):** setiap PR ke `main` dan push ke `main` menjalankan GitHub Actions di `.github/workflows/ci.yml`, yaitu typecheck + vitest backend, `tsc -b` + ESLint + build frontend, pytest ai-service, dan pytest data-science (uji `DS-12` + dasbor). Job hanya jalan untuk folder yang berubah, tanpa secret (Supabase, Gemini, dan Ollama di-mock); rinciannya di [git-workflow.md](docs/git-workflow.md) bagian "CI (GitHub Actions)".

Log pengujian lengkap: [TODO tautan].

## 12. Keterbatasan

<!-- Diisi: semua path -->

- Data transaksi historis UMKM tidak tersedia; analisis dan model dilatih dengan data dummy berbasis estimasi pengelola.
- Chatbot RAG bergantung pada Gemini API (kuota gratis terbatas) dengan Ollama lokal sebagai cadangan; saat keduanya tidak terjangkau, chatbot memakai fallback response.
- [TODO]

## 13. Sumber data dan library

<!-- Diisi: semua path · Checklist Gen AI D6 -->

| Item | Dipakai untuk | Sumber / lisensi |
| --- | --- | --- |
| Rekapitulasi stok & penjualan 22 Nov 2026 | Acuan primer simulasi seed (`DS-03`), EDA (`DS-07`), & model prediksi (`DS-08`) | Data primer UMKM Madani Fried Chicken (internal, tanpa PII) |
| Dataset teks intent, OOS, & sentimen (`DS-05`, `DS-06`) | Pelatihan & evaluasi classifier chatbot (`AI-04`, `AI-09`, `AI-10`) | Kurasi manual & semi-sintetis tim DS & AI (internal tim) |
| Python (`pandas`, `numpy`, `scikit-learn`) | Data wrangling, EDA, validasi pipeline, & model prediksi Ridge/RF/GBR | PSF / BSD-3-Clause |
| `matplotlib`, `seaborn`, `streamlit` | Visualisasi grafik EDA/evaluasi & dasbor analitik interaktif (`DS-09`) | PSF / BSD-3-Clause / Apache-2.0 |
| `psycopg` (`psycopg[binary]`) | Koneksi opsional dasbor Streamlit ke PostgreSQL/Supabase (`DS_DATABASE_URL`) | LGPL-3.0 |
| [TODO path FS & AI] | Backend, Frontend, & AI Service | |

## 14. Tim

| Nama | Learning path | Tanggung jawab |
| --- | --- | --- |
| Abdur Rachman (ketua) | Data Science | Data wrangling, EDA, dasbor, prediksi stok, dataset intent (bersama Ulya), evaluasi AI |
| Anggun Ramadayanti | Data Science | Data wrangling, EDA, dasbor, prediksi stok, evaluasi AI |
| Ulya Sara | Next-Gen AI Engineer | Dataset intent, AI service FastAPI, failover, RAG, sentimen |
| Meiza Zafira Angraini | Next-Gen AI Engineer | Model intent, integrasi chatbot, RAG, sentimen, evaluasi AI |
| Fawwaz Prayitno | AI Full-Stack Developer | Auth, stok, POS, dashboard, deploy; AI service FastAPI dan failover bersama Ulya |
| Raditya Meyka Harry Sandhiva | AI Full-Stack Developer | Auth, stok, POS, dashboard, deploy; integrasi chatbot bersama Meiza |

Terima kasih kepada Madani Fried Chicken yang bersedia menjadi mitra capstone ini.

## 15. Kontribusi tim

<!-- Untuk anggota tim; penilai boleh melewati bagian ini -->

| Dokumen | Isi |
| --- | --- |
| [docs/PRD.md](docs/PRD.md) | Tugas per path, siapa menunggu siapa, aturan perubahan dan fitur baru |
| [docs/system-design.md](docs/system-design.md) | Keputusan arsitektur, skema database, kontrak API |
| [docs/database-schema.md](docs/database-schema.md) | Rancangan database terperinci (H-02): enum, tabel, constraint, fungsi stok, view |
| [docs/data-dictionary.md](docs/data-dictionary.md) | Master produk, format CSV seed, dan aturan impor (H-03) |
| [docs/open-questions.md](docs/open-questions.md) | Pertanyaan terbuka ke Mas Fawad, keputusan tim, dan asumsi rancangan yang perlu dikonfirmasi |
| [docs/git-workflow.md](docs/git-workflow.md) | Fork, upstream, branch, commit, dan PR |
| [docs/CHANGELOG.md](docs/CHANGELOG.md) | Satu baris per PR yang di-merge |
| [AGENTS.md](AGENTS.md) | Instruksi untuk AI assistant |

- **Setiap perubahan wajib membawa dokumentasinya** di PR yang sama, sesuai tabel di PRD bagian "Perubahan dan fitur baru". Fitur di luar PRD diusulkan dulu lewat GitHub Issue berlabel `type:feature`.
- **Memakai AI assistant:** tool yang membaca repo (Claude Code, Copilot, Cursor, Codex, dan sejenisnya) otomatis diarahkan ke dokumen tim lewat `AGENTS.md`, `CLAUDE.md`, dan `.github/copilot-instructions.md`. Kalau memakai chatbot di browser (ChatGPT, Gemini, dan sejenisnya), lampirkan `AGENTS.md`, `AGENTS.md` di folder path-mu, dan bagian path-mu di PRD ke percakapan sebelum meminta bantuan.

### Laporan stok owner (FS-08)

Tab Stok pada Laporan menampilkan saldo saat ini, status per lokasi produk, pencarian, filter lokasi, riwayat periode/jenis, dan pagination lima baris. Saldo tidak mengikuti periode historis. Riwayat maksimal 200 catatan dan dapat mencakup simulasi; bukan agregat mutasi lengkap. Menggunakan endpoint yang sudah tersedia, tanpa migrasi. Bukti pengujian: `docs/testing/FS-08/laporan-stok.md`.
