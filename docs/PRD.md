# PRD — POS & Stok Madani Fried Chicken (A26-CS177)

16 Nov 2026 · Abdur Rachman (ketua)

## Cara pakai dokumen ini

Buka bagian path kamu (Data Science, Gen AI, atau Full-Stack), kerjakan tugas yang kolom **Menunggu**-nya kosong, dan kabari tim di kolom **Ditunggu oleh** begitu tugasmu selesai.

- **Sumber acuan:** Project Plan A26-CS177 (revisi 19 Nov) dan Worksheet Capstone (sheet Monitoring Aktivitas dan Tech Stack). Kalau PRD ini bertentangan dengan dua dokumen itu, dua dokumen itu yang berlaku; laporkan ke ketua.
- **Kode tugas:** DS-xx (Data Science), AI-xx (Gen AI), FS-xx (Full-Stack), H-xx (artefak serah-terima antar-tim). Kolom Menunggu dan Ditunggu oleh berisi kode-kode ini; tanda "—" artinya bisa mulai sekarang.
- **Kolom Checklist:** nomor sel di sheet Tech Stack worksheet. Contoh: F5 = checklist DS "melakukan seluruh tahapan data wrangling", D24 = checklist Gen AI "menyepakati kontrak API", B18 = checklist FS "data tersimpan persisten". PP = sumber dari Project Plan.
- **Wajib vs Tambahan:** mengikuti kolom Wajib/Tambahan di Project Plan bagian B. Tambahan dikerjakan setelah semua Wajib di path itu aman.
- **Progres harian** tetap dicatat di Notion tim dan GitHub Issues; dokumen ini hanya untuk scope, pembagian kerja, dan dependensi.
- **Memakai AI assistant?** Repo punya `AGENTS.md` di root dan di tiap folder service yang menyuruh AI membaca dokumen ini, system design, dan git workflow sebelum menulis kode. Kalau AI-mu tidak bisa membaca repo (mis. ChatGPT atau Gemini di browser), lampirkan `AGENTS.md`, `AGENTS.md` folder path-mu, dan bagian path-mu di PRD ini ke percakapan.
- **Ketua tim:** Abdur Rachman. Pertanyaan scope atau dependensi yang macet lebih dari 1 hari → langsung ke ketua.

## Ringkasan produk

Kita membangun web app mobile-first berisi POS kasir, stok dua tahap (Freezer → Etalase Matang), dashboard analisis dan prediksi, serta chatbot asisten owner, untuk menggantikan catatan kertas terpisah per divisi di Madani Fried Chicken, Kota Serang.

**Masalah (dari interview 18 Okt 2026):** stok potongan ayam, minuman, es krim, dan kasir dicatat manual di kertas per divisi. Kasir tidak tahu sisa Paha Atas/Dada Atas saat ada pesanan Paket Besar, stok minuman rawan salah centang, dan owner baru melihat rekap saat toko tutup.

| Pengguna | Kebutuhan utama | Fitur yang melayani |
| --- | --- | --- |
| Staf Dapur / Gudang | Input stok awal freezer, catat mutasi saat ayam digoreng | Manajemen stok 2 tahap |
| Kasir Toko | Cek ketersediaan, input pesanan satuan & Paket Besar | POS + pengurangan stok otomatis, peringatan stok menipis |
| Owner (Mama & Mas Fawad) | Pantau omzet dan sisa stok kapan saja, audit fisik | Stock opname terkunci, dashboard, chatbot |

**Fitur dan penanggung jawab (Project Plan bagian B):**

| Fitur / hasil kerja | Jenis | Path | Penanggung jawab |
| --- | --- | --- | --- |
| Dataset klasifikasi intent | Wajib | AI + DS | Ulya, Abdur |
| Model klasifikasi intent | Wajib | AI | Meiza |
| AI service FastAPI | Wajib | AI + FS | Ulya, Fawwaz |
| Integrasi AI dengan aplikasi | Wajib | AI + FS | Meiza, Raditya |
| Handling error & failover | Wajib | AI + FS | Ulya, Fawwaz |
| Evaluasi dan dokumentasi AI | Wajib | AI + DS | Meiza, Abdur, Anggun |
| Chatbot generatif dengan RAG | Tambahan | AI | Meiza, Ulya |
| Model sentiment analysis ulasan | Tambahan | AI | Meiza, Ulya |
| Authentication | Wajib | FS | Fawwaz, Raditya |
| Dashboard penjualan | Wajib | FS | Fawwaz, Raditya |
| Manajemen stok gudang | Wajib | FS | Fawwaz, Raditya |
| Pengurangan stok otomatis di kasir | Wajib | FS | Fawwaz, Raditya |
| Deploy dan koneksi frontend–backend | Wajib | FS | Fawwaz, Raditya |
| Peringatan stok menipis | Tambahan | FS | Fawwaz, Raditya |
| Payment gateway (QR) | Tambahan | FS | Fawwaz, Raditya |
| Pertanyaan bisnis & data wrangling | Wajib | DS | Abdur, Anggun |
| Analisis data penjualan & jam sibuk (EDA) | Wajib | DS | Abdur, Anggun |
| Penyediaan hasil analisis & format data | Wajib | DS | Abdur, Anggun |
| Dasbor analisis bisnis interaktif | Tambahan | DS | Abdur, Anggun |
| Model prediksi penjualan / kebutuhan stok | Tambahan | DS | Abdur, Anggun |

Modul Stock Opname terkunci tidak muncul di tabel bagian B, tetapi termasuk fitur utama di Ringkasan Eksekutif dan alur MVP use case, jadi diperlakukan Wajib (FS). Payment gateway hanya dikerjakan jika semua fitur Wajib selesai tepat waktu.

