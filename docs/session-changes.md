# Catatan Perubahan Sesi — Rancangan Database H-02

Dokumen ini mencatat **seluruh perubahan** yang dilakukan pada sesi penyusunan dan audit rancangan database H-02, beserta **alasan** setiap perubahan. Disusun agar reviewer FS dan DS bisa menelusuri kenapa sebuah keputusan diambil, bukan hanya apa keputusannya.

Tanggal sesi: 19 November 2026 · Pengusul: DS (Abdur, Anggun) · Pemilik H-02: FS (Fawwaz, Raditya) · Pemeriksa: DS

## Cara membaca dokumen ini

Setiap entri punya empat bagian: **apa** yang berubah, **kenapa** (alasan bisnis atau teknis), **dampak** ke path lain, dan **status**. Status `selesai` berarti sudah diterapkan di `docs/database-schema.md` atau `docs/system-design.md`. Status `menunggu angka` berarti strukturnya siap tetapi isinya harus diisi dari jawaban Mas Fawad.

> **Koreksi 21 Nov (penting).** Dokumen ini sebelumnya menulis banyak keputusan sebagai "jawaban Mas Fawad". Itu **salah atribusi**: yang menetapkan pada 19–21 Nov adalah **Radit & Fawwaz (Full-Stack, pemilik H-02)**, bukan mitra. Beberapa butir di bawah juga murni **asumsi saya**. Lihat `docs/open-questions.md` §0 untuk daftar koreksinya. Mulai sekarang setiap entri menyebut sumbernya.

Alasan dikelompokkan supaya mudah dicari: **B** = alasan bisnis, **T** = alasan teknis, **A** = alasan audit (bug/kontradiksi yang ditemukan).

---

## 1. Ringkasan jumlah perubahan

| Kategori | Jumlah | Keterangan |
| --- | --- | --- |
| Tabel ditambah | 3 | `paket_items`, `closing_sessions`, `stock_thresholds` |
| Tabel dihapus | 1 | `package_rules` |
| Kolom dihapus | 2 | `products.paket_mode` beserta enum `paket_mode` |
| Fungsi Postgres ditambah | 5 | `fn_void_transaction`, `fn_cancel_ojol_order`, `fn_open_store`, `fn_close_store`, `fn_paket_availability` |
| View ditambah | 4 | `v_daily_losses`, `v_cancelled_transactions`, `v_stock_reconciliation`, `v_paket_availability` |
| Endpoint ditambah | 9 | users, thresholds, perkedel-production, reopen, payment, void, cancel-ojol, paket-availability, cancellations |
| Bug pemblokir diperbaiki | 3 | DDL tidak sinkron, opname tidak lengkap, `fn_move_stock` tanpa parameter sesi |
| Pertanyaan terjawab | 14 | M1–M9, T1–T5 ditutup |
| Asumsi terdokumentasi | 41 | H1–H41 di `docs/open-questions.md` |

---

## 2. Perubahan berdasarkan permintaan langsung

### 2.1 Menu paket berkomposisi tetap

**Apa:** jenis paket bisa ditambah owner kapan saja; komposisi tersimpan sebagai resep; stok berkurang sesuai isi paket.

**Kenapa:**
- **B** — Warung menjual paket dengan isi yang diketahui pembeli ("Ayam Besar = 1 Dada + 2 Minuman + 1 Es Krim"). Kalau komposisi dinegosiasikan di kasir, harga paket tidak bermakna dan kasir jadi lambat.
- **B** — Menu satuan (hanya nasi, hanya ayam) harus tetap ada; tidak semua penjualan lewat paket.
- **T** — Komposisi harus data, bukan kode, karena owner pemilik usaha akan menambah paket sendiri.

**Dampak:** FS-07, DS-03. Tabel `paket_items` baru. (Saat itu masih bernama `bundle_items` dan masih ada `paket_mode`; keduanya dirapikan di §3A.2.)

**Status:** selesai.

### 2.2 Paket tidak bisa dipesan bila komponen kurang

**Apa:** paket ditolak seluruhnya bila satu komponen kurang, dengan pesan yang menyebut komponen mana.

**Kenapa:**
- **B** — Menjual paket yang isinya tidak lengkap merusak kepercayaan pembeli; lebih baik kasir tahu di depan bahwa paket tidak bisa dijual.
- **T** — Validasi dilakukan dua lapis: `v_paket_availability` untuk tampilan, dan `fn_create_transaction` dengan `FOR UPDATE` untuk keputusan. Lapis kedua wajib karena stok bisa berubah antara layar dirender dan tombol bayar ditekan.

