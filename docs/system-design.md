# System Design — POS & Stok Madani Fried Chicken (A26-CS177)

16 Nov 2026 · Abdur Rachman (ketua)

## Keputusan arsitektur

Delapan keputusan di bawah harus disetujui pemiliknya sebelum 23 Nov, karena kontrak API (H-01) dan skema DB (H-02) di PRD bergantung padanya. Kolom Rekomendasi adalah usulan ketua; berlaku setelah pemilik keputusan setuju.

| # | Keputusan | Rekomendasi | Alasan / sumber | Diputuskan oleh | Tenggat |
| --- | --- | --- | --- | --- | --- |
| D1 | Framework backend | Express.js + Joi, URL berpola /api/v1/... | Checklist FS B14 dan B23 (nilai tambah); Axios sudah di stack | Fawwaz, Raditya | 20 Nov |
| D2 | Siapa boleh akses database & AI | Frontend hanya memanggil backend. Supabase Auth untuk login, role disimpan di tabel profiles, backend memverifikasi token | Checklist FS B19 (Gen AI lewat backend); satu pintu validasi | Fawwaz, Raditya | 20 Nov |
| D3 | Di mana routing chatbot | AI service mengklasifikasi intent lalu merutekan; data stok/omzet diambil lewat endpoint internal backend, bukan akses DB langsung | Checklist Gen AI D19; AI service tidak perlu memegang kredensial DB | Ulya, Meiza + Fawwaz | 22 Nov |
| D4 | Engine generation dan lokasinya | Gemini API = engine utama generation RAG; Ollama SLM di laptop tim lewat tunnel = cadangan. FastAPI (intent, sentimen, routing) di-deploy online. Urutan: Gemini gagal (error, timeout, kuota habis) → Ollama; Ollama juga gagal → fallback response | Project Plan revisi 19 Nov (bagian A, D, E, F). Playbook mengizinkan API proprietary untuk fitur generatif dan memberi nilai tambah untuk SLM lokal yang bisa diakses tim web. Batas RAM free tier harus dicek dulu | Ulya, Meiza + Fawwaz | 24 Nov |
| D5 | Cara hasil prediksi DS masuk ke web | Job batch DS menulis tabel stock_forecasts di Supabase; FS hanya membaca | Tidak perlu hosting model tambahan; FS cukup query | Abdur, Anggun + Fawwaz | 23 Nov |
| D6 | Bentuk dasbor DS | Grafik utama (omzet, jam sibuk) di halaman owner web, dibaca dari view SQL buatan DS; analisis lanjutan di Streamlit yang ditautkan dari web | Checklist DS F12 (Streamlit) dan F16 (integrasi ke web) | Abdur, Anggun + Raditya | 26 Nov |
| D7 | Model penyimpanan stok | Ledger: setiap perubahan stok jadi satu baris stock_movements; saldo di stock_balances diubah dalam satu fungsi Postgres yang menolak saldo negatif | Aturan stok tidak boleh negatif, stock opname terkunci, dan data jam sibuk goreng untuk EDA | Fawwaz, Raditya + Abdur | 22 Nov |
| D8 | Struktur repo | Satu repo tim (monorepo): frontend, backend, ai-service, data-science, docs | Checklist FS B29; satu README untuk penilai; detail di dokumen git workflow | Ketua | 19 Nov |

## Arsitektur

HP hanya bicara dengan frontend, frontend hanya dengan backend, dan backend satu-satunya yang memegang kunci database dan memanggil AI service.

![Arsitektur komponen: siapa memanggil siapa](img/arsitektur.png)

Panah menunjuk dari pemanggil ke yang dipanggil. Satu-satunya panggilan balik adalah AI service ke endpoint internal backend untuk data stok dan omzet (keputusan D3); generation memakai Gemini API dengan Ollama sebagai cadangan best effort (keputusan D4). Gambar arsitektur belum memuat Gemini dan perlu digambar ulang.

## Tech stack

Versi dan pilihan cadangan mengikuti Project Plan revisi (19 Nov) bagian D; hanya baris bertanda D1, hosting backend, dan hosting AI service yang ditambahkan dokumen ini.

| Lapisan | Teknologi | Cadangan | Path |
| --- | --- | --- | --- |
| Frontend | React JS v19.3.1, Vite v8.1.4, Tailwind v4.3.3, Axios v1.21.0 | Laravel 13, Webpack, Bootstrap v5.3.8 | FS |
| Backend | Express.js + Joi (keputusan D1) | — | FS |
| Database & auth | Supabase (PostgreSQL + Supabase Auth) | Firebase | FS |
| Hosting frontend | Vercel (Hobby), satu project Vite dari `frontend/` | Netlify | FS |
| Hosting backend | Vercel Functions (Hobby), satu project Express dari `backend/` dengan `api/index.ts` dan rewrite di `vercel.json` | Render/Fly/Cloud Run | FS |
| AI service | FastAPI, Python 3.11, validasi Pydantic, Swagger di /docs | Flask | AI |
| Hosting AI service | Render (Free), satu web service Python dari `ai-service/` dengan `SOP_RETRIEVER_MODE=R3`, deploy dari branch `main` (keputusan ketua 17 Des) | Hugging Face Spaces (Docker) | AI |
| Generation (utama) | Gemini API (Google); kuota gratis terbatas | Ollama SLM | AI |
| SLM cadangan | Ollama: Qwen3 4B (utama), Llama 3.2 3B, Gemma 2 2B; batas RAM laptop ~12 GB | Model kandidat lain yang lolos evaluasi | AI |
| Vector database | ChromaDB (embedding dokumen SOP) | PostgreSQL | AI |
| Data science | Python di Google Colab atau lokal; Streamlit untuk dasbor | Google Data Studio / halaman dashboard khusus | DS |
| Pengujian API | Postman v12 | Katalon Studio v11.7.0 | Semua |
| Desain UI | Figma | Figcraft | FS |
| Kolaborasi | GitHub (kode, Issues), Notion (tugas, log QA), Google Spreadsheet monitoring pengujian | — | Semua |

Library tambahan (mis. untuk ML atau embedding) boleh dipakai, tetapi wajib dicatat beserta sumbernya di README (checklist Gen AI D6).

## Alur utama

Setiap aksi yang mengubah stok berjalan sebagai satu transaksi database: ledger dicatat, saldo diubah, dan seluruh aksi dibatalkan jika ada saldo yang akan menjadi negatif.

**Mutasi goreng (Staf Dapur)**

1. Frontend mengirim `POST /api/v1/stock/fry` berisi daftar potongan dan jumlahnya.
2. Backend memvalidasi dengan Joi (jumlah bilangan bulat > 0) dan memastikan role staf_dapur atau owner.
3. Backend memanggil satu RPC `fn_fry_batch`, yang menggunakan `fn_move_stock` untuk tiap item: saldo Freezer berkurang, saldo Etalase bertambah, dan satu baris `stock_movements` bertipe `goreng` tercatat beserta user dan waktu.
4. Jika saldo Freezer tidak cukup, semua item dibatalkan dan backend membalas 409 `STOCK_INSUFFICIENT`.

**Stok masuk dan produksi perkedel**

`fn_stock_in_batch` mencatat stok masuk dan alokasi perkedel dalam satu transaksi. Trigger pada ledger stok menulis kredit bahan dari pemotongan dan sisa etalase ke `perkedel_material_movements`. Sejak 0022, `fn_inventory_perkedel_production` memeriksa saldo tiap sumber, mengurangi bahan yang dipakai, dan menambah stok perkedel jadi di Gudang lewat `fn_move_stock` dalam satu transaksi. Kegagalan membatalkan seluruh mutasi batch. RPC batch hanya diberikan kepada `service_role`.

**Transaksi kasir**

1. Halaman kasir membaca `GET /api/v1/stock?location=etalase` dan `GET /api/v1/paket-availability` untuk menampilkan ketersediaan serta paket mana yang bisa dijual.
2. Kasir mengirim `POST /api/v1/transactions` berisi kanal (offline/WhatsApp/ojol), metode bayar, item, dan `total_confirm` — total yang tampil di layar kasir setelah ia mencentang "total sudah dicek".
3. Backend menghitung total dari harga di database. Bila berbeda dari `total_confirm` → 409 `TOTAL_MISMATCH`, transaksi tidak disimpan.
4. Backend memanggil `fn_create_transaction`: memvalidasi ketersediaan (termasuk seluruh komponen paket), menyimpan transaksi dan item, mengurangi saldo lewat ledger bertipe `jual`.
5. Respons berisi transaksi tersimpan, daftar item yang kini di bawah batas minimum, dan `available_paket` terbaru.

**Void transaksi salah input (Kasir/Owner)**

1. Kasir menyadari salah input setelah pembayaran; ia mengirim `POST /api/v1/transactions/:id/void` dengan **`reason_code`** (wajib, salah satu: `salah_input`, `pelanggan_batal`, `ojol_batal`, `stok_habis`, `lainnya`) dan **`reason`** (wajib, minimal 5 karakter).
2. Backend menolak bila salah satu kosong — UI menonaktifkan tombol konfirmasi sampai keduanya terisi.
3. Backend memanggil `fn_void_transaction`: `status = cancelled`, alasan tersimpan, `loss_amount = total`, `loss_bearer` ditentukan dari `reason_code` (`salah_input` → kasir, lainnya → toko).
4. **Stok tidak dikembalikan** dan uang tidak kembali. UI menampilkan peringatan ini sebelum konfirmasi.
5. Migration 0020 menolak role selain owner dan kasir di fungsi database; kasir hanya dapat melakukan void transaksi miliknya dengan alasan `salah_input`.
6. Transaksi `cancelled` tidak muncul di omzet maupun EDA, tetapi **muncul di `v_cancelled_transactions`** sebagai buku kas pembatalan lengkap dengan alasan dan penanggung kerugian.

**Pembatalan ojol/COD (Kasir/Owner)**

1. Kurir membatalkan; kasir mengirim `POST /api/v1/transactions/:id/cancel-ojol` dengan alasan.
2. `fn_cancel_ojol_order` menandai `cancelled` dengan `loss_amount = total` tetapi **tidak** membebankannya ke kasir.
3. Stok juga tidak kembali, karena makanan sudah disiapkan.
4. Nama platform (Grab/Gojek/ShopeeFood) dicatat di `note` agar laporan bisa memecah penyebab per platform meskipun `channel` tetap satu nilai `ojol`.

**Tutup toko (Kasir/Owner)**

1. Owner atau kasir memeriksa sesi aktif. Sesi lama yang masih terbuka harus diselesaikan sebelum membuka toko hari ini; penutupan menggunakan tanggal operasional sesi tersebut.
2. Selesaikan seluruh transaksi draft pada tanggal sesi. Cocokkan jumlah fisik seluruh ayam etalase yang bersaldo positif (termasuk produk nonaktif yang masih bersaldo) dengan sistem. Jika berbeda, Owner melakukan koreksi beralasan melalui Persediaan; penutupan tidak melakukan koreksi otomatis.
3. Kirim `POST /api/v1/store/close` dengan `sisa_etalase` yang memuat seluruh saldo positif yang sesuai fisik dan `hasil_perkedel: []`. Jika etalase kosong, kirim array kosong. Backend memanggil `fn_close_store`, mencatat `sisa_ke_perkedel`, menghitung rekap transaksi confirmed pada tanggal sesi, dan menutup sesi secara atomik.
4. Penjualan baru ditolak sampai toko dibuka kembali. Pembukaan ulang pada tanggal yang sama memerlukan alasan dan membuat sesi baru.
5. Owner atau Staf Dapur membaca saldo bahan lintas hari melalui `GET /stock/production-balance`, lalu mencatat bahan yang dipakai dan hasil aktual melalui `POST /stock/perkedel-production`. `GET /stock/production-allocations` menampilkan ringkasan alokasi dan sisa pada hari berjalan (WIB).