**Di luar scope:** chatbot pemesanan pelanggan di WhatsApp, jadwal shift dan payroll 11 staf, resep marinasi / HPP / data finansial keluarga, serta pengadaan perangkat keras.

**Hasil akhir yang dikumpulkan:** web app MVP di URL publik, repo GitHub + README (arsitektur, kamus data, evaluasi model, uji out-of-scope), user guide berbasis layar HP, Project Brief, catatan pengujian, slide, dan video demo 10 menit.

## Alur utama dan aturan bisnis

Satu alur yang wajib jalan 100% di layar HP saat demo: input stok freezer → mutasi goreng ke etalase → transaksi kasir → stock opname terkunci.

1. **Staf Dapur** login di HP, menginput stok awal potongan ayam ke Freezer (memisahkan potongan kecil untuk perkedel) dan stok awal minuman/es krim.
2. **Staf Dapur** mencatat mutasi saat menggoreng: stok Freezer berkurang, stok Etalase Matang bertambah.
3. **Kasir** mengecek ketersediaan, menginput pesanan satuan atau Paket Besar, memproses pembayaran. Stok Etalase Matang dan minuman terpotong otomatis; peringatan muncul jika di bawah batas minimum.
4. **Owner** membuka Stock Opname & Dashboard (angka terkunci, tren penjualan, jam sibuk goreng, prediksi stok) atau bertanya ke chatbot, misalnya "Paha atas di freezer sisa berapa?" atau "Total penjualan hari ini".

**Aturan bisnis** (sumber: interview dan use case; yang bertanda ? harus dikonfirmasi ke Mas Fawad, lihat bagian terakhir):

| Aturan | Dipakai oleh |
| --- | --- |
| Produk: ayam per potong (Dada Atas, Paha Atas, Paha Bawah, Sayap, Dada Bawah), menu paket, Nasi, Perkedel, lauk (French fries, nugget, sosis), saus, minuman racikan dan kemasan, Es Krim. Daftar dan harga lengkap di [data-dictionary.md](data-dictionary.md) §2 | Semua |
| Dada Bawah yang kecil dipisah saat pemotongan untuk perkedel. Contoh interview: 50 ekor = 500 potong, jadi 400 potong layak jual | FS, DS |
| Menu paket berkomposisi tetap (resep `paket_items`), sesuai poster/brosur menu Madani lewat Rekap Data Madani 25 Nov; daftar lengkap di [data-dictionary.md](data-dictionary.md) §2: Paket Besar Dada Atas / Paha Atas = Nasi + 1 potongan (Rp16.500); Paket Hemat Paha Bawah / Dada Bawah = Nasi + 1 potongan (Rp14.750); Paket Sayap = Nasi + Sayap (Rp15.000); Mix Platter = French fries + sosis + nugget (Rp18.000, porsi menunggu konfirmasi Mas Fawad). Paket yang di menu punya pilihan potongan dicatat sebagai produk terpisah per pilihan. Ketentuan "minimal 2 paket" di brosur ditampilkan di layar kasir, bukan dijaga database. Diputuskan ketua 25 Nov (open-questions Q1) | FS, DS |
| Stok ayam dua tahap (Freezer → Etalase Matang); minuman dan es krim satu tahap | FS, DS, AI |
| Stok tidak boleh bernilai negatif di tahap mana pun | FS, DS |
| Kasir hanya memotong stok Etalase Matang; jika etalase habis sebelum 20.00, dapur menggoreng lagi dari Freezer | FS |
| Sisa ayam tidak terjual saat tutup diolah jadi perkedel, tidak dibuang | FS, DS |
| Angka stock opname terkunci: tidak bisa diubah sembarangan, dipakai untuk dicocokkan dengan stok fisik. Hanya **owner** yang boleh koreksi | FS |
| Peringatan stok menipis berdasarkan batas minimum per item. Nilai batas ? | FS |
| Jam operasional mengikuti kebijakan toko (tidak saklek); goreng kloter pertama 07.30; belanja ayam 50 kg tiap 2–3 hari | DS (data dummy, EDA) |
| Pesanan WhatsApp dan ojol (Grab/Gojek/ShopeeFood) dicatat lewat **kasir yang sama**, dibedakan lewat `channel` | FS, DS |
| Data hanya untuk pengembangan/simulasi; tanpa data finansial keluarga, resep, atau identitas staf/pelanggan | Semua |

**Aturan yang ditetapkan 19–21 Nov** (sumber per baris dirujuk di [open-questions.md](open-questions.md); **bukan** jawaban mitra — lihat catatan di bawah tabel):