**Dampak:** FS-07, FS-13.

**Status:** selesai.

### 2.3 Peringatan stok menipis hanya untuk internal

**Apa:** peringatan tampil di layar kasir, staf dapur, dan owner. Tidak ada endpoint publik yang mengembalikan angka stok.

**Kenapa:**
- **B** — Pemilik usaha memutuskan pelanggan tidak boleh tahu stok menipis; itu informasi internal yang bisa dimanfaatkan pesaing atau membuat pelanggan ragu.
- **T** — Karena frontend hanya memanggil backend dan semua endpoint ber-role, pelanggan tidak punya jalur. Tetapi ini juga berarti halaman menu publik (bila dibuat) hanya boleh menampilkan ketersediaan boolean, bukan `qty`.

**Dampak:** FS-13, FS-05.

**Status:** selesai.

---

## 3. Perubahan dari jawaban Radit & Fawwaz — **bukan jawaban mitra**

> Judul asli bagian ini adalah "Perubahan dari jawaban pemilik usaha". Itu **salah atribusi**: yang menetapkan pada 19–21 Nov adalah **Radit & Fawwaz** (Full-Stack, pemilik H-02), bukan mitra. Asumsi bisnis yang saya susun pun mereka tetapkan sebagai keputusan mereka.

### 3.1 Fitur tutup toko masuk MVP

**Apa:** ada sesi tutup toko harian; setelah ditutup, transaksi tanggal itu ditolak. Kasir **atau** owner boleh menutup.

**Kenapa:**
- **B** — "Penjualan telah berakhir" harus punya momen yang jelas, karena laporan harian dan pengolahan sisa ayam bergantung pada momen itu.
- **B** — Yang hadir saat toko tutup adalah kasir. Kalau harus owner setiap malam, fitur ini tidak akan dipakai dan penjualan tetap dicatat di luar sistem.
- **T** — Menolak transaksi setelah `closed` butuh status yang tersimpan, bukan sekadar tombol di UI.

**Dampak:** FS-06, FS-07, DS-07. Tabel `closing_sessions`.

**Status:** selesai.

### 3.2 Sisa ayam diolah jadi perkedel

**Apa:** perkedel punya stok sendiri di gudang; dua sumber bahan: potongan mentah saat pemutian, dan sisa matang saat tutup toko. **Keputusan Radit & Fawwaz, 21 Nov**, atas usulan saya.

**Kenapa:**
- **B** — PRD menegaskan sisa ayam tidak dibuang. Mengolahnya jadi perkedel berarti ada produk baru yang bisa dijual, jadi harus punya saldo.
- **A** — Versi pertama rancangan mencatat `alokasi_perkedel` **tanpa** menambah saldo, sehingga perkedel tidak pernah punya stok. Itu bertentangan dengan perkedel sebagai komponen paket.

**Dampak:** FS-06, DS-07. `v_perkedel_ratio` dipecah tiga angka mentah.

**Status:** selesai.

### 3.3 Transaksi salah input: kerugian ditanggung kasir

**Apa:** total dihitung sistem dan dikonfirmasi kasir sebelum bayar; bila tetap salah setelah dibayar, transaksi di-void, stok tidak kembali, kerugian ditanggung kasir, tanpa refund.

**Kenapa:**
- **B** — Radit & Fawwaz menetapkan bahwa kasir menanggung kerugian. **Bukan konfirmasi mitra** — masih terbuka sebagai Q3 untuk Mas Fawad. Rancangan hanya menerjemahkannya, tidak menilai.
- **T** — Stok tidak dipulihkan karena makanan sudah disiapkan dan tidak bisa dijual ulang.

**Dampak:** FS-07. `fn_void_transaction`, `loss_amount`, `loss_bearer`.

**Status:** selesai.

### 3.4 Pesanan ojol/COD batal = kerugian toko

**Apa:** pembatalan oleh kurir dicatat sebagai kerugian toko, bukan kerugian kasir. Stok tidak kembali. **Pembagian kasir/toko dan istilah "toko" adalah keputusan Radit & Fawwaz**, 21 Nov.