Catatan FS-07: alur strict closing dan pemisahan produksi merupakan penyesuaian implementasi migration 0017–0019; sinkronkan aturan bisnis dengan PRD dan review tim.

**Stock opname terkunci (Owner)**

1. Owner membuka sesi: sistem menyalin saldo saat itu ke `opname_items.system_qty` untuk **semua** produk yang seharusnya bersaldo (termasuk yang masih nol).
2. Owner mengisi jumlah fisik; selisih dihitung otomatis.
3. Owner mengunci sesi: angka sesi tidak bisa diubah lagi. Koreksi stok sesudahnya hanya lewat movement bertipe `koreksi` dengan alasan, dan hanya owner yang boleh melakukannya.
4. Akurasi dihitung `1 − (Σ|selisih| / Σstok sistem)`; target ≥ 95%.

**Chatbot asisten owner:** pertanyaan masuk lewat backend, AI service mengklasifikasi intent, lalu merutekan ke data stok/omzet, RAG SOP, atau pencatatan keluhan, seperti diagram berikut.

![Routing chatbot: 4 intent](img/routing-chatbot.png)

Hanya cabang tanya_sop yang bergantung pada generation (Gemini, cadangan Ollama); cek stok dan cek omzet tetap menjawab dari database walau keduanya gagal, sehingga indikator owner (< 5 detik) tidak terganggu fallback.

**Notifikasi ringan (tambahan):** `GET /api/v1/notifications` menghitung notifikasi langsung dari data yang ada tanpa tabel atau cron baru, dengan bentuk `{ "items": [ { "id", "type", "severity", "title", "message", "link" } ] }`. Role `owner` menerima seluruh stok; `kasir` hanya stok etalase; `staf_dapur` hanya stok (tanpa status sesi toko). Stok `qty = 0` selalu dihitung sebagai habis meskipun `min_stock` kosong; status `menipis` hanya dihitung bila `is_below_min` true. Untuk `owner`/`kasir`, notifikasi sesi toko menampilkan sesi tertunda, toko belum dibuka, toko sedang buka (waktu buka), atau toko sudah tutup (waktu buka dan tutup), dalam zona WIB.

## Skema database (draft)

FS memfinalkan tipe kolom dan constraint, DS memastikan kolom untuk EDA tersedia (H-02). Rancangan per kolom, enum, fungsi, dan view ada di [database-schema.md](database-schema.md).

| Tabel | Kolom utama | Dipakai oleh | Catatan |
| --- | --- | --- | --- |
| profiles | id (= auth.users.id), nama, role | FS | role: staf_dapur, kasir, owner |
| products | id, nama, kategori, unit, harga, is_active, track_stock | Semua | kategori: potongan_ayam, paket, nasi, perkedel, minuman, es_krim, lainnya. `unit = 'paket'` menandai menu paket. Lokasi penyimpanan diturunkan dari kategori. Ambang minimum ada di `stock_thresholds` |
| stock_balances | product_id, location, qty, updated_at | FS, AI | location: freezer, etalase, gudang (semua kategori selain potongan ayam). CHECK qty >= 0. Diubah hanya oleh fungsi Postgres. Baris dibuat di muka untuk semua produk ber-stok (`track_stock = true`) × lokasi |
| stock_movements | id, product_id, type, from_location, to_location, qty, transaction_id, closing_session_id, is_dummy, created_by, created_at | FS, DS | type: masuk, goreng, jual, alokasi_perkedel, sisa_ke_perkedel, produksi_perkedel, koreksi. Sumber utama EDA jam sibuk goreng |
| perkedel_material_movements | id, source, kind, qty, stock_movement_id, reason, is_dummy, created_by, created_at | FS | Ledger 0022 untuk alokasi, sisa, pemakaian, dan koreksi. View `perkedel_material_balance` menjumlahkan mutasi non-dummy per sumber. |
| inventory_enhancement_refs | client_ref, actor, operation, payload, result, created_at | FS | Idempotensi koreksi stok batch, produksi, dan koreksi bahan. |
| stock_thresholds | product_id, location, min_stock | FS | Ambang menipis per produk per lokasi; `null` = belum ditetapkan |
| transactions | id, kasir_id, channel, payment_method, payment_status, status, total, total_verified, loss_amount, is_dummy, created_at | FS, DS, AI | status: draft, confirmed, cancelled. Transaksi cancelled tidak dihitung di laporan omzet |
| transaction_items | id, transaction_id, product_id, qty, unit_price, subtotal, parent_item_id, is_from_paket | FS, DS | Item anak lewat parent_item_id: komponen otomatis dari resep paket, `unit_price = 0` |
| paket_items | paket_product_id, component_product_id, qty | FS, DS | Resep paket berkomposisi tetap, mis. Paket Besar Dada Atas = Nasi ×1 + Dada Atas ×1 (resep lengkap di `data-dictionary.md` §2B). Komponen selalu produk spesifik; jenis paket bisa ditambah owner kapan saja |
| closing_sessions | id, business_date, status, opened_by, opened_at, closed_by, closed_at, total_omzet, total_transaksi | FS, DS | Fitur tutup toko: setelah closed, transaksi baru ditolak sampai buka ulang. Sumber `sisa_ke_perkedel`; produksi dicatat terpisah |
| opname_sessions | id, opened_by, status, opened_at, locked_at | FS | status: draft, locked. Setelah locked tidak bisa diubah |
| opname_items | session_id, product_id, location, system_qty, physical_qty, diff | FS, DS | Dasar ukuran akurasi stock opname ≥ 95% |
| chat_logs | id, user_id, question, intent, confidence, answer, source, latency_ms, created_at | AI, FS | source: database, rag, fallback, out_of_scope, keluhan. Wajib menurut checklist B21 |
| reviews | id, text, sentiment, confidence, created_at | AI, FS | Hasil model sentimen untuk dasbor owner |
| stock_forecasts | forecast_date, product_id, predicted_qty, model_version, created_at | DS, FS | Ditulis job batch DS (keputusan D5) |

**Aturan yang dijaga di database, bukan hanya di frontend:**

- `stock_balances.qty >= 0` sebagai CHECK constraint.
- Produk `track_stock = false` (minuman racikan, saus) tidak dipotong stok dan tidak menulis ledger `jual`; produk seperti itu tidak punya baris saldo.
- Semua perubahan saldo lewat fungsi Postgres (`fn_move_stock`, `fn_create_transaction`, `fn_correct_stock`, `fn_close_store`) yang menulis ledger dan saldo dalam satu transaksi.
- `masuk`, `goreng`, `jual`, `sisa_ke_perkedel`, `produksi_perkedel`, dan `koreksi` mengubah saldo produk di `stock_balances`. `alokasi_perkedel` menambah saldo bahan melalui ledger 0022 tanpa menambah saldo produk.
- Paket berkomposisi tetap: komponennya dibuat fungsi dari `paket_items` (produk spesifik, varian ditentukan owner), dan transaksi ditolak bila salah satu komponen kurang.
- Total transaksi dihitung database dan wajib cocok dengan total yang dikonfirmasi kasir; beda sedikit pun menggagalkan transaksi.
- Setelah toko tutup, transaksi baru untuk tanggal itu ditolak; kasir atau owner bisa membuka ulang dengan alasan tercatat (sesi baru, `POST /store/reopen`).
- Transaksi yang dibatalkan tidak mengembalikan stok; kerugian dicatat dan dibedakan antara tanggungan kasir dan tanggungan toko.
- Row Level Security aktif di semua tabel; backend memakai service key, frontend tidak pernah membaca tabel langsung (keputusan D2).
- Semua waktu disimpan sebagai `timestamptz`, ditampilkan dalam WIB.

**Hak akses per role:** Radit & Fawwaz menetapkan owner penuh, kasir melihat stok, staf dapur mengurus persediaan. **Rincian per kemampuan ditetapkan Radit & Fawwaz (21 Nov)** — termasuk hak kasir membuat transaksi, void, dan tutup toko. Matriks lengkap ada di [database-schema.md](database-schema.md) §9.2.

**View untuk DS dan dashboard** (dibuat DS, dibaca FS): `v_daily_sales`, `v_hourly_sales`, `v_hourly_frying`, `v_perkedel_ratio`, `v_stock_current`, `v_paket_availability`, `v_daily_losses`, `v_stock_reconciliation`. Semua view penjualan hanya menghitung transaksi `confirmed`. `v_perkedel_ratio` mengekspos tiga angka mentah (alokasi saat potong, sisa saat tutup, hasil perkedel), bukan satu rasio gabungan.

## Kontrak API

Status: **disepakati FS (Fawwaz) dan AI (Ulya)** lewat review PR sinkronisasi kontrak 28 Nov (diusulkan FS 25 Nov); butir yang belum final dicatat di akhir bagian ini. Model Pydantic di `ai-service/` adalah sumber kebenaran request/response AI Service; OpenAPI yang dihasilkan FastAPI diekspor ke `docs/` (checklist Gen AI D27). Backend tetap Express + Joi dan tidak menulis ulang skema AI.

**Konvensi umum:**

- JSON `snake_case`, `Content-Type: application/json`, body request maksimum **1 MB** (usulan awal; diukur ulang saat pengujian).
- Timestamp sistem ISO-8601 UTC; tanggal operasional memakai `business_date` WIB.
- Backend: semua path diawali `/api/v1`. AI Service: root tanpa prefix versi (`/predict-intent`, `/chat`, `/analyze-sentiment`, `/health`).
- AI Service tidak dipanggil browser. Hanya backend, dengan service token.
- `AI_SERVICE_URL`, `AI_SERVICE_TOKEN`, `INTERNAL_SERVICE_TOKEN` hanya ada di environment service, tidak pernah di frontend.

**Auth antar-service:**

| Arah | Header | Token |
| --- | --- | --- |
| Backend → AI Service | `Authorization: Bearer <AI_SERVICE_TOKEN>` | `AI_SERVICE_TOKEN` di backend dan AI service |
| AI Service → Backend (`/internal/*`) | `Authorization: Bearer <INTERNAL_SERVICE_TOKEN>` | `INTERNAL_SERVICE_TOKEN` di backend dan AI service |

Private network atau IP whitelist backend→AI boleh ditambahkan sebagai lapisan kedua bila platform mendukung; bukan pengganti token.

**Backend (Express) — semua path diawali `/api/v1`, frontend hanya memanggil ini**