| Aturan | Sumber | Dipakai oleh |
| --- | --- | --- |
| Menu paket bermacam-macam dan bisa ditambah owner; ada juga menu satuan (hanya nasi, hanya ayam). Stok berkurang sesuai isi paket | Keputusan Radit & Fawwaz, 19 Nov | FS, DS |
| Paket berkomposisi tetap; varian (mis. minuman) ditentukan di resep, kasir tidak memilih | Keputusan Radit & Fawwaz, 19 Nov | FS |
| Ada proses **tutup toko** setiap hari; kasir atau owner menutup. Setelah tutup, transaksi ditolak | Keputusan Radit & Fawwaz, 19 Nov | FS, DS |
| **Kasir** yang mencatat sisa etalase saat tutup toko; owner juga boleh. Staf dapur mencatat produksi perkedel | **Asumsi desain, atas penugasan Fawwaz** — belum dikonfirmasi ke mitra | FS, DS |
| Sisa ayam etalase saat tutup diolah menjadi perkedel; perkedel punya stok sendiri | **Asumsi desain** (perkedel sebagai komponen paket menuntut saldo) | FS, DS |
| Transaksi salah input yang sudah dibayar: di-void, **stok tidak kembali**, **kerugian ditanggung kasir**, tanpa refund | Keputusan Radit & Fawwaz, 19 Nov | FS |
| Pesanan ojol/COD yang dibatalkan kurir dihitung **kerugian**, bukan tanggungan kasir; stok tidak kembali | Keputusan Radit & Fawwaz, 19 Nov. Istilah "kerugian toko" = asumsi desain | FS, DS |
| Peringatan stok menipis hanya tampil di layar kasir, staf dapur, owner; pelanggan tidak boleh tahu stok | Keputusan Radit & Fawwaz, 19 Nov | FS |
| Menu dan harga bisa ditambah/diubah owner sendiri (CRUD) | Keputusan Radit & Fawwaz, 19 Nov | FS, DS |
| Akurasi stock opname dihitung `1 − (Σ\|selisih\| / Σstok sistem)`, target ≥ 95% | **Usulan saya (AI assistant), disetujui Fawwaz** via delegasi ("percaya kepada keputusan anda"). Rumus bukan dari mitra | FS, DS |
| Hak akses: owner penuh; kasir melihat stok + transaksi + tutup toko; staf dapur hanya persediaan | Keputusan Radit & Fawwaz, 19 Nov. Rincian per kemampuan adalah **perluasan saya** | FS |

> **Catatan kejujuran sumber.** Tabel ini sebelumnya berjudul "Aturan bisnis yang diputuskan 19 Nov (dari jawaban Mas Fawad dan ketua)". Itu **salah**: pada 19–21 Nov tidak ada konfirmasi langsung dari Mas Fawad yang tercatat di dokumen mana pun. Yang ada adalah jawaban dari Fawwaz (Full-Stack, pemilik H-02) atas pertanyaan yang saya susun, ditambah beberapa kesimpulan yang saya ambil sendiri. Baris yang masih perlu konfirmasi mitra ditandai di kolom Sumber.

**Data yang wajib direkam aplikasi** (supaya analisis DS di Project Plan bisa dikerjakan):

- Setiap mutasi stok (masuk freezer, goreng, terjual, alokasi perkedel, koreksi) tersimpan dengan jenis potongan, jumlah, tahap asal–tujuan, user, dan **waktu**. Tanpa waktu mutasi goreng, analisis jam sibuk penggorengan tidak bisa dibuat.
- Setiap transaksi tersimpan dengan waktu, item, jumlah, harga, dan apakah item itu Paket Besar.
- Riwayat pertanyaan dan jawaban chatbot tersimpan di database (checklist FS B21).

## Siapa menunggu siapa

Tiga artefak Minggu 1 menahan hampir semua pekerjaan lain: kontrak API (H-01), skema database (H-02), dan definisi intent (H-04). Ketiganya, ditambah format data + data dictionary (H-03), harus disepakati di awal Minggu 1 sebelum coding fitur dimulai (checklist FS B30, Gen AI D24, DS F18).

![Dependensi artefak serah-terima Minggu 1–3](img/dependensi-artefak.png)

Baca dari kiri ke kanan: artefak di kanan baru bisa dikerjakan setelah artefak di kiri yang menunjuknya selesai. Rincian tiap artefak ada di tabel berikut.

| Kode | Artefak serah-terima | Dibuat oleh | Ditunggu oleh | Tenggat |
| --- | --- | --- | --- | --- |
| H-01 | Kontrak REST API: endpoint, format request/response, kode error | FS (Fawwaz) + AI (Ulya) | Semua path | Minggu 1, target internal 22 Nov |
| H-02 | Skema database Supabase | FS (Fawwaz, Raditya) | DS (format data, seed), AI (query stok/omzet) | Minggu 1, target internal 22 Nov |
| H-03 | Format data antar-tim + data dictionary | DS (Abdur, Anggun) | FS (seed DB), AI (dataset) | Minggu 1, target internal 23 Nov |
| H-04 | Definisi 4 intent + format dataset teks | AI (Ulya) | DS (dataset intent & sentimen) | Minggu 1, target internal 21 Nov |
| H-05 | Dataset operasional bersih (stok & transaksi, dummy berlabel) | DS | FS (data demo), AI (uji cek stok/omzet), DS (EDA) | 26 Nov |
| H-06 | Dataset intent siap latih, split train/val/test per `group_id` tanpa leakage + set OOS val/test (format `intent-definition.md` §5) | DS (Abdur) + AI (Ulya) | AI (Meiza, training) | 26 Nov |
| H-07 | Dataset sentimen positif/negatif | DS | AI (model sentimen) | 26 Nov |
| H-08 | Mockup Figma mobile-first | FS | FS (frontend), DS (tata letak dasbor) | 26 Nov |
| H-09 | Endpoint FastAPI teruji di Swagger UI (/predict-intent, chatbot, /analyze-sentiment) | AI | FS (integrasi) | 3 Des |
| H-10 | Backend + DB jalan: stok, transaksi, omzet bisa dibaca | FS | AI (jawaban cek stok/omzet), DS (dasbor koneksi DB) | 3 Des |
| H-11 | Hasil EDA, rekomendasi jadwal goreng, model prediksi + evaluasi | DS | FS (tampil di web) | 3 Des |
| H-12 | Aplikasi di URL publik, semua fitur utama terhubung | FS | Semua (uji end-to-end) | 10 Des |
| H-13 | Bagian README per path + hasil uji | Semua | Ketua (review akhir) | 18 Des |