**Kenapa:**
- **B** — Membebankan pembatalan kurir ke kasir akan menyalahkan orang yang tidak bersalah, dan memicu konflik internal tim warung.
- **A** — Versi pertama menyimpulkan penanggung kerugian dari `channel`. Akibatnya void non-ojol dengan `charge_kasir=false` menghilangkan kerugian dari laporan.

**Dampak:** FS-07. `fn_cancel_ojol_order`, kolom `loss_bearer` eksplisit.

**Status:** selesai.

### 3.5 Rumus akurasi stock opname

**Apa:** `akurasi = 1 − (Σ|selisih| / Σstok sistem) × 100%`, target ≥ 95%.

**Kenapa:**
- **B** — **Rumus ini usulan saya yang ditetapkan Radit & Fawwaz, 21 Nov** (Fawwaz mendelegasikan pada 19 Nov). Bukan angka dari mitra. Rumus ini menghukum selisih **berdasarkan besarnya**, bukan jumlah baris yang salah: satu item selisih 40 potong tidak sama buruknya dengan 40 item selisih 1.
- **A** — Project Plan mewajibkan ≥ 95% tetapi tidak ada dokumen yang mendefinisikan rumusnya, sehingga DS tidak bisa mengklaim target tercapai.

**Dampak:** FS-09, DS-11.

**Status:** selesai.

### 3.6 Matriks hak akses per role

**Apa:** owner penuh; kasir melihat stok, membuat/membatalkan transaksi, dan tutup toko; staf dapur hanya persediaan. **Rincian per kemampuan ditetapkan Radit & Fawwaz**, 21 Nov.

**Kenapa:**
- **B** — Pemisahan tugas di warung: staf dapur tidak perlu tahu omzet, kasir tidak mengatur menu.
- **A** — Dua jawaban bertabrakan: "kasir hanya melihat stok" vs "kasir bisa tutup toko". Diselesaikan dengan jalur terkontrol: kasir hanya boleh **menulis** stok lewat `fn_close_store`, tidak lewat `POST /stock/*`.

**Dampak:** FS-05, FS-06, FS-09.

**Status:** selesai.

### 3.7 Menu bisa ditambah owner sendiri (CRUD)

**Apa:** menu, harga, dan paket bisa ditambah/diubah owner tanpa mengubah kode. Kategori `lainnya` menampung menu di luar daftar PRD (mis. nugget).

**Kenapa:**
- **B** — Menu warung berubah; memaksa deploy ulang untuk menambah satu lauk tidak realistis.
- **A** — Enum kategori yang saya karang tidak punya tempat untuk nugget; tanpa `lainnya`, menu baru harus mengubah tipe data.

**Dampak:** FS-06, DS-03.

**Status:** selesai.

---

## 3A. Perubahan lanjutan 21 November

### 3A.1 Pembatalan transaksi wajib beralasan dan tercatat di buku kas

**Apa:** baris transaksi yang sudah dibayar lalu dibatalkan **tetap ada** dengan seluruh jejaknya; ditambah kolom `cancel_reason_code` (enum) dan `cancel_reason` (narasi ≥5 karakter), keduanya wajib. Ditambah view `v_cancelled_transactions` sebagai buku kas pembatalan.

**Kenapa:**
- **B** — Kebutuhan pembukuan menyebutkan "catatan untuk pesanan yang sudah dibayar namun dibatalkan". Laporan harus bisa menjawab **kenapa**, bukan hanya **bahwa** pesanan dibatalkan. Teks bebas saja tidak bisa dijumlahkan; kode saja tidak cukup menjelaskan kasus nyata. Jadi disimpan dua-duanya.
- **B** — Penanggung kerugian diturunkan dari kode alasan (`salah_input` → kasir, sisanya → toko). Kalau kasir bebas memilih kode, ia bisa memakai `salah_input` untuk pembatalan kurir agar tanggungannya pindah ke toko.
- **T** — Ojol dipaksa `ojol_batal` oleh fungsi, bukan dikirim bebas, dengan alasan yang sama.
- **A** — Versi pertama hanya punya `cancel_reason` teks bebas tanpa panjang minimum, sehingga `"-"` lolos dan laporan tidak bisa dianalisis.

**Kode alasan:** `salah_input`, `pelanggan_batal`, `ojol_batal`, `stok_habis`, `lainnya`.

**Dampak:** FS-07, FS-08. Endpoint baru `GET /reports/cancellations`.