| Method | Path | Role | Fungsi | Tugas PRD |
| --- | --- | --- | --- | --- |
| GET | /health | — | Health check backend + status koneksi DB (tambahan implementasi FS-04; konfirmasi kontrak saat review AI) | FS-04 |
| POST | /auth/login | Semua | Login, mengembalikan token + role | FS-05 |
| POST | /auth/refresh | Semua | Perbarui access token (Supabase 1 jam; shift kasir ±12 jam) | FS-05 |
| GET | /auth/me | Semua | Profil dan role user aktif; backend menolak token milik akun `is_active = false` | FS-05 |
| PATCH | /auth/password | Semua (terautentikasi) | Ubah kata sandi sendiri dengan verifikasi kata sandi lama | FS-05 |
| POST | /users | Owner | Buat akun staf (Supabase Auth + baris `profiles`) | FS-05 |
| GET | /users | Owner | Daftar akun dan role | FS-05 |
| PATCH | /users/:id | Owner | Ubah nama/role atau nonaktifkan (`is_active = false`) | FS-05 |
| PATCH | /users/:id/password | Owner | Reset kata sandi karyawan | FS-05 |
| DELETE | /users/:id | Owner | Hapus karyawan tanpa riwayat aktivitas | FS-05 |
| GET | /products?include_inactive=true | Semua (include_inactive hanya owner) | Daftar menu, harga, batas minimum, komposisi paket; owner dapat melihat produk nonaktif untuk diaktifkan kembali | FS-06 |
| POST, PUT, DELETE | /products, /products/:id | Owner | Kelola menu dan paket (CRUD); paket wajib disertai resep | FS-06 |
| PUT | /paket/:id/items | Owner | Ganti resep paket (`paket_items`) | FS-06 |
| GET | /stock?location= | Semua | Saldo per produk per lokasi + status di bawah minimum | FS-06, FS-07, FS-13 |
| POST | /stock/in | Staf dapur, owner | Stok masuk Freezer/gudang, termasuk alokasi bahan perkedel | FS-06 |
| POST | /stock/fry | Staf dapur, owner | Mutasi Freezer → Etalase | FS-06 |
| POST | /stock/perkedel-production | Staf dapur, owner | Catat pemakaian bahan dari pemotongan atau sisa goreng dan tambah stok jadi di Gudang | FS-06 |
| PUT | /stock/thresholds | Owner | Atur batas minimum per produk per lokasi | FS-13 |
| GET | /paket-availability | Semua | Jumlah paket yang masih bisa dijual + komponen penghambat | FS-07, FS-13 |
| POST | /stock/corrections | Owner | Koreksi stok dengan alasan | FS-09 |
| POST | /stock/corrections-batch | Owner | Koreksi stok produk dari saldo sistem dan hasil hitung fisik | FS-06 |
| GET | /stock/production-balance | Staf dapur, owner | Saldo bahan perkedel lintas hari | FS-06 |
| GET | /stock/production-allocations | Staf dapur, owner | Ringkasan alokasi dan sisa untuk perkedel hari ini (WIB) | FS-07 |
| GET | /stock/movements?from=&to=&type= | Owner | Riwayat ledger | FS-06, DS |
| POST | /transactions | Kasir, owner | Simpan transaksi + potong stok; wajib kirim `client_ref` dan `total_confirm` | FS-07 |
| POST | /transactions/:id/void | Kasir (miliknya), owner | Kasir hanya transaksi sendiri dengan alasan salah_input; owner sesuai kode alasan; wajib `reason_code` + `reason`; stok tidak kembali, kerugian sesuai kode alasan | FS-07 |
| PATCH | /transactions/:id/payment | Kasir, owner | Lunasi atau gagalkan QR (`fn_settle_payment`); setelah `failed` kasir wajib pilih ganti tunai atau void | FS-15 |
| PATCH | /transactions/:id/loss-settled | Owner | Tandai kasir sudah menyetor kerugiannya (`loss_settled_at`) | FS-07 |
| POST | /transactions/:id/cancel-ojol | Kasir, owner | Batalkan pesanan ojol/COD; `reason_code = 'ojol_batal'`, kerugian ditanggung toko | FS-07 |
| GET | /transactions?date= | Kasir (hari ini), owner | Daftar transaksi | FS-07 |
| POST | /store/open | Kasir, owner | Buka hari operasional | FS-06 |
| POST | /store/close | Kasir, owner | Tutup sesi aktif (termasuk sesi lama): validasi fisik, catat sisa etalase sebagai bahan perkedel, hentikan penjualan | FS-06, FS-07 |
| POST | /store/reopen | Kasir, owner | Buka ulang setelah tutup; alasan wajib, tercatat sebagai sesi baru (`session_no` naik) | FS-06 |
| GET | /store/current | Kasir, owner | Status buka/tutup hari ini dan informasi sesi tertunda | FS-06 |
| GET | /store/closing-items | Kasir, owner | Daftar ayam kategori `potongan_ayam` dengan saldo etalase > 0, termasuk produk nonaktif, untuk pencocokan fisik saat tutup toko | FS-06 |
| GET | /notifications | Semua role | Notifikasi ringan role-aware: stok perlu perhatian dan status sesi toko (owner/kasir) dengan waktu buka/tutup | FS-13 (tambahan) |
| GET | /reports/daily?date= | Owner | Omzet, jumlah transaksi, item terlaris, kerugian | FS-08 |
| GET | /reports/hourly?from=&to= | Owner | Penjualan/penggorengan per jam dan peringkat produk sepanjang periode | FS-08, DS-07 |
| GET | /reports/losses?from=&to= | Owner | Kerugian kasir vs kerugian toko, dipecah per kode alasan | FS-08 |
| GET | /reports/cancellations?from=&to= | Kasir (hari ini), owner | Buku kas pembatalan: transaksi, alasan, penanggung, status lunas | FS-07, FS-08 |
| POST, PUT | /opname, /opname/:id | Owner | Buka sesi (hanya di luar jam layanan), simpan jumlah fisik per batch secara atomik | FS-09 |
| GET | /opname/:id | Owner | Hasil opname per sesi: selisih per item + akurasi per kategori | FS-09 |
| POST | /opname/:id/lock | Owner | Kunci sesi; selisih otomatis menjadi movement `koreksi` | FS-09 |
| POST | /chat | Owner | Teruskan ke AI service, simpan chat_logs | FS-10 |
| GET | /chat-logs?from=&to=&source=&intent= | Owner | Riwayat chatbot: bukti uji OOS, failover, dan latency (checklist B21) | FS-10, AI-09 |
| POST | /reviews | Kasir, owner | Simpan ulasan, minta label sentimen ke AI service | FS-08, AI-10 |
| GET | /reviews?from=&to=&sentiment= | Kasir (hari ini), owner | Daftar ulasan berlabel untuk dasbor sentimen | FS-08, AI-10 |
| GET | /forecasts?date= | Owner | Prediksi kebutuhan stok dari DS | FS-11 |
| GET | /internal/stock-summary, /internal/sales-summary?date= | AI service (service token) | Data real-time untuk jawaban chatbot | AI-06 |

**Catatan hak akses yang penting:** `GET /stock` boleh diakses semua role internal, tetapi **tidak ada endpoint publik** yang mengembalikan angka stok. Peringatan stok menipis hanya tampil di layar kasir, staf dapur, dan owner. Kalau nanti dibuat halaman menu publik, endpoint-nya hanya boleh mengembalikan ketersediaan (boolean), bukan `qty`.

**Detail pengelolaan akun (FS-05 — usulan perubahan kontrak untuk review tim)**

Semua endpoint berikut memerlukan `Authorization: Bearer <access_token>` dan memakai envelope respons backend. ID pengguna berupa UUID.

| Method dan path | Body JSON | Respons sukses (HTTP 200) |
| --- | --- | --- |
| PATCH /auth/password | `{"current_password":"<password lama>","new_password":"<password baru>"}` | `{"success":true,"data":{"updated":true}}` |
| PATCH /users/:id/password | `{"password":"<password baru>"}` | `{"success":true,"data":{"updated":true}}` |
| DELETE /users/:id | Tidak ada | `{"success":true,"data":{"deleted":true}}` |

- Kata sandi 8–72 karakter; kata sandi baru untuk akun sendiri harus berbeda dari kata sandi lama. Backend memverifikasi kata sandi lama melalui klien Supabase Auth terisolasi. Kesalahan verifikasi menghasilkan `VALIDATION_ERROR` (400).
- Reset dan hapus hanya untuk owner yang menargetkan akun bukan owner dan bukan dirinya sendiri; pelanggaran menghasilkan `FORBIDDEN` (403). Target profil yang tidak ditemukan menghasilkan `NOT_FOUND` (404).
- PATCH /users/:id menolak penonaktifan akun sendiri (400), perubahan role sendiri, serta penurunan role atau penonaktifan akun owner (403).
- Sebelum menghapus akun, backend memeriksa referensi pada `closing_sessions` (opened_by, closed_by), `transactions` (kasir_id, cancelled_by), `opname_sessions` (opened_by, locked_by), `stock_movements` (created_by), `chat_logs` (user_id), dan `reviews` (created_by). Jika ada riwayat, respons 409 `USER_HAS_HISTORY`; gunakan penonaktifan akun. Kegagalan pemeriksaan atau penghapusan dapat menghasilkan 500 `INTERNAL_ERROR`. Pemeriksaan dan penghapusan bukan satu transaksi atomik.
- Frontend memperbarui token otomatis melalui /auth/refresh ketika diperlukan; jika sesi tidak dapat diperbarui karena token tidak valid, pengguna harus login kembali. Pemeriksaan status aktif pada refresh mengikuti hardening FS-12 saat integrasi. Pencabutan seluruh sesi setelah reset password belum diverifikasi.
- Pada branch FS-05 saat ini, limiter per IP (20 permintaan/15 menit) juga diterapkan pada PATCH /auth/password.

**Endpoint internal backend (dipanggil AI Service, bukan frontend)**

Keduanya memakai token internal dan envelope `{success, data}`. Tanpa token atau token salah → `401 UNAUTHORIZED`; bila `INTERNAL_SERVICE_TOKEN` belum diset di server → `503 AI_UNAVAILABLE` (bukan 500). Penanganan 403/404/5xx ada di bagian error. Token hanya dipegang backend dan AI service, tidak pernah dikirim ke frontend.

`GET /internal/stock-summary`

Query opsional: `product_id`, `location`. Tanpa filter, `items` memuat **semua produk aktif selain paket** (`kategori <> 'paket'`), termasuk yang `track_stock = false`. Paket hanya muncul di `paket_availability`. Sumber: `products` (daftar produk aktif + `kategori`/`unit`) LEFT JOIN `v_stock_current` (saldo; `product_name` adalah alias kolom `nama`) dan `v_paket_availability` untuk ketersediaan paket (menutup pertanyaan I3). Produk tanpa saldo tetap dikirim dengan `qty: null`.

**Ketentuan pemanggilan oleh AI Service:**