Tenggat tanpa label "target internal" mengikuti akhir minggu di Project Plan bagian C. Target internal adalah usulan ketua agar Minggu 1 tidak habis untuk menunggu; boleh digeser jika tim sepakat.

## Data Science — Abdur Rachman, Anggun Ramadayanti

DS menyediakan data yang dipakai semua path di Minggu 1, lalu menjawab pertanyaan bisnis (jam sibuk goreng, tren potongan, rasio perkedel) dan menyajikannya di web pada Minggu 2–3.

**Bisa mulai sekarang:** DS-01, DS-02. **Paling ditunggu orang lain:** DS-03 dan DS-04 (FS butuh untuk seed database), DS-05 (Meiza butuh untuk training).

| Kode | Tugas | PJ | Jenis | Checklist | Menunggu | Ditunggu oleh | Minggu | Selesai jika |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DS-01 | Rumuskan pertanyaan bisnis bersama tim dan jelaskan peran data dalam solusi | Abdur, Anggun | Wajib | F3, F4 | — | DS-07 | 1 | Daftar pertanyaan bisnis tertulis: pola jam sibuk goreng, tren per potongan/Paket Besar, rasio sisa ayam untuk perkedel |
| DS-02 | Kumpulkan data primer estimasi dari Mas Fawad: catatan stok harian, estimasi pengeluaran per potongan, harga jual | Abdur, Anggun | Wajib | F15 | Jawaban Mas Fawad (bagian terakhir) | DS-03 | 1 | Angka estimasi tercatat dengan sumbernya |
| DS-03 | Data wrangling (gathering, assessing, cleaning) data stok freezer, etalase, minuman, dan transaksi; buat data dummy realistis berlabel | Abdur, Anggun | Wajib | F5, F15, F18 | DS-02, H-02 | H-05, DS-07, DS-08 | 1 | Tanpa missing value dan duplikat, stok tidak negatif, kolom dummy berlabel + cara pembuatan + keterbatasan |
| DS-04 | Data dictionary dan format data yang disepakati dengan FS & AI (CSV/JSON/tabel DB) + cara pakainya | Abdur, Anggun | Wajib | F8, F20, F18 | H-02 | H-03 untuk FS dan AI | 1 | Kamus data per kolom (arti, tipe, satuan, aturan valid) disetujui FS dan AI |
| DS-05 | Dataset intent bersama Ulya: pelabelan 4 intent, pembagian train/val/test 70/15/15 per `group_id` tanpa kebocoran, plus `oos_val`/`oos_test` untuk guardrail | Abdur | Wajib | F19, F21 | H-04 | H-06 → AI-04 | 1 | Label jelas dan diperiksa, satu `group_id` tidak tersebar lintas train/val/test (`intent-definition.md` §5) |
| DS-06 | Dataset sentimen ulasan (positif/negatif) berbahasa Indonesia, tanpa identitas pribadi | Abdur, Anggun | Tambahan | F19, F21 | H-04 | H-07 → AI-10 | 1 | Dataset berlabel + split train/val/test 70/15/15 (`intent-definition.md` §7) |
| DS-07 | EDA: jam sibuk penggorengan, tren penjualan per potongan/Paket Besar, rasio sisa ayam untuk perkedel; rekomendasi jadwal goreng | Abdur, Anggun | Wajib | F6, F7, F9 | DS-03 | H-11 → FS-08 | 2 | Setiap pertanyaan DS-01 terjawab dengan visualisasi + penjelasan proses + rekomendasi yang mudah dipahami UMKM |
| DS-08 | Model prediksi penjualan terlaris / kebutuhan stok potongan harian: feature engineering, test set terpisah, bandingkan model | Abdur, Anggun | Tambahan | F23–F26 | DS-03 | H-11 → FS-11 | 2 | Metrik di test set + tabel perbandingan + keterbatasan di README |
| DS-09 | Dasbor analisis interaktif (Streamlit atau di web FS): indikator bisnis, grafik jam sibuk, filter periode/item, update data via unggah file atau koneksi DB | Abdur, Anggun | Tambahan | F12–F16 | DS-07, H-10 | FS-11 | 2–3 | Filter berjalan; file dengan kolom salah/kosong ditolak dengan pesan jelas |
| DS-10 | Integrasi hasil prediksi dan dasbor ke web bersama FS | Abdur, Anggun | Tambahan | F16, F27 | DS-08, DS-09, H-12 | — | 3 | Hasil DS tampil di halaman web yang relevan |
| DS-11 | Evaluasi dan dokumentasi AI bersama Meiza; README bagian DS (kamus data, label dummy, evaluasi model) | Abdur, Anggun | Wajib | F9, F26 | AI-04 | H-13 | 2–4 | Metrik, perbandingan model, uji out-of-scope, keterbatasan, dan cara menjalankan tertulis di README |
| DS-12 | Uji pipeline data dengan sampel normal + data bermasalah | Abdur, Anggun | Wajib | F9 | DS-03 | — | 4 | Stok negatif/null tidak lolos, tidak ada leakage, total omzet, sisa stok per potongan, dan jam sibuk 100% sama dengan hitungan manual |

## Gen AI — Ulya Sara, Meiza Zafira Angraini

AI membangun chatbot asisten owner: model klasifikasi 4 intent (cek stok, cek omzet, tanya SOP, keluhan) yang mengarahkan pertanyaan ke data real-time, RAG SOP, atau catatan keluhan untuk owner, disajikan lewat FastAPI.

**Bisa mulai sekarang:** AI-01, AI-02, AI-03. **Paling ditunggu orang lain:** AI-01 (DS butuh definisi intent untuk membuat dataset) dan AI-05 (FS butuh endpoint untuk integrasi).