**Status:** selesai.

### 3A.2 Istilah "bundle" diganti "paket", `paket_mode` dihapus

**Apa:** `bundle_items` → `paket_items`, `bundle_product_id` → `paket_product_id`, `is_from_bundle` → `is_from_paket`, `v_bundle_availability` → `v_paket_availability`, `fn_bundle_availability` → `fn_paket_availability`, `GET /bundle-availability` → `GET /paket-availability`. Kolom dan enum `paket_mode` dihapus; constraint produk diganti `products_paket_unit` yang hanya menjaga `kategori='paket' ↔ unit='paket'`.

**Kenapa:**
- **B** — PRD, Project Plan, dan Mas Fawad semuanya menyebut **paket**. Kata "bundle" hanya muncul dari pembedaan yang sudah tidak ada setelah `package_rules` dihapus. Kalau dibiarkan, FS akan menulis `bundle` di kode sementara dokumen bisnis bilang `paket`.
- **T** — `paket_mode` tinggal satu nilai (`bundle`). Kolom dengan satu nilai hanya menambah hal yang harus dijaga konsisten. Penanda "ini paket" sudah ada di `kategori`, dan penanda "paket wajib punya resep" ditegakkan `fn_create_transaction`.
- **A** — Rename paling murah dilakukan sekarang karena belum ada kode; setelah migrasi ditulis, rename berarti migrasi tambahan.

**Dampak:** FS-02, FS-06, FS-07.

**Status:** selesai.

---

## 3B. Menjawab pertanyaan desain: kenapa resep paket berbentuk baris, bukan array

**Apa:** tidak ada perubahan struktur — ini catatan alasan.

**Kenapa baris (`paket_items`) dipilih daripada `uuid[]` / JSONB di `products`:**

| Kebutuhan | Baris | Array |
| --- | --- | --- |
| Jaga komponen merujuk produk valid | FK otomatis | manual, UUID hantu bisa lolos |
| Hitung ketersediaan paket | join biasa | `unnest` di setiap view dan fungsi |
| Ubah satu komponen | update 1 baris | tulis ulang seluruh array |
| `qty > 0` per komponen | `CHECK` | fungsi validasi sendiri |
| Cari paket yang memuat produk X | index pada `component_product_id` | GIN + query jauh lebih rumit |
| Bentuk data | simetris dengan `transaction_items` | berbeda dari struk |

Alasan terakhir yang menentukan: `transaction_items` sudah berbentuk baris. Kalau resep juga baris, `fn_create_transaction` cukup menyalin pola yang sama — dari resep ke struk. Kalau resep berbentuk array, fungsi itu harus membongkar dua bentuk data yang berbeda.

Array akan lebih baik hanya jika komponen tidak pernah di-query terpisah dan tidak perlu dijaga integritasnya. Di sini tiga hal memaksa komponen dibaca terpisah: hitung ketersediaan, potong stok, dan analisis komposisi paket oleh DS.

**Status:** tidak ada perubahan kode.

---

## 3C. Revisi-01 Kelas A — aturan bisnis yang dilanggar

Review H-02 (Revisi-01, 21 Nov) menemukan hal yang lolos dari audit saya sendiri. Yang diperbaiki:

| Butir | Masalah | Perbaikan |
| --- | --- | --- |
| **R1** | Supabase memberi `EXECUTE` ke `anon`/`authenticated` untuk semua fungsi di `public`, dan PostgREST mengeksposnya di `/rest/v1/rpc/`. Karena `security definer`, RLS terlewati — matriks hak akses §9.2 hilang seluruhnya | Blok `revoke execute` + `grant to service_role` + `alter default privileges` di §7 pembuka |
| **R2** | `v_paket_availability` **tidak akan compile**: `case … then 'etalase' else 'gudang' end` tanpa cast → tidak ada operator `stock_location = text`. Juga `min()` melewati NULL, dan `where pp.is_active` membuang komponen nonaktif alih-alih menjadikan paket tidak tersedia | View ditulis ulang: `coalesce`, `bool_and`, `fn_sales_location()`. Nama kolom diseragamkan jadi `komponen_penghambat` |
| **R5** | Kasir bebas memilih `reason_code`. Cukup pilih `pelanggan_batal`, kerugiannya pindah ke toko — keputusan "kerugian ditanggung kasir" hilang | Kasir **hanya** boleh `salah_input`; kode lain owner. Ditegakkan di fungsi lewat `profiles.role`. Ojol dipaksa `ojol_batal` **dan** wajib `channel = 'ojol'` |
| **K1** | Contoh request API masih mengirim `pieces` (kasir memilih komponen paket) dan tidak mengirim `total_confirm` — bertentangan dengan jawaban M2 | Contoh ditulis ulang: paket hanya `{product_id, qty}`, plus `client_ref` dan `total_confirm` |
| **K2** | `closing_session_id` untuk `produksi_perkedel`: "wajib" di §5.4 dan §5.11, "opsional" di §5.4.1. A7 juga usang | Diseragamkan **opsional** (jalur pagi = null). A7 ditulis ulang |
| **R4** | QR `pending` berstatus `draft` menggantung selamanya: stok hilang, tidak masuk omzet, tidak bisa di-void | `fn_settle_payment` (§7.2.5): `paid` → `confirmed`; `failed` → kasir wajib pilih ganti tunai atau void. `fn_void_transaction` menerima `draft` |
| **R3** | `fn_close_store` menolak `STORE_NOT_OPEN`, padahal buka toko tidak wajib (H31) | Fungsi membuat sesinya sendiri bila belum ada |
| **R8** | `system_qty` basi karena penjualan tetap jalan; lock tidak menyesuaikan saldo | Opname ditolak saat toko `open` (`STORE_OPEN`); lock menulis `koreksi` per selisih; akurasi per kategori + `nullif` |
| **K7** | `loss_bearer` pakai `text` + check, padahal semua himpunan tertutup lain enum | Jadi enum `loss_bearer ('kasir','toko')` |

**Catatan R5:** kasir kini tidak bisa membereskan pembatalan non-`salah_input` saat owner tidak di tempat. Itu konsekuensi yang disadari; jalur usulan (`POST /transactions/:id/void-request`) dicatat sebagai C7 di `open-questions`.

## 3D. Revisi-01 Kelas B — alur bisnis yang macet saat demo

| Butir | Masalah | Perbaikan |
| --- | --- | --- |
| **A1** | Access token Supabase 1 jam, shift kasir ±12 jam → logout di tengah jualan | `POST /auth/refresh` + interceptor Axios |
| **A2** | `is_active = false` hanya mencegah login; token lama tetap sah | Middleware backend cek `profiles.is_active` di setiap request |
| **A3** | Kolom/entity ada tapi endpoint tidak: chat log, daftar ulasan, hasil opname, `loss_settled_at` | `GET /chat-logs`, `GET /reviews`, `GET /opname/:id`, `PATCH /loss-settled` |
| **A5** | `SUPABASE_READONLY_KEY` **tidak ada** di Supabase — env DS menuntut variabel yang mustahil diisi | Role `ds_reader`/`ds_writer` + `DS_DATABASE_URL`; `.env.example` DS diganti |
| **A6** | RLS policy baca `profiles` tidak pernah dievaluasi (backend pakai `service_role`) | Policy dihapus; RLS tanpa policy lebih mudah diaudit |
| **D4** | `is_dummy` diekspos di view tapi tidak ada aturan filter default | `/reports/*` memfilter `is_dummy = false`; `include_dummy=true` hanya owner |
| **O4** | Nugget dibekukan dan digoreng, tapi kategori `lainnya` memaksanya ke `gudang` sehingga tidak bisa lewat `goreng` | Dicatat sebagai keputusan terbuka, bukan dikarang. Perubahan kategori produk berjejak kini ditolak |

**Tidak dikerjakan (Kelas C):** K3 (teks A5), K4 (penomoran — sudah ikut beres saat renumber), K5 (nama kolom — sudah ikut), K6 (`/packages` → `/paket`, sudah), K7-enum (sudah). Sisanya kosmetik dan tidak menahan migrasi.

## 3E. Yang tidak saya putuskan sendiri

| # | Keputusan | Pemilik |
| --- | --- | --- |
| Q1 | Komposisi final Paket Besar untuk demo | Ketua |
| Q2 | Seed di project terpisah atau satu DB | Ketua + FS + DS |
| Q3/D2 | Apakah stok selalu tidak kembali saat void | Ketua → Mas Fawad |
| O1 | Siapa boleh mencatat goreng | FS + Mas Fawad |
| O4 | Kategori nugget | FS + Mas Fawad |
| C7 | Jalur persetujuan void oleh owner dari HP | Ketua + FS |