- AI Service memanggil endpoint `GET /internal/stock-summary` tanpa parameter `product_id` dan `location`. AI Service tidak menyimpan UUID produk dan membutuhkan seluruh data produk aktif beserta lokasi yang berlaku.
- AI Service melakukan penyaringan lokasi di sisi AI Service berdasarkan lokasi yang disebutkan pengguna dan data lokasi yang dikembalikan backend. Hal ini diperlukan agar kombinasi produk dan lokasi yang tidak mungkin tetap dapat dijawab dengan menyebutkan lokasi yang benar beserta stoknya.
- AI Service mencocokkan nama produk berdasarkan `product_name` dari respons backend. Pencocokan dilakukan setelah proses trim dan secara case-insensitive, dengan mengacu pada penamaan standar di Data Dictionary.
- Daftar kandidat produk diambil dari respons backend, bukan daftar nama tetap (hardcode) di AI Service, sehingga produk baru yang ditambahkan owner tetap dapat dikenali.
- Pencocokan nama paket juga dilakukan terhadap `paket_availability[].paket_nama`. Jika `paket_availability[].available` bernilai `null`, artinya ketersediaan paket tidak dibatasi stok dan harus ditampilkan sebagai tersedia, bukan 0.
- Jika produk tidak ditemukan dalam `items` maupun `paket_availability`, AI Service menjawab "Produk itu belum terdaftar di sistem".
- Jika produk ditemukan dalam `items` dengan `track_stock: false`, AI Service menjawab "Stok produk ini tidak dicatat di sistem". AI Service tidak boleh mengarang atau memperkirakan angka stok.
- **Isolasi stok (F47-04):** jika lokasi saldo tidak sesuai kategori produk, seluruh saldo produk terdampak ditahan. Produk valid lain tetap dapat dijawab. Identitas katalog dipertahankan untuk domain checking dan pencocokan nama.
- Ketersediaan paket ditahan selama terdapat produk terisolasi karena snapshot tidak memuat komposisi paket lengkap. Data yang ditahan bukan stok nol. Prinsip ini diterima pada review PR #47; perbaikan konsistensi kategori dan lokasi di backend ditangani terpisah oleh FS.

```json
{
  "success": true,
  "data": {
    "as_of": "2026-11-25T03:00:00Z",
    "business_date": "2026-11-25",
    "items": [
      {
        "product_id": "<uuid>",
        "product_name": "Paha Atas",
        "kategori": "potongan_ayam",
        "location": "freezer",
        "qty": 12,
        "unit": "potong",
        "min_stock": 5,
        "is_below_min": false,
        "track_stock": true
      },
      {
        "product_id": "<uuid>",
        "product_name": "Es Teh",
        "kategori": "minuman",
        "location": null,
        "qty": null,
        "unit": "gelas",
        "min_stock": null,
        "is_below_min": false,
        "track_stock": false
      }
    ],
    "paket_availability": [
      {
        "paket_product_id": "<uuid>",
        "paket_nama": "Paket Besar Dada Atas",
        "available": 3,
        "komponen_penghambat": "Dada Atas"
      }
    ]
  }
}
```

- Lokasi mengikuti kategori: `potongan_ayam` → `freezer` + `etalase`; kategori lain → `gudang`; paket dihitung dari komponennya.
- Produk `kategori = 'paket'` **tidak dikirim di `items`**. Paket tidak punya saldo sendiri (stoknya dari komponen, `database-schema.md` §5.2), jadi kalau ikut ia akan muncul dengan `qty: null` tetapi `track_stock: true`, kombinasi yang tidak didefinisikan. Ketersediaan paket hanya ada di `paket_availability`.
- Produk `track_stock = false` (minuman racikan, saus) dikirim di `items` dengan `qty: null`, `location: null`, `min_stock: null`, `is_below_min: false`, dan `track_stock: false`. AI memakai `track_stock` untuk membedakan **"terdaftar tapi stok tidak dicatat"** dari **"belum terdaftar"** — keputusan FS (26 Nov), opsi (a).
- Lauk `lainnya` (nugget, French fries, sosis) memakai satu tahap `gudang` dan digoreng saat dibutuhkan, tanpa movement `goreng` — **diputuskan ketua, 28 Nov** (open-questions O4).
- `is_below_min` selalu boolean. Nilainya `false` bila ambang belum ditetapkan; `min_stock: null` adalah penanda bahwa ambang belum ada.
- `komponen_penghambat` adalah **satu nama produk** (teks) dari `v_paket_availability`, bukan array UUID. Contoh: `"Dada Atas"`.
- `paket_availability[].available` boleh bernilai `null` bila semua komponen paket `track_stock = false`; artinya ketersediaan tidak dibatasi stok, jadi tampilkan sebagai tersedia — jangan diperlakukan sebagai 0.

`GET /internal/sales-summary?date=YYYY-MM-DD`

- `date` adalah `business_date` WIB; default hari ini.
- Sumber `v_daily_sales`; hanya `status = 'confirmed'`. `draft` dan `cancelled` tidak pernah dihitung.
- Baris `is_dummy = true` mengikuti `INCLUDE_DUMMY_DATA` di backend, sama dengan `/reports/*`: `false` (default, project produksi) tidak menghitungnya; `true` (project demo berisi seed DS, open-questions Q2) menghitungnya, sehingga `cek_omzet` bisa diuji dengan seed (H-05). Endpoint ini tidak menerima parameter `include_dummy`; parameter itu hanya ada di `/reports/*` untuk owner dan menimpa env per request (`database-schema.md` §8). Saldo stok tidak punya penanda dummy, jadi data dummy hanya diimpor ke project demo.
- Periode yang didukung: hari ini, kemarin, atau satu tanggal tertentu. Mingguan/bulanan belum didukung; pertanyaan seperti itu tetap intent `cek_omzet` dan dijawab bahwa omzet dicek per tanggal.
- Hari tanpa transaksi → `200` dengan `total_omzet: 0` dan `jumlah_transaksi: 0`.

```json
{
  "success": true,
  "data": {
    "business_date": "2026-11-25",
    "timezone": "Asia/Jakarta",
    "total_omzet": 1250000,
    "jumlah_transaksi": 43
  }
}
```

**AI service (FastAPI) — hanya dipanggil backend**

| Method | Path | Request | Response | Tugas PRD |
| --- | --- | --- | --- | --- |
| GET | / | — | `{message}`; diagnostik dasar, bukan pengganti `/health` | AI-03 |
| GET | /health | — | status service, Gemini API, dan SLM | AI-08 |
| POST | /predict-intent | `{text}` | `{intent, confidence}` | AI-05 |
| POST | /chat | `{text, user_role}` | `{intent, confidence, answer, source, fallback}` | AI-06, AI-07 |
| POST | /analyze-sentiment | `{text}` | `{label, confidence}` | AI-10 |

**Label intent final (AI-01, review H-04 24 Nov; revisi 8 Des 2026):** `cek_stok_potongan`, `cek_omzet`, `tanya_sop`, `keluhan`. Nama `cek_stok_potongan` dipertahankan karena tertulis di skenario uji Project Plan bagian F, tetapi **cakupannya semua produk aktif** (potongan ayam, paket, nasi, perkedel, minuman, es krim, `lainnya`) di lokasi yang sah untuk kategorinya: `potongan_ayam` di freezer/etalase, produk non-paket lainnya yang melacak stok di gudang, dan paket dari `v_paket_availability`.

Classifier menentukan label berdasarkan teks pesan pengguna, tanpa membaca dokumen SOP, ChromaDB, atau data aktual backend. Pemeriksaan domain, ekstraksi parameter, pengambilan konteks produk, dan retrieval SOP merupakan proses terpisah sesuai kebutuhan routing.

| Kasus | `intent` | `source` | Jawaban |
| --- | --- | --- | --- |
| Ditolak guardrail (topik di luar toko, sapaan, gaji, permintaan hasil opname atau angka selisih hasil opname, data/laporan transaksi void, laporan kerugian, prediksi stok, jam sibuk, serta permintaan menjalankan aksi opname atau void) | `out_of_scope` | `out_of_scope` | Penolakan sopan; dihitung untuk uji AI-09 |
| Pertanyaan prosedur stock opname atau void transaksi | `tanya_sop` | `rag` | Jawaban berdasarkan dokumen SOP; jika informasi tidak ditemukan, nyatakan informasi belum tersedia |
| Produk tidak terdaftar di `products` (mis. "stok minyak goreng") | `cek_stok_potongan` | `database` | "Produk itu belum terdaftar di sistem"; tidak dihitung untuk AI-09 |
| Produk terdaftar tetapi `track_stock = false` (mis. "stok es teh berapa?") | `cek_stok_potongan` | `database` | "Stok produk ini tidak dicatat di sistem" — bukan "belum terdaftar"; tidak dihitung untuk AI-09 |
| Kombinasi produk–lokasi tidak mungkin (mis. "ayam di gudang") | `cek_stok_potongan` | `database` | Sebutkan lokasi yang benar beserta stoknya, bukan "0" |
| Periode omzet selain per tanggal (mis. "omzet minggu ini") | `cek_omzet` | `database` | "Omzet baru bisa dicek per tanggal"; tidak dihitung untuk AI-09 |
| Keluhan, termasuk laporan masalah saat opname atau void | `keluhan` | `keluhan` | Konfirmasi bahwa keluhan dicatat; owner melihatnya lewat `GET /chat-logs?source=keluhan` |

`out_of_scope` bukan kelas training classifier, tetapi boleh tersimpan di `chat_logs.intent` saat guardrail menolak pesan. Penyebutan kata opname atau void tidak otomatis menyebabkan penolakan; sistem membedakan maksud prosedur, permintaan data aktual, dan laporan masalah operasional. Permintaan menjalankan aksi opname atau void transaksi berada di luar fungsi chatbot.

Ketersediaan informasi SOP diperiksa pada tahap RAG, bukan pada saat klasifikasi intent. Jika informasi prosedur operasional tidak ditemukan dalam dokumen SOP, intent tetap `tanya_sop` dan tidak dianggap `out_of_scope`.

Chatbot hanya dipakai owner, jadi keluhan dicatat, bukan diteruskan. Generation memakai Gemini API dengan Ollama sebagai cadangan (D4). Definisi dan batasan intent selengkapnya mengikuti [intent-definition.md](intent-definition.md) versi 1.3.

**Skema request/response tiap endpoint AI**

`GET /health`

```json
{
  "status": "ok",
  "gemini": "up",
  "slm": "down",
  "model": "<nama model Gemini yang dikonfigurasi>",
  "version": "0.1.0"
}
```


`GET /health` diimplementasikan pada AI-08 sebagai
endpoint diagnostik AI Service dan generation engine.

Ketentuan implementasi C6 yang telah diuji secara lokal:

- Endpoint tidak membutuhkan request body atau parameter.
- HTTP `200` selama AI Service berhasil menyelesaikan
  health check, termasuk ketika kedua engine berstatus
  `down`.
- `status`: bernilai `ok` sebagai indikator bahwa AI
  Service berhasil merespons.
- `gemini` dan `slm`: bernilai `up` | `down` | `unknown`.
- `up`: pemeriksaan akses dan ketersediaan model berhasil.
- `down`: pemeriksaan gagal, timeout, respons tidak valid,
  atau model tidak tersedia.
- `unknown`: konfigurasi engine belum lengkap.
- `model`: nama model Gemini yang dikonfigurasi atau
  `unknown` jika belum tersedia.
- `version`: versi aplikasi FastAPI.

Pemeriksaan Gemini menggunakan model metadata.
Pemeriksaan Ollama menggunakan endpoint `/api/tags`
dan memeriksa ketersediaan model yang dikonfigurasi.

Kedua pemeriksaan dijalankan secara asynchronous
dan paralel dengan application timeout 3 detik
per engine, tanpa menjalankan generation.

Status `up` tidak menjamin keberhasilan generation
atau pemenuhan budget latency chatbot.

Health check tidak mencakup pemeriksaan ChromaDB,
classifier intent, atau konektivitas backend.

**Keputusan C6 — Disepakati Ulya (AI) dan Fawwaz (FS)**

Kebijakan health check dan autentikasi C6 telah disepakati melalui koordinasi WhatsApp antara Ulya dan Fawwaz.
Hasil kesepakatan didokumentasikan pada 14 Desember 2026.

- `GET /health` menggunakan autentikasi Bearer
  `AI_SERVICE_TOKEN` melalui dependency bersama
  `require_service_token` dari AI-05.