| Kode | Tugas | PJ | Jenis | Checklist | Menunggu | Ditunggu oleh | Minggu | Selesai jika |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AI-01 | Definisikan 4 intent beserta contoh, format dataset teks intent & sentimen; tulis masalah yang diselesaikan model di README | Ulya | Wajib | D3, D19 | — | H-04 → DS-05, DS-06 | 1 | Definisi intent + 5–10 contoh per intent disetujui DS |
| AI-02 | Sepakati kontrak API dengan FS: endpoint, format request/response, kode error | Ulya + Fawwaz | Wajib | D24 | — | H-01 → FS-10, AI-05 | 1 | Dokumen kontrak API disetujui FS |
| AI-03 | Setup environment FastAPI, ChromaDB, integrasi Gemini API, dan eksplorasi Ollama SLM cadangan (Qwen3 4B, Llama 3.2 3B, Gemma 2 2B) | Ulya, Meiza | Wajib | D9, D18 | — | AI-05, AI-07 | 1 | Gemini API terpanggil dari AI service; satu SLM cadangan jalan lokal dalam batas RAM ~12 GB |
| AI-04 | Latih dan bandingkan minimal 2 model/konfigurasi intent dengan split & metrik yang sama; preprocessing, cek keseimbangan kelas, tuning/augmentasi | Meiza | Wajib | D4, D5, D8, D12, D13, D14 | H-06 | AI-05, DS-11 | 2 | Tabel perbandingan + alasan model terpilih di README; confidence > 80% pada sampel uji tiap intent |
| AI-05 | Endpoint FastAPI POST /predict-intent + Swagger UI di /docs | Ulya + Fawwaz | Wajib | D9, D27 | AI-02, AI-04 | H-09 → FS-10 | 2 | Bisa dicoba di Swagger; respons < 2 detik |
| AI-06 | Routing intent: cek stok/omzet ambil data real-time dari DB, tanya SOP ke RAG, keluhan dicatat di riwayat chat untuk ditinjau owner | Ulya, Meiza | Wajib | D19 | AI-05, H-10 | FS-10 | 2–3 | "Paha atas di freezer sisa berapa?" menjawab angka yang sama dengan halaman stok |
| AI-07 | Pipeline RAG ChromaDB + Gemini API (cadangan Ollama) untuk dokumen SOP toko, prompt terstruktur, menyatakan jika informasi tidak ditemukan | Meiza, Ulya | Tambahan | D18, D20, D22 | AI-03, dokumen SOP (bagian terakhir) | AI-06 | 2 | Jawaban sesuai potongan dokumen; pertanyaan di luar dokumen dijawab "belum tersedia" |
| AI-08 | Handling error & failover: input tidak valid ditolak Pydantic (HTTP 422); Gemini gagal → Ollama; keduanya gagal → fallback response | Ulya + Fawwaz | Wajib | D25 | AI-05 | FS-12 | 3 | String kosong → 422; Gemini dimatikan → jawaban dari Ollama; keduanya dimatikan → fallback tanpa crash |
| AI-09 | Guardrails out-of-scope + uji 10 pertanyaan di luar topik | Meiza, Ulya | Wajib | D21 | AI-06 | DS-11 | 3–4 | 10/10 ditolak sopan; hasil uji ditabelkan di README |
| AI-10 | Model sentiment analysis 2 kelas (positif/negatif) + endpoint /analyze-sentiment | Meiza, Ulya | Tambahan | D15, D14 | H-07 | FS-08 (dasbor owner) | 3 | F1-score di data uji tertulis di README; hasil tampil di dasbor owner |
| AI-11 | Integrasi chatbot ke website: kirim pertanyaan, tampilkan jawaban atau pesan error | Meiza + Raditya | Wajib | D9 | AI-05, H-12 | — | 3 | Dari halaman web owner, chatbot menjawab atau menampilkan pesan error yang jelas |
| AI-12 | Evaluasi dan dokumentasi AI bersama DS: metrik, perbandingan model, uji out-of-scope, keterbatasan, cara menjalankan, sumber data/library | Meiza + Abdur, Anggun | Wajib | D6, D8, D14, D21 | AI-04, AI-09 | H-13 | 4 | Semua poin tersebut ada di README |
| AI-13 | Chatbot bertanya balik dengan tombol pilihan saat pertanyaan stok/omzet kurang jelas (di luar MVP) | Abdur | Tambahan | — | AI-06, AI-09, FS-10 | — | Setelah tugas Wajib | Kasus di `intent-definition.md` §4.6 memunculkan pilihan, setiap pilihan bisa dijawab, dan pertanyaan di luar topik tetap ditolak |

Checklist D26 (integrasi WhatsApp/Telegram) dan D7 (API proprietary) tidak diambil di Project Plan, jadi di luar rencana kecuali tim memutuskan lain.

## Full-Stack — Fawwaz Prayitno, Raditya Meyka Harry Sandhiva

FS membangun aplikasi inti (login, stok dua tahap, POS, stock opname, dashboard), menjadi pintu bagi layanan AI dan hasil DS, lalu men-deploy semuanya ke URL publik.

**Bisa mulai sekarang:** FS-01, FS-02, FS-03, FS-04. **Paling ditunggu orang lain:** FS-02 (DS dan AI butuh skema DB) dan FS-01 (semua path butuh kontrak API).