Semua tercatat di `docs/open-questions.md` §5.

---

## 4. Bug dan kontradiksi yang ditemukan saat audit

Bagian ini mencatat kesalahan **saya sendiri** yang ditemukan reviewer independen, bukan permintaan baru. Diurutkan dari yang paling merusak.

### 4.1 `fn_move_stock` tidak punya parameter yang diwajibkan constraint

**Apa:** tanda tangan fungsi hanya punya `product_id, type, qty, from, to, actor, note` — tanpa `transaction_id`, `closing_session_id`, `opname_session_id`.

**Kenapa diperbaiki (A):** `constraint stock_movements_shape` mewajibkan `transaction_id` untuk `jual` dan `closing_session_id` untuk `sisa_ke_perkedel`/`produksi_perkedel`. Artinya `fn_create_transaction` dan `fn_close_store` **gagal di runtime** walaupun logikanya benar. Bug ini tidak akan muncul sampai FS menulis migrasi lalu mengetes tutup toko.

**Dampak:** FS-02, FS-06.

**Status:** selesai — parameter sesi ditambahkan, validasinya dinaikkan ke langkah 2 agar gagal sebelum menyentuh saldo.

### 4.2 DDL ringkas tidak sinkron dengan tabel detail

**Apa:** contoh `create table stock_movements` di §6 tidak memuat `closing_session_id`, dan constraint-nya tidak punya cabang `sisa_ke_perkedel`/`produksi_perkedel`.

**Kenapa diperbaiki (A):** Kalau FS menyalin §6 ke `0007_stock.sql`, tutup toko tidak akan bisa jalan karena constraint, bukan karena logika. Dua sumber kebenaran untuk hal yang sama adalah resep bug.

**Dampak:** FS-02.

**Status:** selesai — DDL disamakan dan diberi catatan peringatan untuk FS.

### 4.3 Opname tidak menghitung produk yang belum pernah bergerak

**Apa:** baris `stock_balances` dibuat *lazily* saat ada movement pertama.

**Kenapa diperbaiki (A):** `fn_open_opname` menyalin baris yang ada. Produk yang belum pernah bergerak **tidak ikut terhitung**, jadi selisihnya tidak pernah terdeteksi — padahal justru itu tujuan opname.

**Dampak:** FS-02, FS-09.

**Status:** selesai — semua kombinasi produk × lokasi dibuat di muka dengan saldo 0 lewat trigger.

### 4.4 Siklus perkedel tidak bisa dimulai

**Apa:** satu-satunya penambah saldo perkedel adalah `produksi_perkedel` yang wajib `closing_session_id` dan hanya lewat tutup toko.

**Kenapa diperbaiki (A):** Dua akibat nyata. Pertama, perkedel = 0 sampai tutup toko pertama, sehingga **Paket Besar tidak bisa dijual di hari pertama** — kegagalan demo. Kedua, aturan yang **ditetapkan Radit & Fawwaz** menyebut pengolahan bisa dilakukan pagi, sementara hak akses membuat staf dapur tidak boleh tutup toko — jadi tidak ada yang bisa mencatatnya.

**Dampak:** FS-06, DS-07.

**Status:** selesai — `produksi_perkedel` tidak lagi wajib sesi, plus endpoint `POST /stock/perkedel-production` untuk staf dapur.

### 4.5 Kasir tidak bisa menutup toko saat sisa fisik > saldo sistem

**Apa:** `fn_close_store` mewajibkan saldo etalase mencukupi, dan `fn_move_stock` membatalkan seluruh aksi bila kurang.

**Kenapa diperbaiki (A):** "Fisik lebih banyak dari sistem" adalah kondisi **normal** — satu penjualan luput dicatat. Menolak berarti kasir tidak bisa menutup toko pada jam 20.00, dan satu-satunya jalan keluar adalah owner yang mungkin sudah pulang. Itu kegagalan operasional, bukan validasi berguna.

**Dampak:** FS-06.

**Status:** selesai — selisih dicatat sebagai `koreksi` beralasan lalu penutupan lanjut, selisih dikembalikan sebagai `warnings[]`.

### 4.6 Paket "pilihan" tanpa batas atas komposisi

**Apa:** `package_rules` hanya punya `min_pieces`, tidak ada batas atas, dan baris anak tidak punya `unit_price` yang jelas.