- `GET /` tetap terbuka untuk pemeriksaan dasar aplikasi
  dan deployment health probe.
- Request tanpa token atau dengan token tidak valid
  menghasilkan HTTP `401`.
- Konfigurasi service token yang tidak tersedia pada
  server menghasilkan HTTP `503`.
- Request yang gagal autentikasi tidak menjalankan
  pemeriksaan Gemini maupun Ollama.
- HTTP `200` dikembalikan untuk health check yang
  berhasil diselesaikan dengan autentikasi valid,
  termasuk ketika kedua engine berstatus `down`.
- Service token hanya digunakan pada komunikasi
  antar-service dan tidak diteruskan ke frontend.

Kebijakan akses tersebut telah diimplementasikan
dan diverifikasi secara lokal berdasarkan review
PR #43 serta disepakati oleh Ulya (AI) dan Fawwaz (FS)
melalui koordinasi WhatsApp.

Konfirmasi tertulis C6 telah diberikan oleh Fawwaz
pada thread PR #43.

Hasil pengujian tersedia pada
[QA Report AI-08](testing/AI-08/README.md).

Spesifikasi OpenAPI tersedia pada
[OpenAPI AI Service](openapi-ai-service.json).

`POST /predict-intent`

Request: `{ "text": "stok paha atas di freezer berapa?" }`

Respons `200`: `{ "intent": "cek_stok_potongan", "confidence": 0.92 }`

- `text` wajib berupa string, di-trim, 1–2000 karakter setelah trim; input kosong, hanya spasi, tipe data tidak valid, atau melebihi batas panjang menghasilkan `422`.
- `intent`: salah satu dari empat kelas final AI-01 (`cek_stok_potongan`, `cek_omzet`, `tanya_sop`, `keluhan`). `out_of_scope` **bukan** kelas kelima; guardrail berjalan di `/chat`.
- `confidence`: probabilitas kelas hasil prediksi pada skala 0–1, dibulatkan maksimal empat angka desimal pada respons API (kolom `chat_logs.confidence` bertipe `numeric(5,4)`).
- Endpoint ini untuk pengujian klasifikasi dan demo AI-05; alur FS-10 hanya memanggil `/chat`.

**Implementasi AI-05 (9 Desember 2026):**

- Menggunakan classifier E13 dari artefak resmi `ai-service/models/intent_e13.joblib`.
- Model diverifikasi menggunakan SHA-256 sebelum dimuat.
- Model dimuat sekali per proses aplikasi melalui FastAPI lifespan dan digunakan kembali selama inference.
- Preprocessing menggunakan lowercase dan normalisasi whitespace sesuai konfigurasi AI-04.
- Label diperoleh melalui `predict()` dan confidence melalui `predict_proba()`.
- Tidak melakukan fitting ulang saat startup maupun inference.
- Classifier tidak mengakses backend, katalog produk, ChromaDB, dokumen SOP, Gemini, atau Ollama.
- Confidence rendah tetap dikembalikan sebagai hasil klasifikasi. Tidak ada threshold penolakan pada implementasi endpoint saat ini.
- Autentikasi menggunakan `Authorization: Bearer <AI_SERVICE_TOKEN>`.

**Respons HTTP pada implementasi AI-05:**

| HTTP | Kondisi |
| --- | --- |
| 200 | Klasifikasi berhasil |
| 401 | Token tidak tersedia atau tidak valid |
| 422 | Request gagal validasi Pydantic |
| 503 | Konfigurasi `AI_SERVICE_TOKEN` pada server tidak tersedia |