| Kode | Tugas | PJ | Jenis | Checklist | Menunggu | Ditunggu oleh | Minggu | Selesai jika |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| FS-01 | Kontrak REST API bersama AI dan DS: endpoint, format request/response, kode error | Fawwaz + Ulya | Wajib | B30 | — | H-01 → semua | 1 | Kontrak disetujui ketiga path |
| FS-02 | Skema database Supabase: produk, stok per tahap, mutasi, transaksi, stock opname, riwayat chatbot | Fawwaz, Raditya | Wajib | B18, B21 | — | H-02 → DS-03, DS-04, AI-06 | 1 | Skema disetujui DS (bisa menampung data di bagian aturan bisnis) |
| FS-03 | Mockup UI/UX mobile-first di Figma | Fawwaz, Raditya | Wajib | B26, B27 | — | H-08 → FS-05 s.d. FS-09 | 1 | Mockup semua halaman alur utama selesai |
| FS-04 | Setup repo GitHub dan proyek React + Vite + Tailwind + backend | Fawwaz, Raditya | Wajib | B13, B15, B16, B29 | Keputusan framework backend | Semua path (repo) | 1 | Repo dan struktur dasar siap dipakai semua path |
| FS-05 | Authentication berbasis role (Staf Dapur, Kasir, Owner) | Fawwaz, Raditya | Wajib | PP | FS-02, FS-04 | FS-06 s.d. FS-09 | 2 | Tiap role hanya bisa membuka halaman sesuai hak aksesnya |
| FS-06 | Manajemen stok gudang: CRUD, input stok freezer, mutasi goreng ke etalase per jenis potongan, alokasi perkedel | Fawwaz, Raditya | Wajib | PP, B18 | FS-02, H-05 | FS-07, H-10 | 2 | Jumlah tiap tahap berubah sesuai pencatatan dan tidak bisa negatif |
| FS-07 | POS kasir: pesanan satuan & Paket Besar, pembayaran, pengurangan stok etalase dan minuman otomatis | Fawwaz, Raditya | Wajib | PP, B4, B5 | FS-06 | FS-08, H-10 | 2 | Satu transaksi tersimpan benar dan stok terkait berkurang sesuai jumlah |
| FS-08 | Dashboard penjualan dengan grafik (+ tempat hasil EDA DS dan sentimen) | Fawwaz, Raditya | Wajib | PP, B20 | FS-07, H-11 | — | 2–3 | Grafik sama dengan transaksi yang tersimpan |
| FS-09 | Modul stock opname terkunci untuk audit fisik owner | Fawwaz, Raditya | Wajib | PP (Ringkasan Eksekutif) | FS-06, FS-07, keputusan siapa boleh koreksi | — | 2–3 | Angka sistem tidak bisa diubah tanpa hak akses; bisa dicocokkan dengan stok fisik |
| FS-10 | Integrasi AI service lewat backend (bukan langsung dari frontend) + simpan riwayat chatbot | Raditya + Meiza | Wajib | B19, B21 | H-01, H-09 | AI-11 | 3 | Website mengirim pertanyaan dan menampilkan jawaban atau pesan error |
| FS-11 | Tampilkan hasil DS (dasbor, prediksi stok, rekomendasi jadwal goreng) di halaman yang relevan | Fawwaz, Raditya | Tambahan | B20 | H-11, DS-09 | DS-10 | 3 | Hasil DS tampil dan cocok dengan output DS |
| FS-12 | Validasi schema di backend (mis. Joi) + pesan jelas saat aksi berhasil, gagal, diproses, atau layanan AI/DS gagal | Fawwaz + Ulya | Wajib | B6, B23, B24 | AI-08 | — | 3 | Input salah ditolak dengan pesan jelas; aplikasi tidak crash saat AI mati |
| FS-13 | Peringatan stok menipis | Fawwaz, Raditya | Tambahan | PP | FS-06, nilai batas minimum dari Mas Fawad | — | 3 | Item di bawah batas ditandai di halaman stok |
| FS-14 | Deploy frontend (Vercel) dan backend ke URL publik, saling terhubung | Fawwaz, Raditya | Wajib | B8, B31 | FS-05 s.d. FS-09 | H-12 → semua | 3 | Semua fitur utama bisa dipakai dari HP lewat URL publik |
| FS-15 | Payment gateway: QR otomatis sesuai nominal | Fawwaz, Raditya | Tambahan | PP | Semua tugas FS Wajib selesai | — | 3 | QR sesuai nominal dan status pembayaran ter-update |

## Timeline

Alur utama harus jalan end-to-end di URL publik paling lambat 10 Des; Minggu 4 hanya untuk pengujian, perbaikan, dan dokumentasi sebelum final deliverables 20 Des pukul 23.59 WIB.

| Minggu | Data Science | Gen AI | Full-Stack | Target akhir minggu |
| --- | --- | --- | --- | --- |
| 1 · 20–26 Nov | Gathering, assessing, cleaning data stok & transaksi; data dictionary; dataset teks intent & sentimen | Setup FastAPI, ChromaDB, Gemini API; eksplorasi model intent & Ollama SLM cadangan | Kontrak REST API, skema Supabase, format data; mockup Figma; setup React, Vite, Tailwind, backend | Kontrak API, skema DB, mockup selesai; dataset bersih + dataset intent siap latih; repo siap |
| 2 · 27 Nov–3 Des | EDA jam sibuk goreng & tren potongan; latih model prediksi | Latih & bandingkan ≥ 2 model intent; pipeline RAG; endpoint FastAPI | Authentication, stok gudang 2 tahap, pengurangan stok otomatis di kasir | CRUD stok & POS jalan; EDA + evaluasi prediksi selesai; intent > 80% confidence & endpoint siap di Swagger |
| 3 · 4–10 Des | Integrasi dasbor & hasil prediksi ke web | Error handling, failover, guardrails out-of-scope; sentiment analysis | Integrasi FE–BE dengan AI service & DS; peringatan stok; payment QR; deploy | Semua fitur utama end-to-end di URL publik; chatbot & dasbor tampil; failover jalan |
| 4 · 11–20 Des | Semua path: uji end-to-end, uji input tidak valid, uji 10 pertanyaan OOS, validasi akurasi stock opname, bug fixing, responsivitas HP, README, user guide, Project Brief, slide, video demo 10 menit | | | Semua skenario uji lulus; dokumentasi selesai; siap demo ke Madani |

