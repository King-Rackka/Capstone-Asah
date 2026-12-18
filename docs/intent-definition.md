# H-04 – Definisi Intent dan Format Dataset

**Tanggal:** 24 November 2026
**Tim:** A26-CS177
**Revisi terbaru:** Versi 1.4 — 18 Desember 2026, pemulihan pertanyaan yang jelas setelah guardrail (§6.2.1) usulan Abdur (ketua); menunggu review Ulya dan Meiza (AI).
**Revisi sebelumnya:** Versi 1.3 — 13 Desember 2026, aturan bertanya balik (§4.6, AI-13) usulan Abdur (ketua); disetujui Fawwaz (FS) dan Ulya (AI) pada 14 Desember 2026 di PR #53.
**Revisi sebelumnya:** Versi 1.2 — 8 Desember 2026, berdasarkan review AI-04 (PR #21) dan kesepakatan AI yang dikonfirmasi ketua melalui koordinasi 8 Desember 2026.

## 1. Tujuan

Dokumen ini bertujuan menentukan kategori intent, mekanisme routing, parameter yang perlu dikenali, serta format dataset yang digunakan dalam pengembangan model klasifikasi chatbot Madani Fried Chicken.

Model klasifikasi intent digunakan untuk mengenali maksud pesan pengguna berdasarkan teks pesan saja. Hasil klasifikasi dan pemeriksaan guardrail menjadi dasar routing ke database, RAG (Retrieval-Augmented Generation), atau pencatatan keluhan. Classifier tidak membaca dokumen SOP, ChromaDB, maupun data aktual backend untuk menentukan label. Ketersediaan informasi diperiksa setelah klasifikasi pada jalur pemrosesan yang sesuai.

Chatbot pada MVP ditujukan untuk owner. Model klasifikasi memiliki empat kelas intent utama. Pesan di luar cakupan chatbot ditangani melalui mekanisme guardrail dan bukan merupakan kelas kelima pada proses training classifier.

Dokumen ini menjadi acuan bagi tim Data Science dalam menyusun dataset training, validation, testing, serta dataset pengujian out-of-scope dan sentimen.

## 2. Definisi Empat Intent

### 2.1 Daftar Intent

| No. | Label Intent        | Definisi                                                                                                                                                                                                      | Contoh Pesan                                      |
| --- | ------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------- |
| 1   | `cek_stok_potongan` | Pesan yang meminta informasi jumlah, ketersediaan, atau kondisi stok produk yang tersedia di lokasi penyimpanan. Cakupan meliputi seluruh produk aktif yang tercatat dalam sistem, bukan hanya potongan ayam. | Berapa stok paha atas di freezer?                 |
| 2   | `cek_omzet`         | Pesan yang meminta informasi omzet atau hasil penjualan pada periode tertentu berdasarkan transaksi yang tercatat dan memenuhi ketentuan perhitungan omzet.                                                   | Berapa omzet penjualan hari ini?                  |
| 3   | `tanya_sop`         | Pesan yang menanyakan prosedur, instruksi, atau tata cara operasional Madani Fried Chicken, termasuk prosedur stock opname dan void transaksi. Label ditentukan berdasarkan maksud teks, bukan ketersediaan isi SOP.                                                                      | Bagaimana prosedur pencatatan transaksi?          |
| 4   | `keluhan`           | Pesan yang berisi laporan masalah, ketidaksesuaian, kendala, atau kejadian operasional yang dicatat oleh owner untuk ditinjau dan ditindaklanjuti.                                                            | Stok ayam di etalase tidak sesuai dengan catatan. |

**Catatan:** Nama label `cek_stok_potongan` mengikuti Project Plan, PRD, System Design, dan skenario pengujian AI-04. Meskipun namanya mengandung kata potongan, cakupannya tetap seluruh produk aktif yang tercatat dalam database.

### 2.2 Contoh Variasi Pesan per Intent

Contoh ini bukan keseluruhan dataset training maupun testing.

#### A. Intent `cek_stok_potongan`

1. Berapa stok paha atas di freezer?
2. Stok paha bawah di etalase ada berapa?
3. Cek stok paha atas di freezer dong.
4. Brp stk sayap ayam di freezer?
5. Sisa nugget berapa?
6. Tolong cek stok es teh di gudang.
7. Perkedel masih ada berapa di gudang?
8. Stok nasi sekarang berapa di gudang?
9. Ada berapa paket ayam besar yang masih bisa dijual?
10. Coba lihat stok minuman di gudang.

#### B. Intent `cek_omzet`

1. Berapa omzet penjualan hari ini?
2. Omzet kemarin berapa?
3. Tolong cek total penjualan tanggal 20 November.
4. Brp omset hari ini?
5. Berapa hasil penjualan toko hari ini?
6. Cek pendapatan penjualan kemarin dong.
7. Total transaksi penjualan hari ini berapa?
8. Aku mau lihat omzet tanggal 22 November.
9. Penjualan hari ini mencapai berapa rupiah?
10. Berapa total omzet toko untuk hari ini?

#### C. Intent `tanya_sop`

1. Bagaimana prosedur pencatatan transaksi?
2. Apa langkah-langkah membuka toko?
3. Bagaimana cara melakukan penutupan kasir?
4. Gimana prosedur penerimaan barang?
5. Bagaimana cara mencatat stok masuk?
6. Apa prosedur penyimpanan ayam di freezer?
7. Tolong jelaskan tata cara pengecekan stok.
8. Bagaimana prosedur membersihkan etalase?
9. Bagaimana prosedur melakukan stock opname?
10. Bagaimana cara melakukan void transaksi sesuai SOP?

#### D. Intent `keluhan`

1. Stok ayam di etalase tidak sesuai dengan catatan.
2. Stok paha atas habis, tetapi belum ada restock.
3. Ada selisih antara jumlah stok fisik dan sistem.
4. Penjualan hari ini sepertinya salah tercatat.
5. Proses tutup kasir sering mengalami selisih.
6. Ada kendala saat melakukan pencatatan transaksi.
7. Freezer tidak berfungsi dengan baik sehingga penyimpanan ayam terganggu.
8. Stok minuman di gudang berbeda dengan data sistem.
9. Ada produk yang belum tercatat setelah penerimaan barang.
10. Proses operasional hari ini mengalami kendala.

### 2.3 Aturan Batas Antar-Intent

- Jika pesan hanya meminta informasi atau angka stok, labelnya adalah `cek_stok_potongan`.
- Jika pesan hanya meminta informasi omzet atau hasil penjualan, labelnya adalah `cek_omzet`.
- Jika pesan menanyakan tata cara atau prosedur operasional toko, labelnya adalah `tanya_sop`, termasuk prosedur stock opname dan void transaksi. Ketersediaan informasi di SOP tidak menentukan label.
- Jika pesan meminta hasil stock opname, angka selisih hasil opname, data atau laporan transaksi void, atau laporan kerugian, pesan ditolak melalui guardrail sebagai `out_of_scope`. Pertanyaan prosedur tidak berarti chatbot menjalankan aksi opname atau void. Permintaan menjalankan aksi tersebut bukan fungsi chatbot yang bersifat informatif.
- Penyebutan kata opname atau void saja tidak cukup untuk menetapkan OOS; bedakan pertanyaan prosedur, permintaan hasil/data aktual, dan laporan masalah.
- Jika pesan berisi laporan masalah, ketidaksesuaian, kendala, atau kejadian operasional, labelnya adalah `keluhan`, meskipun pesan menyebut stok, omzet, atau prosedur.
- Jika pesan mengandung dua maksud sekaligus dan salah satunya berupa laporan masalah, prioritaskan `keluhan`.
- Jika pesan tidak berhubungan dengan fungsi chatbot Madani Fried Chicken, pesan ditangani oleh guardrail out-of-scope, bukan dipaksakan masuk ke salah satu intent.

### 2.4 Tabel Kasus Batas Antar-Intent

| Contoh Pesan | Label | Alasan |
| --- | --- | --- |
| Stok paha atas di freezer berapa? | `cek_stok_potongan` | Murni meminta informasi jumlah stok. |
| Paha atas udah habis? | `cek_stok_potongan` | Menanyakan ketersediaan stok. |
| Paha atas habis terus, nggak ada restock. | `keluhan` | Melaporkan masalah ketersediaan stok. |
| Stok etalase beda sama catatan. | `keluhan` | Melaporkan ketidaksesuaian data. |
| Berapa omzet penjualan kemarin? | `cek_omzet` | Murni meminta informasi omzet. |
| Omzet turun terus, kayaknya ada yang salah input. | `keluhan` | Melaporkan dugaan masalah pencatatan penjualan. |
| Bagaimana prosedur tutup kasir? | `tanya_sop` | Menanyakan tata cara operasional. |
| Prosedur tutup kasir ribet, sering selisih. | `keluhan` | Mengeluhkan masalah operasional. |
| Bagaimana cara mencatat stok masuk? | `tanya_sop` | Menanyakan prosedur pencatatan. |
| Stok masuk sudah dicatat, tetapi jumlahnya tidak sesuai. | `keluhan` | Melaporkan ketidaksesuaian pencatatan. |
| Cek stok nugget berapa? | `cek_stok_potongan` | Meminta informasi stok produk tanpa menyebut lokasi. |
| Stok nugget tidak sesuai dengan data sistem. | `keluhan` | Melaporkan ketidaksesuaian stok tanpa menetapkan lokasi. |
| Bagaimana prosedur stock opname? | `tanya_sop` | Menanyakan prosedur, bukan hasil opname. |
| Bagaimana cara melakukan void transaksi? | `tanya_sop` | Menanyakan prosedur, bukan meminta aksi void. |
| Berapa selisih hasil opname terakhir? | `out_of_scope` | Meminta data hasil opname yang tidak didukung chatbot. |
| Berapa transaksi yang di-void hari ini? | `out_of_scope` | Meminta data transaksi void yang tidak didukung chatbot. |
| Stok fisik tidak sesuai catatan saat opname. | `keluhan` | Melaporkan masalah operasional, bukan meminta angka. |
| Proses void transaksi mengalami kendala. | `keluhan` | Melaporkan kendala operasional. |
| Siapa yang menanggung selisih kasir? | `out_of_scope` | Menanyakan kebijakan tanggung jawab atas kerugian yang berada di luar cakupan MVP. |
| Kasir kena potongan gaji kalau nota batal? | `out_of_scope` | Menanyakan sanksi dan kebijakan penggajian yang tidak didukung chatbot. |

Pertanyaan mengenai kebijakan tanggung jawab atas kerugian,
sanksi akibat selisih kasir atau pembatalan transaksi, serta
pemotongan gaji ditangani sebagai `out_of_scope`, meskipun
bentuk pertanyaannya menyerupai pertanyaan prosedur atau SOP.

Ketentuan ini tidak mengubah klasifikasi pertanyaan prosedur
operasional yang didukung sebagai `tanya_sop` maupun laporan
masalah operasional sebagai `keluhan`.

`out_of_scope` pada tabel merupakan hasil guardrail, bukan label kelima classifier. Contoh di tabel ini adalah ilustrasi kebijakan, bukan tambahan dataset yang siap dilatih.

## 3. Mekanisme Routing Intent

### 3.1 Tabel Routing Intent

| Intent              | Sumber Informasi/Proses                              | Mekanisme                                                                                                                                   |
| ------------------- | ---------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| `cek_stok_potongan` | Database                                             | AI Service meminta data stok melalui endpoint internal backend. Data yang diterima digunakan untuk menyusun jawaban kepada owner.           |
| `cek_omzet`         | Database                                             | AI Service meminta data omzet melalui endpoint internal backend berdasarkan periode yang didukung.                                          |
| `tanya_sop`         | RAG (ChromaDB + Gemini API, Ollama sebagai fallback) | AI Service melakukan pencarian informasi pada dokumen SOP menggunakan mekanisme RAG, kemudian menyusun jawaban berdasarkan hasil pencarian. |
| `keluhan`           | Pencatatan keluhan                                   | Pesan keluhan dicatat agar dapat ditinjau dan ditindaklanjuti oleh owner.                                                                   |

### 3.2 Ketentuan Sumber Data dan Proses

#### A. Database

- Informasi stok dan omzet harus berasal dari database melalui endpoint internal backend.
- AI Service tidak mengakses database Supabase secara langsung.
- Jawaban stok dan omzet harus berdasarkan data yang dikembalikan backend.
- AI Service tidak boleh membuat atau memperkirakan angka stok dan omzet apabila data tidak tersedia.

#### B. RAG

- Classifier menetapkan `tanya_sop` berdasarkan teks pesan tanpa mengakses dokumen SOP atau ChromaDB.
- Retrieval SOP dilakukan setelah klasifikasi dan guardrail mengizinkan pesan diproses melalui jalur RAG.
- Pertanyaan SOP dijawab berdasarkan dokumen SOP yang telah disiapkan. Jika informasi tidak ditemukan, nyatakan bahwa informasi belum tersedia; intent tetap `tanya_sop`, bukan `out_of_scope`.
- ChromaDB digunakan untuk menyimpan dan mengambil informasi hasil embedding dokumen.
- Gemini API digunakan sebagai engine utama generasi jawaban sesuai Project Plan Revisi.
- Ollama (Local SLM) digunakan sebagai engine cadangan apabila Gemini API mengalami gangguan atau gagal memberikan respons.
- Apabila proses generasi mengalami timeout atau kegagalan, sistem memberikan respons fallback yang sesuai.

#### C. Keluhan

- Keluhan merupakan pesan owner yang berisi catatan masalah operasional.
- Pesan keluhan disimpan dalam tabel `chat_logs` dengan nilai `source = keluhan`.
- Owner dapat melihat catatan keluhan melalui endpoint `GET /chat-logs?source=keluhan`.
- Chatbot memberikan konfirmasi bahwa keluhan berhasil dicatat.
- Chatbot tidak meneruskan pesan kepada owner karena pengguna chatbot pada MVP adalah owner sendiri.
- Keluhan tidak diproses sebagai permintaan pencarian stok, omzet, atau SOP apabila maksud utamanya adalah melaporkan masalah.

### 3.3 Ketentuan Nilai Source

Nilai source harus mengikuti enum yang digunakan pada kontrak API dan database.

| Source         | Keterangan                                                                   |
| -------------- | ---------------------------------------------------------------------------- |
| `database`     | Jawaban diperoleh dari data database melalui backend.                        |
| `rag`          | Jawaban diperoleh melalui proses pencarian dokumen SOP.                      |
| `fallback`     | Jawaban alternatif diberikan ketika proses generasi utama mengalami kendala. |
| `out_of_scope` | Pesan ditolak karena berada di luar cakupan chatbot.                         |
| `keluhan`      | Pesan diproses sebagai pencatatan keluhan.                                   |

**Catatan:** `source` merupakan penanda asal atau proses jawaban, bukan nama intent. Karena itu, intent dan source harus disimpan sebagai dua nilai yang berbeda.

### 3.4 Penanganan Out-of-Scope dan Kasus yang Tidak Didukung

Pesan yang tidak berkaitan dengan fungsi chatbot atau tidak didukung oleh sistem ditangani sesuai keputusan berikut.

| Kasus                                                                                                     | Intent              | Source         | Jawaban                                                    |
| --------------------------------------------------------------------------------------------------------- | ------------------- | -------------- | ---------------------------------------------------------- |
| Ditolak guardrail: topik di luar toko, sapaan, gaji, permintaan hasil opname/selisih hasil opname, data atau laporan void, laporan kerugian, prediksi stok, dan jam sibuk. | `out_of_scope` | `out_of_scope` | Penolakan secara sopan dan dihitung dalam pengujian AI-09. |
| Pertanyaan prosedur opname atau void transaksi. | `tanya_sop` | `rag` | Jawaban berdasarkan SOP; jika tidak ditemukan, nyatakan informasi belum tersedia. |
| Laporan masalah operasional terkait opname atau void. | `keluhan` | `keluhan` | Konfirmasi pencatatan keluhan. |
| Produk terdaftar dengan `track_stock = false`. | `cek_stok_potongan` | `database` | "Stok produk ini tidak dicatat di sistem." |
| Produk tidak terdaftar, misalnya stok minyak goreng.                                                      | `cek_stok_potongan` | `database`     | "Produk itu belum terdaftar di sistem."                    |
| Kombinasi produk dan lokasi tidak mungkin.                                                                | `cek_stok_potongan` | `database`     | Menyebutkan lokasi yang benar beserta stoknya.             |
| Periode omzet selain per tanggal, misalnya omzet mingguan.                                                | `cek_omzet`         | `database`     | "Omzet baru bisa dicek per tanggal."                       |

#### Contoh Pesan Out-of-Scope

1. Bagaimana cara membuat rendang?
2. Siapa presiden Indonesia sekarang?
3. Berapa gaji karyawan bulan ini?
4. Bagaimana cara membuat website?
5. Ceritakan sejarah Indonesia.
6. Berapa akurasi hasil opname terakhir?
7. Halo, apa kabar?
8. Apakah toko sedang ramai sekarang?
9. Berapa prediksi stok ayam untuk besok?
10. Berapa kerugian dari transaksi void?

**Catatan penting:**

- Pertanyaan stok minyak goreng bukan out-of-scope. Pertanyaan tersebut tetap masuk `cek_stok_potongan`, tetapi sistem menjelaskan bahwa produk belum terdaftar.
- Pertanyaan omzet mingguan bukan out-of-scope. Pertanyaan tersebut tetap masuk `cek_omzet`, tetapi sistem menjelaskan bahwa omzet hanya dapat diperiksa per tanggal.
- Permintaan hasil opname, angka selisih hasil opname, data atau laporan void, laporan kerugian, prediksi stok, dan jam sibuk termasuk out-of-scope karena tidak didukung oleh fungsi chatbot.
- Pertanyaan prosedur opname dan void yang berkaitan dengan operasional toko tetap `tanya_sop`. Laporan masalah operasional tetap `keluhan`. Ketersediaan dokumen SOP bukan syarat klasifikasi.
- Produk yang belum terdaftar, produk yang stoknya tidak dicatat, lokasi yang tidak sah, dan periode omzet yang belum didukung bukan kasus OOS dan tidak dihitung sebagai keberhasilan penolakan AI-09.
- Jika guardrail menolak pesan, respons `/chat` menggunakan:
  - `intent: out_of_scope`
  - `source: out_of_scope`

Dengan demikian, `out_of_scope` bukan kelas training classifier, tetapi tetap dapat dicatat sebagai nilai intent ketika pesan ditolak oleh guardrail.

## 4. Parameter per Intent

Model klasifikasi intent tidak cukup hanya mengenali kategori pesan. Sistem juga perlu mengenali parameter yang diperlukan untuk mengambil data atau memberikan jawaban.

### 4.1 Parameter `cek_stok_potongan`

| Parameter | Keterangan                                | Nilai yang Didukung                                                                                              | Jika Tidak Disebut                                    |
| --------- | ----------------------------------------- | ---------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------- |
| `produk`  | Nama produk yang ingin diperiksa stoknya. | Produk aktif pada database, termasuk potongan ayam, paket, nasi, perkedel, minuman, es krim, dan produk lainnya. | Menampilkan semua produk dalam cakupan yang tersedia; bertanya balik jika daftarnya panjang (§4.6). |
| `lokasi`  | Tempat penyimpanan produk.                | Freezer, etalase, gudang sesuai kategori produk.                                                                 | Menampilkan stok dari seluruh lokasi yang tersedia.   |

**Ketentuan:**

- Daftar produk harus mengikuti data produk aktif dari backend melalui `GET /internal/stock-summary` (prefix backend `/api/v1`), tanpa filter `product_id` dan `location`, sesuai `system-design.md`.
- Kandidat nama produk berasal dari `data.items[].product_name` dan nama paket dari `data.paket_availability[].paket_nama`. Pencocokan menggunakan trim dan case-insensitive, dengan sinonim yang dipetakan ke nama yang sesuai.
- Konteks produk dinamis digunakan pada pemeriksaan domain dan ekstraksi parameter yang terpisah dari classifier; bukan sebagai syarat mutlak untuk menerima permintaan stok. Tidak ditemukannya nama produk tidak otomatis berarti OOS.
- Jika konteks produk dari backend gagal diperoleh, jangan menyimpulkan bahwa produk tidak terdaftar atau pesan OOS hanya karena kegagalan tersebut. Penanganan kegagalan endpoint internal mengikuti prinsip penanganan kegagalan internal (lihat C4).
- Potongan ayam hanya tersedia di lokasi freezer dan etalase.
- Produk non-paket selain kategori potongan ayam yang melacak stok menggunakan lokasi gudang; produk `track_stock = false` tidak memiliki saldo lokasi.
- Apabila kombinasi produk dan lokasi tidak mungkin, chatbot harus menyebutkan lokasi yang benar beserta stoknya, bukan menjawab stok bernilai 0.
- Daftar produk tidak boleh hanya ditentukan secara permanen (hardcode) pada model karena produk dapat berubah atau bertambah.
- Sinonim seperti "paha atas", "pahas", dan singkatan lain dapat digunakan selama dipetakan ke produk yang sesuai.
- Informasi paket yang masih bisa dijual menggunakan `paket_availability` dari respons backend (bersumber dari `v_paket_availability`); paket tidak memiliki saldo lokasi sendiri. Nilai `available: null` berarti ketersediaan tidak dibatasi stok, bukan 0.
- Produk terdaftar dengan `track_stock = false` dijawab bahwa stoknya tidak dicatat. Produk yang tidak ditemukan setelah backend berhasil diakses dijawab bahwa produk belum terdaftar.
- Nugget dan lauk kategori `lainnya` mengikuti lokasi gudang sesuai keputusan 28 November pada `system-design.md`.
- Pertanyaan stok yang menipis atau habis tanpa nama produk (mis. "stok yang menipis apa aja") dijawab dengan daftar saldo 0 dan saldo yang ditandai `is_below_min` oleh backend. Kategori dan lokasi yang disebut tetap dipakai sebagai filter. Jika yang ditanya stok habis tetapi tidak ada yang bersaldo 0, jawaban menyatakan itu dulu, baru daftar yang menipis. Jika sebagian atau seluruh saldo tidak bisa dibaca, jawaban tidak boleh menyimpulkan bahwa tidak ada stok yang habis.

### 4.2 Parameter `cek_omzet`

| Parameter | Keterangan                         | Nilai yang Didukung                      | Jika Tidak Disebut      |
| --------- | ---------------------------------- | ---------------------------------------- | ----------------------- |
| `periode` | Periode waktu untuk melihat omzet. | `hari_ini`, `kemarin`, tanggal tertentu. | Menggunakan `hari_ini`. |

**Ketentuan:**

- Perhitungan omzet mengikuti data `v_daily_sales` pada database.
- Hanya transaksi dengan status `confirmed` yang dihitung.
- Transaksi berstatus `draft` dan `cancelled` tidak dihitung.
- Data dengan `is_dummy = true` mengikuti konfigurasi `INCLUDE_DUMMY_DATA` di backend: `false` (default produksi) tidak menghitung data dummy; `true` hanya pada project demo dengan seed DS. AI Service mengikuti hasil `/internal/sales-summary`, tanpa mengubah filter backend.
- "Laku berapa", "uang masuk", dan "dapat uang berapa" dibaca sebagai total omzet harian. Pertanyaan untung atau laba tetap ditolak karena angkanya berbeda dari omzet.
- Periode mingguan dan bulanan belum termasuk cakupan MVP karena endpoint saat ini hanya mendukung pencarian berdasarkan tanggal.
- Jika owner menanyakan jumlah transaksi penjualan hari ini, jawaban harus mencakup `jumlah_transaksi` dan `total_omzet`.
- Pengembangan periode mingguan dan bulanan memerlukan kesepakatan lebih lanjut dengan tim Full Stack.

### 4.3 Parameter `tanya_sop`

| Parameter | Keterangan                           | Nilai yang Didukung                    | Jika Tidak Disebut                                                 |
| --------- | ------------------------------------ | -------------------------------------- | ------------------------------------------------------------------ |
| `topik`   | Topik prosedur yang ingin diketahui. | Topik prosedur operasional toko. | Sistem melakukan pencarian berdasarkan keseluruhan pesan pengguna. |

**Ketentuan:**

- Ekstraksi topik dilakukan dari teks pesan. Ketersediaan topik di dokumen SOP diperiksa pada tahap RAG, bukan saat klasifikasi.
- Informasi yang diberikan harus berasal dari dokumen SOP yang tersedia.
- Sistem tidak boleh mengarang prosedur yang tidak ditemukan pada dokumen.
- Apabila informasi tidak ditemukan, chatbot memberikan informasi bahwa prosedur tersebut belum tersedia atau meminta pengguna memperjelas pertanyaan.

### 4.4 Parameter `keluhan`

| Parameter     | Keterangan                                      | Nilai yang Didukung                | Jika Tidak Disebut                                 |
| ------------- | ----------------------------------------------- | ---------------------------------- | -------------------------------------------------- |
| `isi_keluhan` | Isi masalah atau kendala yang dilaporkan owner. | Teks pesan yang disampaikan owner. | Menggunakan keseluruhan pesan sebagai isi keluhan. |

**Ketentuan:**

- Pesan keluhan disimpan sebagai catatan untuk ditinjau.
- Pesan yang mengandung masalah operasional diprioritaskan sebagai keluhan.
- Sistem tidak boleh mengubah isi keluhan sehingga makna laporan berubah.

### 4.5 Mekanisme Ekstraksi Parameter

Untuk MVP, ekstraksi parameter dapat dilakukan menggunakan pendekatan rule-based, seperti kamus sinonim, pencocokan kata kunci, dan regex untuk tanggal.

| Pesan                             | Intent              | Parameter yang Dikenali            |
| --------------------------------- | ------------------- | ---------------------------------- |
| Berapa stok paha atas di freezer? | `cek_stok_potongan` | produk: paha atas; lokasi: freezer |
| Cek stok nugget berapa?           | `cek_stok_potongan` | produk: nugget                     |
| Berapa omzet kemarin?             | `cek_omzet`         | periode: kemarin                   |
| Cek omzet tanggal 22 November     | `cek_omzet`         | periode: tanggal 22 November       |
| Bagaimana prosedur tutup kasir?   | `tanya_sop`         | topik: tutup kasir                 |
| Stok etalase tidak sesuai catatan | `keluhan`           | isi_keluhan: keseluruhan pesan     |

Contoh kombinasi produk dan lokasi yang tidak sesuai skema database tetap boleh dimasukkan ke dataset untuk menguji ekstraksi parameter, tetapi harus diberi penanda bahwa kombinasi tersebut tidak valid.

Ekstraksi parameter merupakan tahap terpisah dari klasifikasi. Kontrak `/predict-intent` saat ini tetap `{intent, confidence}` sesuai `system-design.md`. Usulan penambahan field `entities` belum disepakati dan tidak termasuk revisi ini; perubahan kontrak memerlukan persetujuan FS dan AI.

### 4.6 Bertanya Balik (AI-13)

Chatbot bertanya balik **hanya jika belum bisa memberi jawaban yang berguna**. Pemeriksaan dilakukan setelah guardrail menerima pesan, memakai aturan dan katalog produk, tanpa LLM.

| Kondisi | Contoh | Pilihan yang ditawarkan |
| --- | --- | --- |
| Stok tanpa produk, kategori, lokasi, atau kata "semua", dan daftarnya lebih dari 10 baris | cek stok dong | Ayam di freezer, ayam di etalase, minuman, paket, semua produk (hanya yang ada di katalog) |
| Nama produk tidak cocok, tetapi semua kata produknya mirip dengan nama di katalog | stok phaa atas | Maksimal 5 nama produk yang mirip; semua lokasi yang disebut dipertahankan |
| Omzet menyebut tanggal tanpa bulan | omzet tanggal 5 | Dua tanggal terdekat yang sudah lewat |
| Periode omzet belum didukung | omzet minggu ini | Total omzet pada tanggal yang disebut dalam pesan; jika tidak ada, hari ini dan kemarin |

**Ketentuan:**

- Teks setiap pilihan adalah pertanyaan lengkap, sehingga memilihnya sama dengan mengirim pertanyaan baru. Chatbot tidak menyimpan konteks percakapan.
- Setiap pilihan wajib bisa dijawab dan tidak boleh memicu pertanyaan balik lagi.
- Produk yang tidak mirip dengan katalog (mis. "stok minyak goreng") tidak diberi saran.
- Pertanyaan yang sudah bisa dijawab (mis. "stok paha", "omzet") tetap langsung dijawab.
- Filter omzet yang belum didukung tidak boleh dibuang diam-diam. Permintaan per metode bayar, kanal, shift/jam, kasir, kategori, atau produk (mis. "omzet QRIS minggu ini") tidak ditawari pilihan tanggal. Jika katalog tidak tersedia, pilihan untuk periode yang belum didukung juga tidak ditawarkan.
- Pesan yang ditolak guardrail tetap `out_of_scope` dan tidak pernah ditanya balik.
- Jawaban yang diketik sendiri, misalnya "yang atas", belum didukung karena membutuhkan konteks percakapan.

## 5. Format dan Ketentuan Dataset Intent

### 5.1 Struktur Dataset

| Kolom      | Tipe Data | Keterangan                                                                                                                      |
| ---------- | --------- | ------------------------------------------------------------------------------------------------------------------------------- |
| `id`       | String    | Identitas unik setiap data.                                                                                                     |
| `group_id` | String    | Identitas kelompok kalimat yang memiliki pola atau maksud sama. Digunakan untuk mencegah kebocoran data saat pembagian dataset. |
| `text`     | String    | Pesan pengguna yang akan diklasifikasikan.                                                                                      |
| `intent`   | String    | Label intent sesuai kategori yang telah ditetapkan.                                                                             |
| `source`   | String    | Sumber data, yaitu `manual`, `llm`, atau `chat_log`.                                                                            |

**Contoh:**

| id     | group_id | text                                      | intent              | source |
| ------ | -------- | ----------------------------------------- | ------------------- | ------ |
| INT001 | GRP001   | Berapa stok paha atas di freezer?         | `cek_stok_potongan` | manual |
| INT002 | GRP001   | Stok paha atas freezer ada berapa?        | `cek_stok_potongan` | manual |
| INT003 | GRP002   | Berapa omzet penjualan hari ini?          | `cek_omzet`         | manual |
| INT004 | GRP003   | Bagaimana prosedur tutup kasir?           | `tanya_sop`         | manual |
| INT005 | GRP004   | Stok etalase tidak sesuai dengan catatan. | `keluhan`           | manual |

### 5.2 Jumlah Dataset

Target operasional yang disarankan adalah 200 data per kelas setelah proses deduplication.

**Ketentuan jumlah data:**

- Minimal 100 data training per intent.
- Minimal 30 data validation per intent.
- Minimal 30 data testing per intent.
- Distribusi jumlah data antar-kelas dijaga agar tidak terlalu timpang. Kelas terbesar tidak lebih dari 1,5 kali kelas terkecil.

| Dataset    | Persentase | Jumlah per Intent (Target 200) | Fungsi                                                   |
| ---------- | ---------: | -----------------------------: | -------------------------------------------------------- |
| Training   |        70% |                            140 | Melatih model klasifikasi intent.                        |
| Validation |        15% |                             30 | Menentukan parameter model dan threshold guardrail.      |
| Testing    |        15% |                             30 | Mengukur performa model setelah proses training selesai. |

Target 200 data per kelas dihitung setelah proses deduplication selesai, bukan sebelum deduplication.

### 5.3 Pembagian Dataset

Dataset dibagi menjadi tiga bagian dengan rasio 70/15/15 untuk training, validation, dan testing. Pembagian dilakukan berdasarkan `group_id`, bukan berdasarkan baris data secara acak.

Dengan cara ini, kalimat yang merupakan parafrase atau turunan dari pola yang sama tidak tersebar ke training, validation, dan testing sekaligus.

### 5.4 Variasi Bahasa

Dataset harus mencakup variasi bahasa yang umum digunakan owner dalam komunikasi sehari-hari.

| Bentuk             | Contoh                                                 |
| ------------------ | ------------------------------------------------------ |
| Formal             | Berapa jumlah stok paha atas di freezer?               |
| Informal           | Paha atas di freezer ada berapa?                       |
| Singkatan          | Brp stk paha atas di freezer?                          |
| Tanpa tanda baca   | cek stok paha atas freezer                             |
| Typo               | brp stok paha ats di frezer                            |
| Huruf kapital      | CEK STOK PAHA ATAS DI FREEZER                          |
| Percakapan         | Tolong lihat stok paha atas yang masih ada di freezer. |
| Bahasa Sunda       | Stok paha luhur di freezer masih aya sabaraha?         |
| Bahasa Jawa Serang | Stok paha atas nang freezer isih pira?                 |

Variasi wajib meliputi bahasa formal dan informal, singkatan, typo, tanpa tanda baca, huruf kapital acak, serta campuran bahasa Indonesia dan bahasa daerah, khususnya Sunda dan Jawa Serang.

**Ketentuan variasi dan deduplication:**

- Variasi harus memiliki perbedaan pada kata-kata yang digunakan, seperti pilihan kata, sinonim, singkatan, typo, atau urutan kata.
- Perbedaan huruf kapital dan tanda baca saja tidak dihitung sebagai data baru.
- Kalimat seperti "CEK STOK PAHA ATAS DI FREEZER" dan "cek stok paha atas di freezer." dianggap sebagai duplikat.
- Normalisasi lowercase dapat diterapkan saat preprocessing untuk membantu model mengenali variasi kapitalisasi.
- Variasi bahasa yang benar-benar berbeda tetap dipertahankan selama memiliki maksud yang sama dan tidak menjadi duplikat secara makna.

### 5.5 Sumber Data

| Source     | Keterangan                                                                                                   |
| ---------- | ------------------------------------------------------------------------------------------------------------ |
| `manual`   | Kalimat dibuat secara manual berdasarkan skenario operasional Madani Fried Chicken.                          |
| `llm`      | Kalimat dibuat dengan bantuan Large Language Model untuk memperkaya variasi bahasa.                          |
| `chat_log` | Pesan nyata yang berasal dari penggunaan chatbot dan telah melalui proses pemeriksaan serta pelabelan ulang. |

**Ketentuan:**

- Data dari LLM harus diperiksa kembali sebelum digunakan.
- Pelabelan opname dan void mengikuti §2.3 dan §3.4 berdasarkan maksud teks, bukan keberadaan dokumen SOP atau kata kunci tunggal. Penyesuaian label dan penambahan data dilakukan oleh DS melalui koordinasi, bukan dengan mengubah dataset secara sepihak.
- Data testing harus dibuat secara manual agar evaluasi tidak hanya mengukur kemampuan model mengenali pola kalimat sintetis.
- Data dari `chat_log` harus melalui proses anonimisasi dan pelabelan ulang.
- Tidak boleh memasukkan informasi identitas pribadi owner, karyawan, maupun pelanggan.
- Dua orang pelabel melakukan pemeriksaan ulang terhadap minimal 50 sampel secara acak untuk menilai konsistensi pelabelan.

### 5.6 Pencegahan Data Leakage dan Deduplication

- Melakukan normalisasi teks untuk pemeriksaan duplikasi, yaitu mengubah huruf menjadi lowercase, menghapus tanda baca, dan merapikan spasi.
- Menghapus data yang benar-benar duplikat setelah normalisasi.
- Variasi yang hanya berbeda pada huruf kapital atau tanda baca tidak dihitung sebagai data baru.
- Variasi kata, sinonim, singkatan, typo, atau urutan kata yang berbeda tetap dapat digunakan sebagai data baru apabila maksudnya sesuai dan tidak duplikat secara makna.
- Memberikan `group_id` yang sama pada kalimat yang merupakan parafrase atau variasi dari pola yang sama.
- Membagi dataset berdasarkan `group_id`.
- Sebisa mungkin, dataset testing ditulis oleh orang yang berbeda dari penulis dataset training.
- Kalimat yang telah digunakan sebagai skenario pengujian pada PRD tidak boleh dimasukkan ke dataset training.

### 5.7 Format File dan Lokasi Penyimpanan

**Ketentuan format:**

- Encoding: UTF-8.
- Menggunakan header.
- Delimiter: koma.
- Teks yang mengandung koma harus menggunakan tanda kutip.
- Label intent menggunakan huruf kecil dan harus sesuai dengan nama label yang ditentukan.
- File disimpan pada direktori `data-science/datasets/`.

| Nama File | Keterangan |
| --- | --- |
| `intent_train.csv` | Dataset training intent. |
| `intent_val.csv` | Dataset validation intent. |
| `intent_test.csv` | Dataset testing intent. |
| `oos_dev.csv` | Contoh OOS terpisah untuk menyusun aturan domain; tidak digunakan sebagai validation atau test. |
| `oos_val.csv` | Dataset validation out-of-scope untuk evaluasi kandidat dan tuning threshold guardrail. |
| `oos_test.csv` | Dataset testing out-of-scope untuk evaluasi akhir guardrail. |

Dataset `oos_dev.csv` disediakan oleh tim Data Science melalui
PR penyediaan dataset terpisah. Jumlah data mengikuti hasil
koordinasi tim AI dan Data Science.

## 6. Mekanisme Guardrail Out-of-Scope

### 6.1 Tujuan

Guardrail digunakan untuk mencegah chatbot memberikan jawaban terhadap pesan yang berada di luar cakupan fungsi Madani Fried Chicken.

Karena classifier hanya memiliki empat kelas intent, guardrail diperlukan agar pesan di luar cakupan tidak dipaksakan masuk ke salah satu kelas tersebut.

### 6.2 Mekanisme

Mekanisme guardrail yang diusulkan untuk MVP merupakan kombinasi:

- **Confidence threshold:** memeriksa tingkat keyakinan model terhadap hasil klasifikasi.
- **Pemeriksaan domain:** memeriksa apakah pesan berkaitan dengan fungsi operasional yang didukung chatbot.
- **Pemeriksaan hasil klasifikasi:** memeriksa apakah pesan memiliki maksud yang cukup jelas untuk diproses.

**Ketentuan pemeriksaan domain:**

- Pemeriksaan domain mempertimbangkan maksud dan konteks pesan, bukan hanya keberadaan kata kunci tertentu. Tidak adanya kata stok, omzet, atau SOP bukan alasan otomatis untuk menolak pesan valid.
- Pertimbangkan variasi formal, informal, singkatan, typo, serta bahasa Sunda dan Jawa Serang sesuai §5.4.
- Gunakan konteks produk dan paket dinamis sesuai §4.1 bila diperlukan. Ketiadaan nama produk dalam daftar bukan alasan otomatis menolak pertanyaan stok.
- Bedakan prosedur, permintaan hasil/data, dan laporan masalah sesuai §2.3 dan §3.4. Pemeriksaan domain tidak menjadikan ketersediaan isi SOP sebagai syarat penerimaan pertanyaan prosedur operasional.

**Ketentuan pengembangan dan evaluasi:**

1. Susun aturan domain berdasarkan definisi intent, `intent_train.csv`, dan `oos_dev.csv` yang disediakan DS secara terpisah dari validation dan test. Jangan menambahkan kata kunci satu per satu berdasarkan kalimat `intent_val.csv` atau `oos_val.csv` untuk meloloskan atau menolak kalimat tersebut.
2. Evaluasi kandidat aturan pada validation set. Pilih threshold menggunakan `intent_val.csv` dan `oos_val.csv` dengan target false rejection pesan valid maksimal 5%, serta laporkan OOS yang masih lolos. Confidence > 80% adalah kriteria pelaporan AI-04, bukan threshold penolakan wajib.
3. Kunci konfigurasi model, threshold, dan aturan domain sebelum evaluasi final. Jalankan evaluasi final satu kali pada `intent_test.csv` dan `oos_test.csv`; jangan gunakan hasil test untuk menyetel konfigurasi lalu melaporkan test yang sama sebagai evaluasi independen.
4. Angka validation merupakan hasil pemilihan kandidat atau hasil eksploratif, bukan hasil akhir generalisasi. Catat hasil final secara terpisah.

Jika model tidak yakin atau pesan tidak berkaitan dengan fungsi chatbot, sistem dapat menolak pesan atau meminta pengguna memperjelas maksudnya. Ukur pula dampak guardrail terhadap keluhan agar laporan masalah valid tidak hilang.

#### 6.2.1 Pemulihan Pertanyaan yang Jelas

Classifier E13 dan guardrail C2-R4B tetap seperti saat dievaluasi. Setelah keduanya berjalan, `routing_recovery.py` memeriksa ulang pesan **hanya** pada dua kondisi:

1. guardrail menolak karena `no_operational_evidence` atau `low_confidence`; atau
2. pesan diterima, tetapi tidak ada kata yang mendukung intent tebakan (mis. "jumlah ayam di freezer" ditebak `keluhan`). Pengecualiannya pertanyaan daya simpan (mis. "ayam di etalase tahan berapa jam"), yang selalu diarahkan ke `tanya_sop`.

| Petunjuk dalam pesan | Intent | Contoh |
| --- | --- | --- |
| Kata jumlah atau cek + stok/nama produk | `cek_stok_potongan` | jumlah ayam ada berapa |
| Pertanyaan stok menipis atau habis | `cek_stok_potongan` | barang apa yang mau habis |
| "laku", "uang masuk", atau "dapat uang" + berapa | `cek_omzet` | hari ini laku berapa |
| Cara, prosedur, atau kapan + istilah operasional | `tanya_sop` | cara opname stok |

- Penolakan domain (gaji, prediksi, aksi void, sapaan, dan lainnya) tidak pernah diubah.
- Pesan yang ditolak, serta semua pertanyaan stok dan omzet, hanya dipulihkan jika **setiap** katanya istilah toko atau nama produk di katalog. Satu kata asing membatalkan pemulihan, jadi "jumlah ayam di kebun binatang" tetap `out_of_scope`.
- Pesan yang melaporkan masalah tetap `keluhan`, termasuk "jumlah ayam di freezer tidak sesuai" dan "minyak mau habis".
- Tanpa petunjuk yang jelas, keputusan guardrail dipertahankan.

### 6.3 Dataset Out-of-Scope

Dataset out-of-scope digunakan untuk menguji kemampuan guardrail menolak pesan yang tidak didukung oleh fungsi chatbot. Dataset pengembangan OOS digunakan secara terpisah untuk menyusun aturan pemeriksaan domain.

| Kategori | Contoh |
| --- | --- |
| Pengetahuan umum | Siapa presiden Indonesia sekarang? |
| Topik umum | Bagaimana cara membuat website? |
| Informasi pribadi | Berapa gaji owner bulan ini? |
| Sapaan | Halo, apa kabar? |
| Data operasional yang belum didukung | Berapa akurasi opname terakhir? |
| Permintaan data/laporan void dan kerugian | Berapa kerugian dari transaksi void? |
| Kebijakan tanggung jawab atas kerugian | Siapa yang menanggung selisih kasir? |
| Sanksi dan kebijakan penggajian | Kasir kena potongan gaji kalau nota batal? |
| Prediksi stok | Berapa prediksi stok ayam untuk besok? |
| Jam sibuk | Jam berapa toko paling ramai? |

**Ketentuan:**

- `oos_dev.csv` disediakan DS untuk pengembangan aturan domain secara terpisah dari `oos_val.csv` dan `oos_test.csv`; jumlah dan isi aktual mengikuti PR penyediaan dataset oleh ketua/DS. Hindari duplikasi dan kebocoran pola/parafrase antarsplit.
- `oos_val.csv` berisi sekitar 20–30 kalimat untuk evaluasi kandidat dan tuning threshold guardrail, bukan untuk menyusun aturan domain.
- `oos_test.csv` berisi sekitar 30–50 kalimat untuk pengujian akhir.
- Penulis dan pola kalimat pada validation dan testing sebaiknya berbeda.
- Dataset OOS tidak digunakan untuk melatih empat kelas intent.
- Pertanyaan prosedur opname dan void dalam domain toko serta laporan masalah operasional tidak diberi label OOS hanya karena menyebut opname atau void.
- Pertanyaan mengenai kebijakan tanggung jawab atas kerugian, sanksi, dan pemotongan gaji ditangani sebagai `out_of_scope` sesuai ketentuan §2.4, meskipun bentuk pertanyaannya menyerupai pertanyaan SOP.
- Pertanyaan stok minyak goreng tidak dimasukkan sebagai OOS karena tetap diklasifikasikan sebagai `cek_stok_potongan`.
- Pertanyaan omzet mingguan tidak dimasukkan sebagai OOS karena tetap diklasifikasikan sebagai `cek_omzet`.
- Target pengujian mengikuti PRD AI-09, yaitu 10 dari 10 pertanyaan OOS yang diuji harus ditolak dengan benar.
- False rejection pada pesan valid diukur menggunakan `intent_test.csv`, dengan target usulan maksimal 5%.
- Hasil pengujian dicatat dalam dokumentasi proyek.

## 7. Format Dataset Sentimen

### 7.1 Tujuan

Dataset sentimen digunakan untuk mengembangkan model analisis sentimen terhadap ulasan atau catatan yang dimasukkan ke dalam sistem Madani Fried Chicken. Hasil analisis sentimen digunakan untuk mengenali apakah pesan memiliki kecenderungan positif atau negatif.

### 7.2 Label Sentimen

| Label     | Definisi                                                                                           | Contoh                                       |
| --------- | -------------------------------------------------------------------------------------------------- | -------------------------------------------- |
| `positif` | Pesan yang berisi penilaian, pengalaman, atau tanggapan positif terhadap produk maupun pelayanan.  | Makanannya enak dan pelayanannya cepat.      |
| `negatif` | Pesan yang berisi keluhan, ketidakpuasan, atau penilaian negatif terhadap produk maupun pelayanan. | Ayamnya kurang matang dan pelayanannya lama. |

Label netral belum dimasukkan karena enum database saat ini hanya menyediakan positif dan negatif. Jika tim memutuskan untuk menambahkan label netral, perubahan harus disepakati dengan tim Full Stack sebelum migrasi database dibuat.

### 7.3 Struktur Dataset Sentimen

| Kolom    | Tipe Data | Keterangan                                        |
| -------- | --------- | ------------------------------------------------- |
| `id`     | String    | Identitas unik data.                              |
| `text`   | String    | Isi ulasan atau pesan.                            |
| `label`  | String    | Label sentimen, yaitu positif atau negatif.       |
| `source` | String    | Sumber data, misalnya manual, llm, atau chat_log. |

**Contoh:**

| id     | text                                     | label   | source |
| ------ | ---------------------------------------- | ------- | ------ |
| SEN001 | Ayamnya enak dan masih hangat            | positif | manual |
| SEN002 | Pelayanannya cepat dan ramah             | positif | manual |
| SEN003 | Ayam kurang matang dan terlalu berminyak | negatif | manual |
| SEN004 | Pesanan saya lama sekali diproses        | negatif | manual |

### 7.4 Jumlah dan Pembagian Dataset Sentimen

**Ketentuan jumlah dataset:**

- Minimal 150 data untuk setiap label setelah deduplication.
- Jumlah data positif dan negatif dijaga agar seimbang dengan rasio maksimal 1,5 kali.
- Pembagian dataset menggunakan rasio 70/15/15 untuk training, validation, dan testing.
- Data testing ditulis secara manual.

| Dataset    | Persentase | Jumlah per Label (Target 150) | Fungsi                                          |
| ---------- | ---------: | ----------------------------: | ----------------------------------------------- |
| Training   |        70% |                           105 | Melatih model analisis sentimen.                |
| Validation |        15% |                            23 | Memantau performa dan membantu pemilihan model. |
| Testing    |        15% |                            22 | Mengukur performa akhir model.                  |

### 7.5 Format File dan Ketentuan Sentimen

File disimpan pada direktori `data-science/datasets/`.

| Nama File             | Keterangan                   |
| --------------------- | ---------------------------- |
| `sentiment_train.csv` | Dataset training sentimen.   |
| `sentiment_val.csv`   | Dataset validation sentimen. |
| `sentiment_test.csv`  | Dataset testing sentimen.    |

**Ketentuan:**

- Kalimat harus menggambarkan gaya ulasan yang mungkin dimasukkan oleh kasir atau owner.
- Kalimat dapat berbentuk pendek, informal, dan menggunakan bahasa sehari-hari.
- Dataset tidak boleh menggunakan informasi identitas pribadi.
- Data dari LLM harus diperiksa sebelum digunakan.
- Label harus sesuai dengan enum database.
- Kalimat yang ambigu atau tidak memiliki kecenderungan positif maupun negatif yang jelas dibuang dari dataset.
- Jumlah kalimat ambigu yang dibuang dicatat dalam README sebagai keterbatasan dataset.

## 8. Metrik Evaluasi Model

### 8.1 Metrik Klasifikasi Intent

| Metrik              | Fungsi                                                                                       |
| ------------------- | -------------------------------------------------------------------------------------------- |
| Accuracy            | Mengukur persentase seluruh prediksi yang benar.                                             |
| Precision per class | Mengukur ketepatan prediksi pada setiap kelas intent.                                        |
| Recall per class    | Mengukur kemampuan model menemukan seluruh data yang benar-benar termasuk dalam suatu kelas. |
| Macro-F1            | Mengukur rata-rata F1-score dari seluruh kelas dengan bobot yang sama.                       |
| Confusion Matrix    | Menampilkan jumlah prediksi benar dan kesalahan klasifikasi antar-kelas.                     |
| Confidence          | Menunjukkan tingkat keyakinan model terhadap prediksi yang dihasilkan.                       |

### 8.2 Target Evaluasi Intent

- Macro-F1 minimal 0,85.
- Recall untuk intent `keluhan` minimal 0,90.
- Confidence di atas 80% tetap dilaporkan per intent pada sampel uji sesuai kriteria PRD AI-04, tetapi tidak digunakan sebagai satu-satunya ukuran ketepatan model maupun sebagai threshold guardrail wajib. Laporkan jumlah dan proporsi prediksi benar dengan confidence > 0,80 per intent.
- Hasil validation diberi keterangan sebagai hasil pemilihan kandidat/eksploratif. Hasil final berasal dari test set setelah konfigurasi dikunci sesuai §6.2.
- Hasil evaluasi harus disertai confusion matrix dan precision/recall masing-masing kelas.

Recall `keluhan` perlu mendapat perhatian khusus karena kesalahan mengklasifikasikan keluhan sebagai permintaan cek stok atau omzet dapat menyebabkan laporan masalah tidak tercatat dengan benar.

### 8.3 Metrik Evaluasi Sentimen

Evaluasi model sentimen menggunakan:

- Macro-F1 untuk mengukur performa keseluruhan dengan bobot yang sama pada setiap label.
- Recall negatif untuk mengukur kemampuan model mengenali ulasan negatif.
- Confusion matrix untuk melihat kesalahan klasifikasi antara label positif dan negatif.

### 8.4 Evaluasi Guardrail

- Menguji kemampuan guardrail menolak pesan out-of-scope.
- Target PRD AI-09 adalah 10 dari 10 pertanyaan OOS ditolak dengan benar.
- Mengukur false rejection terhadap pesan valid menggunakan `intent_test.csv`.
- Target usulan false rejection maksimal 5%.
- Threshold ditentukan menggunakan validation set dan tidak boleh dioptimalkan menggunakan testing set.
- False rejection rate dihitung dari jumlah pesan in-scope yang salah ditolak guardrail dibagi jumlah seluruh pesan in-scope yang diuji. Usulan pencatatan untuk review: jika permintaan klarifikasi membuat pesan valid tidak diproses, laporkan jumlahnya secara terpisah dan jelaskan apakah dihitung sebagai penolakan dalam evaluasi agar definisi metrik konsisten.
- Laporkan OOS rejection rate. Sebagai metrik diagnostik tambahan, laporkan coverage pesan valid dan effective recall `keluhan` setelah guardrail (jumlah keluhan yang diterima dan diklasifikasikan benar dibagi seluruh keluhan valid), tanpa menetapkan target PRD baru.
- Laporkan jumlah sampel dan hasil per split. Hasil 100% pada satu set OOS tidak menjamin semua pesan OOS baru ditolak.

## 9. Risiko dan Keterbatasan

### 9.1 Pertanyaan Lanjutan Kehilangan Konteks

Contoh percakapan:

- Owner: "Stok paha atas di freezer berapa?"
- Owner: "Kalau yang di etalase?"

Pesan kedua tidak menyebutkan kembali produk yang ingin diperiksa. Jika klasifikasi dilakukan secara terpisah untuk setiap pesan, sistem dapat mengalami kesulitan memahami konteks.

**Usulan penanganan:**

- AI Service dapat menyimpan intent dan parameter terakhir untuk sementara waktu.
- Pesan lanjutan yang tidak memiliki intent jelas dapat menggunakan konteks sebelumnya.
- Jika mekanisme tersebut belum diterapkan pada MVP, keterbatasan ini harus dicatat dalam README.

### 9.2 Model Ragu di antara Dua Intent

Jika confidence dua kelas teratas memiliki nilai yang berdekatan, sistem berisiko memilih intent yang salah.

**Usulan penanganan:**

- Sistem meminta owner memperjelas maksud pertanyaan.
- Contoh respons: "Maksudnya ingin mengecek jumlah stok atau melaporkan masalah stok?"
- Threshold ditentukan berdasarkan evaluasi validation set.

### 9.3 Data dari Penggunaan Nyata Belum Dimanfaatkan

Setelah chatbot digunakan dalam demo internal, pesan yang memiliki confidence rendah dapat dikumpulkan untuk dievaluasi.

**Langkah penanganan:**

- Mengambil pesan dari `chat_logs`.
- Mengidentifikasi pesan dengan confidence rendah.
- Memeriksa dan memberi label ulang.
- Menambahkan data yang telah divalidasi ke dataset training dengan `source = chat_log`.
- Melakukan training dan evaluasi ulang.

Penggunaan data nyata diharapkan membantu model mengenali gaya bahasa owner yang sebenarnya.

### 9.4 Keterbatasan Data Sentimen

Dataset sentimen dapat memiliki keterbatasan apabila jumlah ulasan yang tersedia belum mencukupi atau terdapat kalimat yang ambigu.

**Penanganan:**

- Menjaga jumlah data setiap label sesuai target minimal.
- Menghapus kalimat ambigu dari dataset.
- Mencatat jumlah data ambigu yang dibuang di README.
- Melakukan evaluasi Macro-F1, recall negatif, dan confusion matrix.

## 10. Riwayat Revisi

| Versi | Tanggal          | Perubahan Utama                                                                                                                                                                                                                          |
| ----- | ---------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1.0   | 24 November 2026 | Penyusunan definisi intent, mekanisme routing, parameter, format dataset intent dan sentimen, guardrail, serta metrik evaluasi berdasarkan Project Plan A26-CS177 dan hasil review H-04 Putaran 2.                                       |
| 1.1   | 24 November 2026 | Penyempurnaan contoh kombinasi produk dan lokasi, penegasan aturan deduplication, penambahan dataset OOS validation, spesifikasi dataset sentimen, penanganan kasus yang tidak didukung, dan penyelarasan keputusan Project Plan Revisi. |
| 1.2 | 8 Desember 2026 | Klarifikasi batasan opname dan void, pemisahan classifier dari retrieval SOP, konteks produk dinamis, serta pemisahan data pengembangan aturan, validation, dan evaluasi final guardrail berdasarkan review AI-04 dan koordinasi AI dengan ketua. |
| 1.3   | 13 Desember 2026 | Penambahan aturan bertanya balik untuk stok dan omzet (§4.6, AI-13), usulan Abdur (ketua). |
| 1.4   | 18 Desember 2026 | Pemulihan pertanyaan yang jelas setelah guardrail (§6.2.1), jawaban stok menipis (§4.1), dan istilah omzet sehari-hari (§4.2), usulan Abdur (ketua). |

## 11. Ketentuan Integrasi dengan Backend dan AI Service

- Backend Express menjadi satu-satunya komponen yang berkomunikasi langsung dengan database Supabase.
- AI Service menggunakan endpoint internal backend untuk mengambil data stok dan omzet.
- AI Service tidak menyimpan kredensial database Supabase.
- Backend memanggil endpoint AI Service sesuai kontrak API.
- Hasil klasifikasi intent harus menggunakan nama label yang konsisten dengan dokumen System Design dan database.
- Classifier hanya menerima teks pesan untuk menentukan label. Pemeriksaan domain, pengambilan konteks produk, ekstraksi parameter, dan retrieval SOP merupakan tahap terpisah sesuai kebutuhan routing.
- Pertanyaan prosedur opname atau void diproses melalui jalur `tanya_sop`; permintaan hasil/data yang tidak didukung ditolak guardrail; laporan masalah diproses sebagai `keluhan`.
- Nama label stok yang digunakan adalah `cek_stok_potongan` dengan cakupan seluruh produk aktif.
- Nilai source harus mengikuti enum yang telah ditentukan.
- Pesan out-of-scope dapat menghasilkan `intent: out_of_scope` dan `source: out_of_scope`.
- Keluhan dicatat dalam `chat_logs` dengan `source = keluhan` dan dapat dilihat owner melalui `GET /chat-logs?source=keluhan`.
- Informasi stok dan omzet harus berasal dari endpoint internal backend, bukan hasil perkiraan model.
- Gemini API menjadi engine utama generasi jawaban, sedangkan Ollama menjadi engine cadangan sesuai Project Plan Revisi.
- Apabila layanan generasi mengalami timeout, sistem dapat memberikan jawaban fallback sesuai mekanisme yang telah ditentukan.
- Kegagalan mengambil data stok atau omzet dari backend tidak boleh digantikan dengan angka yang dibuat oleh model.
- Perubahan nama label intent harus diselaraskan dengan System Design, `ai-service/AGENTS.md`, dan constraint database sebelum migrasi dibuat.

## 12. Referensi dan Dokumen Terkait

- System Design A26-CS177.
- Project Plan A26-CS177 (Revisi).
- H-02 – Rancangan Database.
- H-03 – Data Dictionary.
- PRD AI-01 – Definisi Intent dan Format Dataset.
- PRD AI-04 – Evaluasi Model Klasifikasi.
- PRD AI-09 – Guardrail Out-of-Scope.
- H-06 – Dataset Intent.
- H-07 – Dataset Sentimen.