Perilaku respons autentikasi `401` dan `503` mengikuti keputusan review kontrak AI-05 (PR #40) bersama Raditya (Full Stack). Respons tersebut berasal dari AI Service dan dipetakan oleh backend menjadi `502 AI_ERROR` sesuai kontrak komunikasi antar-service. `503 AI_UNAVAILABLE` pada backend digunakan apabila AI Service tidak dapat dihubungi atau mengalami timeout.

Spesifikasi OpenAPI aktual tersedia di
[openapi-ai-service.json](openapi-ai-service.json)
dan Swagger UI tersedia melalui `/docs` pada AI Service.

**Hasil pengujian lokal AI-05:**

- Swagger UI: 5/5 skenario berhasil, mencakup empat intent dan validasi input kosong.
- HTTP latency: 40/40 request terukur memenuhi target kurang dari 2 detik.
- Mean latency: 10,50 ms.
- P95 latency: 17,56 ms.
- Maximum latency: 29,47 ms.
- Full regression testing AI Service: 111 passed, 1 warning.

Pengujian latency dilakukan pada localhost menggunakan Uvicorn dan HTTPX, secara berurutan setelah warm-up. Hasil tersebut bukan jaminan performa production, concurrent requests, atau cold start.

**Status C2:** **Disepakati:** Raditya pada 9 Des 2026 melalui PR #40; Ulya dan Fawwaz pada 13 Des 2026 melalui review PR #47. `/predict-intent` tetap classifier-only; guardrail hanya pada `/chat`. Evaluasi guardrail aktual dilanjutkan pada AI-09.

`POST /chat`

Request: `{ "text": "<pertanyaan owner>", "user_role": "owner" }`

Respons `200`: `{ "intent": "cek_stok_potongan", "confidence": 0.92, "answer": "Paha Atas di freezer tersisa 12 potong.", "source": "database", "fallback": false }`

- `user_role` berasal dari token terverifikasi backend (enum `profiles.role`), bukan input bebas klien. MVP: hanya `owner` yang boleh memanggil `/chat`; perluasan role butuh perubahan kontrak.
- Input tidak valid menghasilkan `422`. Pesan valid yang secara eksplisit ditolak guardrail menghasilkan `200` dengan `intent: out_of_scope`, `confidence: null`, `source: out_of_scope`, dan `fallback: false`. Guardrail unavailable menghasilkan error service, bukan OOS. Respons normal menghasilkan `200`.
- Klasifikasi intent, guardrail, dan routing dilakukan di dalam AI Service; backend tidak memanggil `/predict-intent` lebih dulu.
- Classifier menentukan label berdasarkan teks pesan pengguna, tanpa mengakses dokumen SOP atau data aktual backend.
- Pemeriksaan domain mempertimbangkan maksud pesan, variasi bahasa, dan konteks produk dinamis bila diperlukan. Nama produk dan paket mengikuti respons `/internal/stock-summary`; ketiadaan nama produk tidak otomatis menyebabkan penolakan OOS.
- Retrieval dokumen SOP dilakukan setelah klasifikasi dan pemeriksaan guardrail pada jalur `tanya_sop`. Ketiadaan informasi SOP tidak mengubah intent menjadi `out_of_scope`.
- Setelah guardrail, pertanyaan yang jelas tetapi salah tebak atau ditolak karena kurang bukti diarahkan ulang dengan aturan tanpa LLM (`intent-definition.md` §6.2.1). Bentuk request dan respons tidak berubah. Pada pesan yang diarahkan ulang, `confidence` tetap nilai mentah classifier untuk tebakan awalnya.
- Pengembangan dan evaluasi guardrail mengikuti `intent-definition.md` §6.2 dan §8.4. Confidence > 80% pada PRD AI-04 merupakan kriteria pelaporan evaluasi, bukan threshold penolakan wajib.
- **`clarification` (AI-13):** berisi pilihan ketika chatbot bertanya balik pada `cek_stok_potongan` atau `cek_omzet`. Pada jawaban biasa, **AI service tidak menyertakan field ini**, sedangkan **backend selalu mengirimnya ke frontend dengan nilai `null`**. Bentuknya `{ "options": [{ "label": "Ayam di freezer", "text": "Berapa stok ayam di freezer?" }] }`, 1–5 pilihan, `label` maksimal 120 dan `text` maksimal 2000 karakter; backend membuang pilihan yang tidak sah. `answer` berisi pertanyaan baliknya, `source` tetap `database`, dan `fallback` tetap `false`. `text` adalah pertanyaan lengkap yang dikirim apa adanya ke `POST /chat` saat dipilih. Aturannya ada di [intent-definition.md](intent-definition.md) §4.6.
- **Siapa menyusun jawaban:** untuk jalur database (`cek_stok_potongan`, `cek_omzet`), backend mengirim data terstruktur dari endpoint internal dan AI Service menyusun kalimatnya dengan **template**, tanpa LLM. Template wajib memakai angka, satuan, lokasi, dan periode persis dari data backend. Ini syarat AI-06 dan menjaga target < 5 detik. Generation (Gemini, cadangan Ollama) hanya untuk `tanya_sop`.
- **`fallback`:** `false` untuk jawaban RAG normal, termasuk saat Ollama berhasil mengambil alih Gemini dan ketika retrieval tidak menemukan informasi. `true` untuk jawaban cadangan SOP ketika kedua engine gagal, budget generation habis, terminal provider timeout, atau RAG provider tidak tersedia (F47-02/F47-03). Respons fallback yang ditangani tetap HTTP `200`, `intent: tanya_sop`, dan `source: fallback`. Unexpected provider errors tidak disamarkan sebagai fallback.
- **`latency_ms`:** backend mengukur total waktu request `/chat` dan menyimpannya ke `chat_logs`. AI Service boleh mencatat latency internal untuk debugging.
- **`confidence` (C3):** field wajib hadir pada setiap respons sukses `/chat`. Empat intent valid, termasuk `keluhan` dan fallback SOP, menggunakan confidence classifier numerik pada rentang 0-1, dibulatkan maksimal empat angka desimal. Confidence bukan ukuran ketepatan angka database atau kualitas jawaban. Khusus `out_of_scope`, confidence wajib `null`. Raw classifier confidence tetap digunakan secara internal oleh guardrail. Aturan kondisional ditegakkan oleh `ChatResponse`.

`POST /analyze-sentiment`

Request: `{ "text": "<isi ulasan>" }`

Respons `200`: `{ "label": "positif", "confidence": 0.97 }`

- `text` wajib, di-trim, 1–2000 karakter setelah trim; kosong → `422`.
- `label`: `positif` | `negatif`; label `netral` belum ada karena enum database baru dua nilai.

- **Keputusan C5 (disepakati Ulya dan Fawwaz, 10 Desember 2026):** analisis sentimen menggunakan alur sinkron.
- Backend menyimpan review ke tabel `reviews` terlebih dahulu, kemudian memanggil `POST /analyze-sentiment` dan menunggu hasil analisis.
- Jika analisis berhasil, backend memperbarui `sentiment` dan `confidence` pada review yang telah disimpan.
- Jika analisis gagal, review tetap tersimpan dengan `sentiment = null` dan `confidence = null`. Respons backend menyertakan informasi `analisis_gagal`.
- Frontend menampilkan pesan "Gagal memuat" apabila analisis sentimen gagal.
- Implementasi saat ini belum menyediakan retry otomatis maupun mekanisme analisis ulang terhadap review yang sama. Pengiriman ulang melalui `POST /reviews` merupakan pembuatan review baru, bukan retry terhadap review sebelumnya.
- Mekanisme retry khusus tidak menjadi bagian dari lingkup integrasi saat ini dan dapat dibahas terpisah apabila diperlukan.

**Keterbatasan dan kebijakan penggunaan model sentimen T09**

Berdasarkan keputusan ketua/DS pada 10 Desember 2026 (PR #41), model T09 dipertahankan sebagai baseline integrasi sentiment analysis.

**1. Hasil Evaluasi Model**

| Metrik | Final Test Resmi | Diagnostic Testing |
| --- | ---: | ---: |
| Total sampel | 48 | 8 |
| Accuracy | 87.50% | 37.50% |
| Macro-F1 | 87.48% | Tidak dilaporkan |
| Negative recall | 83.33% | 0.00% |
| Positive recall | 91.67% | 100.00% |

Diagnostic testing menggunakan sampel manual tambahan dan bukan pengganti final test resmi.

**2. Keterbatasan Model**

- Belum konsisten dalam memahami negasi.
- Kesulitan mengklasifikasikan ulasan pendek dan informal.
- Belum optimal dalam menangani sentimen campuran.
- Beberapa keluhan eksplisit terkait kualitas produk dan pelayanan masih diprediksi positif.
- Model terindikasi mempelajari korelasi karakter yang kurang representatif terhadap makna sentimen.
- Confidence model belum dikalibrasi.

Contoh kesalahan prediksi: "Pelayanannya buruk dan sangat lama" diklasifikasikan sebagai positif dengan confidence 78.59%.

**3. Kebijakan Penggunaan Operasional**

- T09 digunakan sebagai baseline untuk integrasi `POST /analyze-sentiment`.
- T09 digunakan untuk pengujian alur ulasan end-to-end.
- Hasil analisis sentimen dapat ditampilkan untuk kebutuhan integrasi dan demonstrasi sistem.
- **Label sentimen pada dashboard owner belum boleh digunakan sebagai dasar pengambilan keputusan operasional** sampai tersedia kandidat model baru yang telah dievaluasi secara memadai.
- Confidence tidak boleh dianggap sebagai jaminan kebenaran prediksi model.

**4. Tindak Lanjut Pengembangan**

Perbaikan kualitas model dilanjutkan melalui kandidat T10 sebagai tugas terpisah bersama tim AI dan DS, meliputi:

- Penambahan data ulasan pendek, informal, negasi, dan keluhan eksplisit.
- Eksplorasi kombinasi fitur word n-gram dan character n-gram.
- Pemilihan kandidat menggunakan train dan development data.
- Evaluasi akhir menggunakan test set independen baru.

**5. Konsistensi Kontrak dan Artefak**

- Artefak resmi model T09 tetap dipertahankan.
- Configuration lock dan model manifest tidak diubah.
- Tidak dilakukan retraining maupun pengulangan final test T09.
- Kontrak request dan response `POST /analyze-sentiment` tetap dipertahankan.
- Keputusan C5 mengenai analisis sentimen sinkron dan penanganan kegagalan tetap berlaku.

Detail evaluasi dan keterbatasan model tersedia pada [AI Service README](../ai-service/README.md).

**Implementasi endpoint sentimen (AI-10):**

- Autentikasi menggunakan header `Authorization: Bearer <AI_SERVICE_TOKEN>`.
- Request divalidasi menggunakan Pydantic.
- Confidence diperoleh dari probabilitas kelas hasil prediksi model.
- Token tidak valid atau tidak tersedia pada request menghasilkan HTTP 401, mengikuti shared authentication AI-05.
- Input tidak valid menghasilkan HTTP 422.
- Kegagalan inference atau output model tidak valid menghasilkan HTTP 500.
- Model tidak tersedia, gagal dimuat, atau gagal dalam pemeriksaan integritas menghasilkan HTTP 503.
- Konfigurasi `AI_SERVICE_TOKEN` pada server yang tidak tersedia juga menghasilkan HTTP 503, mengikuti shared authentication AI-05.
- Respons autentikasi HTTP 401 dan 503 mengikuti keputusan kontrak AI-05 bersama Raditya (Full Stack) pada PR #40, bukan keputusan autentikasi baru pada AI-10.
- AI Service tidak mengakses database secara langsung.
- Model tidak melakukan fitting ulang saat inference.
- Mekanisme penyimpanan dan pembaruan review di backend mengikuti alur C5. AI Service hanya mengembalikan label dan confidence, tanpa mengelola ID review atau melakukan operasi database.
- Kegagalan AI pada alur review tidak boleh menghapus review yang sudah tersimpan. Penanganan hasil analisis gagal mengikuti C5.
- Implementasi endpoint dan error handling telah diuji menggunakan mock model dan artefak T09 asli.
- Model T09 menggunakan lazy loading dengan verifikasi SHA-256 sebelum deserialisasi artefak model dan caching service.
- Combined runtime verification E13 dan T09 telah dilakukan melalui temporary model path menuju worktree review PR #41. Hasil prediksi langsung model dan respons HTTP menunjukkan agreement 8/8 pada diagnostic samples.
- Artefak resmi T09 sudah ada di `main` sejak PR #41 dan dimuat lewat default model path. Pengujian end-to-end bersama backend dan dashboard owner belum diselesaikan.
- T09 dipertahankan sebagai baseline integrasi dan demonstrasi sesuai keputusan ketua/DS pada PR #41. Label sentimen pada dashboard owner belum boleh digunakan sebagai dasar pengambilan keputusan operasional.

**Format respons backend**

```json
{ "success": true, "data": { "id": "...", "total": 0 } }
{ "success": false, "error": { "code": "STOCK_INSUFFICIENT", "message": "Stok Paha Atas di etalase tidak cukup", "details": [] } }
```

**Bentuk payload endpoint backend (implementasi 29 Nov; tabel kontrak di atas + ringkasan ini = acuan frontend)**

- **Auth** — `POST /auth/login` `{ "email", "password" }` → `{ "access_token", "refresh_token", "expires_in", "token_type": "bearer", "user": { "id", "nama", "role" } }`; `POST /auth/refresh` `{ "refresh_token" }` → token tanpa `user`; `GET /auth/me` → `{ "id", "nama", "role", "is_active" }`.
- **Users (owner)** — `POST /users` `{ "email", "password", "nama", "role" }`; `PATCH /users/:id` `{ "nama"?, "role"?, "is_active"? }`; `GET /users` → daftar profil + email.
- **Menu** — `GET /products` → `{ "products": [ { "id", "nama", "kategori", "unit", "harga", "track_stock", "ambang_minimum": { "etalase": 2 } } ], "paket": [ { "product_id", "nama", "harga", "komposisi": [ { "product_id", "nama", "qty" } ], "ketersediaan": { "available", "komponen_penghambat" } } ] }`; owner dapat memakai `?include_inactive=true` untuk melihat produk nonaktif di Menu; `POST /products` `{ "nama", "kategori", "unit", "harga", "track_stock"? }`; `PUT /products/:id` subset (menonaktifkan produk bersaldo ditolak 409 `PRODUCT_HAS_STOCK`); `DELETE /products/:id` → `{ "terhapus": true }` atau 409 `PRODUCT_HAS_HISTORY`; `PUT /paket/:id/items` `{ "items": [ { "product_id", "qty" } ] }`.
- **Stok produk** — `GET /stock?location=` → baris `v_stock_current`. `POST /stock/in` menerima `{client_ref, items:[{product_id, qty, alokasi_perkedel?, total_potong?}], note?}` dengan `qty + alokasi_perkedel = total_potong` bila ada alokasi. `POST /stock/fry` menerima `{client_ref, items:[{product_id, qty}], note?}`. `PUT /stock/thresholds` menerima `{items:[{product_id, location, min_stock}]}` dengan `min_stock` berupa angka atau `null`. `POST /stock/corrections` menerima `{product_id, location, qty, direction, reason, opname_session_id?}` dengan `direction` berupa `tambah` atau `kurang`. Mutasi dari `GET /stock/movements?from=&to=&type=` menyertakan `petugas_nama`.
- **Koreksi stok batch (owner)** — `POST /stock/corrections-batch` menerima `{client_ref, reason, items:[{product_id, location, expected_qty, actual_qty}]}` dan mengembalikan 201 dengan `data: {dikoreksi}`. Alasan setelah trim 5–500 karakter, 1–200 baris unik per produk dan lokasi, serta selisih per baris 1–999. Saldo yang sudah berubah membatalkan seluruh batch dengan 409 `STOCK_INSUFFICIENT`.
- **Bahan dan produksi perkedel (owner, staf dapur)** — `GET /stock/production-balance` mengembalikan `data: {alokasi_perkedel, sisa_ke_perkedel, since}` dari ledger non-dummy. `since` adalah waktu mulai ledger. `GET /stock/production-allocations` mengembalikan `data: {date, alokasi_perkedel, sisa_ke_perkedel}` dari alokasi hari itu (WIB). `POST /stock/perkedel-production` menerima `{client_ref, used_cut, used_left, items:[{product_id, qty}], note?}` dengan dua jumlah bahan integer nonnegatif dan total 1–999. `items` berisi satu perkedel aktif yang melacak stok dengan `qty` hasil 1–999. Respons 201 berisi `data: {diproduksi, used_cut, used_left}`. Saldo bahan kurang ditolak dengan 409 `STOCK_INSUFFICIENT`.
- **Idempotensi operasi 0022** — Koreksi batch dan produksi menerima UUID `client_ref` baru per operasi. Pengulangan dengan actor, operasi, dan payload identik menambahkan `deduplicated: true` ke hasil tersimpan. Ref yang dipakai untuk data berbeda ditolak dengan 400 `VALIDATION_ERROR`.
- **Toko** — `POST /store/open` `{ "note"? }`; `POST /store/close` `{ "sisa_etalase": [ { "product_id", "qty_sisa" } ], "hasil_perkedel": [], "note"? }` → `{ "session", "warnings" }`; `POST /store/reopen` `{ "note" }` (≥5 karakter); `GET /store/current` → `{ "business_date", "sesi" }` dengan informasi sesi tertunda jika ada. Untuk strict closing, `hasil_perkedel` wajib kosong; `sisa_etalase` hanya memuat saldo ayam positif yang cocok dengan fisik.
- **Laporan (owner)** — `GET /reports/daily?date=` → `{ "tanggal", "penjualan", "item_terlaris", "kerugian", "data_contoh" }`; `/reports/hourly?from=&to=` → `{ "dari", "sampai", "penjualan_per_jam": [{"jam", "qty", "omzet"}], "penggorengan_per_jam": [{"jam", "qty_goreng"}], "peringkat_produk": [{"product_id", "nama", "qty"}], "data_contoh" }`. `peringkat_produk` menjumlah seluruh kategori produk aktif pada rentang tanggal yang diminta dan menyertakan produk tanpa penjualan dengan `qty: 0`; data aktivitas per jam dijumlahkan backend per jam WIB dan hanya untuk kategori `potongan_ayam`. Baris view dipaginasi agar batas 1.000 baris PostgREST tidak memotong hasil. `/reports/cancellations` mengembalikan `{ "pembatalan", "data_contoh" }`. `data_contoh` bernilai `true` hanya jika baris hasil laporan yang dikembalikan mengandung `is_dummy = true`; filter dummy tetap mengikuti `include_dummy` owner atau konfigurasi `INCLUDE_DUMMY_DATA`, dan parameter opsional `include_dummy` owner menimpa env.
- **Opname (owner)** — `POST /opname` → `{ "session_id" }`; `GET /opname/:id` → `{ "sesi", "items", "akurasi_per_kategori" }`; `PUT /opname/:id` `{ "items": [ { "product_id", "location", "physical_qty" } ] }`; `POST /opname/:id/lock` → detail akhir.
- **Chatbot & sentimen** — `POST /chat` `{ "text" }` → `{ "intent", "confidence", "answer", "source", "fallback", "latency_ms", "chat_log_id", "clarification" }` (tersimpan di `chat_logs`, kecuali `clarification`: `{ "options": [{ "label", "text" }] }` saat bertanya balik, selain itu `null`); `GET /chat-logs?from=&to=&source=&intent=`; `POST /reviews` `{ "isi" }` → review (`sentiment: null` + `analisis_gagal` bila AI gagal — C5); `GET /reviews?from=&to=&sentiment=` (kasir hari ini).
- **Prediksi (owner)** — `GET /forecasts?date=` → `{ "tanggal", "prediksi": [ { "product_id", "nama", "predicted_qty", "model_version" } ] }`.
- **Internal (token internal)** — sesuai spesifikasi "Endpoint internal backend" di atas.

**Contoh request transaksi dengan Paket Besar**

```json
{
  "client_ref": "<uuid v4, dibuat frontend saat keranjang dibuka>",
  "total_confirm": 24500,
  "channel": "offline",
  "payment_method": "tunai",
  "items": [
    { "product_id": "<uuid Paket Besar Dada Atas>", "qty": 1 },
    { "product_id": "<uuid Es Teh>", "qty": 2 }
  ]
}
```

**Paket hanya dikirim sebagai `{product_id, qty}`.** Komponennya **tidak** dikirim kasir — backend membacanya dari `paket_items` (§5.8) sehingga isi paket tidak bisa diakali dari frontend. Ini mengikuti keputusan Radit & Fawwaz: varian ditentukan saat resep dibuat, bukan dipilih kasir.

`client_ref` wajib dan **idempoten**: bila request yang sama terkirim ulang (retry Axios, tombol ditekan dua kali karena sinyal jelek), backend mengembalikan transaksi yang sudah tersimpan, bukan membuat transaksi baru. Tanpa ini, transaksi dobel dan stok terpotong dua kali — dan karena void tidak mengembalikan stok, kesalahan itu tidak bisa dibalik.

**Contoh jawaban chatbot**

```json
{ "intent": "cek_stok_potongan", "confidence": 0.9, "answer": "Paha Atas di freezer tersisa ... potong.", "source": "database", "fallback": false }
```

**Kode error**

| HTTP | Kode | Kapan |
| --- | --- | --- |
| 400 | VALIDATION_ERROR | Input gagal validasi Joi atau aturan fungsi database, termasuk stok fisik berbeda, sisa etalase belum lengkap, draft belum selesai saat tutup toko |
| 401 | UNAUTHORIZED | Token tidak ada atau kedaluwarsa |
| 403 | FORBIDDEN | Role tidak berhak atas endpoint, atau `reason_code` di luar yang boleh untuk role pelaku |
| 404 | NOT_FOUND | Data tidak ditemukan |
| 409 | STOCK_INSUFFICIENT | Aksi akan membuat saldo negatif |
| 409 | TOTAL_MISMATCH | Total hasil hitung database tidak sama dengan total yang dikonfirmasi kasir |
| 409 | OPNAME_LOCKED | Mengubah sesi opname yang sudah terkunci |
| 409 | STORE_CLOSED | Transaksi baru untuk tanggal yang sudah ditutup |
| 409 | STORE_NOT_OPEN | Menutup toko yang belum dibuka, atau membuka ulang sesi yang belum ditutup |
| 409 | STORE_ALREADY_OPEN | Membuka toko padahal masih ada sesi `open` — tutup dulu sebelum buka ulang |
| 409 | STORE_ALREADY_CLOSED | Menutup toko padahal sesi terbaru hari itu sudah `closed` (dipancarkan `fn_close_store`, `database-schema.md` §7.6) |
| 409 | STORE_OPEN | Membuka opname padahal toko sedang melayani (hanya boleh sebelum buka / setelah tutup) |
| 409 | OPNAME_ALREADY_OPEN | Membuka sesi opname kedua saat masih ada sesi `draft` |
| 409 | TRANSACTION_CANCELLED | Membatalkan transaksi yang sudah dibatalkan |
| 409 | USER_HAS_HISTORY | Pengguna memiliki referensi riwayat aktivitas; nonaktifkan akun sebagai alternatif |
| 409 | PRODUCT_HAS_HISTORY | Menghapus produk, atau mengubah `kategori`/`track_stock`-nya, padahal produk itu sudah punya riwayat transaksi/stok (`database-schema.md` §5.2) |
| 409 | PRODUCT_HAS_STOCK | Menonaktifkan produk yang masih memiliki saldo stok lebih dari 0 di salah satu lokasi |
| 429 | RATE_LIMITED | Terlalu banyak permintaan login/refresh/ubah password dari satu IP (rate limit 20 permintaan per 15 menit) |
| 422 | (bawaan Pydantic) | Input tidak valid di AI service, mis. teks kosong atau lebih dari 2000 karakter; backend memetakannya menjadi `VALIDATION_ERROR` |
| 502 | AI_ERROR | AI Service membalas error autentikasi 401 atau 503, error 5xx lainnya yang tidak dipetakan secara khusus, JSON rusak, atau respons tidak sesuai kontrak |
| 503 | AI_UNAVAILABLE | AI service tidak bisa dihubungi, timeout/network failure, atau mengembalikan 503 dengan detail.code BACKEND_UNAVAILABLE atau CHAT_UNAVAILABLE pada /chat |

**Kontrak error `/chat` (C4, review PR #47):**

AI Service mengembalikan error layanan terstruktur dengan
`detail.code` dan `detail.message`.

| Kondisi | HTTP AI Service | detail.code | Mapping backend |
| --- | --- | --- | --- |
| Data internal backend yang diperlukan tidak tersedia | 503 | BACKEND_UNAVAILABLE | 503 AI_UNAVAILABLE |
| Chat runtime atau keputusan guardrail tidak tersedia | 503 | CHAT_UNAVAILABLE | 503 AI_UNAVAILABLE |
| Timeout/network failure backend ke AI Service | Tidak ada respons yang dapat digunakan | - | 503 AI_UNAVAILABLE |

Mapping awal dibahas Ulya dan Fawwaz pada 13 Desember 2026 melalui review PR #47.
Penyelarasan 14 Desember 2026 mengikuti implementasi PR #61 dan rekomendasi ketua:
kedua kode layanan terstruktur pada /chat dipetakan menjadi 503 AI_UNAVAILABLE.
Konfirmasi final bersama FS dan acceptance lintas service masih diperlukan.
Error autentikasi dan 5xx lain yang tidak dipetakan secara khusus tetap menjadi 502 AI_ERROR.
Error terstruktur AI Service telah diimplementasikan.
Implementasi mapping backend ditangani FS melalui PR #61.
Kompatibilitas AI-10, UI FS-12, dan acceptance lintas service
masih perlu diverifikasi.

**Timeout dan retry (usulan awal, diuji ulang):**

| Arah / batas | Nilai awal | Catatan |
| --- | --- | --- |
| Backend → AI Service `/chat` | `AI_REQUEST_TIMEOUT_MS = 25000` | Safety net; harus lebih besar dari total budget generation di AI service |
| AI Service → Backend internal | `INTERNAL_REQUEST_TIMEOUT_MS = 2000` | Target jalur database < 5 detik; implementasi AI-06 menggunakan application-level deadline 2 detik per request tanpa retry. Usulan retry 5xx belum diaktifkan |
| Gemini API | `GEMINI_TIMEOUT_SECONDS = 8` | Engine utama generation (D4) |
| Ollama cadangan | `SLM_TIMEOUT_SECONDS = 8` | Mulai hanya setelah Gemini gagal (D4) |
| Total budget generation di AI Service | 20 detik | Gemini 8 + Ollama 8 + retrieval/overhead 4; saat budget habis → `200` `fallback: true` |

- **Jalur database**: Stock Service dan Sales Service menggunakan deadline internal maksimal 2 detik per request tanpa retry. Jalur non-generation menargetkan latency di bawah 5 detik; pencapaian aktual harus diverifikasi melalui acceptance testing.
- **Jalur generation** (`tanya_sop`): backend timeout 25 detik lebih besar daripada budget generation 20 detik agar fallback memiliki kesempatan sampai sebelum backend memutus request. Mapping `503 AI_UNAVAILABLE` mengikuti C4, termasuk `BACKEND_UNAVAILABLE`, `CHAT_UNAVAILABLE`, timeout, dan network failure. Latency aktual masih perlu diverifikasi.
- Backend **tidak** melakukan retry otomatis pada `/chat` agar `chat_logs` tidak tercatat ganda. Bila nanti ditambahkan, wajib memakai idempotency key (`client_ref`).
- Kegagalan generation yang ditangani menghasilkan failover atau fallback. Gemini gagal dapat dilanjutkan ke Ollama; jika Ollama berhasil, `fallback: false`. Kedua engine gagal, budget habis, terminal provider timeout, atau RAG provider tidak tersedia menghasilkan HTTP 200 dengan `source: fallback` dan `fallback: true`. Unexpected provider errors tidak disamarkan sebagai fallback. Target `/predict-intent` tetap < 2 detik dan jalur stok/omzet < 5 detik.
- Untuk `cek_stok_potongan` dan `cek_omzet`, kegagalan endpoint internal yang diperlukan bukan fallback generation. AI tidak boleh mengarang angka dan mengembalikan error terstruktur sesuai C4. Kegagalan katalog tidak otomatis menyebabkan OOS.

**Status keputusan kontrak (C1-C7):**

| # | Butir | Kondisi sekarang | Pemilik | Target |
| --- | --- | --- | --- | --- |
| C1 | Timeout dan budget generation | **Disepakati FS dan AI, 28 Nov:** jalur database < 5 detik (internal 2 detik, tanpa retry timeout, jawaban pakai template); generation Gemini 8 + Ollama 8 + retrieval/overhead 4 = budget 20 detik; backend 25 detik | Ulya + Fawwaz | selesai |
| C2 | Guardrail di `/predict-intent` | **Disepakati:** Raditya pada 9 Des 2026 melalui PR #40; Ulya dan Fawwaz pada 13 Des 2026 melalui review PR #47. `/predict-intent` tetap classifier-only; guardrail hanya pada `/chat`. Evaluasi guardrail aktual dilanjutkan pada AI-09. | Ulya + Fawwaz | keputusan selesai |
| C3 | `confidence` untuk jawaban non-model | **Disepakati Ulya dan Fawwaz, 13 Des 2026:** `confidence` wajib hadir; `null` khusus `out_of_scope`, numerik 0-1 untuk empat intent valid termasuk keluhan. Implementasi dan OpenAPI diperbarui pada 14 Des 2026. | Ulya + Fawwaz | keputusan selesai |
| C4 | Respons `/chat` saat endpoint internal gagal | **Penyelarasan 14 Des 2026:** mengikuti implementasi PR #61 dan rekomendasi ketua, `503 BACKEND_UNAVAILABLE` dan `503 CHAT_UNAVAILABLE` sama-sama dipetakan menjadi `503 AI_UNAVAILABLE`, termasuk timeout/network failure. Error autentikasi dan 5xx lain tetap `502 AI_ERROR`. Konfirmasi final FS dan acceptance lintas service masih diperlukan. | Ulya + Fawwaz | mapping diselaraskan; konfirmasi FS dan integrasi pending |
| C5 | Sinkron/asinkron sentimen | **Disepakati Ulya (AI) dan Fawwaz (FS), 10 Des 2026:** alur sinkron; backend menyimpan review terlebih dahulu, lalu memanggil `/analyze-sentiment` dan memperbarui `sentiment` serta `confidence` pada review yang sama. Jika analisis gagal, review tetap tersimpan dengan nilai sentimen dan confidence `null`, disertai `analisis_gagal`. Frontend menampilkan pesan gagal memuat. | Ulya + Fawwaz | selesai |
| C6 | Bentuk `/health`, status HTTP, dan kebijakan akses | **Disepakati Ulya (AI) dan Fawwaz (FS) melalui WhatsApp:** `GET /health` menggunakan Bearer `AI_SERVICE_TOKEN`; `GET /` tetap public untuk deployment health probe. Format `{status, gemini, slm, model, version}` dengan status engine `up`, `down`, atau `unknown`. HTTP `200` untuk health check yang berhasil diselesaikan, termasuk ketika kedua engine down; `401` untuk token request tidak tersedia atau tidak valid; `503` jika konfigurasi token server tidak tersedia. Service token tidak diteruskan ke frontend. Implementasi dan pengujian lokal telah selesai. | Ulya + Fawwaz | Disepakati; dikonfirmasi Fawwaz pada PR #43 |
| C7 | Review DS untuk `chat_logs` dan `reviews` | Disepakati DS dilibatkan; jadwal dan daftar field yang wajib belum ditetapkan | Ketua + DS | sebelum DS-04 |

## Alur data Data Science

DS memakai database yang sama dengan aplikasi: data dummy masuk sebagai seed bertanda, analisis membaca dari Supabase, dan hasilnya kembali ke Supabase sebagai view dan tabel prediksi yang tinggal dibaca FS.

1. **Seed (Minggu 1):** data primer estimasi dari Mas Fawad + data dummy realistis disusun dan divalidasi di notebook, lalu diimpor ke `transactions`, `transaction_items`, dan `stock_movements` dengan waktu historis. Setiap baris seed diberi penanda `is_dummy = true` supaya bisa dipisah dari data asli dan dijelaskan di README.
2. **Analisis (Minggu 2):** EDA dan model prediksi membaca data dari Supabase (atau ekspor CSV-nya). Untuk prediksi harian, pembagian train/test berdasarkan waktu (periode awal untuk latih, periode akhir untuk uji), bukan acak, agar tidak bocor.
3. **Hasil ke web:** DS membuat view SQL (`v_daily_sales`, `v_hourly_sales`, `v_hourly_frying`, `v_perkedel_ratio`) yang dibaca dashboard owner, dan job batch yang menulis `stock_forecasts`. Job dijalankan manual sebelum demo; dijadwalkan otomatis hanya jika waktu cukup.
4. **Dasbor Streamlit:** membaca Supabase lewat connection string Postgres `DS_DATABASE_URL` (role `ds_reader`, `database-schema.md` §9.1.1) dan menerima unggahan CSV; file dengan kolom salah atau kosong ditolak dengan pesan jelas (skenario uji Project Plan F).
5. **Dataset teks AI:** dataset intent dan sentimen dibagi train/val/test 70/15/15 sebagai file terpisah. Dataset intent dibagi per `group_id` agar parafrase dari pola yang sama tidak tersebar lintas file, ditambah set out-of-scope untuk guardrail. Pengembangan aturan domain menggunakan `intent_train.csv` dan `oos_dev.csv` yang terpisah dari validation dan test. Validation menggunakan `intent_val.csv` dan `oos_val.csv` untuk evaluasi kandidat dan pemilihan threshold; test menggunakan `intent_test.csv` dan `oos_test.csv` untuk evaluasi final satu kali setelah konfigurasi dikunci. Dataset `oos_dev.csv` disediakan melalui PR penyediaan dataset oleh ketua/DS, dengan jumlah data mengikuti hasil koordinasi tim AI dan DS. Format dan ketentuan lengkap di `intent-definition.md` §5, §6, §7, dan §8.

| Artefak | Format | Lokasi | Dipakai oleh |
| --- | --- | --- | --- |
| Data dictionary | Markdown | docs/ di repo + README | FS, AI, penilai |
| Seed operasional | CSV + script impor | data-science/ di repo | FS (demo), DS |
| View analisis | SQL view di Supabase | Supabase | FS (dashboard), Streamlit |
| Prediksi stok | Tabel `stock_forecasts` | Supabase | FS (FS-11) |
| Dataset intent | CSV `intent_train/val/test.csv` (kolom `id, group_id, text, intent, source`) + `oos_dev.csv`, `oos_val.csv`, `oos_test.csv` | data-science/datasets/ | AI (AI-04, AI-09) |
| Dataset sentimen | CSV `sentiment_train/val/test.csv` (kolom `id, text, label, source`) | data-science/datasets/ | AI (AI-10) |

Data mentah dari Mas Fawad tidak di-commit ke repo; yang masuk repo hanya data yang sudah dibersihkan dan tidak memuat identitas atau data finansial keluarga.

## Deployment, keamanan, dan penanganan error

Semua komponen kecuali Ollama cadangan harus online di layanan gratis paling lambat 10 Des (H-12). Gemini API dipanggil dari AI service yang online; kalau Gemini dan Ollama sama-sama gagal, chatbot tetap menjawab lewat fallback.

| Komponen | Tempat | Catatan |
| --- | --- | --- |
| Frontend React | Vercel (cadangan Netlify) | Satu-satunya yang dibuka user di HP |
| Backend Express | Free tier, dipilih FS (checklist B31) | Satu-satunya yang memegang service key Supabase |
| Database + Auth | Supabase free tier | RLS aktif di semua tabel |
| AI service FastAPI + ChromaDB | Free tier online (keputusan D4) | Cek dulu apakah RAM free tier cukup untuk model intent dan embedding |
| Gemini API | Layanan Google, API key di AI service | Engine utama generation; kuota gratis terbatas |
| Ollama SLM | Laptop tim lewat tunnel | Cadangan best effort saat Gemini gagal; ikut gagal → fallback |
| Dasbor Streamlit | Hosting gratis, dipilih DS | Connection string `DS_DATABASE_URL` (role `ds_reader`) |

**Environment variable** (nama usulan; tiap folder punya `.env.example`, file `.env` tidak pernah di-commit):

| Service | Variabel |
| --- | --- |
| Frontend | VITE_API_BASE_URL |
| Backend | SUPABASE_URL, SUPABASE_ANON_KEY (dipakai backend untuk login/refresh; kunci publik by design), SUPABASE_SERVICE_KEY, AI_SERVICE_URL, AI_SERVICE_TOKEN, AI_REQUEST_TIMEOUT_MS, INTERNAL_SERVICE_TOKEN, CORS_ORIGIN, PORT, LOG_LEVEL, NODE_ENV, INCLUDE_DUMMY_DATA (`true` hanya di project demo) |
| AI service | BACKEND_URL, AI_SERVICE_TOKEN, INTERNAL_SERVICE_TOKEN, INTERNAL_REQUEST_TIMEOUT_MS, GEMINI_API_KEY, GEMINI_MODEL, GEMINI_TIMEOUT_SECONDS, OLLAMA_URL, OLLAMA_MODEL, OLLAMA_AUTH_USERNAME, OLLAMA_AUTH_PASSWORD, SLM_TIMEOUT_SECONDS, CHROMA_PATH |
| Data science | DS_DATABASE_URL (connection string Postgres, role `ds_reader`/`ds_writer` — `SUPABASE_READONLY_KEY` tidak ada di Supabase) |

Untuk Ollama remote, `OLLAMA_URL` wajib menggunakan HTTPS dan
`OLLAMA_AUTH_USERNAME` serta `OLLAMA_AUTH_PASSWORD` wajib diisi
keduanya. Kredensial disimpan melalui environment service, bukan
di dalam URL atau repository. Kosongkan kedua variabel autentikasi
jika Ollama tidak digunakan atau menggunakan loopback lokal tanpa
autentikasi.

**Keamanan:**

- Hak akses per role dicek di backend untuk setiap endpoint (tabel kontrak API), bukan hanya disembunyikan di UI.
- CORS backend hanya mengizinkan domain frontend.
- Backend dan AI service saling memanggil dengan token service masing-masing; AI service tidak bisa diakses langsung dari browser.
- API key Gemini hanya ada di `.env` AI service; tidak pernah di frontend, backend, atau repo.
- Tidak ada secret di kode frontend; kunci Supabase di frontend tidak dipakai (keputusan D2).

**Penanganan kegagalan** (Project Plan bagian E dan F, checklist B6, B24, D25):

| Kegagalan | Ditangani di | Yang dilihat user |
| --- | --- | --- |
| Input salah atau kosong | Joi di backend (400), Pydantic di AI service (422) | Pesan per kolom yang salah |
| Stok tidak cukup | Fungsi Postgres → 409 STOCK_INSUFFICIENT | "Stok Paha Atas di etalase tidak cukup" |
| Gemini error, timeout, atau kuota habis | AI service → beralih ke Ollama | Jawaban tetap muncul, mungkin lebih lambat |
| Gemini dan Ollama sama-sama gagal, budget habis, terminal provider timeout, atau RAG provider tidak tersedia | AI Service: 200, source fallback, fallback true | Jawaban cadangan SOP |
| Data backend yang diperlukan tidak tersedia | AI Service: 503 BACKEND_UNAVAILABLE; mapping sesuai C4 | Data belum tersedia, tanpa angka buatan |
| Chat runtime atau guardrail unavailable | AI Service: 503 CHAT_UNAVAILABLE; mapping sesuai C4 | Asisten sementara tidak tersedia, bukan OOS |
| Lokasi saldo tidak sesuai kategori | Isolasi produk dan penahanan ketersediaan paket F47-04 | Informasi stok terdampak belum tersedia |
| AI service mati | Backend → 503 AI_UNAVAILABLE | Pesan bahwa asisten sedang tidak tersedia; fitur lain tetap jalan |
| Pertanyaan di luar topik | Guardrail AI Service: HTTP 200, out_of_scope, confidence null | Penolakan sopan |
| Jawaban tidak ada di dokumen SOP | Pipeline RAG | "Informasi belum tersedia" dan arahan ke manager |
| Data grafik bermasalah | Backend / dashboard | Laporan ditampilkan sebagai tabel |
| Stok sistem tidak sesuai fisik | Riwayat ledger + koreksi beralasan | Selisih terlihat di sesi opname; cadangan sementara spreadsheet |
| Login gagal / hak akses salah | Backend auth | Reset password lewat admin (owner) |

Setiap aksi di frontend menampilkan tanda jelas saat diproses, berhasil, atau gagal (checklist FS B6).

### Penerapan migrasi FS-06

Owner menghitung bahan layak secara fisik per sumber saat pencatatan mutasi dijeda. Saldo awal dan penyesuaian berikutnya dicatat sebagai entri koreksi beralasan lewat RPC internal `fn_correct_perkedel_material` dengan actor owner aktif. View saldo mengecualikan data dummy dan dimulai dari ledger kosong pada 0022. Rincian penerapan dan pemeriksaan saldo tersedia di [skema database](database-schema.md#fs-06--ledger-bahan-perkedel-dan-koreksi-persediaan).

Review FS dan AI diperlukan untuk kontrak HTTP, FS dan DS untuk skema, serta ketua untuk aturan saldo awal sebelum penerapan operasional. Kebijakan umur simpan dan pembuangan bahan menunggu konfirmasi mitra.