**Kenapa diperbaiki (A):** Kasir bisa mengirim 1 Paket Besar + 10 potongan anak dengan harga paket tetap — stok bocor dan `TOTAL_MISMATCH` tidak menangkapnya karena total dihitung dari database. Lebih parah: aturan PRD "2 **potongan besar** berbeda" tidak bisa ditegakkan karena skema tidak punya atribut ukuran potongan, jadi Sayap ikut lolos.

**Dampak:** FS-07, DS-03.

**Status:** selesai — tabel `package_rules` dan `paket_mode='pilihan'` **dihapus**. Semua paket memakai resep tetap.

### 4.7 Transaksi QR `pending` masuk omzet

**Apa:** transaksi QR diberi `status='confirmed'` walaupun uang belum masuk.

**Kenapa diperbaiki (A):** Dashboard akan melaporkan pendapatan yang tidak pernah diterima toko. Selain itu tidak ada endpoint untuk mengubah `payment_status`, jadi status tidak akan pernah berubah dari `pending`.

**Dampak:** FS-07, FS-15.

**Status:** selesai — QR pending berstatus `draft` (tidak masuk omzet) sampai dilunasi lewat `PATCH /transactions/:id/payment`.

### 4.8 Endpoint yang hilang dan akan menggagalkan demo

| Endpoint | Kalau tidak ada |
| --- | --- |
| `POST /users` | Tidak ada cara membuat akun; demo tidak bisa login sebagai kasir/staf dapur, dan `kasir_id`/`created_by` tidak punya nilai sah |
| `PUT /stock/thresholds` | `min_stock` tidak punya jalur tulis; `is_below_min` selalu false, skenario uji "peringatan stok tampil" gagal |
| `POST /store/reopen` | Buka ulang setelah tutup tidak punya jalur (sekarang ditangani sesi `session_no`) |

**Status:** selesai — ketiganya ditambahkan ke kontrak API.

### 4.9 `v_paket_availability` tidak memfilter komponen nonaktif

**Apa:** view tidak memfilter `pp.is_active`, padahal transaksi menolaknya.

**Kenapa diperbaiki (A):** Kasir melihat `available: 5`, lalu ditolak `VALIDATION_ERROR` saat menekan bayar. Konsistensi antara tampilan dan keputusan wajib.

**Status:** selesai.

### 4.10 Kontradiksi kecil yang dibersihkan

| Masalah | Perbaikan |
| --- | --- |
| Alasan void 10 karakter di satu tempat, 5 di tiga tempat | Disatukan jadi 5, divalidasi di Joi saja |
| Hak koreksi opname masih ditulis "menunggu keputusan" padahal sudah owner-only | Ditegaskan owner-only |
| `reviews.text` memakai nama kolom sama dengan tipe | Diganti `reviews.isi` |
| Tidak ada constraint `kategori='paket' → unit='paket'` | Constraint ditambahkan |
| Rujukan langkah `fn_create_transaction` salah sasaran | Dibetulkan (langkah 6 dan 10) |
| Rujukan silang §5.x bergeser setelah tabel ditambah | Dibereskan |
| `is_dummy` hanya ada di satu view analitik | Ditambahkan ke semua view analitik |

**Status:** selesai semua.

---

## 5. Keputusan desain yang saya ambil sendiri

Semua butir di bawah **tidak ada di PRD, Project Plan, atau system design**. Saya memutuskan agar rancangan bisa jalan; penggantinya tercatat di `docs/open-questions.md` dengan kode H.