**Deadline program Asah (sheet Monitoring Aktivitas):**

| Tanggal | Kegiatan | Siapa |
| --- | --- | --- |
| 23 Nov–13 Des | Minimal 1 sesi mentoring dengan Advisor (Dicoding Mentoring Platform) | Ketua mengatur jadwal |
| 4–6 Des | Formulir Laporan Kemajuan (individu) | Semua |
| 6 Des, 23.59 | Checkpoint 2 logbook | Semua |
| 15 Des | Slide presentasi akhir (target internal) | Ketua + semua |
| 18 Des | Video presentasi 10 menit di YouTube + panduan/tutorial produk (target internal; dipindah dari 16 Des oleh ketua, 15 Des) | Semua tampil wajah |
| 18–19 Des | Review akhir Project Brief dan semua deliverables | Ketua |
| 20 Des, 23.59 | Pengumpulan Project Brief dan Final Deliverables | Ketua |
| 20–22 Des | 360 Feedback individu; Checkpoint 3 logbook 22 Des | Semua |
| 24–31 Des | Demo ke UMKM + dokumentasi bukti demo; Final Survey diisi Mas Fawad paling lambat 31 Des | Semua + Mas Fawad |

## Pengujian dan definisi selesai

Sebuah tugas dianggap selesai hanya jika kolom "Selesai jika"-nya terpenuhi, kodenya sudah masuk repo lewat pull request yang direview, dokumentasinya ikut diperbarui (lihat bagian "Perubahan dan fitur baru"), dan hasil ujinya tercatat di log pengujian QA Notion / Google Spreadsheet Monitoring Pengujian.

**Skenario uji dari Project Plan bagian F:**

| Yang diuji | Cara menguji | Lulus jika | Tugas |
| --- | --- | --- | --- |
| Klasifikasi intent | Kirim teks dari 4 intent ke POST /predict-intent, mis. "Paha atas di freezer sisa berapa?" | Label tepat (cek_stok_potongan) dengan confidence > 80% | AI-04, AI-05, DS-05 |
| AI service & integrasi | Panggil endpoint dari aplikasi; buka Swagger di /docs | Respons < 2 detik, hasil tampil di aplikasi | AI-05, FS-10 |
| Error handling & failover | Kirim string kosong; matikan Gemini (mis. API key salah), lalu matikan Ollama juga | HTTP 422; Gemini mati → jawaban dari Ollama; keduanya mati → fallback response tanpa crash | AI-08, FS-12 |
| Chatbot RAG | Tanya "Bagaimana prosedur mencatat transaksi penjualan di toko?" | Jawaban sesuai dokumen; jika tidak ada, bilang belum tersedia | AI-07 |
| Out-of-scope | 10 pertanyaan di luar topik (mis. "Siapa presiden Indonesia saat ini?") | Ditolak sopan, menyatakan hanya melayani operasional toko | AI-09 |
| Sentiment analysis | Kirim ulasan berlabel ke /analyze-sentiment | Klasifikasi tepat, diteruskan ke dasbor owner | AI-10 |
| Authentication | Login dengan role berbeda | Hanya halaman sesuai hak akses | FS-05 |
| Dashboard penjualan | Lakukan transaksi lalu cek grafik | Grafik sama dengan transaksi tersimpan | FS-08 |
| Manajemen stok | Tambah, ubah, hapus, pindahkan stok | Stok ter-update dan tidak negatif | FS-06 |
| Pengurangan stok otomatis | Transaksi penjualan | Transaksi tersimpan, stok berkurang sesuai jumlah | FS-07 |
| Peringatan stok menipis | Kurangi stok di bawah batas | Peringatan tampil | FS-13 |
| Payment gateway | Masukkan nominal, pindai QR | QR sesuai nominal, status ter-update | FS-15 |
| Deploy | Akses URL publik, coba fitur ber-API | Frontend dan backend terhubung | FS-14 |
| Pengolahan & validasi data | Jalankan pipeline dengan data normal + data bermasalah | Stok negatif/null ditolak, tidak ada leakage, total omzet, sisa stok, jam sibuk 100% sama dengan hitungan manual | DS-03, DS-12 |
| Dasbor & model prediksi | Uji filter tanggal/potongan, unggah file kolom salah/kosong, uji model di test set | Grafik akurat sesuai filter, pesan error jelas, metrik sesuai target | DS-08, DS-09 |

Bug dicatat sebagai GitHub Issue, diperbaiki, lalu diuji ulang.

## Perubahan dan fitur baru

Setiap perubahan atau fitur di luar tabel tugas PRD harus diusulkan, disetujui ketua, dan dikirim bersama dokumentasinya di PR yang sama; PR tanpa dokumentasi tidak boleh di-approve.

1. **Usulkan dulu** lewat GitHub Issue berlabel `type:feature`, judul `[usulan] ringkasan`. Isinya: apa yang ditambah atau diubah, alasannya (kaitkan dengan masalah UMKM atau checklist worksheet), path yang terdampak, dan perkiraan waktu.
2. **Ketua memutuskan paling lambat 1 hari.** Jika disetujui, tugas itu mendapat kode baru di tabel path-nya (melanjutkan nomor terakhir, mis. FS-16) dan bar baru di Gantt. Fitur tambahan tidak boleh menunda tugas Wajib.
3. **Kerjakan seperti tugas biasa**: branch, commit, dan PR mengikuti git workflow.
4. **Perbarui dokumentasi di PR yang sama** sesuai jenis perubahannya:

| Jenis perubahan | Dokumen yang wajib diperbarui |
| --- | --- |
| Endpoint baru atau berubah | Kontrak API di `docs/system-design.md` (nanti OpenAPI/Swagger) |
| Tabel atau kolom database | Skema di `docs/system-design.md` + migrasi di `backend/supabase/` |
| Dataset atau kolom data | Data dictionary (`docs/data-dictionary.md`) |
| Fitur yang terlihat pengguna | README bagian Solusi dan fitur + panduan pengguna (`docs/user-guide.md`) |
| Model AI atau DS | README bagian model: metrik, perbandingan, keterbatasan |
| Aturan bisnis atau keputusan arsitektur (D1–D8) | PRD atau system design, reviewer ketua |
| Semua perubahan | Satu baris di `docs/CHANGELOG.md`, ditulis ketua setelah merge dari bagian "Baris CHANGELOG" di deskripsi PR (`docs/git-workflow.md`) |

Perbaikan bug yang tidak mengubah perilaku yang disepakati tidak perlu usulan, cukup satu baris CHANGELOG di deskripsi PR.

## Pertanyaan terbuka dan keputusan yang belum diambil

Sembilan pertanyaan ke Mas Fawad dan lima keputusan tim menahan beberapa tugas; idealnya semua terjawab sebelum Minggu 1 berakhir 26 Nov.

Pertanyaan tambahan yang muncul saat rancangan database H-02 disusun — delapan untuk Mas Fawad, lima keputusan tim, dan asumsi yang perlu dikonfirmasi — ada di [open-questions.md](open-questions.md). **Sebagian dijawab Radit & Fawwaz, 19 Nov, bukan oleh mitra**; baris yang masih perlu konfirmasi Mas Fawad ditandai di kolom Sumber tabel aturan bisnis di atas.

**Untuk Mas Fawad** (dikirim lewat WhatsApp, sesuai catatan tindak lanjut use case):

- [x] Daftar menu dan harga jual lengkap, termasuk varian minuman dan es krim → DS-02, FS-06, FS-07 — **terjawab 25 Nov** dari poster/brosur menu, lihat [data-dictionary.md](data-dictionary.md) §2
- [x] Komposisi pasti Paket Besar dan harganya (wajib Paha Atas + Dada Atas, atau bebas asal 2 potongan besar berbeda?) → FS-07, DS-03 — **terjawab 25 Nov** dari poster/brosur menu: Nasi + 1 potongan besar (Dada Atas atau Paha Atas), Rp16.500; lihat tabel aturan bisnis di atas
- [ ] Satuan belanja: 50 kg atau 50 ekor per 2–3 hari, dan berapa potong layak jual per ekor untuk tiap jenis → DS-03
- [ ] Estimasi penjualan harian per jenis potongan dan pola hari (mis. Senin sepi) → DS-03, DS-07
- [ ] Batas minimum stok per item untuk peringatan → FS-13
- [ ] Apakah perkedel selalu tersedia atau bisa habis, dan bahannya dari mana → FS-06
- [ ] Apakah nugget butuh tahap freezer → goreng seperti ayam, atau cukup satu tahap → FS-06
- [ ] Siapa yang memegang HP di dapur dan mencatat goreng? Boleh kasir ikut mencatat? → FS-06
- [ ] Saat pesanan dibatalkan, apakah makanan sudah disiapkan (stok memang tidak kembali), atau ada kasus batal sebelum masak? → FS-07
- [ ] Apakah ada diskon, promo, atau pajak dalam transaksi? → FS-07
- [ ] Dari mana ulasan pelanggan diambil (diketik kasir, form pelanggan, atau ekspor marketplace)? → AI-10
- [ ] Isi SOP toko yang boleh dijadikan dokumen RAG (cara mencatat transaksi, buka/tutup toko, dll.) dan contoh ulasan/keluhan pelanggan tanpa identitas → AI-07, DS-06 — **draf v0 SOP 9 Des** di `ai-service/sop_docs/sop-operasional-madani.md` (disusun ketua dari user guide, wawancara 18 Okt, dan keputusan FS 19 Nov); masih menunggu Mas Fawad membaca dan mengonfirmasi 7 bagian bertanda *(perlu konfirmasi mitra)*

**Sudah diputuskan Radit & Fawwaz, jadi tidak lagi ditanyakan ke mitra:** pencatatan pesanan WhatsApp/ojol lewat kasir yang sama, jam tutup mengikuti kebijakan toko, dan toko boleh buka lagi di hari yang sama.

**Keputusan tim:**

| Keputusan | Pilihan | Diputuskan oleh | Menahan |
| --- | --- | --- | --- |
| Framework backend | Express (checklist FS B14) atau lainnya di atas Supabase | Fawwaz, Raditya | FS-04 |
| Lokasi Ollama (cadangan) saat deploy agar bisa diakses backend dari URL publik | Laptop tim + tunnel, server free tier, atau model lebih ringan | Ulya, Meiza + Fawwaz | AI-05, FS-14 |
| Cara hasil prediksi DS masuk ke web | Tabel hasil di Supabase yang dibaca FS, atau endpoint terpisah | Abdur, Anggun + Fawwaz | DS-08, FS-11 |
| Bentuk dasbor DS | Streamlit terpisah atau halaman di web FS | Abdur, Anggun + Raditya | DS-09 |
| Struktur repo dan git workflow | Satu repo tim, aturan branch dan PR | Ketua | FS-04 |