| # | Keputusan | Alasan |
| --- | --- | --- |
| H2 | Nama lokasi ketiga `gudang` | Dokumen hanya menyebut "satu tahap", tidak pernah menamainya |
| H3 | Tipe `masuk_freezer` di-rename `masuk` | Tipe yang sama dipakai untuk barang masuk ke gudang; nama lama menyesatkan |
| H5 | Stok selalu dalam satuan jual (`potong`/`porsi`/`buah`), konversi kg/ekor di luar database | Database tidak boleh menyimpan dua satuan untuk produk yang sama |
| H6 | Baris saldo dibuat di muka | Perbaikan bug §4.3 |
| H7 | `min_stock` nullable; `null` = belum ditetapkan, `0` = ambang sah | `0` berarti "ingatkan saat habis", jadi tidak boleh dipakai sebagai sentinel |
| H8 | Hapus produk fisik bila tanpa jejak, `409` bila ada jejak | Uji CRUD Project Plan mengetik "hapus"; ledger tidak boleh menjadi yatim |
| H26 | Batas qty per baris 1–99 | Pesanan UMKM tidak realistis melebihi itu dalam satu baris |
| H30 | Lokasi diturunkan dari kategori, bukan kolom `storage_location` | Satu kolom skalar tidak bisa menyatakan "ayam ada di freezer **dan** etalase" |
| H31 | Buka toko tidak wajib sebelum transaksi; hanya `closed` yang memblokir | Memaksa buka toko membuat kasir tidak bisa berjualan hanya karena lupa menekan tombol |
| H32 | Stok awal produk baru = 0 | Menu baru belum punya stok sampai dihitung; wajib disebut di UI dan README |
| H33 | Nama produk di laporan mengikuti data master | MVP tidak mencetak ulang struk lama |
| H34 | `produksi_perkedel` boleh tanpa sesi tutup | Perbaikan bug §4.4 |
| H35 | Nasi dilacak per `porsi` | Lebih mudah dihitung kasir daripada kg |
| H37 | Tutup toko auto-koreksi bila sisa fisik > saldo | Perbaikan bug §4.5 |
| H38 | QR pending berstatus `draft` | Perbaikan bug §4.7 |
| H39 | Akun dibuat owner lewat `POST /users` | Perbaikan §4.8 |

---

## 6. Tabel dan view: daftar lengkap

### Tabel (14)

`profiles`, `products`, `stock_balances`, `stock_thresholds`, `stock_movements`, `transactions`, `transaction_items`, `paket_items`, `closing_sessions`, `opname_sessions`, `opname_items`, `chat_logs`, `reviews`, `stock_forecasts`.

Dari 12 tabel di system design: **3 ditambah**, **1 dihapus**, sehingga menjadi 14.

### View (9)

`v_daily_sales`, `v_hourly_sales`, `v_hourly_frying`, `v_perkedel_ratio`, `v_stock_current`, `v_paket_availability`, `v_daily_losses`, `v_cancelled_transactions`, `v_stock_reconciliation`.

Aturan yang mengikat semua view penjualan: **hanya menghitung transaksi `status = 'confirmed'`**, dan **wajib mengekspos `is_dummy`** agar data seed bisa dipisahkan.

---

## 7. Yang masih terbuka

Hanya **nilai angka** dari Mas Fawad. Tidak satu pun memblokir migrasi FS-02, karena strukturnya sudah siap diisi setelah tabel dibuat.

| Yang dibutuhkan | Dipakai untuk |
| --- | --- |
| Harga jual lengkap | Seed `products` |
| `min_stock` per produk per lokasi | Isi awal `stock_thresholds`; tanpa ini peringatan tidak berbunyi |
| Rasio potong per ekor | Seed DS-03 dan invariant `masuk + alokasi = total potong` |

Satu hal yang perlu keputusan ketua, bukan Mas Fawad: **"Paket Besar" punya tiga komposisi berbeda di tiga dokumen** (PRD: 2 potongan besar bebas; contoh dari Fawwaz saat menjawab pertanyaan saya: 1 Dada + 2 Minuman + 1 Es Krim; contoh di dokumen: Dada ×2 + Es Teh ×2 + Perkedel ×2). Mana yang jadi produk demo harus dipilih sebelum seed dibuat.

---

## 8. File yang berubah di sesi ini

| File | Perubahan |
| --- | --- |
| `docs/database-schema.md` | Dokumen baru: 14 tabel, 9 view, 6 fungsi, matriks hak akses, keputusan asumsi |
| `docs/system-design.md` | Skema database diperbarui, endpoint ditambah, alur void/ojol/tutup toko, kode error baru |
| `docs/PRD.md` | Tabel aturan bisnis 19 Nov, penunjuk ke `open-questions.md` |
| `docs/open-questions.md` | Dokumen baru: 9 pertanyaan Mas Fawad, 5 keputusan tim, 41 asumsi |
| `docs/CHANGELOG.md` | 10 baris ringkasan |
| `README.md` | Dua baris dokumen baru di tabel |
| `docs/session-changes.md` | Dokumen ini |
| `docs/pdf/` | Versi PDF: system design, rancangan database, catatan perubahan ini |
