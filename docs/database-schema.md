# Rancangan Database — POS & Stok Madani Fried Chicken (A26-CS177)

19 Nov 2026 · Draf H-02 · pemilik: FS (Fawwaz, Raditya) · pemeriksa: DS (Abdur, Anggun)

Status: **tersepakati dan menjadi migrasi** (`backend/supabase/migrations/`, sumber kebenaran database — daftar file dan isinya di tabel §6). Draft ini memperinci bagian "Skema database" di `docs/system-design.md` menjadi bentuk SQL; persetujuan FS + DS terjadi lewat review migrasi 0001–0012 (rilis v0.1.0, 26 Nov). Setiap perubahan skema selanjutnya wajib file migrasi baru — file yang sudah ter-merge immutable.

Database: **Supabase (PostgreSQL 15)**, satu schema `public`, semua waktu `timestamptz` dan ditampilkan dalam WIB (`Asia/Jakarta`).

---

## 1. Analisis dokumen Project Plan

Sumber yang dibaca: `[Asah 2026] Project Plan Template.docx` (Project Plan tim A26-CS177), dibandingkan dengan `docs/PRD.md` dan `docs/system-design.md`.

### 1.1 Temuan yang mengubah atau memperjelas skema

| Temuan di Project Plan | Dampak ke database |
| --- | --- |
| Indikator keberhasilan stock opname: akurasi **≥ 95%** | Selisih per item harus tersimpan dan bisa dihitung, bukan hanya angka akhir. Butuh `opname_items.system_qty`, `physical_qty`, dan `diff`. |
| Manajemen stok gudang diuji dengan **Create, Read, Update, Delete** bahan baku | `products` tidak boleh di-*hard delete* kalau sudah punya riwayat ledger. Perlu `is_active` (soft delete) + penolakan hapus saat ada FK. |
| Payment gateway QR: "QR dibuat sesuai nominal dan **status pembayaran diperbarui**" | `transactions` butuh status pembayaran, referensi QR, dan waktu bayar. Draft system design belum punya kolom ini. |
| Chatbot: 4 intent + guardrail Out-of-Scope + fallback SLM | `chat_logs.source` harus bisa membedakan `database`, `rag`, `fallback`, `out_of_scope`, dan `keluhan`. |
| Sentiment analysis ditampilkan di dasbor owner | `reviews` butuh pencatat (`created_by`) dan penanda data dummy agar tidak tercampur data asli. |
| Risiko "pencatatan sementara melalui spreadsheet" | Tidak perlu tabel baru, tetapi ledger `stock_movements` harus bisa diekspor apa adanya (tanpa join wajib). |
| Belanja ayam **50 kg setiap 2–3 hari**, sementara transaksi dihitung per potong | Satuan stok = `potong`; konversi kg → potong dilakukan di luar database. Ini konfirmasi pertanyaan terbuka PRD. |
| Alur kerja: backend satu-satunya yang menyimpan "riwayat layanan AI secara persisten" | `chat_logs` dan `reviews` adalah tabel backend-only, tidak dibaca langsung frontend. |
| Menu **paket** berkomposisi tetap, mis. Paket Besar Dada Atas = Nasi ×1 + Dada Atas ×1, Mix Platter = French fries + sosis + nugget (resep lengkap di `data-dictionary.md` §2B); stok berkurang sesuai komposisi dan paket tidak bisa dipesan jika salah satu komponen kurang | Butuh tabel resep `paket_items` (bukan sekadar aturan pilihan), perhitungan ketersediaan turunan, dan penjagaan stok di fungsi transaksi. Lihat §5.8 dan §7.2. |

### 1.1.1 Catatan tentang mockup Figma

Tautan Figma `Capstone-Project-Madani` (node `126-2`) **tidak bisa dibaca otomatis**: halaman Figma adalah aplikasi web yang memerlukan sesi login, dan embed publiknya dialihkan ke halaman interstitial. Thumbnail publik hanya menampilkan palet warna (merah, putih, kuning) dan tata letak kasar layar, tanpa label field.

Karena itu rancangan ini **tidak** diturunkan dari Figma. Yang bisa dikonfirmasi dari thumbnail hanya bahwa desainnya mobile-first dan memakai tiga warna brand — tidak mengubah skema. Penyelarasan nama field, label menu, dan kategori produk menunggu mockup H-08 dari FS (FS-03); kalau mockup memakai nama kategori atau status yang berbeda, `product_category` dan `product_unit` yang disesuaikan, bukan strukturnya.


### 1.2 Hal yang masih terbuka dan memblokir kolom tertentu

| Pertanyaan | Memengaruhi |
| --- | --- |
| Komposisi Paket Besar | **Diputuskan 25 Nov:** mengikuti poster/brosur menu, resep di `data-dictionary.md` §2B (open-questions Q1) |
| Batas minimum stok: per item saja atau per item **per lokasi**? | **Diputuskan:** per lokasi, tabel `stock_thresholds` (§5.3.1). Nilai angkanya masih menunggu Mas Fawad |
| Apakah stok nasi dilacak (porsi/kg)? | **Diputuskan:** per `porsi` di `gudang` (§12) |
| Siapa yang boleh mengoreksi angka stock opname | **Diputuskan:** hanya owner (`fn_correct_stock`) |
| Apakah pesanan ShopeeFood/Grab/Gojek masuk lewat kasir yang sama | **Diputuskan:** satu kanal `ojol`; platform dicatat di `note` |
| Apakah perkedel punya stok bahan sendiri atau langsung produk jadi | **Diputuskan:** perkedel punya stok sendiri di gudang; dua sumber bahan (§5.4.1) |

---

## 2. Prinsip desain

1. **Saldo tidak pernah dihitung ulang dari ledger saat runtime.** `stock_balances` menyimpan saldo terkini; `stock_movements` adalah ledger append-only. Keduanya ditulis dalam satu transaksi database.
2. **Stok tidak boleh negatif** dijaga di database (`CHECK qty >= 0`), bukan di frontend.
3. **Semua perubahan stok lewat fungsi Postgres** (`security definer`), sehingga aturan ledger + saldo tidak bisa dilewati walaupun ada bug di backend.
4. **Harga disimpan sebagai snapshot** di `transaction_items.unit_price`, jadi mengubah harga produk tidak mengubah laporan lama.
5. **Data dummy dapat dipisahkan** dari data asli lewat `is_dummy` di tabel yang menyimpan kejadian (transaksi, movement, ulasan).
6. **Frontend tidak pernah membaca tabel.** RLS aktif, backend memakai service key (keputusan D2).

---

## 3. Diagram relasi

```mermaid
erDiagram
    profiles ||--o{ transactions : kasir
    profiles ||--o{ stock_movements : pencatat
    profiles ||--o{ chat_logs : penanya
    profiles ||--o{ opname_sessions : pembuka
    products ||--o{ stock_balances : saldo
    products ||--o{ stock_movements : ledger
    products ||--o{ transaction_items : item
    products ||--o{ stock_forecasts : prediksi
    products ||--o{ paket_items : resep_paket
    products ||--o{ paket_items : komponen
    transactions ||--o{ transaction_items : berisi
    transactions ||--o{ stock_movements : memotong
    opname_sessions ||--o{ opname_items : menyalin
    opname_sessions ||--o{ stock_movements : koreksi
    closing_sessions ||--o{ stock_movements : sisa_dan_perkedel
    profiles ||--o{ closing_sessions : membuka_menutup
```

---

## 4. Domain nilai (enum)

Enum dipakai untuk himpunan nilai tertutup. Menambah nilai memakai `alter type ... add value`, bukan mengubah tipe kolom.

```sql
create extension if not exists pgcrypto;

create type user_role          as enum ('staf_dapur', 'kasir', 'owner');
create type product_category   as enum ('potongan_ayam', 'paket', 'nasi', 'perkedel', 'minuman', 'es_krim', 'lainnya');
create type product_unit       as enum ('potong', 'porsi', 'buah', 'gelas', 'botol', 'paket');
create type stock_location     as enum ('freezer', 'etalase', 'gudang');
create type movement_type      as enum ('masuk', 'goreng', 'jual', 'alokasi_perkedel', 'sisa_ke_perkedel', 'produksi_perkedel', 'koreksi');
create type transaction_channel as enum ('offline', 'whatsapp', 'ojol');
create type payment_method     as enum ('tunai', 'qr');
create type payment_status     as enum ('pending', 'paid', 'failed');
create type transaction_status as enum ('draft', 'confirmed', 'cancelled');
create type cancel_reason_code as enum ('salah_input', 'pelanggan_batal', 'ojol_batal', 'stok_habis', 'lainnya');
create type loss_bearer      as enum ('kasir', 'toko');
create type closing_status     as enum ('open', 'closed');
create type opname_status      as enum ('draft', 'locked');
create type chat_source        as enum ('database', 'rag', 'fallback', 'out_of_scope', 'keluhan');
create type sentiment_label    as enum ('positif', 'negatif');
```

Catatan `stock_location`: `gudang` dipakai semua kategori kecuali `potongan_ayam`; ayam hanya di `freezer` dan `etalase`.

Catatan `product_category`: `lainnya` dipakai untuk menu yang tidak masuk kategori lain, mis. **nugget** atau lauk tambahan. Kategori menentukan lokasi penyimpanan dan tampilan di layar kasir — bukan aturan bisnis yang kaku — sehingga owner bisa menambah menu baru tanpa mengubah enum. Kalau kategori baru dibutuhkan sering, pertimbangkan memindahkannya ke tabel `categories` (lihat §12 poin 9).

---

## 5. Tabel

### 5.1 `profiles`

Satu baris per pengguna, terhubung ke Supabase Auth. Role disimpan di sini, bukan di token frontend.

| Kolom | Tipe | Constraint | Keterangan |
| --- | --- | --- | --- |
| `id` | `uuid` | PK, FK → `auth.users(id)` on delete cascade | sama dengan `auth.users.id` |
| `nama` | `text` | not null, check panjang 1–80 | nama tampilan |
| `role` | `user_role` | not null | `staf_dapur`, `kasir`, `owner` |
| `is_active` | `boolean` | not null default true | user nonaktif tidak boleh login |
| `created_at` | `timestamptz` | not null default now() | |
| `updated_at` | `timestamptz` | not null default now() | |

Index: `profiles(role) where is_active`.

### 5.2 `products`

Menu dan bahan yang punya saldo. Harga jual ada di sini; batas minimum **tidak**, karena ayam punya ambang berbeda per lokasi (§5.3.1).

| Kolom | Tipe | Constraint | Keterangan |
| --- | --- | --- | --- |
| `id` | `uuid` | PK default `gen_random_uuid()` | |
| `nama` | `text` | not null | mis. "Paha Atas", "Paket Besar Dada Atas"; unik hanya di antara produk aktif |
| `kategori` | `product_category` | not null | **satu-satunya penentu lokasi penyimpanan dan penanda paket** (lihat catatan di bawah) |
| `unit` | `product_unit` | not null | `potong` untuk ayam, `botol`/`gelas` untuk minuman, `porsi` untuk nasi, `paket` untuk menu paket |
| `harga` | `numeric(12,2)` | not null, check `>= 0` | harga jual satuan |
| `is_active` | `boolean` | not null default true | produk nonaktif tidak muncul di kasir |
| `track_stock` | `boolean` | not null default true | `false` = dijual tanpa saldo fisik (minuman racikan, saus): tidak dipotong stok dan tidak menulis baris `jual` |
| `created_at` | `timestamptz` | not null default now() | |
| `updated_at` | `timestamptz` | not null default now() | |

```sql
constraint products_paket_unit check (
  (kategori = 'paket'     and unit = 'paket')
  or (kategori <> 'paket' and unit <> 'paket')
)
```

**`track_stock = false` untuk produk tanpa saldo fisik (keputusan F2).** Minuman racikan dan saus dibuat saat dipesan, jadi tidak punya saldo: tidak dibuatkan baris `stock_balances`/`stock_thresholds`, tidak muncul di `v_stock_current`, dan tidak menulis movement `jual`. `fn_create_transaction` (§7.2) melewati produk ini saat cek ketersediaan dan pemotongan, `fn_move_stock` (§7.1) menolak movement apa pun, dan `PUT /stock/thresholds` menolak produk `track_stock = false` karena tidak punya baris `stock_thresholds`. Kemasan dan es krim tetap `track_stock = true` karena punya saldo gudang. Daftar lengkap per produk ada di `data-dictionary.md` §2. `v_stock_current` tetap hanya memuat produk ber-saldo; endpoint `/internal/stock-summary` mengirim **semua produk aktif selain paket** di `items`, dengan `qty = null` untuk produk `track_stock = false` (paket hanya lewat `paket_availability`), supaya chatbot bisa membedakan "terdaftar tapi stok tidak dicatat" dari "belum terdaftar" (lihat kontrak API di `system-design.md`).

**Tidak ada kolom `paket_mode`.** Sebelumnya kolom itu membedakan paket berkomposisi tetap dari paket yang dipilih kasir. Setelah `package_rules` dihapus (§5.7), pembedaan itu tidak ada lagi: **semua paket berkomposisi tetap**. Kolom dengan satu nilai hanya menambah hal yang harus dijaga konsisten, jadi dihapus. Penanda "ini paket" cukup `kategori = 'paket'`, dan penanda "paket ini punya resep" ditegakkan `fn_create_transaction` (§7.2) yang menolak paket tanpa baris resep.

Index: `products(kategori) where is_active`; unique parsial `products(lower(nama)) where is_active` — nama unik hanya di antara produk aktif, sehingga produk lama yang dinonaktifkan tidak memblokir nama yang dipakai ulang.

**Lokasi diturunkan dari kategori, bukan disimpan sebagai kolom.** `potongan_ayam` → `freezer` + `etalase`; kategori lain → `gudang`. Satu kolom skalar tidak bisa menyatakan "ayam ada di dua lokasi", jadi menambah `storage_location` justru menciptakan sumber kebenaran kedua yang bisa bertentangan dengan trigger saldo dan cek di `fn_move_stock`. Kalau nanti sebuah menu perlu lokasi jual khusus (pasca-MVP), tambahkan `sales_location` yang **hanya** menimpa lokasi jual — bukan lokasi penyimpanan.

**Nugget, French fries, dan sosis: alur satu tahap `gudang` (usulan FS, diputuskan ketua 28 Nov di `open-questions` O4; lauk digoreng saat dibutuhkan).** Ketiganya tetap `kategori = 'lainnya'` dengan `track_stock = true`, jadi hanya punya lokasi `gudang`: barang masuk dicatat `masuk`, penjualan memotong `gudang`. Penggorengan **tidak** dicatat sebagai movement, sama seperti memasak nasi, karena tipe `goreng` khusus alur ayam `freezer → etalase` yang dipakai analisis jam sibuk goreng (`v_hourly_frying`). Konsekuensinya, kalau toko menyimpan lauk **sudah digoreng di etalase**, saldo `gudang` akan lebih besar dari fisik; itu butuh tahap kedua dan dibahas pasca-MVP sebagai kategori baru — jangan dipindah ke `potongan_ayam`, karena akan merusak arti lokasi dan mencampur EDA jam sibuk ayam dengan lauk.

**Perubahan kategori atau `track_stock` ditolak bila produk sudah punya jejak.** Trigger saldo (§9.3) berjalan pada `after update of kategori, track_stock`. Kalau produk sudah punya baris `stock_movements`/`transaction_items`, perubahan itu ditolak `PRODUCT_HAS_HISTORY` — mengubah kategori memindahkan lokasi saldo, dan mengubah `track_stock` mengharuskan baris saldo ditambah/dihapus, keduanya membingungkan opname dan riwayat kalau produk sudah bergerak. Untuk produk yang belum punya jejak: `false → true` membuat baris `stock_balances`/`stock_thresholds`, dan `true → false` menghapus baris saldo serta ambang produk itu.

**Tidak ada `min_stock` di sini.** Ambang peringatan disimpan per lokasi di §5.3.1, karena "menipis" di freezer (perlu goreng lagi) dan di etalase (perlu goreng batch baru) adalah dua hal berbeda.

Aturan: `kategori = 'paket'` tidak punya saldo sendiri — stoknya berasal dari item komponen (lihat §5.7 dan §5.8).

### 5.3 `stock_balances`

Saldo terkini per produk per lokasi. Hanya boleh diubah oleh fungsi (§7).

| Kolom | Tipe | Constraint | Keterangan |
| --- | --- | --- | --- |
| `product_id` | `uuid` | FK → `products(id)` **on delete cascade** | ikut terhapus bersama produk; bukan jejak audit |
| `location` | `stock_location` | | |
| `qty` | `integer` | not null default 0, **check `qty >= 0`** | aturan bisnis "stok tidak boleh negatif" |
| `updated_at` | `timestamptz` | not null default now() | |

PK: `(product_id, location)`.
Index tambahan: `stock_balances(location)` untuk layar kasir (`GET /stock?location=etalase`).

### 5.3.1 `stock_thresholds`

Batas peringatan stok menipis **per produk per lokasi**. Satu tabel kecil, satu alasan: "menipis" di freezer dan di etalase adalah dua kejadian bisnis berbeda. Freezer menipis berarti *perlu goreng lagi*; etalase menipis berarti *perlu goreng batch baru sekarang*. Satu angka di `products` tidak bisa mewakili keduanya, dan memaksakannya membuat `v_stock_current` memberi peringatan yang salah arti.

| Kolom | Tipe | Constraint | Keterangan |
| --- | --- | --- | --- |
| `product_id` | `uuid` | FK → `products(id)` **on delete cascade** | |
| `location` | `stock_location` | | |
| `min_stock` | `integer` | **null**, check `>= 0` | `null` = belum ditetapkan (tidak pernah ditandai menipis); `0` = ambang sah "ingatkan saat habis" |
| `updated_at` | `timestamptz` | not null default now() | |

PK: `(product_id, location)`, dibuat di muka bersama `stock_balances` (§9.3) dengan `min_stock = null`.

`null` dipakai sebagai "belum ada ambang", **bukan** `0`. `0` adalah nilai yang sah secara bisnis ("beri tahu saya saat barang habis"), jadi memakainya sebagai sentinel mencampur dua arti berbeda ke dalam satu angka.

Nilai ambang diisi owner lewat `PUT /stock/thresholds` setelah Mas Fawad memberi angkanya; sebelum itu semua baris tetap `null` dan FS-13 tidak memblokir apa pun.

**Tanpa endpoint itu, fitur ini mati.** `is_below_min` mensyaratkan `min_stock is not null`, jadi kalau tidak ada jalur tulis, peringatan tidak akan pernah berbunyi dan skenario uji PRD "kurangi stok di bawah batas → peringatan tampil" gagal di demo. Endpoint ini minimum yang harus ada.

### 5.4 `stock_movements` (ledger)

Sumber utama EDA jam sibuk penggorengan dan audit fisik. Append-only: tidak ada `update`/`delete`.

| Kolom | Tipe | Constraint | Keterangan |
| --- | --- | --- | --- |
| `id` | `bigserial` | PK | urutan ledger; sengaja bukan UUID agar indeks kecil dan urutan kronologis |
| `product_id` | `uuid` | not null, FK → `products` restrict | |
| `type` | `movement_type` | not null | lihat bentuk per tipe di §5.4.1 |
| `from_location` | `stock_location` | null | lokasi asal |
| `to_location` | `stock_location` | null | lokasi tujuan |
| `qty` | `integer` | not null, check `qty > 0` | selalu nilai mutlak |
| `transaction_id` | `uuid` | null, FK → `transactions` restrict | wajib untuk `jual` |
| `opname_session_id` | `uuid` | null, FK → `opname_sessions` | wajib untuk koreksi hasil opname |
| `closing_session_id` | `uuid` | null, FK → `closing_sessions` | wajib untuk `sisa_ke_perkedel`; **opsional** untuk `produksi_perkedel` (lihat §5.4.1) |
| `reason` | `text` | null | wajib untuk `koreksi` |
| `note` | `text` | null | catatan bebas |
| `is_dummy` | `boolean` | not null default false | penanda data seed |
| `created_by` | `uuid` | not null, FK → `profiles` | |
| `created_at` | `timestamptz` | not null default now() | **waktu goreng** untuk analisis jam sibuk |

#### 5.4.1 Bentuk sah tiap jenis movement

| Type | `from_location` | `to_location` | Efek saldo | `transaction_id` | `reason` / sesi |
| --- | --- | --- | --- | --- | --- |
| `masuk` | null | `freezer` / `gudang` | **ya** (+) | null | null |
| `goreng` | `freezer` | `etalase` | **ya** (− / +) | null | null |
| `jual` | `etalase` / `gudang` | null | **ya** (−) | wajib | null |
| `alokasi_perkedel` | null | null | **tidak** (hanya catat porsi yang dipisah saat pemotongan) | null | null |
| `sisa_ke_perkedel` | `etalase` | null | **ya** (−) | null | `closing_session_id` wajib |
| `produksi_perkedel` | null | `gudang` | **ya** (+) | null | `closing_session_id` **opsional** (lihat catatan) |
| `koreksi` | salah satu | salah satu | **ya** (±) | null | `reason` wajib |

```sql
constraint stock_movements_shape check (
      (type = 'masuk'               and from_location is null     and to_location in ('freezer','gudang') and transaction_id is null)
   or (type = 'goreng'              and from_location = 'freezer' and to_location = 'etalase' and transaction_id is null)
   or (type = 'jual'                and from_location in ('etalase','gudang') and to_location is null and transaction_id is not null)
   or (type = 'alokasi_perkedel'    and from_location is null     and to_location is null and transaction_id is null)
   or (type = 'sisa_ke_perkedel'    and from_location = 'etalase' and to_location is null and transaction_id is null and closing_session_id is not null)
   or (type = 'produksi_perkedel'   and from_location is null     and to_location = 'gudang' and transaction_id is null)
   or (type = 'koreksi'             and num_nonnulls(from_location, to_location) = 1 and transaction_id is null and reason is not null)
)
```

**`produksi_perkedel` sengaja tidak mewajibkan `closing_session_id`.** Perkedel diproduksi dari dua jalur yang waktunya berbeda:

| Jalur | Kapan | Pencatat | `closing_session_id` |
| --- | --- | --- | --- |
| Bahan dari potongan Dada Bawah | pagi/siang, setelah pemotongan | **staf dapur** lewat `POST /stock/perkedel-production` | null |
| Sisa etalase saat tutup | malam | **kasir/owner** lewat `POST /store/close` | wajib terisi |

Kalau produksi diwajibkan lewat `fn_close_store` saja, **perkedel tidak akan pernah punya stok sebelum tutup toko pertama** — jadi perkedel tidak bisa dijual sama sekali di hari pertama, dan paket apa pun yang kelak memakai perkedel sebagai komponen ikut tidak bisa dipesan. Itu kegagalan demo, bukan kasus tepi.

**`alokasi_perkedel` tetap tidak mengubah saldo**, karena ia mencatat bahan **mentah** yang baru akan diolah, bukan perkedel jadi. Yang menambah saldo perkedel adalah `produksi_perkedel`. Bila bahan dipisah lalu langsung diolah dalam satu langkah, staf mencatat **keduanya** di request yang sama: `alokasi_perkedel` (bahan) + `produksi_perkedel` (hasil).

**Invariant yang wajib divalidasi backend dalam `POST /stock/in`:**

```
qty(masuk, layak jual) + qty(alokasi_perkedel) = total potong yang dihasilkan
```

Karena kedua baris ditulis dalam satu request, backend bisa memeriksanya sebelum insert. Tanpa ini, catatan "500 potong, 400 layak jual" tidak bisa diaudit.

**Whitelist tipe yang mengubah saldo** — wajib dihafal backend dan DS:

```
mengubah saldo : masuk, goreng, jual, sisa_ke_perkedel, produksi_perkedel, koreksi
tidak berubah  : alokasi_perkedel
```

`alokasi_perkedel` sengaja tidak mengubah saldo karena barang itu **tidak pernah masuk stok jual** — ia dipisahkan saat pemotongan sebelum stok dicatat. Tapi karena baris itu tetap menunjuk `product_id` Dada Bawah, rekonsiliasi `Σ movement = saldo` akan terlihat tidak seimbang kalau whitelist ini diabaikan. Karena itu ada `v_stock_reconciliation` (§8) yang memakai whitelist yang sama; DS memakainya untuk uji DS-12.

**Dua sumber bahan perkedel** — *keputusan Radit & Fawwaz, 21 Nov*:

| Sumber | Movement | Bahan | Kapan |
| --- | --- | --- | --- |
| Potongan Dada Bawah yang tidak layak jual | `alokasi_perkedel` (+ `produksi_perkedel`) | **mentah** | pagi/siang saat pemotongan |
| Sisa ayam matang di etalase | `sisa_ke_perkedel` + `produksi_perkedel` | **matang** | malam saat tutup toko |

Dua-duanya menuju produk perkedel yang sama, tetapi **fenomenanya berbeda**: yang pertama pemborosan bahan mentah saat pemotongan, yang kedua sisa produk matang yang tidak terjual. Karena itu `v_perkedel_ratio` mengekspos ketiga angka mentahnya terpisah, bukan satu rasio gabungan — menggabungkannya akan membuat rekomendasi jadwal goreng DS salah arah.

Ayam tidak boleh tercatat di `gudang` dan produk non-ayam tidak boleh tercatat di `freezer`/`etalase`; aturan ini dijaga di fungsi dengan membaca `products.kategori`.

Index:
- `stock_movements(created_at)` — filter periode EDA
- `stock_movements(type, created_at)` — `v_hourly_frying`
- `stock_movements(product_id, created_at)` — tren per potongan
- `stock_movements(transaction_id)` — rincian transaksi
- `stock_movements(opname_session_id)`
- `stock_movements(closing_session_id)`

### 5.5 `transactions`

| Kolom | Tipe | Constraint | Keterangan |
| --- | --- | --- | --- |
| `id` | `uuid` | PK default `gen_random_uuid()` | |
| `client_ref` | `uuid` | not null, **unique** | dibuat frontend saat keranjang dibuka; idempotency key (§7.2 langkah 1) |
| `kasir_id` | `uuid` | not null, FK → `profiles` restrict | |
| `channel` | `transaction_channel` | not null default `offline` | Satu nilai `ojol` untuk semua platform; nama platform di `note` (§12 nomor 5) |
| `payment_method` | `payment_method` | not null default `tunai` | `qr` untuk FS-15 |
| `payment_status` | `payment_status` | not null default `paid` | tunai langsung `paid`; QR mulai `pending` |
| `payment_ref` | `text` | null | string QR / referensi provider |
| `paid_at` | `timestamptz` | null | wajib diisi saat `payment_status = 'paid'` |
| `status` | `transaction_status` | not null default `confirmed` | `draft` = belum dibayar, `confirmed` = sah, `cancelled` = dibatalkan |
| `total` | `numeric(12,2)` | not null, check `>= 0` | dihitung backend dari harga database |
| `total_verified` | `boolean` | not null default false | kasir sudah mengonfirmasi total sebelum bayar |
| `loss_amount` | `numeric(12,2)` | not null default 0, check `>= 0` | kerugian yang dicatat (lihat §7.2.2) |
| `loss_bearer` | `loss_bearer` | null | `kasir` / `toko` (enum); siapa menanggung kerugian, wajib bila `loss_amount > 0` |
| `loss_settled_at` | `timestamptz` | null | kapan kasir melunasi (owner menandai) |
| `cancel_reason_code` | `cancel_reason_code` | null | alasan terstruktur, wajib bila `status = 'cancelled'` (lihat §7.2.2) |
| `cancel_reason` | `text` | null | narasi bebas dari kasir, wajib minimal 5 karakter bila dibatalkan |
| `cancelled_by` | `uuid` | null, FK → `profiles` | kasir atau owner yang membatalkan |
| `cancelled_at` | `timestamptz` | null | |
| `note` | `text` | null | |
| `is_dummy` | `boolean` | not null default false | |
| `created_at` | `timestamptz` | not null default now() | |

```sql
constraint transactions_paid_at check (payment_status <> 'paid' or paid_at is not null)
constraint transactions_cancel check (
  status <> 'cancelled'
  or (cancel_reason_code is not null
      and cancel_reason is not null and length(btrim(cancel_reason)) >= 5
      and cancelled_by is not null
      and cancelled_at is not null)
)
constraint transactions_loss check (loss_amount = 0 or status = 'cancelled')
constraint transactions_loss_bearer check (loss_amount = 0 or loss_bearer is not null)
```

**Kenapa alasan disimpan dua bentuk (kode + narasi):** kode bisa dijumlahkan (`GROUP BY cancel_reason_code`) sehingga owner tahu pola — misalnya banyak `salah_input` berarti kasir perlu dilatih, banyak `ojol_batal` berarti masalah eksternal bukan kesalahan staf. Narasi bebas tidak bisa dijumlahkan. Tapi narasi tetap wajib karena kode tidak cukup menjelaskan kasus nyata; `lainnya` tanpa penjelasan tidak berguna saat audit.

| Kode | Arti | Penanggung lazim |
| --- | --- | --- |
| `salah_input` | kasir salah memasukkan item/jumlah | kasir |
| `pelanggan_batal` | pelanggan membatalkan sebelum/sesudah bayar | toko |
| `ojol_batal` | kurir atau platform membatalkan pesanan COD | toko |
| `stok_habis` | item ternyata tidak tersedia setelah transaksi tercatat | toko |
| `lainnya` | wajib dijelaskan di `cancel_reason` | sesuai isi narasi |

Index: `transactions(created_at desc)`, `transactions(kasir_id, created_at desc)`, `transactions(status) where status <> 'confirmed'`.

**Mengapa ada `status` terpisah dari `payment_status`:** `payment_status` menjawab "apakah uangnya sudah masuk", `status` menjawab "apakah penjualannya sah". Transaksi ojol yang dibatalkan kurir bisa sudah `paid` (COD) tapi `cancelled`. Menggabungkan keduanya membuat laporan omzet tidak bisa membedakan pendapatan nyata dari uang yang harus dikembalikan.

**Mengapa `client_ref` unik:** kasir bekerja di HP dengan sinyal tidak stabil. Request yang terkirim ulang (retry Axios, tombol ditekan dua kali) akan membuat transaksi dobel dan stok terpotong dua kali — dan karena void tidak mengembalikan stok, kesalahan itu **tidak bisa dibalik**. `unique` di sini adalah penjagaan terakhir; `fn_create_transaction` memeriksanya lebih dulu (langkah 1) dan mengembalikan transaksi yang sudah ada.

### 5.6 `transaction_items`

| Kolom | Tipe | Constraint | Keterangan |
| --- | --- | --- | --- |
| `id` | `uuid` | PK default `gen_random_uuid()` | |
| `transaction_id` | `uuid` | not null, FK → `transactions` on delete cascade | |
| `product_id` | `uuid` | not null, FK → `products` restrict | |
| `qty` | `integer` | not null, check `qty > 0` | |
| `unit_price` | `numeric(12,2)` | not null, check `>= 0` | snapshot harga saat transaksi |
| `subtotal` | `numeric(12,2)` | not null, check `>= 0` | `qty × unit_price` |
| `parent_item_id` | `uuid` | null, FK → `transaction_items(id)` on delete cascade | rincian komponen di dalam paket |
| `is_from_paket` | `boolean` | not null default false | true bila baris ini komponen paket yang dipotong otomatis |

```sql
constraint transaction_items_subtotal check (subtotal = qty * unit_price)
```

Aturan tambahan (dijaga fungsi):

- Baris anak (`parent_item_id` tidak null) harus menunjuk induk ber-`kategori = 'paket'`, dan **dibuat otomatis oleh fungsi** dari `paket_items` — bukan dikirim kasir — serta wajib lengkap (tidak boleh kurang komponen). Baris anak diberi `is_from_paket = true`, `qty` = `qty paket × qty komponen`, dan `unit_price = 0` karena harganya sudah termasuk harga paket.
- Hanya baris **daun** yang mengurangi stok: baris anak paket dan baris satuan. Baris induk paket tidak pernah punya baris saldo (lihat §7.2 langkah 10).

Index: `transaction_items(transaction_id)`, `transaction_items(product_id)`, `transaction_items(parent_item_id)`.

### 5.7 ~~`package_rules`~~ — dihapus

Tabel ini tadinya untuk paket yang komposisinya dipilih kasir. **Diputuskan dihapus** karena tidak bisa dipertahankan secara bisnis maupun teknis:

- ~~Aturan inti PRD "Paket Besar = minimal 2 **potongan besar**, tidak boleh satu jenis"~~ — **sudah diganti 25 Nov** dengan menu paket berisi tetap (lihat `data-dictionary.md` §2B). Skema tidak punya atribut ukuran potongan, jadi `allowed_categories = {potongan_ayam}` juga menerima Sayap dan Paha Bawah — aturan lama tidak bisa ditegakkan.
- Hanya ada `min_pieces` tanpa batas atas: kasir bisa mengirim 1 Paket Besar dengan 10 potongan anak dan harga paket tetap, sehingga stok bocor tanpa tertangkap `TOTAL_MISMATCH` (total dihitung dari harga di database, bukan dari jumlah potongan anak).

**Penggantinya:** semua paket memakai `paket_items` (§5.8) dengan komposisi produk spesifik. Kalau owner ingin paket "2 potongan besar bebas", ia membuat dua paket terpisah — mis. "Paket Paha+Dada" dan "Paket Sayap+Dada" — atau satu paket yang ia tentukan sendiri isinya. Itu memang cara warung menawarkan paket: komposisi diketahui pembeli, bukan dinegosiasikan di kasir.

Konsekuensinya, `paket_mode` (enum dan kolom) **ikut dihapus**: setelah tabel ini hilang, tidak ada lagi dua jenis paket untuk dibedakan. Semua paket berkomposisi tetap, dan penandanya cukup `kategori = 'paket'` di `products` (§5.2).

### 5.8 `paket_items`

**Resep paket**: daftar komponen tetap yang harus dipenuhi satu menu paket. Satu baris = satu komponen, dan komponen **selalu menunjuk produk spesifik** — bukan kategori. Contoh dari menu Madani (resep lengkap di `data-dictionary.md` §2B):

| `paket_product_id` | `component_product_id` | `qty` |
| --- | --- | --- |
| Paket Besar Dada Atas | Nasi | 1 |
| Paket Besar Dada Atas | Dada Atas | 1 |
| Mix Platter | French Fries | 1 |
| Mix Platter | Sosis | 1 |
| Mix Platter | Nugget | 1 |

Menu satuan (hanya Nasi, hanya Dada Atas) tetap produk biasa di `products` tanpa baris `paket_items` — tidak perlu perlakuan khusus.

**Jenis paket bersifat dinamis.** Owner dapat menambah, mengubah, dan menonaktifkan paket beserta komposisinya kapan saja tanpa mengubah kode: cukup tambah baris `products` (`kategori = 'paket'`, `unit = 'paket'`) lalu isi `paket_items`-nya. Tidak ada daftar paket yang di-*hardcode*.

| Kolom | Tipe | Constraint | Keterangan |
| --- | --- | --- | --- |
| `paket_product_id` | `uuid` | FK → `products` on delete cascade | induk, harus `kategori = 'paket'` |
| `component_product_id` | `uuid` | FK → `products` on delete restrict | komponen, produk apa pun kecuali `kategori = 'paket'` (paket bersarang tidak diizinkan) |
| `qty` | `integer` | not null, check `qty > 0` | jumlah komponen per 1 paket |

PK: `(paket_product_id, component_product_id)` — satu komponen hanya boleh muncul sekali per paket; kalau butuh 2, naikkan `qty`.

```sql
constraint paket_items_not_self check (paket_product_id <> component_product_id)
```

Larangan komponen berkategori `paket` (paket bersarang) tidak bisa ditulis sebagai `CHECK` karena butuh membaca tabel lain; dijaga oleh trigger `trg_paket_items_no_nested` (atau validasi di `fn_save_paket` bila FS lebih suka lewat backend).

Index: `paket_items(component_product_id)` — dipakai saat menghitung ketersediaan paket (cari paket mana yang terpengaruh stok komponen).

**Ketersediaan paket** tidak disimpan sebagai kolom, tetapi diturunkan dengan rumus:

```
available_paket(b) = min over komponen c of floor(stock(c) / qty(c))
```

di mana `stock(c)` = `stock_balances.qty` untuk lokasi jual komponen (`etalase` untuk `potongan_ayam`, `gudang` untuk kategori lain). Rumus ini dipakai `v_paket_availability` (§8) dan divalidasi ulang di `fn_create_transaction` (§7.2) di dalam transaksi database, supaya paket tidak bisa terjual saat stok berubah di antara layar kasir dan tombol bayar.

**Konsekuensi yang perlu dicatat:** karena komponen selalu produk spesifik, paket yang berisi "2 minuman" memotong stok **varian minuman yang tertulis di resep** (mis. Es Teh), bukan varian pilihan kasir. Kalau nanti owner ingin paket yang minumannya bisa dipilih, resep perlu tabel slot terpisah — lihat §12 poin 2.

### 5.9 `opname_sessions`

| Kolom | Tipe | Constraint | Keterangan |
| --- | --- | --- | --- |
| `id` | `uuid` | PK default `gen_random_uuid()` | |
| `status` | `opname_status` | not null default `draft` | `locked` = terkunci |
| `opened_by` | `uuid` | not null, FK → `profiles` | |
| `opened_at` | `timestamptz` | not null default now() | |
| `locked_by` | `uuid` | null, FK → `profiles` | wajib saat locked |
| `locked_at` | `timestamptz` | null | |
| `note` | `text` | null | |

```sql
constraint opname_sessions_locked check (status <> 'locked' or (locked_by is not null and locked_at is not null))
```

Index parsial `opname_sessions(status) where status = 'draft'` — memastikan tidak ada dua sesi terbuka sekaligus (unik lewat `create unique index ... where status = 'draft'`).

### 5.10 `opname_items`

| Kolom | Tipe | Constraint | Keterangan |
| --- | --- | --- | --- |
| `id` | `uuid` | PK default `gen_random_uuid()` | |
| `session_id` | `uuid` | not null, FK → `opname_sessions` on delete cascade | |
| `product_id` | `uuid` | not null, FK → `products` restrict | |
| `location` | `stock_location` | not null | |
| `system_qty` | `integer` | not null, check `>= 0` | salinan saldo saat sesi dibuka |
| `physical_qty` | `integer` | null, check `>= 0` | diisi owner |
| `diff` | `integer` | generated always as (`physical_qty - system_qty`) stored | dasar akurasi ≥ 95% |
| `checked_at` | `timestamptz` | null | |

Unique: `(session_id, product_id, location)`.
Indeks laporan akurasi: `opname_items(session_id) where physical_qty is not null`.

Rumus akurasi yang dipakai dasbor (ditulis di data dictionary):
`akurasi = 1 − (Σ|diff| / Σsystem_qty) × 100%` untuk item dengan `physical_qty` terisi.

Rumus ini **usulan saya**, disetujui Fawwaz lewat delegasi (lihat `docs/open-questions.md` T1). Bukan rumus dari mitra dan belum dikonfirmasi pemilik usaha. Dasar pemilihannya: rumus ini menghukum selisih **berdasarkan besarnya**, bukan sekadar jumlah item yang salah — satu item dengan selisih 40 potong tidak boleh dianggap sama buruknya dengan 40 item yang masing-masing selisih 1. Itu sesuai tujuan opname di UMKM ini: memastikan jumlah fisik ayam benar, bukan sekadar "berapa banyak baris yang cocok".

Contoh: sistem mencatat 400 potong total, selisih absolut 12 potong → akurasi `1 − 12/400 = 97%`, memenuhi target ≥ 95%.

### 5.11 `closing_sessions`

**Tutup toko** — memastikan penjualan hari itu berakhir dan sisa etalase diolah menjadi perkedel. Fitur ini masuk MVP menurut keputusan Radit & Fawwaz, 19 Nov.

**Satu baris = satu siklus buka → tutup.** Toko bisa tutup dan buka lagi beberapa kali dalam satu hari (istirahat siang, menunggu pesanan terakhir, buka lagi karena ada pesanan besar), jadi `business_date` **tidak** unik — satu tanggal boleh punya banyak baris.

| Kolom | Tipe | Constraint | Keterangan |
| --- | --- | --- | --- |
| `id` | `uuid` | PK default `gen_random_uuid()` | |
| `business_date` | `date` | not null | tanggal operasional (WIB); **boleh berulang** |
| `session_no` | `integer` | not null, check `>= 1` | urutan siklus dalam satu hari: 1 = buka pertama, 2 = buka ulang pertama, dst. |
| `status` | `closing_status` | not null default `open` | `open` = toko sedang melayani, `closed` = sudah tutup |
| `opened_by` | `uuid` | not null, FK → `profiles` | kasir atau owner yang membuka |
| `opened_at` | `timestamptz` | not null default now() | |
| `closed_by` | `uuid` | null, FK → `profiles` | kasir atau owner yang menutup |
| `closed_at` | `timestamptz` | null | |
| `total_omzet` | `numeric(12,2)` | null, check `>= 0` | **omzet kumulatif hari itu** saat sesi ditutup, dari transaksi `confirmed` |
| `total_transaksi` | `integer` | null, check `>= 0` | jumlah transaksi kumulatif hari itu |
| `note` | `text` | null | alasan bila sesi ini adalah buka ulang |

```sql
constraint closing_sessions_closed check (
  status <> 'closed' or (closed_by is not null and closed_at is not null
                         and total_omzet is not null and total_transaksi is not null)
)
constraint closing_sessions_session_no check (session_no >= 1)
```

Index:
- `closing_sessions(business_date desc, session_no)` — riwayat siklus per hari
- unique parsial `(business_date, session_no)` — nomor siklus tidak boleh dobel
- unique parsial `(status) where status = 'open'` — **hanya satu sesi terbuka di seluruh sistem**, apa pun tanggalnya. Ini yang menjaga "toko hanya bisa buka sekali pada satu waktu".

**Aturan yang dijaga fungsi:**

- Transaksi baru ditolak bila **sesi terbaru** untuk `business_date` hari itu berstatus `closed` (`STORE_CLOSED`). Yang dicek adalah sesi dengan `session_no` terbesar, bukan "ada sesi closed".
- `fn_open_store` menolak bila masih ada sesi `open` (`STORE_ALREADY_OPEN`). Ini yang membuat buka-ulang harus didahului tutup.
- `sisa_ke_perkedel` **wajib** `closing_session_id`; `produksi_perkedel` **boleh** `closing_session_id` null (jalur pagi staf dapur, lihat §5.4.1).
- Setiap siklus punya pencatatan sisa→perkedel sendiri, jadi satu hari bisa punya beberapa pasangan movement. Ini benar: sisa pukul 14.00 berbeda dari sisa pukul 20.00.
- `total_omzet` **tidak** dipakai sebagai sumber kebenaran laporan; ia snapshot kumulatif untuk ditampilkan dan dicocokkan. Angka resmi tetap dari `v_daily_sales`.

**Jam tutup tidak saklek.** Jawaban Radit & Fawwaz, 22 Nov: jam tutup mengikuti kebijakan toko, tidak ada standar tetap. Karena itu tidak ada kolom `close_time` dan tidak ada validasi jam — yang penting adalah **status**, supaya aplikasi bisa memberi tahu "toko buka" atau "toko tutup" dan menolak transaksi di luar jam layanan secara konsisten.

**Mengapa `reopened_by/at/reason` dihapus:** versi sebelumnya hanya punya satu set kolom itu, jadi buka ulang kedua dalam sehari akan menimpa jejak yang pertama. Dengan satu baris per siklus, jejak setiap buka ulang otomatis tersimpan lengkap (`opened_by`, `opened_at`, `session_no`, `note`). `fn_reopen_store` juga tidak ada lagi — buka ulang cukup `fn_open_store` biasa, yang akan menaikkan `session_no`.

### 5.12 `chat_logs`

| Kolom | Tipe | Constraint | Keterangan |
| --- | --- | --- | --- |
| `id` | `uuid` | PK default `gen_random_uuid()` | |
| `user_id` | `uuid` | not null, FK → `profiles` restrict | |
| `question` | `text` | not null, check panjang ≥ 1 | |
| `intent` | `text` | null, check in 4 intent + `out_of_scope` | nama final ditetapkan AI-01 |
| `confidence` | `numeric(5,4)` | null, check antara 0 dan 1 | dari AI service |
| `answer` | `text` | null | |
| `source` | `chat_source` | not null | `database` / `rag` / `fallback` / `out_of_scope` / `keluhan` |
| `latency_ms` | `integer` | null, check `>= 0` | untuk target < 5 detik |
| `created_at` | `timestamptz` | not null default now() | |

Index: `chat_logs(created_at desc)`, `chat_logs(intent)`.

### 5.13 `reviews`

| Kolom | Tipe | Constraint | Keterangan |
| --- | --- | --- | --- |
| `id` | `uuid` | PK default `gen_random_uuid()` | |
| `isi` | `text` | not null, check panjang ≥ 1 | teks ulasan; tanpa identitas pelanggan |
| `sentiment` | `sentiment_label` | null | hasil model AI |
| `confidence` | `numeric(5,4)` | null, check antara 0 dan 1 | |
| `created_by` | `uuid` | not null, FK → `profiles` | kasir/owner yang mencatat |
| `is_dummy` | `boolean` | not null default false | |
| `created_at` | `timestamptz` | not null default now() | |

Index: `reviews(created_at desc)`, `reviews(sentiment)`.

### 5.14 `stock_forecasts`

Ditulis job batch DS (keputusan D5), dibaca FS-11.

| Kolom | Tipe | Constraint | Keterangan |
| --- | --- | --- | --- |
| `forecast_date` | `date` | not null | tanggal yang diprediksi (WIB) |
| `product_id` | `uuid` | not null, FK → `products` restrict | |
| `predicted_qty` | `numeric(10,2)` | not null, check `>= 0` | boleh desimal untuk hasil model |
| `model_version` | `text` | not null | mis. `baseline_ma7`, `rf_v1` |
| `created_at` | `timestamptz` | not null default now() | |

PK: `(forecast_date, product_id, model_version)`.
Index: `stock_forecasts(forecast_date)`.

### 5.15 `stock_batch_refs` (infrastruktur idempotensi batch)

Bukan tabel bisnis — buku catatan idempotensi untuk fungsi batch stok (§7.7). Paritas dengan `transactions.client_ref` (§5.5): satu `client_ref` = satu batch diproses, retry jaringan tidak menggandakan stok.

| Kolom | Tipe | Null | Keterangan |
| --- | --- | --- | --- |
| `client_ref` | `uuid` | not null | PK; dikirim frontend per submit (`crypto.randomUUID()`) |
| `batch_type` | `text` | not null | check: `masuk`, `goreng`, `produksi_perkedel` |
| `actor` | `uuid` | not null | → `profiles.id` |
| `result` | `jsonb` | not null default `{}` | hasil batch tersimpan; dikembalikan dengan `deduplicated: true` saat ref sama datang lagi |
| `created_at` | `timestamptz` | not null default now() | |

RLS aktif tanpa policy (deny-all, §9.1); grant hanya `service_role`. Buku ini dibersihkan bersama data demo (dataset `is_dummy`), bukan ledger historis.

---

## 6. DDL ringkas

Urutan migrasi (satu file per nomor di `backend/supabase/migrations/`):

| File | Isi |
| --- | --- |
| `0001_extensions_enums.sql` | `pgcrypto` + semua enum (§4) |
| `0002_profiles.sql` | `profiles` |
| `0003_products.sql` | `products`, `paket_items`, `stock_thresholds` |
| `0004_closing.sql` | `closing_sessions` (dibuat sebelum `stock_movements` karena direferensikan) |
| `0005_transactions.sql` | `transactions`, `transaction_items` |
| `0006_opname.sql` | `opname_sessions`, `opname_items` |
| `0007_stock.sql` | `stock_balances`, `stock_movements` |
| `0008_ai.sql` | `chat_logs`, `reviews` |
| `0009_forecasts.sql` | `stock_forecasts` |
| `0010_functions.sql` | fungsi stok, transaksi, tutup toko, void (§7) |
| `0011_views.sql` | view DS dan dasbor (§8) |
| `0012_rls.sql` | RLS, grant, dan pembuatan baris `stock_balances` + `stock_thresholds` untuk semua kombinasi produk × lokasi (§9.3) |
| `0013_ds_roles.sql` | role `ds_reader`/`ds_writer` + grant select view (§9.1.1) |
| `0014_hardening.sql` | gate role di dalam fungsi, void milik sendiri, batas panjang teks, fingerprint `client_ref`, revoke default privileges |
| `0015_hardening_insider.sql` | kunci silang opname↔toko (N-1), `fn_assert_active`, gate staf dapur, koreksi owner-only, pemisahan `fn_move_stock_internal` |
| `0016_stock_atomicity.sql` | `fn_stock_in_batch`/`fn_fry_batch`/`fn_perkedel_production_batch` — batch = satu transaksi (§7.7) |
| `0017_store_session_recovery.sql` | buka-ulang sesi lintas hari (recovery) |
| `0018_strict_store_closing.sql` | tutup toko strict: sisa etalase wajib = saldo DB (`qty_sisa`), draft wajib selesai |
| `0019_reconcile_hardening_and_stock.sql` | rekonsiliasi 0014–0018 + revoke ACL ulang seluruh fungsi |
| `0020_void_transaction_role_guard.sql` | void: kasir miliknya + hanya `salah_input` (tegaskan ulang) |
| `0021_post_close_guard_and_batch_idempotency.sql` | `STORE_CLOSED` untuk void/cancel-ojol milik sesi tanggal tertutup; tabel `stock_batch_refs` (idempotensi batch, §5.15); duplikat produk ditolak di fry/produksi |
| `0022_inventory_enhancement.sql` | Ledger dan saldo bahan perkedel, koreksi stok batch, serta saldo awal dan penyesuaian bahan melalui RPC owner |
| `0023_ds_reader_perkedel.sql` | Akses baca DS ke ledger bahan perkedel: view `v_perkedel_material_movements` + grant `ds_reader`/`ds_writer` (§9.1.1, §FS-06) |
| `0024_opname_batch_fill.sql` | RPC `fn_fill_opname_batch` untuk menyimpan jumlah fisik opname sekaligus dalam satu transaksi (§7.4) |

Contoh bentuk tabel inti:

```sql
create table stock_balances (
  product_id uuid not null references products(id) on delete cascade,
  location   stock_location not null,
  qty        integer not null default 0 check (qty >= 0),
  updated_at timestamptz not null default now(),
  primary key (product_id, location)
);

create table stock_thresholds (
  product_id uuid not null references products(id) on delete cascade,
  location   stock_location not null,
  min_stock  integer check (min_stock >= 0),   -- null = belum ditetapkan
  updated_at timestamptz not null default now(),
  primary key (product_id, location)
);

create table stock_movements (
  id                bigserial primary key,
  product_id        uuid not null references products(id) on delete restrict,
  type              movement_type not null,
  from_location     stock_location,
  to_location       stock_location,
  qty               integer not null check (qty > 0),
  transaction_id    uuid references transactions(id) on delete restrict,
  opname_session_id uuid references opname_sessions(id),
  closing_session_id uuid references closing_sessions(id),
  reason            text,
  note              text,
  is_dummy          boolean not null default false,
  created_by        uuid not null references profiles(id),
  created_at        timestamptz not null default now(),
  constraint stock_movements_shape check (
       (type = 'masuk'               and from_location is null     and to_location in ('freezer','gudang') and transaction_id is null)
    or (type = 'goreng'              and from_location = 'freezer' and to_location = 'etalase' and transaction_id is null)
    or (type = 'jual'                and from_location in ('etalase','gudang') and to_location is null and transaction_id is not null)
    or (type = 'alokasi_perkedel'    and from_location is null     and to_location is null and transaction_id is null)
    or (type = 'sisa_ke_perkedel'    and from_location = 'etalase' and to_location is null and transaction_id is null and closing_session_id is not null)
    or (type = 'produksi_perkedel'   and from_location is null     and to_location = 'gudang' and transaction_id is null)
    or (type = 'koreksi'             and num_nonnulls(from_location, to_location) = 1 and transaction_id is null and reason is not null)
  )
);
```

**Catatan penting untuk FS:** `closing_session_id` wajib ada di DDL dan ketiga cabang `sisa_ke_perkedel`/`produksi_perkedel` wajib ada di `constraint`. Tanpa itu `fn_close_store` (§7.6) tidak mungkin jalan, dan fitur tutup toko yang sudah diputuskan masuk MVP akan gagal karena constraint, bukan karena logika.

---

## 7. Fungsi Postgres

Semua `security definer`, `set search_path = public`, dan dipanggil hanya oleh backend. Kesalahan dikirim sebagai `raise exception` dengan `errcode = 'P0001'` dan pesan berawalan kode error kontrak API (`STOCK_INSUFFICIENT`, `VALIDATION_ERROR`, `OPNAME_LOCKED`) supaya backend bisa memetakan ke HTTP 409/400 tanpa parsing teks.

**Hak eksekusi wajib dicabut dari klien.** Supabase secara default memberi `EXECUTE` ke `public`, `anon`, dan `authenticated` untuk setiap fungsi di schema `public`, dan PostgREST mengeksposnya di `/rest/v1/rpc/<nama>`. Karena semua fungsi di bawah `security definer`, RLS ikut terlewati — siapa pun yang memegang anon key + JWT hasil login bisa memanggil `fn_correct_stock` atau `fn_void_transaction` dengan `p_actor` sembarang, dan matriks hak akses §9.2 hilang seluruhnya. Wajib ada di `0012_rls.sql` **dan dijalankan ulang setelah setiap migrasi fungsi**:

```sql
revoke execute on all functions in schema public from public, anon, authenticated;
grant  execute on all functions in schema public to service_role;

-- jaga agar migrasi berikutnya tidak diam-diam membukanya lagi
alter default privileges for role postgres in schema public
  revoke execute on functions from public, anon, authenticated;
```

Tambahan yang disarankan: trigger yang menolak `update`/`delete` pada `stock_movements` (append-only ditegakkan, bukan sekadar konvensi), dan `revoke update on stock_balances` dari semua role selain pemilik fungsi.

### 7.0 `fn_sales_location`

```sql
fn_sales_location(p_kategori product_category) returns stock_location
  language sql immutable
```

Satu-satunya tempat aturan "dari lokasi mana produk ini dijual" ditulis:

| `kategori` | Lokasi jual |
| --- | --- |
| `potongan_ayam` | `etalase` |
| `nasi`, `perkedel`, `minuman`, `es_krim`, `lainnya` | `gudang` |

Dipanggil oleh `v_paket_availability` (§8), `fn_move_stock` (§7.1 langkah 3), dan `fn_create_transaction` (§7.2 langkah 6). Sebelumnya ekspresi `case when kategori = 'potongan_ayam' then ... else ... end` disalin di tiga tempat — dan salah satunya bahkan tidak bertipe sehingga view gagal compile. Satu aturan, satu fungsi.

### 7.1 `fn_move_stock`

```sql
fn_move_stock(
  p_product_id        uuid,
  p_type              movement_type,
  p_qty               integer,
  p_actor             uuid,                        -- wajib, sama dengan created_by
  p_from              stock_location default null,
  p_to                stock_location default null,
  p_transaction_id    uuid default null,           -- wajib untuk 'jual'
  p_closing_session_id uuid default null,          -- wajib untuk 'sisa_ke_perkedel'; opsional untuk 'produksi_perkedel'
  p_opname_session_id uuid default null,           -- untuk 'koreksi' hasil opname
  p_reason            text default null,           -- wajib untuk 'koreksi'
  p_note              text default null
) returns stock_movements
```

Algoritma:

1. Tolak `p_qty` null atau ≤ 0 → `VALIDATION_ERROR`. **Produk `track_stock = false` dan paket juga ditolak di sini** — keduanya tidak punya baris `stock_balances`, jadi movement apa pun untuknya selalu gagal di langkah 4; lebih baik ditolak sejak awal dengan pesan jelas.
2. Cocokkan `p_type` dengan bentuk sah di §5.4.1, **termasuk kolom sesi**: `jual` wajib `p_transaction_id`; `sisa_ke_perkedel` wajib `p_closing_session_id`; `produksi_perkedel` `p_closing_session_id` **boleh null** (jalur pagi staf dapur — selaras §5.4.1 dan §7.5); `koreksi` wajib `p_reason`. Salah satu tidak terpenuhi → `VALIDATION_ERROR` **sebelum** menyentuh saldo.
3. Cocokkan `products.kategori` dengan lokasi: `potongan_ayam` hanya `freezer`/`etalase`, kategori lain hanya `gudang`. `jual` wajib dari `fn_sales_location(kategori)` (§7.0) — ini yang menegakkan "kasir hanya memotong stok etalase".
4. Jika `p_from` terisi: `select qty from stock_balances ... for update`. Tidak ada baris atau `qty < p_qty` → `STOCK_INSUFFICIENT` (seluruh aksi batal).
5. Kurangi saldo `p_from`, tambah/upsert saldo `p_to`.
6. `insert into stock_movements (product_id, type, qty, from_location, to_location, transaction_id, closing_session_id, opname_session_id, reason, note, created_by) values (...) returning *`.
7. Kembalikan baris ledger.

**Catatan implementasi:** langkah 2 dan 6 harus ada sejak versi pertama. Tanpa parameter sesi, `fn_move_stock` tidak mungkin menulis baris `jual`, `sisa_ke_perkedel`, atau `produksi_perkedel` karena `constraint stock_movements_shape` mewajibkan kolom itu terisi — `fn_create_transaction` dan `fn_close_store` akan gagal di runtime walaupun logikanya benar.

`fn_move_stock` dipakai untuk `masuk`, `goreng`, `jual`, `sisa_ke_perkedel`, `produksi_perkedel`, dan `koreksi`. Tipe `alokasi_perkedel` tidak mengubah saldo sehingga tidak lewat fungsi ini (lihat §7.5).

### 7.2 `fn_create_transaction`

```sql
fn_create_transaction(
  p_kasir         uuid,
  p_client_ref    uuid,              -- idempotency key dari frontend
  p_channel       transaction_channel,
  p_method        payment_method,
  p_items         jsonb,
  p_total_confirm numeric,           -- total yang dilihat kasir di layar
  p_note          text default null
) returns jsonb   -- { transaction, items, low_stock, deduplicated }
```

Algoritma:

1. **Cek idempotency.** Bila `transactions.client_ref = p_client_ref` sudah ada, **kembalikan transaksi itu apa adanya** dengan `deduplicated = true` dan **jangan** potong stok lagi. Ini yang mencegah transaksi dobel saat request retry karena sinyal jelek — dan karena void tidak mengembalikan stok, kesalahan dobel tidak bisa dibalik.
2. **Tolak bila toko sedang tutup** — sesi **terbaru** untuk `business_date` (WIB) hari itu berstatus `closed` → `STORE_CLOSED`. Yang dicek sesi dengan `session_no` terbesar, karena satu hari bisa punya beberapa siklus buka–tutup. Ini yang membuat "penjualan berakhir saat tutup" bermakna tanpa melarang buka ulang.
3. Validasi struktur `p_items` (array, tiap item punya `product_id` dan `qty > 0`). `qty` harus bilangan bulat; `qty` desimal atau 0 → `VALIDATION_ERROR`.
4. Ambil `harga` dari `products`; **abaikan harga kiriman frontend**. Produk nonaktif → `VALIDATION_ERROR`.
5. **Paket:** kasir hanya mengirim `product_id` paket dan `qty`. Fungsi membaca `paket_items` — yang berisi produk spesifik — dan **mengisi sendiri** item anaknya (`is_from_paket = true`, `unit_price = 0`), sehingga komposisi tidak bisa diakali dari frontend. Paket tanpa baris `paket_items` → `VALIDATION_ERROR`. Paket yang komponennya sudah nonaktif (`is_active = false`) → `VALIDATION_ERROR` dengan nama komponennya. Semua baris anak (paket maupun bukan) memakai `unit_price = 0`; harga hanya ada di induk, sehingga `subtotal` baris anak = 0 dan `total` dihitung sekali.
6. **Cek ketersediaan paket sebelum menyimpan apa pun:**
   - Kumpulkan kebutuhan per produk daun **dengan `track_stock = true`** (produk `false` dilewati karena tidak punya saldo): `butuh(p) = Σ over item (qty item × qty komponen p)`. Untuk item satuan, `butuh = qty`.
   - Kunci baris saldo terkait dengan `select ... from stock_balances where (product_id, location) in (...) for update`. Penguncian dilakukan **terurut berdasarkan `product_id`** agar tidak deadlock antar transaksi bersamaan.
   - Bila ada produk dengan `qty_saldo < butuh(p)` → `STOCK_INSUFFICIENT` dan **tidak ada** yang tersimpan. Pesan menyebut produk dan sisa stoknya (mis. "Paket Besar Dada Atas tidak bisa dipesan: Dada Atas di etalase sisa 1, butuh 2"), sehingga kasir tahu komponen mana yang kurang.
   - Paket yang komponennya kurang **tidak bisa dipesan**, walaupun harga dan item induknya valid.
7. **Hitung total dari database, lalu cocokkan dengan total di layar kasir.** Hitung `subtotal` per item dan `total` transaksi dari `products.harga`. Bila `p_total_confirm` tidak sama dengan `total` hasil hitung → `TOTAL_MISMATCH` dan transaksi **tidak** disimpan. Ini penjagaan utama terhadap salah input: jumlah yang tersimpan selalu berasal dari database, dan ketidaksesuaian dengan yang dilihat kasir menggagalkan transaksi alih-alih menyimpan angka keliru.
8. `payment_status = 'paid'` + `paid_at = now()` bila tunai; `pending` bila `qr`. **`status = 'confirmed'` hanya bila pembayaran sudah selesai** (tunai); untuk QR `pending`, `status = 'draft'` sehingga transaksi **tidak** masuk omzet sampai `fn_settle_payment` (§7.2.5) menandainya lunas. `total_verified = true`.
9. `insert` `transactions` (termasuk `client_ref`), lalu `transaction_items` (induk lebih dulu, anak setelahnya agar `parent_item_id` terpenuhi).
10. Untuk tiap produk **daun dengan `track_stock = true`** (baris satuan dan baris anak paket, bukan induk paket): panggil **`fn_move_stock`** dengan `type = 'jual'`, `p_transaction_id` = hasil insert, `p_from` = `fn_sales_location(kategori)` (§7.0). Satu baris ledger per produk, dengan `qty` = total kebutuhan produk itu dalam transaksi ini. Produk `track_stock = false` tidak membuat baris ledger `jual`.
11. Kembalikan transaksi, item, daftar produk yang kini di bawah ambang (`stock_thresholds`), dan `available_paket` terbaru untuk semua paket yang terdampak (dipakai kasir dan FS-13).

Semua langkah dalam satu transaksi database; kegagalan di langkah mana pun membatalkan seluruhnya.

**Contoh:** resep `Paket Besar Dada Atas` = Nasi ×1 + Dada Atas ×1. Kasir menjual 2 paket. Yang tersimpan: 1 baris induk (qty 2) + 2 baris anak dengan `qty` 2, 2. Yang dipotong: Nasi 2 (gudang), Dada Atas 2 (etalase). Kalau stok Dada Atas di etalase hanya 1, seluruh transaksi ditolak — bukan hanya komponen Dada Atas-nya.

**Menjual satuan tetap bisa:** kalau pelanggan hanya membeli Nasi atau hanya Dada Atas, kasir memilih produk itu langsung, tidak lewat paket. Keduanya memotong saldo produk itu sendiri.

#### 7.2.1 Pencegahan salah input jumlah

Tiga lapis, karena satu lapis saja tidak cukup untuk kasir yang bekerja cepat di layar HP:

| Lapis | Mekanisme | Menangkap |
| --- | --- | --- |
| **Frontend** | Tombol bayar nonaktif sampai kasir mencentang "total sudah dicek"; keranjang menampilkan qty besar dan mudah dibaca | Salah tekan sebelum bayar |
| **Backend** | `p_total_confirm` wajib dikirim; Joi memvalidasi `qty` bilangan bulat 1–99; `TOTAL_MISMATCH` bila beda | Input qty tidak masuk akal, harga di layar basi |
| **Database** | `total` selalu dihitung ulang dari `products.harga`; `transaction_items_subtotal` check; `qty > 0` | Bug backend, request yang dimanipulasi |

**Batas qty 1–99** dipilih karena pesanan UMKM tidak realistis melebihi itu dalam satu baris; kalau kasir mengetik `22` padahal maksudnya `2`, angka 22 masih sah dan harus dicek lewat konfirmasi total, bukan ditolak diam-diam.

### 7.2.2 `fn_void_transaction`

**Keputusan Radit & Fawwaz (Full-Stack, pemilik H-02), 19 Nov — bukan jawaban mitra:** setelah dibayar dan ada kesalahan, kerugian ditanggung kasir dan stok tidak dikembalikan. Fungsi ini menerapkan itu. Q3 ditutup ketua 16 Des: aturan ini tetap dipakai untuk MVP, `void_kembali` tidak ditambahkan, dan konfirmasi ke Mas Fawad tidak dilanjutkan (`open-questions` Q3).

```sql
fn_void_transaction(
  p_transaction_id  uuid,
  p_actor           uuid,
  p_reason_code     cancel_reason_code,   -- wajib; kasir hanya 'salah_input'
  p_reason          text                  -- wajib, minimal 5 karakter
) returns transactions
```

Tidak ada parameter penentu penanggung kerugian: `loss_bearer` **diturunkan dari `p_reason_code`** (langkah 4). Ini sengaja — kalau bisa dikirim sebagai parameter, kasir bisa mengirimnya.

Algoritma:

1. Hanya transaksi berstatus `confirmed` atau `draft` yang bisa di-void; sudah `cancelled` → `VALIDATION_ERROR`. `draft` ikut diterima karena QR yang tidak pernah dilunasi harus bisa dibereskan (§7.2.5).
2. `reason_code` wajib dan harus salah satu nilai enum; `reason` wajib minimal 5 karakter (divalidasi Joi **dan** constraint DB). Keduanya kosong atau `reason = '-'` → `VALIDATION_ERROR`.
3. **Batasi kode alasan menurut role pelaku** (ditegakkan di fungsi, bukan hanya backend):

   | Role `p_actor` | `reason_code` yang boleh |
   | --- | --- |
   | `kasir` | **hanya `salah_input`** |
   | `owner` | semua nilai |

   Selain itu → `FORBIDDEN`. Alasannya: tanpa batas ini, kasir yang salah input cukup memilih `pelanggan_batal` atau `lainnya`, dan kerugiannya pindah dari kasir ke toko — keputusan "kerugian ditanggung kasir" hilang. **Dan sejak 0014 (RT-03) hanya untuk transaksi miliknya sendiri:** bila `p_actor` ber-role `kasir`, fungsi menolak bila `kasir_id` transaksi ≠ `p_actor` — `FORBIDDEN: kasir hanya bisa membatalkan transaksi miliknya sendiri`; owner boleh membatalkan transaksi siapa pun. Pembatalan karena pelanggan/kurir/stok habis adalah urusan owner karena menyangkut uang toko.

   **Konsekuensi operasional yang disadari:** kasir tidak bisa membereskan pembatalan non-`salah_input` saat owner tidak ada di tempat. Mitigasinya jalur usulan: `POST /transactions/:id/void-request` oleh kasir → owner menyetujui dari HP. Lihat `open-questions` Q4.

4. **Tentukan penanggung kerugian** dari `reason_code`:

   | `reason_code` | `loss_bearer` |
   | --- | --- |
   | `salah_input` | `kasir` |
   | `pelanggan_batal`, `ojol_batal`, `stok_habis`, `lainnya` | `toko` |

   Pemetaan ini berlaku otomatis; kasir tidak bisa melepas tanggungannya sendiri dan owner tidak bisa membebankan ke kasir lewat parameter bebas.
5. Set `status = 'cancelled'`, `cancel_reason_code`, `cancel_reason`, `cancelled_by = p_actor`, `cancelled_at = now()`.
6. Bila `payment_status = 'paid'`: `loss_amount = total` dan `payment_status` **tetap** `paid` — uangnya memang sudah masuk dan tidak kembali.
7. Bila `payment_status = 'pending'` (QR belum lunas, status `draft`): `loss_amount = total` juga, karena barang sudah keluar dan tidak bisa dijual ulang. `payment_status` diubah `failed`.
8. **Stok tidak dipulihkan.** Tidak ada movement `jual` balik, tidak ada penambahan saldo. Ini keputusan bisnis, bukan kelalaian — lihat `open-questions` D2 bila ternyata ada kasus barang belum keluar.
9. Transaksi `cancelled` **dikecualikan** dari `v_daily_sales`, laporan omzet, dan EDA; muncul di `v_cancelled_transactions` dan `v_daily_losses`.
10. **Sejak 0021 — guard sesi (`STORE_CLOSED`):** void hanya sah bila ada sesi berstatus `open` yang `business_date`-nya sama dengan tanggal bisnis transaksi (WIB) — relasi sesi↔transaksi memakai definisi tanggal yang sama dengan `fn_close_store` (§7.6). Void milik sesi tanggal tertutup ditolak `STORE_CLOSED`. Alasannya (temuan audit #1): `total_omzet` sesi dibekukan saat close, sementara laporan harian dihitung ulang dari tabel — void pasca-close membuat angka yang sudah disetor divergensi permanen dari laporan tanpa jejak. Komplain esok hari bukan alasan void; jalurnya koreksi/laporan owner.

Konsekuensi yang harus tampil di UI kasir: dialog void **memaksa kasir memilih kode alasan dan mengetik alasan**, lalu menampilkan peringatan eksplisit *"Stok tidak kembali dan selisihnya ditanggung kasir"* sebelum konfirmasi. Tombol konfirmasi nonaktif sampai kedua kolom terisi. Kasir hanya melihat pilihan `salah_input`; pilihan lain hanya muncul untuk owner. **Dan sejak integrasi guard 0021: tombol void dinonaktifkan untuk transaksi milik sesi tanggal tertutup** (guard dua lapis: UI menolak sebelum kirim, DB menolak bila lolos).

### 7.2.3 Pembatalan pesanan ojol/COD

**Keputusan Radit & Fawwaz, 19 Nov — bukan jawaban mitra:** ojol membatalkan pesanan COD dihitung sebagai kerugian. Karena itu pembatalan oleh kurir **tidak** memakai `fn_void_transaction` dengan `loss_bearer = 'kasir'` — kerugiannya bukan kesalahan kasir. Istilah "kerugian toko" dipakai sebagai penanda pihak penanggung; ini keputusan Radit & Fawwaz, 21 Nov.

```sql
fn_cancel_ojol_order(
  p_transaction_id uuid,
  p_actor          uuid,
  p_reason         text,      -- wajib, minimal 5 karakter
  p_platform       text default null   -- Grab / Gojek / ShopeeFood, disimpan di note
) returns transactions
```

Aturannya sama seperti void, dengan tiga perbedaan:

- `cancel_reason_code` **dipaksa `ojol_batal`** oleh fungsi, bukan dikirim bebas, sehingga kasir tidak bisa menyelundupkan pembatalan pelanggan ke jalur ini untuk menghindari batas §7.2.2 langkah 3.
- **`channel` wajib `ojol`.** Fungsi menolak transaksi `offline` atau `whatsapp` dengan `VALIDATION_ERROR`; kalau tidak, jalur ini menjadi pintu belakang untuk membatalkan transaksi apa pun tanpa persetujuan owner.
- `loss_bearer` selalu `toko`, jadi `loss_amount = total` tetapi tidak dibebankan ke kasir.
- `p_platform` ditulis ke `note` (`'ojol batal — Grab'`) agar laporan bisa memecah penyebab per platform tanpa menambah nilai enum.

Stok **juga tidak dikembalikan**, karena makanan sudah disiapkan dan tidak bisa dijual ulang. Ini konsekuensi yang sama dan sebaiknya dikonfirmasi ulang ke Mas Fawad bila ada kasus makanan tidak jadi dibawa.

Kasir boleh memakai fungsi ini tanpa persetujuan owner karena hanya berlaku untuk `channel = 'ojol'` dan kodenya dipaksa — tidak ada tanggungan yang bisa dipindahkan.

### 7.2.4 `fn_paket_availability`

```sql
fn_paket_availability(p_paket_id uuid default null)
returns table (paket_product_id uuid, available int)
```

Menghitung `floor(saldo / qty_komponen)` minimum di antara semua komponen **ber-`track_stock = true`**, dibaca dari `v_paket_availability` (§8). Komponen tanpa saldo fisik tidak membatasi ketersediaan (dianggap tak terbatas). Dipakai `GET /paket-availability` untuk menonaktifkan tombol pesan di layar kasir. Nilai ini **hanya untuk tampilan**; keputusan akhir tetap di `fn_create_transaction` langkah 6, karena stok bisa berubah setelah layar dirender.

### 7.2.5 `fn_settle_payment`

Jalur keluar untuk transaksi QR yang belum lunas. Tanpa fungsi ini, `pending` + `draft` menggantung selamanya: stok sudah terpotong, tapi transaksi tidak masuk omzet dan tidak bisa di-void karena `fn_void_transaction` dulu hanya menerima `confirmed`.

```sql
fn_settle_payment(
  p_transaction_id uuid,
  p_actor          uuid,
  p_result         payment_status,   -- 'paid' | 'failed'
  p_switch_to_cash boolean default false
) returns transactions
```

Mesin status yang dijaga fungsi (semua cabang divalidasi di dalam transaksi):

1. Transaksi harus `payment_status = 'pending'` **atau** `'failed'`, keduanya dengan `status = 'draft'`; selain itu `VALIDATION_ERROR`. Dari `failed`, panggilan tanpa `p_switch_to_cash` ditolak — satu-satunya jalan keluar selain itu adalah `fn_void_transaction` (§7.2.2).
2. `p_switch_to_cash = true` → **ganti ke tunai** dalam satu langkah atomik: `payment_method = 'tunai'`, `payment_status = 'paid'`, `paid_at = now()`, `status = 'confirmed'`. Sah dari `pending` (kasir langsung memilih tunai saat QR gagal) maupun dari `failed` (keputusan menyusul).
3. Tanpa `p_switch_to_cash`: `paid` → `payment_status = 'paid'`, `paid_at = now()`, **`status = 'confirmed'`** (transaksi masuk omzet); `failed` → `payment_status = 'failed'`, `status` **tetap `draft`**, dan kasir wajib memilih jalan keluar — ganti tunai (panggil ulang dengan `p_switch_to_cash`) atau void.
4. `fn_close_store` (§7.6) mengembalikan `warnings[]` bila masih ada transaksi `draft` pada tanggal itu, supaya QR yang terlupakan ketahuan sebelum toko dikunci.

**Bila memakai payment gateway sungguhan** (R1), kebijakan pemanggil berubah — status tidak boleh diubah kasir: `POST /payments/webhook` dengan verifikasi signature yang memanggil, dan pemanggilan manual dibatasi owner di backend. Mesin status di database **tidak berubah** oleh R1; hanya kebijakan siapa boleh memanggil yang ditetapkan backend.

### 7.3 `fn_correct_stock`

```sql
fn_correct_stock(
  p_product_id uuid,
  p_location   stock_location,
  p_qty        integer,      -- jumlah mutlak koreksi
  p_direction  text,         -- 'tambah' | 'kurang'
  p_reason     text,
  p_actor      uuid,
  p_session_id uuid default null
) returns stock_movements
```

Hanya menulis movement bertipe `koreksi` dengan `reason` wajib. **Hanya owner** — ditegakkan di fungsi dengan membaca `profiles.role` milik `p_actor`; selain owner → `FORBIDDEN`. Bila `p_session_id` menunjuk sesi opname, koreksi wajib mereferensikan sesi tersebut agar jejaknya terlihat di laporan opname.

### 7.4 `fn_open_opname` dan `fn_lock_opname`

Belum ada di system design, diusulkan di sini karena penyalinan saldo dan penguncian harus atomik.

- `fn_open_opname(p_actor uuid) returns uuid` — menolak bila sudah ada sesi `draft` (`OPNAME_ALREADY_OPEN`); menyalin semua baris `stock_balances` ke `opname_items.system_qty`.
- `fn_fill_opname_batch(p_session_id uuid, p_actor uuid, p_items jsonb) returns integer` — memvalidasi Owner aktif dan sesi `draft`, lalu memperbarui seluruh item yang dikirim dengan satu statement. Bila ada produk/lokasi yang tidak cocok atau jumlah tidak valid, seluruh batch dibatalkan. RPC ini menggantikan update satu item per request agar penyimpanan sesi besar tidak timeout atau tersimpan sebagian.
- `fn_lock_opname(p_session_id uuid, p_actor uuid) returns void` — `draft` → `locked`, isi `locked_by`/`locked_at`; sesi `locked` tidak bisa diubah (`OPNAME_LOCKED`).

**Opname hanya boleh dibuka saat toko tidak melayani.** `system_qty` adalah foto saldo pada detik sesi dibuka; kalau penjualan dan penggorengan tetap jalan selama owner menghitung, angkanya sudah bergeser dan selisihnya palsu — target akurasi ≥ 95% jadi tidak mungkin dicapai. Karena itu `fn_open_opname` menolak bila ada sesi toko `open` (`STORE_OPEN`), dan pesannya mengarahkan owner membuka opname sebelum toko buka atau setelah tutup.

```sql
-- langkah penjaga di fn_open_opname
if exists (select 1 from closing_sessions where status = 'open') then
  raise exception 'STORE_OPEN: opname hanya boleh dibuka di luar jam layanan';
end if;
```

**Interaksi dengan §7.6 langkah 1:** `fn_close_store` boleh membuat sesinya sendiri, jadi "tidak ada sesi `open`" bukan jaminan toko sedang tidak melayani. Penjaga di atas memeriksa **status sesi**, bukan keberadaan sesi, sehingga tetap benar. Bila kasir belum pernah menekan "Buka toko" hari itu, memang tidak ada baris `open` — dan itu berarti toko belum dibuka secara sistem, bukan bahwa opname boleh jalan sembarangan. Owner tetap wajib menutup toko lebih dulu bila hari itu sudah ada penjualan.

**Setelah lock, selisih menjadi koreksi.** `fn_lock_opname` menulis satu movement `koreksi` per baris `opname_items` dengan `diff <> 0`, membawa `opname_session_id` dan `reason = 'hasil opname'`, lalu menyesuaikan saldo. Alasannya: PRD menyebut angka opname dipakai untuk **dicocokkan** dengan stok fisik; kalau sistem tidak ikut disesuaikan, owner harus membuat koreksi satu per satu dan hasil audit tidak pernah masuk ke ledger. Ini tetap mematuhi "angka terkunci tidak bisa diubah sembarangan" karena koreksinya **otomatis dan terlacak** ke sesi opname, bukan timpaan bebas.

**Akurasi dihitung per kategori**, karena menjumlahkan `potong`, `porsi`, dan `botol` dalam satu pecahan membuat item bervolume besar mendominasi:

```
akurasi(kategori) = 1 − sum(abs(diff)) / nullif(sum(system_qty), 0)
```

`nullif` menjaga pembagi nol bila tidak ada baris terisi. Target "≥ 95%" di Project Plan dihitung pada kategori `potongan_ayam` (barang bernilai tertinggi), dan angka gabungan hanya informatif.

### 7.5 `fn_log_perkedel_allocation`

```sql
fn_log_perkedel_allocation(
  p_product_id uuid,
  p_qty        integer,
  p_actor      uuid,
  p_note       text default null
) returns stock_movements
```

Mencatat porsi yang dipisahkan saat pemotongan untuk perkedel. Tidak mengubah saldo mana pun (`from_location` dan `to_location` keduanya null), hanya menulis satu baris `stock_movements` bertipe `alokasi_perkedel` untuk keperluan `v_perkedel_ratio` dan EDA rasio sisa ayam. Dipanggil dari `POST /stock/in` ketika staf mencatat pemisahan bahan perkedel.

**Fungsi ini hanya mencatat bahan, bukan hasil.** Saldo perkedel bertambah lewat `produksi_perkedel` dari `POST /stock/perkedel-production` (staf dapur atau owner, `closing_session_id` null). **Sejak 0018** `fn_close_store` tidak lagi mencatat produksi, dan **sejak 0022** produksi memakai saldo bahan lintas hari (potongan mentah dan sisa goreng) lewat `fn_inventory_perkedel_production` — lihat [bagian FS-06](#fs-06--ledger-bahan-perkedel-dan-koreksi-persediaan).

### 7.6 `fn_open_store` dan `fn_close_store`

Dua fungsi untuk siklus operasional harian. **Radit & Fawwaz, 19 Nov:** fitur tutup toko ada di MVP, dan owner maupun kasir boleh melakukannya.

```sql
fn_open_store(p_actor uuid, p_note text default null) returns uuid
fn_close_store(
  p_actor           uuid,
  p_sisa_etalase    jsonb,   -- [{product_id, qty_sisa}]
  p_hasil_perkedel  jsonb,   -- [{product_id, qty_hasil}]
  p_note            text default null
) returns jsonb   -- { session, warnings }
```

Dua penyesuaian signature terhadap draf awal (diterapkan di migrasi 0010 dan teruji):

- `fn_open_store` menerima `p_note` opsional. Langkah 4 di bawah mewajibkan alasan bila `session_no > 1`, padahal signature lama `fn_open_store(p_actor uuid)` tidak punya parameternya — fungsi kini menolak buka ulang tanpa alasan dengan `VALIDATION_ERROR`.
- `fn_close_store` mengembalikan `{session, warnings}`, bukan baris `closing_sessions` mentah, karena langkah 3 mewajibkan peringatan (selisih fisik lebih banyak dari sistem, transaksi QR `draft` yang tersisa) sampai ke kasir — tipe `closing_sessions` tidak bisa membawanya.

**`fn_open_store`** — dipakai untuk buka pertama **dan** buka ulang:

1. Tentukan `business_date` = tanggal WIB saat ini.
2. Tolak bila masih ada sesi `open` (`STORE_ALREADY_OPEN`) — apa pun tanggalnya. Toko hanya bisa buka sekali pada satu waktu; buka ulang harus didahului tutup.
3. Hitung `session_no` = `max(session_no) + 1` untuk `business_date` itu (1 bila belum ada).
4. Insert `closing_sessions` dengan `status = 'open'`, `opened_by = p_actor`, `session_no`. Bila `session_no > 1`, `p_note` wajib — itu alasan buka ulang.
5. Kembalikan `id` sesi.

Tidak ada `STORE_ALREADY_CLOSED`: toko boleh buka lagi di hari yang sama, karena jam tutup mengikuti kebijakan toko (keputusan Radit & Fawwaz, 22 Nov).

**`fn_close_store`** (satu transaksi database):

1. **Ambil sesi terbaru atau buat sendiri.** Cari baris dengan `business_date` hari ini dan `session_no` terbesar. Bila belum ada sama sekali, buat sendiri (`session_no = 1`, `status = 'open'`, `note = 'dibuka otomatis saat tutup toko'`) — **jangan** gagalkan dengan `STORE_NOT_OPEN`. Alasannya: buka toko tidak wajib (`open-questions` H31), jadi kasir yang lupa menekan "Buka toko" tidak boleh terhalang menutup toko.

   ```sql
   select * into v_sess from closing_sessions
   where business_date = v_date
   order by session_no desc
   limit 1
   for update;

   if not found then
     insert into closing_sessions (business_date, session_no, status, opened_by, note)
     values (v_date, 1, 'open', p_actor, 'dibuka otomatis saat tutup toko')
     returning * into v_sess;
   elsif v_sess.status = 'closed' then
     raise exception 'STORE_ALREADY_CLOSED: sesi % hari % sudah ditutup', v_sess.session_no, v_date;
   end if;
   ```

2. Ambil semua transaksi `confirmed` **hari itu** (bukan hanya sesi ini), hitung `total_omzet` dan `total_transaksi` **kumulatif**. **Transaksi `cancelled` tidak dihitung.** Kumulatif dipakai supaya penutupan kedua tidak membuat omzet hari itu terlihat turun. Kumpulkan juga transaksi `draft` (QR belum lunas) ke `warnings[]` agar tidak terlupakan (§7.2.5).
3. Untuk tiap item `p_sisa_etalase`: validasi produk berkategori `potongan_ayam` dan `qty_sisa > 0`.
   - **Bila `qty_sisa ≤ saldo etalase`:** panggil `fn_move_stock` dengan `type = 'sisa_ke_perkedel'`, `closing_session_id` = sesi ini.
   - **Bila `qty_sisa > saldo etalase`:** jangan gagalkan penutupan. Catat dulu `koreksi` sebesar selisihnya ( dengan `reason = 'selisih saat tutup toko: fisik lebih banyak dari sistem'`, `closing_session_id` = sesi ini), **lalu** catat `sisa_ke_perkedel`. Selisihnya dikembalikan di response sebagai `warnings[]` agar kasir tahu ada penjualan yang luput dicatat.
   
   Alasannya: kondisi "fisik lebih banyak dari sistem" adalah hal biasa di warung — satu penjualan luput dicatat, atau satu potong terlewat saat input. Kalau `fn_close_store` menolak, kasir **tidak bisa menutup toko sama sekali** pada jam 20.00, dan satu-satunya jalan keluar adalah owner yang mungkin sudah pulang. Itu kegagalan operasional, bukan validasi yang berguna.
4. ~~Untuk tiap item `p_hasil_perkedel`: catat `produksi_perkedel` di `gudang`.~~ **Dicabut sejak 0018:** `p_hasil_perkedel` wajib array kosong (`VALIDATION_ERROR: catat produksi melalui Persediaan`). Sisa etalase dari langkah 3 masuk saldo bahan perkedel (0022) dan diproduksi staf dapur atau owner lewat Persediaan.
5. Set `status = 'closed'`, `closed_by = p_actor`, `closed_at = now()`, `total_omzet`, `total_transaksi`.
6. Setelah ini, `fn_create_transaction` untuk tanggal tersebut menolak dengan `STORE_CLOSED`.

**Siapa yang mencatat sisa etalase:** **kasir**, bukan staf dapur. Alasannya dari segi bisnis:

- Kasir adalah orang terakhir yang menyentuh etalase — ia yang menjual sepanjang hari dan tahu apa yang tersisa saat transaksi berhenti.
- Staf dapur sudah pulang atau sedang membersihkan; memanggil mereka kembali hanya untuk mencatat sisa menambah satu serah-terima yang bisa salah.
- Penjualan berhenti adalah keputusan kasir, jadi pencatatan sisa ada di momen dan orang yang sama.
- Staf dapur atau owner mencatat **produksi perkedel** lewat Persediaan dari saldo bahan lintas hari (keputusan rapat 5 Des, migrasi 0022). Kasir tidak mencatat produksi, termasuk saat tutup toko (0018).

Karena owner juga boleh menutup toko, `fn_close_store` menerima `p_actor` bertipe apa pun selama role-nya `kasir` atau `owner`; pengecekan role dilakukan backend.

**Sejak 0018 (strict closing, hasil review FS-07):** aturan toleransi selisih di atas **dicabut**. Penutupan kini menolak bila laporan fisik ≠ saldo DB: `qty_sisa` wajib sama persis dengan saldo etalase (`VALIDATION_ERROR: stok fisik berbeda; koreksi oleh owner terlebih dahulu`), semua stok etalase — termasuk produk nonaktif — wajib dilaporkan, produk duplikat di payload ditolak, dan transaksi `draft` pada tanggal sesi wajib selesai dulu. Alasannya: selisih yang ditoleransi saat close (0010) membuat `total_omzet` tercatat dari data yang belum diverifikasi; koreksi stok memang wewenang owner (N-4), jadi selisih dibereskan **sebelum** tutup buku, bukan di dalamnya. `hasil_perkedel` juga tidak lagi diterima saat close — produksi dicatat lewat Persediaan (batch §7.7). Versi 0019 merekonsiliasi fungsi ini dengan seluruh hardening 0014–0015.

**Yang tidak dicatat di sini:** sisa ayam yang **dibuang** (bukan dijadikan perkedel). Aturan PRD menyebut sisa tidak dibuang, jadi tidak ada jalur untuk itu; kalau ternyata ada, gunakan `fn_correct_stock` dengan alasan.

---

### 7.7 Fungsi batch stok dan idempotensi (`fn_stock_in_batch`, `fn_fry_batch`, `fn_perkedel_production_batch`)

Ditambahkan 0016 (atomicity batch) dan direkonsiliasi 0019; idempotensi ditambahkan 0021. Ketiganya menjawab temuan audit OWASP A04: `stock.service.ts` versi awal memanggil `fn_move_stock` per item di luar transaksi, sehingga kegagalan di tengah batch menyisakan stok setengah tercatat, dan retry jaringan menggandakan mutasi.

```sql
fn_stock_in_batch(p_actor uuid, p_items jsonb, p_note text, p_client_ref uuid default null) returns jsonb
fn_fry_batch(p_actor uuid, p_items jsonb, p_note text, p_client_ref uuid default null)     returns jsonb
fn_perkedel_production_batch(p_actor uuid, p_items jsonb, p_note text, p_client_ref uuid default null) returns jsonb
```

Aturan yang ditegakkan (semua di dalam fungsi):

1. **Satu RPC = satu transaksi** — kegagalan di tengah batch membatalkan seluruh batch; tidak ada partial write.
2. **Idempotensi** (`0021`, tabel `stock_batch_refs` §5.15): `client_ref` sama diproses tepat sekali; permintaan ulang mengembalikan hasil tersimpan + `deduplicated: true` tanpa menyentuh stok. `p_client_ref` berdefault `null` hanya demi kompatibilitas pemanggil lama selama masa transisi frontend.
3. **`client_ref` wajib di lapisan backend** (Joi) — retry dengan ref sama tidak menggandakan stok, paritas dengan `transactions.client_ref` (§5.5).
4. **Duplikat `product_id` dalam `items` ditolak** `VALIDATION_ERROR` — seragam di ketiga fungsi (0021 menambahkan cek ini ke `fn_fry_batch` dan `fn_perkedel_production_batch`, yang sebelumnya hanya ada di stock-in).
5. Bentuk movement tetap lewat `fn_move_stock` (§7.1), jadi seluruh gate role, bentuk §5.4.1, dan penulisan ledger tidak terduplikasi.

`fn_stock_in_batch` juga satu-satunya jalur yang boleh memicu `fn_log_perkedel_allocation` dalam satu batch dengan `masuk` (invariant `qty + alokasi_perkedel = total_potong` dicek di sini, bukan di backend).

Sejak migrasi 0022, produksi memakai `fn_inventory_perkedel_production` dan akses `service_role` ke `fn_perkedel_production_batch` dicabut. Rincian ledger dan idempotensi operasi baru ada di [bagian FS-06](#fs-06--ledger-bahan-perkedel-dan-koreksi-persediaan).

---

## 8. View untuk DS dan dasbor

Semua view memakai `created_at at time zone 'Asia/Jakarta'` agar tanggal/jam mengikuti WIB.

**Setiap view analitik yang membaca `transactions` atau `stock_movements` wajib mengekspos `is_dummy`** sebagai kolom (bukan filter). Alasannya: data seed DS diberi `is_dummy = true`, dan DS harus bisa memisahkan data dummy dari data asli di analisis mana pun. Kalau hanya `v_daily_sales` yang punya kolom itu, `v_hourly_sales`, `v_hourly_frying`, dan `v_perkedel_ratio` akan mencampur keduanya tanpa cara memisahkannya. `v_stock_reconciliation` adalah pengecualian yang disengaja: ia membandingkan saldo dengan **seluruh** ledger dalam satu pembanding, jadi memecah perhitungannya per penanda dummy justru menghasilkan selisih palsu.

**Tetapi mengekspos kolom saja tidak cukup — harus ada aturan filter default.** Endpoint `/reports/*` dan dashboard owner **memfilter `is_dummy = false`** secara default. Default ini diatur env backend `INCLUDE_DUMMY_DATA`: `false` di project produksi, `true` di project demo yang hanya berisi seed DS (Q2). Urutan prioritasnya:

1. Di `/reports/*`, parameter `include_dummy` (owner saja, `true` atau `false`) **menimpa** env untuk request itu. Tanpa parameter, nilai env yang dipakai.
2. `/internal/sales-summary` **tidak menerima** parameter `include_dummy` dan selalu mengikuti env, supaya AI service tidak bisa ikut menghitung data seed di project produksi. Tanpa aturan ini, data seed DS dan data asli bercampur di laporan yang dilihat Mas Fawad, dan angka omzet demo tidak bisa dibedakan dari data karangan.

> **Peringatan strategi seed:** impor langsung ke `transactions`/`transaction_items`/`stock_movements` **tidak** mengubah `stock_balances` (impor tidak lewat fungsi), sehingga `v_stock_reconciliation` menunjukkan selisih — yang oleh dokumen ini sendiri didefinisikan sebagai bug. **Keputusan Q2 (28 Nov):** seed diimpor ke **project Supabase demo yang terpisah** dari produksi, dan di project itu `stock_balances` wajib sama dengan ledger setelah impor (`v_stock_reconciliation = 0`). Caranya ditentukan FS: impor lewat fungsi dengan `created_at` eksplisit, atau langkah seed yang membangun saldo dari ledger. Lihat `open-questions` Q2.

**Catatan FS-14 (15 Des 2026):** impor data demo November sengaja tidak mengubah `stock_balances` agar saldo Desember yang dipakai demo tetap utuh. Karena `v_stock_reconciliation` saat ini masih menjumlahkan seluruh ledger (termasuk dummy), hasilnya menunjukkan **18 dari 24** pasangan produk/lokasi berselisih — ini wajar untuk seed historis dan bukan bug operasional. Perbaikan view agar hanya menghitung movement non-dummy direncanakan di PR terpisah; sampai itu, catatan Q2 di atas berlaku untuk seed yang membangun saldo, bukan impor historis ini.

| View | Kolom utama | Dipakai |
| --- | --- | --- |
| `v_daily_sales` | `tanggal`, `jumlah_transaksi`, `total_omzet`, `is_dummy` | FS-08, DS-07 |
| `v_hourly_sales` | `tanggal`, `jam`, `product_id`, `qty`, `omzet`, `is_dummy` | FS-08, DS-07 |
| `v_hourly_frying` | `tanggal`, `jam`, `product_id`, `qty_goreng`, `is_dummy` (dari `stock_movements.type = 'goreng'`) | DS-07 (jam sibuk) |
| `v_perkedel_ratio` | `tanggal`, `qty_alokasi_potong`, `qty_sisa_tutup`, `qty_produksi_perkedel`, `is_dummy` | DS-07 |
| `v_stock_current` | `product_id`, `nama`, `kategori`, `location`, `qty`, `min_stock`, `is_below_min` | FS-13, AI-06 |
| `v_paket_availability` | `paket_product_id`, `paket_nama`, `available`, `komponen_penghambat` | FS-07 (kasir), FS-13 |
| `v_daily_losses` | `tanggal`, `reason_code`, `jumlah_void`, `total_kerugian`, `kerugian_kasir`, `kerugian_toko` | FS-08 (owner) |
| `v_cancelled_transactions` | `tanggal`, `transaction_id`, `kasir`, `total`, `reason_code`, `cancel_reason`, `loss_bearer`, `loss_settled_at`, `cancelled_by`, `cancelled_at` | FS-07, FS-08 (buku kas) |
| `v_stock_reconciliation` | `product_id`, `location`, `saldo`, `total_movement`, `selisih` | DS-12, QA |

**Aturan penting untuk `v_daily_sales`, `v_hourly_sales`, dan `v_hourly_frying`:** semuanya **hanya menghitung transaksi `status = 'confirmed'`**. Transaksi `cancelled` (void karena salah input, atau ojol batal) dan `draft` (QR belum lunas) tidak boleh muncul sebagai penjualan. Tanpa filter ini, dashboard akan menampilkan omzet yang tidak pernah diterima toko.

`v_perkedel_ratio` **tidak** menyimpan satu kolom `rasio`. Ia mengekspos tiga angka mentah per hari, dan DS yang menghitung rasio di notebook:

| Kolom | Arti |
| --- | --- |
| `qty_alokasi_potong` | potongan **mentah** yang dipisah untuk perkedel saat pemotongan |
| `qty_sisa_tutup` | ayam **matang** sisa yang diolah jadi perkedel saat tutup toko |
| `qty_produksi_perkedel` | jumlah perkedel yang dihasilkan |

Alasannya: mencampur keduanya jadi satu `rasio` membuat dua fenomena bisnis berbeda terlihat sama — pemborosan bahan mentah saat memotong vs sisa produk matang yang tidak terjual. Rekomendasi jadwal goreng DS akan salah arah kalau keduanya dijumlahkan. Rumus rasio dan cara membacanya menjadi tanggung jawab DS di notebook (dan harus masuk ke DS-01/DS-07).

`v_daily_losses` memisahkan dua jenis kerugian menurut **pembagian yang saya usulkan** (kasir vs toko — lihat `open-questions` M8), dan **dipecah per `reason_code`** agar owner tahu penyebabnya:

| Kolom | Sumber | Arti |
| --- | --- | --- |
| `kerugian_kasir` | `transactions` dengan `loss_bearer = 'kasir'` | salah input yang sudah dibayar; ditanggung kasir, dicatat per kasir untuk pelunasan |
| `kerugian_toko` | `transactions` dengan `loss_bearer = 'toko'` | pesanan COD dibatalkan kurir |

`loss_bearer` disimpan eksplisit, bukan disimpulkan dari `channel`. Menyimpulkannya dari kanal membuat void non-ojol dengan `p_charge_kasir = false` menghilang dari laporan — kerugiannya nyata tetapi tidak tercatat di mana pun.

**`v_cancelled_transactions` adalah buku kas pembatalan.** Satu baris per pesanan yang sudah dibayar lalu dibatalkan, lengkap dengan alasannya:

```sql
create view v_cancelled_transactions as
select (t.created_at at time zone 'Asia/Jakarta')::date as tanggal,
       t.id            as transaction_id,
       k.nama          as kasir,
       t.total,
       t.cancel_reason_code as reason_code,
       t.cancel_reason,
       t.loss_bearer,
       t.loss_settled_at,
       c.nama          as cancelled_by,
       t.cancelled_at,
       t.channel,
       t.payment_status
from transactions t
join profiles k on k.id = t.kasir_id
left join profiles c on c.id = t.cancelled_by
where t.status = 'cancelled'
order by t.cancelled_at desc;
```

Inti jawabannya untuk kebutuhan pembukuan: **baris transaksi tidak pernah dihapus atau ditimpa.** Yang berubah hanya `status`, dua kolom alasan, dan kolom audit pembatalan — sehingga laporan bisa menampilkan pesanan itu sebagai "sudah dibayar, dibatalkan, alasan X, ditanggung Y" tanpa kehilangan jejak uang yang benar-benar masuk maupun barang yang benar-benar keluar.

`v_stock_reconciliation` membandingkan saldo dengan jumlah movement, memakai **whitelist tipe yang mengubah saldo** (§5.4.1). Tujuannya agar DS-12 ("sisa stok per potongan 100% sama dengan hitungan manual") bisa diuji tanpa menghitung ulang manual, dan agar `alokasi_perkedel` tidak terlihat sebagai selisih palsu. Baris dengan `selisih <> 0` adalah bug, bukan data normal.

`v_stock_current` membaca ambang dari `stock_thresholds` (§5.3.1), bukan dari `products`:

```sql
create view v_stock_current as
select sb.product_id,
       p.nama,
       sb.location,
       sb.qty,
       t.min_stock,
       (t.min_stock is not null and sb.qty <= t.min_stock) as is_below_min
from stock_balances sb
join products p on p.id = sb.product_id
left join stock_thresholds t
       on t.product_id = sb.product_id and t.location = sb.location
where p.is_active;
```

`is_below_min` hanya true bila ambang **sudah ditetapkan** (`min_stock is not null`). Baris yang belum punya ambang bernilai `null` pada `min_stock` dan tidak pernah ditandai menipis. Ini berbeda dari versi lama yang memakai `min_stock > 0` — dengan cara lama, ambang sah `0` ("ingatkan saat habis") tidak akan pernah berbunyi.

**Peringatan stok hanya untuk internal.** `v_stock_current` adalah view internal; tidak ada endpoint publik dan tidak ada halaman yang bisa diakses pelanggan. Jawaban 19 Nov: peringatan hanya tampil di layar kasir, staf dapur, dan owner. Karena frontend hanya memanggil backend dan semua endpoint ber-role, pelanggan tidak punya jalur untuk melihatnya — tetapi ini juga berarti **tidak boleh ada halaman "menu publik" yang menampilkan sisa stok**; menu publik, bila dibuat nanti, hanya menampilkan produk yang tersedia (boolean), bukan angkanya.

`v_paket_availability` menurunkan ketersediaan tiap paket dari stok komponennya:

```sql
create view v_paket_availability as
select b.paket_product_id,
       p.nama as paket_nama,
       -- komponen nonaktif => paket tidak tersedia, bukan diabaikan
       -- komponen track_stock = false tidak membatasi (dianggap tak terbatas)
       case when bool_and(pp.is_active)
            then (min(floor(coalesce(sb.qty, 0)::numeric / b.qty))
                    filter (where pp.track_stock))::int
            else 0
       end as available,
       -- komponen penghambat: nonaktif diurutkan paling awal; komponen untracked ikut bila nonaktif
       (array_agg(pp.nama
                  order by case when pp.is_active
                                then floor(coalesce(sb.qty, 0)::numeric / b.qty)
                                else -1 end,
                           pp.nama)
        filter (where pp.track_stock or not pp.is_active))[1] as komponen_penghambat
from paket_items b
join products p  on p.id = b.paket_product_id
join products pp on pp.id = b.component_product_id
left join stock_balances sb
       on sb.product_id = b.component_product_id
      and sb.location = fn_sales_location(pp.kategori)   -- lihat §7.0
where p.is_active
group by b.paket_product_id, p.nama;
```

**Tiga kesalahan yang diperbaiki di sini** (ditemukan review H-02, 21 Nov):

1. `min()` mengabaikan `NULL`. Komponen tanpa baris `stock_balances` menghasilkan `NULL` dan dilewati, sehingga paket tampak tersedia dari komponen lain. Sekarang `coalesce(sb.qty, 0)`.
2. `where pp.is_active` **membuang** komponen nonaktif dari perhitungan — bukan menjadikan paket tidak tersedia. Kasir melihat `available: 5` lalu ditolak `VALIDATION_ERROR` saat menekan bayar, dan paket yang seluruh komponennya nonaktif hilang dari view alih-alih tampil 0. Sekarang `bool_and(pp.is_active)`.
3. `case when ... then 'etalase' else 'gudang' end` tanpa cast diresolusi sebagai `text`, dan tidak ada operator `stock_location = text` → **`create view` gagal compile**. Sekarang lewat `fn_sales_location()` yang bertipe `stock_location`.

`available` = 0 berarti paket tidak bisa dipesan; `available` bernilai `null` berarti semua komponennya tanpa stok fisik sehingga ketersediaannya tidak dibatasi. `komponen_penghambat` dipakai untuk pesan seperti "Paket Besar Dada Atas tidak bisa dipesan: Dada Atas kurang". Nama kolom ini disamakan dengan System Design dan tabel view di atas. View hanya untuk tampilan; `fn_create_transaction` tetap menghitung ulang dengan data terkunci (§7.2 langkah 6).

---

## 9. RLS dan hak akses

### 9.1 RLS

- RLS aktif di **semua** tabel.
- **Tidak ada policy sama sekali.** Tidak ada policy untuk `anon`, tidak ada policy tulis untuk `authenticated`, dan **tidak ada policy baca untuk `profiles`** — frontend tidak pernah memanggil Supabase langsung (keputusan D2), backend memakai `service_role` yang melewati RLS, sehingga policy baca `profiles` untuk `GET /auth/me` tidak akan pernah dievaluasi. RLS tanpa policy lebih mudah diaudit daripada RLS dengan satu policy yang tidak terpakai.
- Semua tabel memakai `revoke all ... from anon, authenticated`; akses penuh hanya `service_role`.
- View dijalankan dengan **hak pemilik** (tanpa `security_invoker`), disengaja dan teruji: dengan `security_invoker`, pembaca view harus punya `select` pada tabel dasar — padahal tabel dasar dikunci RLS tanpa policy, sehingga role `ds_reader` (§9.1.1) mustahil membaca apa pun (terbukti `permission denied for table transactions` saat probe). Dengan hak pemilik, base table tetap terkunci untuk semua non-owner, dan akses view dikendalikan murni lewat grant: `anon`/`authenticated` tidak diberi hak apa pun pada view (dicabut di 0013 — loop revoke 0012 hanya mencakup `pg_tables`, view luput), `service_role` dan role DS diberi `select` view secara eksplisit.
- **Fungsi wajib dicabut EXECUTE-nya** — lihat §7 pembuka. Tanpa itu semua poin di atas tidak berarti, karena fungsi `security definer` bisa dipanggil langsung lewat `/rest/v1/rpc/` dan melewati RLS.

### 9.1.1 Akses Data Science

`SUPABASE_READONLY_KEY` **tidak ada di Supabase**; kunci bawaannya hanya `anon` dan `service_role`. Rencana lama di `system-design.md` menuntut variabel environment yang mustahil diisi. Gantinya:

| Peran | Cara akses | Hak |
| --- | --- | --- |
| `ds_reader` | connection string Postgres (`DS_DATABASE_URL`) | `select` pada semua view analitik (`v_*`) dan `perkedel_material_balance` (0023) |
| `ds_writer` | connection string Postgres | `ds_reader` + `insert, update` **hanya** pada `stock_forecasts` |

Streamlit dan job batch DS konek lewat connection string, bukan REST key — karena Streamlit berjalan di server DS sendiri, bukan di browser, sehingga tidak ada alasan memakai jalur anon.

Variabel di `data-science/.env.example` diganti dari `SUPABASE_URL`/`SUPABASE_READONLY_KEY` menjadi `DS_DATABASE_URL`.

### 9.2 Matriks hak akses per role

**Radit & Fawwaz, 19 Nov** menulis tiga kalimat: owner boleh semuanya, kasir melihat stok saja, staf dapur input stok. **Tabel per kemampuan di bawah adalah perluasan saya** atas tiga kalimat itu — misalnya hak kasir membuat transaksi dan menutup toko adalah keputusan desain saya, bukan pernyataan Fawwaz. Tabel ini dipakai backend untuk cek role di setiap endpoint. **Sejak migrasi 0014 (hasil red team), sebagian besar baris matriks juga ditegakkan di dalam fungsi Postgres** — bukan hanya backend: `fn_create_transaction`/`fn_open_store`/`fn_close_store`/`fn_settle_payment`/`fn_cancel_ojol_order` menolak selain kasir–owner, `fn_move_stock` menolak sesuai tipe movement (masuk/goreng → staf dapur–owner; jual/sisa_ke_perkedel → kasir–owner; koreksi → kasir–owner, jalur API tetap `fn_correct_stock` owner-only), dan `fn_void_transaction` menolak kasir yang membatalkan transaksi milik orang lain. **Sejak migrasi 0015 (red team insider): semua fungsi juga menolak akun `is_active = false`** (`fn_assert_active`), `koreksi` di `fn_move_stock` menjadi owner-only (auto-koreksi tutup toko ditulis langsung oleh `fn_close_store`), `produksi_perkedel` di-gate staf dapur–owner + wajib kategori perkedel, dan `fn_open_store`/`fn_lock_opname` saling mengunci dengan sesi opname draft.

| Kemampuan | Owner | Kasir | Staf dapur |
| --- | :---: | :---: | :---: |
| Login & lihat profil sendiri | ✅ | ✅ | ✅ |
| Lihat stok (`GET /stock`) | ✅ | ✅ | ✅ |
| Lihat peringatan stok menipis | ✅ | ✅ | ✅ |
| Input stok masuk (`POST /stock/in`) | ✅ | ❌ | ✅ |
| Mutasi goreng (`POST /stock/fry`) | ✅ | ❌ | ✅ |
| Catat alokasi perkedel saat potong | ✅ | ❌ | ✅ |
| Buat transaksi kasir (`POST /transactions`) | ✅ | ✅ | ❌ |
| Void transaksi salah input | ✅ (semua kode) | ✅ **hanya `salah_input`** | ❌ |
| Batalkan pesanan ojol | ✅ | ✅ | ❌ |
| Buka toko (`fn_open_store`) | ✅ | ✅ | ❌ |
| Tutup toko (`fn_close_store`) — termasuk `sisa_ke_perkedel` (produksi perkedel lewat Persediaan sejak 0018) | ✅ | ✅ | ❌ |
| Buka ulang toko setelah tutup (`fn_open_store`, `session_no` naik) | ✅ | ✅ | ❌ |
| Lihat omzet & laporan | ✅ | ❌ | ❌ |
| Lihat dashboard & prediksi | ✅ | ❌ | ❌ |
| Stock opname (buka, isi, kunci) | ✅ | ❌ | ❌ |
| Koreksi stok (`fn_correct_stock`) | ✅ | ❌ | ❌ |
| Kelola produk & paket (CRUD) | ✅ | ❌ | ❌ |
| Baca chat log | ✅ | ❌ | ❌ |
| Baca daftar ulasan | ✅ | ✅ | ❌ |
| Tandai kerugian kasir sudah disetor | ✅ | ❌ | ❌ |
| Catat ulasan | ✅ | ✅ | ❌ |
| Chatbot asisten | ✅ | ❌ | ❌ |

**Catatan penting yang membedakan jawaban ini dari asumsi awal saya:**

- **Kasir tidak boleh input stok.** Jawaban menyebut "kasir bisa melihat stok saja" — jadi kasir hanya membaca, tidak menulis persediaan. Ini berbeda dari dugaanku sebelumnya yang mengira kasir boleh mencatat sisa etalase saat tutup toko.
- **Namun kasir boleh tutup toko**, dan tutup toko menulis movement `sisa_ke_perkedel`. Jadi ada pengecualian sempit: kasir boleh menulis movement tersebut hanya lewat `fn_close_store`, bukan lewat `POST /stock/*`. Sejak 0018 tutup toko tidak lagi menulis `produksi_perkedel`. Staf dapur tidak boleh tutup toko walaupun ia boleh menulis movement lain.
- **Staf dapur tidak boleh melihat omzet.** Aksesnya murni persediaan.
- Owner punya akses penuh, termasuk bertindak sebagai kasir.

Pengecualian kasir di atas sudah **diputuskan**, bukan lagi konflik terbuka: M5 menjawab bahwa kasir yang mencatat sisa etalase, jadi kasir memang menulis stok lewat satu jalur terkontrol. T5 dan H29 ditutup.

### 9.3 Baris saldo dibuat di muka (memperbaiki bug opname)

Sebelumnya baris `stock_balances` dibuat *lazily* saat ada movement pertama. Itu bug: `fn_open_opname` menyalin baris yang ada, sehingga produk yang belum pernah bergerak **tidak ikut terhitung** dan selisihnya tidak pernah terdeteksi.

Perbaikan: setelah produk dan lokasi ditetapkan, buat semua kombinasi yang masuk akal sekaligus dengan saldo 0.

```sql
-- dipanggil setiap kali produk baru dibuat, dan sekali saat migrasi awal
insert into stock_balances (product_id, location, qty)
select p.id, loc.location, 0
from products p
cross join lateral (
  select unnest(
    case p.kategori
      when 'potongan_ayam' then array['freezer','etalase']::stock_location[]
      else                      array['gudang']::stock_location[]
    end
  ) as location
) loc
where p.kategori <> 'paket' and p.track_stock
on conflict (product_id, location) do nothing;
```

Dijalankan sebagai trigger `after insert on products` dan `after update of kategori, track_stock`, plus sekali di migrasi, untuk **kedua** tabel (`stock_balances` dan `stock_thresholds` dengan `min_stock = null`). Paket dan produk `track_stock = false` dikecualikan karena memang tidak punya saldo sendiri. Saat `track_stock` berubah `true → false`, baris saldo dan ambang produk itu **dihapus**:

```sql
delete from stock_balances   where product_id = new.id and not new.track_stock;
delete from stock_thresholds where product_id = new.id and not new.track_stock;
```

Perubahan `kategori` atau `track_stock` pada produk yang sudah punya `stock_movements`/`transaction_items` ditolak `PRODUCT_HAS_HISTORY` (§5.2), sehingga baris saldo tidak pernah hilang diam-diam setelah produk bergerak. Dengan ini, opname selalu melihat setiap produk yang seharusnya punya saldo, termasuk yang masih nol.

### 9.4 Menghapus produk

Uji manajemen stok di Project Plan menyebut "tambah, ubah, **hapus**", jadi hapus harus benar-benar bisa. Aturannya dua tingkat:

| Kondisi | Perilaku |
| --- | --- |
| Produk belum punya jejak | **Hapus fisik** diizinkan. `stock_balances` dan `stock_thresholds` ikut terhapus (`on delete cascade`), karena keduanya hanya status saat ini, bukan riwayat |
| Produk sudah punya jejak | **409 `PRODUCT_HAS_HISTORY`**, sarankan nonaktifkan (`is_active = false`) |

**Definisi jejak** = ada baris di salah satu tabel ini: `stock_movements`, `transaction_items`, `paket_items`, `opname_items`, `stock_forecasts`. Semua ini `on delete restrict`, jadi database sendiri yang menolak.

Konsekuensi yang perlu disadari FS: dengan §9.3, setiap produk baru langsung punya baris `stock_balances`, jadi "tidak punya jejak" **tidak** bisa diuji dengan `stock_balances`. Cek jejak harus lewat `stock_movements` dan tabel riwayat lain di atas.

### 9.5 Snapshot nama produk pada struk

`transaction_items` menyimpan `unit_price` sebagai snapshot tetapi **tidak** menyimpan nama produk. Kalau owner mengganti nama produk (diizinkan CRUD), struk lama dan laporan historis akan menampilkan nama baru — dan kalau produknya sampai dihapus, baris item kehilangan jejak nama sepenuhnya.

Karena MVP ini tidak butuh cetak ulang struk bertahun-tahun lalu, **tidak perlu** kolom `product_name` tambahan; jejak tetap ada lewat FK dan `product_id` tidak mungkin dihapus selama ada `transaction_items`. Yang wajib dilakukan: laporan menampilkan nama produk saat ini, dan README menyebut bahwa nama laporan mengikuti data master, bukan snapshot. Kalau nanti butuh arsip struk, tambahkan `product_name_snapshot`.

### 9.6 Akun seed untuk impor DS-03

Impor seed DS-03 butuh akun yang sudah ada di Supabase Auth + `profiles` sebelum script impor dijalankan; tanpa itu `kasir_id`, `created_by`, dan `opened_by`/`closed_by` tidak punya nilai sah. Akun yang dibutuhkan:

| Email | Role `profiles` | Dipakai untuk |
| --- | --- | --- |
| `kasir-seed@madani.local` | `kasir` | `transactions.kasir_id`, `created_by` jual & sisa ke perkedel, `closing_sessions.opened_by`/`closed_by` |
| `staf_dapur-seed@madani.local` | `staf_dapur` | `created_by` masuk, goreng, alokasi/produksi perkedel |
| `owner-seed@madani.local` | `owner` | Uji internal fitur owner (opname, tutup toko, dashboard, chatbot); bukan untuk demo ke mitra |

Pembuatan: lewat Supabase Admin API (`auth.admin.createUser`) agar password memakai aturan Supabase, lalu `upsert` baris `profiles` dengan `id = auth.users.id`. Script: `backend/supabase/seed/seed_users.mjs` (lihat README di folder itu). Password diambil dari environment (`SEED_PASSWORD`) dan **tidak boleh** di-commit. Akun seed hanya untuk pengujian internal tim; wajib dinonaktifkan atau dihapus sebelum demo ke mitra, jadi jangan pakai akun seed sebagai akun demo mitra.

---

## 10. Pemetaan aturan bisnis → penjagaan di database

| Aturan (PRD / Project Plan) | Dijaga oleh |
| --- | --- |
| Stok tidak boleh negatif | `stock_balances.qty check (qty >= 0)` + `fn_move_stock` |
| Minuman racikan dan saus tetap bisa dijual walau tanpa saldo | `products.track_stock = false` dilewati `fn_create_transaction` (§7.2) dan ditolak `fn_move_stock` (§7.1) |
| Perubahan kategori/`track_stock` produk berjejak tidak boleh diam-diam | trigger §9.3 + `PRODUCT_HAS_HISTORY` (§5.2) |
| Setiap perubahan stok tercatat dengan waktu dan user | `stock_movements.created_at`, `created_by` wajib |
| Kasir hanya memotong stok etalase | `fn_move_stock` langkah 3 (lokasi jual per kategori) + `stock_movements_shape` |
| Paket berkomposisi tetap dari daftar produk yang ditentukan owner | `paket_items` + item anak otomatis di `fn_create_transaction` |
| Paket tidak bisa dipesan bila salah satu komponennya kurang **atau nonaktif** | `fn_create_transaction` langkah 6 + filter `pp.is_active` di `v_paket_availability` |
| Tidak ada salah input jumlah yang lolos | `p_total_confirm` + `TOTAL_MISMATCH` + `total` selalu dihitung database (§7.2.1) |
| Setelah dibayar dan salah, kerugian ditanggung kasir, stok tidak kembali | `fn_void_transaction`: `loss_amount = total`, tidak ada movement balik (§7.2.2) |
| Pesanan ojol batal dihitung kerugian toko, bukan kasir | `fn_cancel_ojol_order`: `cancel_reason_code` dipaksa `ojol_batal`, `channel` wajib `ojol`, `loss_bearer = 'toko'` (§7.2.3) |
| Kasir tidak bisa memindahkan kerugiannya ke toko | §7.2.2 langkah 3: kasir hanya boleh `salah_input`, ditegakkan di fungsi lewat `profiles.role` |
| Penjualan berakhir saat tutup toko | sesi **terbaru** `closing_sessions.status` + `STORE_CLOSED` di `fn_create_transaction`; buka ulang = sesi baru |
| Sisa ayam tidak terjual diolah jadi perkedel, tidak dibuang | `sisa_ke_perkedel` (wajib `closing_session_id`) + `produksi_perkedel` lewat `fn_close_store` |
| Peringatan stok tidak boleh dilihat pelanggan | `v_stock_current` internal + semua endpoint ber-role (§9.2) |
| Stock opname terkunci tidak bisa diubah | `opname_sessions.status` + `fn_lock_opname` |
| Koreksi stok harus beralasan | `stock_movements_shape` mewajibkan `reason` untuk `koreksi` |
| Data dummy bisa dipisah dari data asli | `is_dummy` di `transactions`, `stock_movements`, `reviews` |
| Riwayat chatbot tersimpan (checklist B21) | `chat_logs` |
| Akurasi stock opname ≥ 95% bisa diukur | `opname_items.diff` generated + rumus di §5.10 |
| Harga dihitung dari database, bukan frontend | `transaction_items.unit_price` diisi `fn_create_transaction` |
| Hak akses per role | matriks §9.2 dicek backend di setiap endpoint **dan dijaga ulang di dalam fungsi Postgres** (0014) |
| Teks bebas tidak dipakai menyimpan payload berlebihan | CHECK 500 karakter pada `transactions.note`, `transactions.cancel_reason`, `stock_movements.note/reason` (0014, RT-05) |
| Replay `client_ref` dengan keranjang berbeda ditolak | fingerprint channel+method+item dibandingkan sebelum dedup (0014, RT-06) |
| `qty` wajib JSON number | `jsonb_typeof` dicek sebelum cast di `fn_create_transaction` (0014, RT-07) |
| `alokasi_perkedel` hanya lewat jalur tunggal | `fn_move_stock` menolak tipe itu (0014, RT-04) |

---

## 11. Perubahan terhadap draft di `docs/system-design.md`

Draft system design menyebut 12 tabel; rancangan ini menjadi **14 tabel** (`paket_items`, `closing_sessions`, `stock_thresholds` ditambah, `package_rules` dihapus) dengan tambahan kolom dan beberapa fungsi.

| Perubahan | Alasan |
| --- | --- |
| **`paket_items` baru** | Menu paket butuh resep komposisi tetap; tidak bisa diwakili `package_rules` yang hanya berisi batasan |
| **`closing_sessions` baru** | Fitur tutup toko masuk MVP; transaksi harus bisa ditolak setelah toko tutup, dan sisa→perkedel butuh sesi |
| **`stock_thresholds` baru** | Ambang menipis per lokasi; satu `products.min_stock` tidak bisa mewakili arti berbeda di freezer vs etalase |
| `products`: `min_stock` **dihapus** | Pindah ke `stock_thresholds`; `null` = belum ditetapkan, `0` tetap nilai sah |
| `stock_balances.product_id` → `on delete cascade` | Agar produk tanpa jejak bisa dihapus fisik (§9.4) |
| `movement_type`: `masuk_freezer` → `masuk` | Tipe yang sama dipakai untuk barang masuk ke gudang |
| `payment_method`: `transfer` dihapus; `payment_status`: `unpaid`/`refunded` dihapus | Tidak ada bukti kebutuhan; PRD menegaskan tanpa refund |
| `product_unit`: `scoop` dihapus, urutan dirapikan | Nilai `scoop` karangan; `porsi` dipakai nasi |
| `closing_sessions` satu baris per siklus (`session_no`) | Jam tutup tidak saklek; toko bisa tutup–buka beberapa kali sehari |
| `v_stock_reconciliation` baru | Whitelist tipe yang mengubah saldo harus bisa diuji (DS-12) |
| `v_perkedel_ratio` jadi 3 angka mentah | Dua sumber bahan perkedel adalah dua fenomena berbeda |
| `products` + `unit` nilai `paket` | Menandai menu paket; penanda "paket punya resep" ditegakkan `fn_create_transaction` |
| `transaction_items` + `is_from_paket` | Membedakan komponen otomatis dari pilihan kasir saat menelusuri struk |
| `transactions` + `status`, `total_verified`, `loss_amount`, `cancel_reason`, `cancelled_by`, `cancelled_at` | Void salah input (kerugian kasir), pembatalan ojol (kerugian toko), dan konfirmasi total |
| `stock_movements` + `closing_session_id`, tipe `produksi_perkedel` | Tutup toko perlu mengikat sisa ayam ke perkedel yang dihasilkan |
| `fn_void_transaction`, `fn_cancel_ojol_order`, `fn_open_store`, `fn_close_store` baru | Tidak ada mekanisme pembatalan/tutup toko sebelumnya |
| `fn_paket_availability` + `v_paket_availability` baru | Kasir perlu tahu paket mana yang tidak bisa dipesan sebelum menekan bayar |
| `v_daily_losses` baru | Owner perlu melihat kerugian kasir vs kerugian toko secara terpisah |
| `transactions` + `payment_status`, `payment_ref`, `paid_at` | FS-15 membutuhkan status QR yang ter-update |
| `stock_movements` + `opname_session_id`, `reason` | Jejak koreksi dan audit opname |
| `stock_movements.id` → `bigserial` | Ledger append-only; urutan kronologis dan indeks lebih kecil |
| `products` + `unit`, `is_active`; `nama` unique parsial | Satuan potong/porsi/botol dan soft delete (uji CRUD) |
| `products` + `kategori` nilai `lainnya` | Nugget dan menu baru di luar daftar PRD |
| `products` + `track_stock` | Minuman racikan dan saus dijual tanpa saldo fisik (keputusan F2, `data-dictionary.md` §2) |
| `opname_items` + `checked_at`, PK unik `(session_id, product_id, location)` | Mencegah baris ganda saat mengisi fisik |
| `reviews` + `created_by`, `is_dummy` | Tidak ada identitas pelanggan, tapi pencatat perlu terlacak |
| `fn_open_opname`, `fn_lock_opname` baru | Penyalinan saldo dan penguncian harus atomik |
| `v_stock_current` baru | FS-13 butuh daftar stok di bawah minimum |
| Seed `stock_balances` di muka (§9.3) | Memperbaiki bug: opname tidak menghitung produk yang belum pernah bergerak |
| `chat_logs.source` memuat `keluhan` | Menyesuaikan 4 intent + routing keluhan ke owner |

---

## 12. Keputusan yang diambil untuk pertanyaan yang tersisa

Semua pertanyaan yang tadinya terbuka sudah diputuskan. **Pemilik keputusan: Radit & Fawwaz (Full-Stack, pemilik H-02)** — mereka menetapkan setiap baris di bawah pada 19–21 Nov. Saya (AI assistant) yang menyusun usulannya, jadi kolom "Dasar" memisahkan mana yang berasal dari PRD/Project Plan dan mana yang murni usulan desain saya yang ia terima.

Asumsi bisnis di dalamnya **juga keputusan Radit & Fawwaz** — mereka menyatakan asumsi bisnis dari saya boleh dipakai. Yang tetap harus datang dari Mas Fawad hanyalah **nilai angka** (harga, ambang minimum, rasio potong per ekor), ditandai **[butuh angka]**.

| # | Pertanyaan lama | Keputusan Radit & Fawwaz | Dasar |
| --- | --- | --- | --- |
| 1 | Batas minimum per lokasi | **Tabel `stock_thresholds(product_id, location, min_stock)`**, `min_stock` nullable. **[butuh angka]** dari Mas Fawad; sebelum itu semua `null` dan tidak memblokir FS-13 | Ambang freezer ("perlu goreng lagi") ≠ ambang etalase ("perlu batch baru"); satu kolom tidak bisa mewakili dua arti |
| 2 | ~~Varian dalam paket~~ | **Ditutup.** `package_rules` dihapus dan `paket_mode` ikut dihapus. Semua paket berkomposisi tetap lewat `paket_items`; varian ditentukan owner | Keputusan Radit & Fawwaz, 19 Nov + aturan PRD tidak bisa ditegakkan tanpa atribut ukuran potongan, dan `min_pieces` tanpa batas atas membocorkan stok |
| 3 | Ambang stok khusus paket | **Tidak ada.** Peringatan per komponen; jumlah paket tersedia dari `v_paket_availability` | Angka turunan tidak perlu disimpan; menambah ambang paket hanya menambah data yang harus dijaga konsisten |
| 4 | Satuan belanja 50 kg vs 50 ekor | **Stok selalu dalam satuan jual (`potong`/`porsi`/`buah`)**, konversi dari kg/ekor dilakukan saat input stok, di luar database. **[butuh angka]** rasio potong per ekor | Database tidak boleh menyimpan dua satuan untuk produk yang sama; konversi adalah pengetahuan operasional, bukan data transaksi |
| 5 | Kanal `ojol` | **Satu nilai `ojol`** untuk semua platform, detail platform di kolom `note` | Memisahkan per platform sekarang menambah nilai enum tanpa ada laporan yang membutuhkannya |
| 6 | Stok nasi | **Dilacak per `porsi`**, punya saldo di `gudang` | Nasi ikut dipotong di paket, jadi harus punya saldo; porsi lebih mudah dihitung kasir daripada kg |
| 7 | Hak koreksi opname | **Hanya owner** | Keputusan Radit & Fawwaz, 19 Nov tentang hak akses, dirinci oleh saya |
| 8 | Sumber bahan perkedel | **Dua-duanya**: `alokasi_perkedel` (mentah, saat potong) dan `sisa_ke_perkedel` + `produksi_perkedel` (matang, saat tutup). Rasio dipecah tiga angka mentah di `v_perkedel_ratio` | Keputusan desain Radit & Fawwaz, 21 Nov. Perkedel punya stok sendiri karena dipakai sebagai komponen paket |
| 9 | Kategori produk dinamis | **Tetap enum + `lainnya`**; tidak pindah ke tabel `categories` | Menu bertambah jarang, dan setiap kategori menentukan perilaku (lokasi, tampilan); tabel kategori baru berguna kalau perilakunya benar-benar berbeda per baris |
| 10 | Konflik "kasir hanya melihat stok" vs "kasir tutup toko" | **Kasir menutup toko** dan hanya boleh menulis stok lewat `fn_close_store` | Keputusan desain Radit & Fawwaz; alasan operasionalnya orang yang hadir saat tutup adalah kasir |

### 12.1 Keputusan desain Radit & Fawwaz yang bisa dikoreksi

Semua baris di bawah adalah **keputusan Radit & Fawwaz** sebagai pemilik H-02, diambil atas usulan saya. Bukan jawaban mitra, dan bukan keputusan saya sendiri — saya hanya mengusulkan, ia yang menetapkan. Kalau nanti ada yang perlu diubah, cukup koreksi barisnya.

| # | Keputusan | Kenapa dipilih |
| --- | --- | --- |
| A1 | **Dada Bawah dijual sebagai satu SKU**, potongan kecil untuk perkedel dicatat sebagai `alokasi_perkedel` tanpa masuk stok | PRD menyebut "Dada Bawah" di daftar produk **dan** sebagai bahan perkedel; satu SKU + catatan alokasi memenuhi keduanya tanpa mengarang SKU kedua |
| A2 | **Harga komponen paket 0**, tren per potongan dihitung dari qty | Semua baris item dijumlahkan ke `total`; memberi harga pada komponen akan menghitung omzet dua kali dan melanggar `subtotal = qty × unit_price` |
| A3 | **Buka toko tidak wajib** sebelum transaksi; hanya `closed` yang memblokir | Memaksa buka toko bisa membuat kasir tidak bisa berjualan karena lupa menekan satu tombol; memblokir setelah tutup sudah cukup untuk "penjualan berakhir" |
| A4 | **Stok awal produk baru = 0**, owner mengisi lewat `POST /stock/in` | Sama seperti barang fisik: menu baru belum punya stok sampai dihitung. README dan UI wajib menyebut langkah ini agar demo tidak gagal |
| A5 | **Void reason minimal 5 karakter**, divalidasi Joi **dan** constraint DB | Lapis terakhir tetap di database; Joi hanya memberi pesan lebih ramah sebelum request sampai ke fungsi |
| A6 | **Nama produk mengikuti data master**, bukan snapshot di struk | MVP tidak mencetak ulang struk lama; menambah kolom snapshot menambah data yang harus dijaga tanpa manfaat demonstrasi |
| A7 | **`produksi_perkedel` tidak mewajibkan `closing_session_id`** (§5.4.1): jalur pagi (staf dapur) = `null`, jalur malam (kasir/owner) = id sesi | Kalau diwajibkan, perkedel tidak punya stok sebelum tutup pertama sehingga Paket berisi perkedel tidak bisa dijual di hari pertama. **Catatan:** bahwa pengolahan benar-benar dilakukan pagi masih asumsi — perlu konfirmasi mitra |
| A8 | **`payment_status` hanya `pending`, `paid`, `failed`**; `refunded` dan `unpaid` dihapus | PRD menegaskan "tanpa refund", dan `unpaid` tidak pernah ditulis fungsi mana pun |
| A9 | **Batas qty per baris transaksi 1–99**, alasan void ≥ 5, satu sesi tutup toko per hari (bisa dibuka ulang kasir atau owner dengan alasan, sesuai §9.2 dan `fn_open_store`) | Angka operasional yang wajar untuk warung; bisa dinaikkan tanpa mengubah struktur |

**[butuh angka] dari Mas Fawad** (tidak memblokir FS-02): nilai `min_stock` per produk per lokasi, rasio potong per ekor untuk tiap jenis, dan harga jual lengkap. Struktur tabelnya sudah siap menerima angkanya — tanpa angka ini, peringatan stok dan seed tidak bisa berbunyi.

---

## 13. Langkah berikutnya

| Langkah | Pemilik |
| --- | --- |
| Setujui atau koreksi §12.1 | FS (Fawwaz, Raditya) + DS (Abdur, Anggun) |
| Isi nilai `min_stock` dan daftar harga dari Mas Fawad | Ketua |
| Kumpulkan daftar paket dan isinya sebagai data seed `products` + `paket_items` | FS + DS |
| Turunkan §4–§9 menjadi `backend/supabase/migrations/` (FS-02) | FS |
| Tulis `docs/data-dictionary.md` per kolom dari tabel di dokumen ini (DS-04) | DS |
| Siapkan seed CSV mengikuti kolom di atas, semua baris `is_dummy = true` (DS-03) | DS |


## FS-06 — Ledger bahan perkedel dan koreksi persediaan

Migrasi `0022_inventory_enhancement.sql` menambahkan dua tabel dan satu view. Migrasi `0023_ds_reader_perkedel.sql` menambahkan satu view baca untuk DS dan membuka akses `ds_reader`/`ds_writer` (pola §9.1.1 — tabel dasar tetap terkunci RLS tanpa policy). Migrasi `0024_opname_batch_fill.sql` menambahkan RPC untuk menyimpan item opname secara batch dan atomik.

| Objek | Isi dan akses |
| --- | --- |
| `perkedel_material_movements` | Ledger dengan `id`, `source`, `kind`, `qty` bertanda, `stock_movement_id` (FK jika berasal dari stok produk), `reason`, `is_dummy`, `created_by` (FK profil), dan `created_at`. Kombinasi `stock_movement_id, source, kind` unik untuk mutasi terkait. |
| `perkedel_material_balance` | View satu baris dengan `singleton = true`, `alokasi_perkedel` dan `sisa_ke_perkedel` berupa `bigint` dari jumlah ledger non-dummy per sumber, serta `since` berupa waktu mulai ledger. `service_role` mendapat akses baca sejak 0022; `ds_reader` dan `ds_writer` sejak 0023. |
| `v_perkedel_material_movements` (0023) | View baca DS dari ledger: kolom ledger tanpa `created_by`, plus `tanggal` WIB. Melengkapi `v_perkedel_ratio` (§8) untuk analisis rasio per bahan; `ds_reader`/`ds_writer` diberi `select`. |
| `inventory_enhancement_refs` | `client_ref` (PK), `actor` (FK profil), `operation` (`correction`, `production`, atau `material_correction`), `payload`, `result`, dan `created_at`. Ruang ref ini terpisah dari `stock_batch_refs` (0021). |

Kedua tabel memakai RLS dan diakses oleh fungsi `SECURITY DEFINER`. Klien dan `service_role` tidak memiliki akses langsung ke tabel atau sequence ID ledger. Trigger `credit_perkedel_material` menyalin penanda dummy serta jejak petugas dan waktu dari `stock_movements`. Mutasi dummy tetap tercatat untuk audit dan selalu dikecualikan dari view saldo, termasuk saat `INCLUDE_DUMMY_DATA=true`.

| `kind` | `source` | `qty` | Pencatatan |
| --- | --- | --- | --- |
| `alokasi` | `pemotongan` | positif | Trigger dari `alokasi_perkedel` saat stok masuk |
| `sisa` | `sisa_goreng` | positif | Trigger dari `sisa_ke_perkedel` saat tutup toko |
| `pakai` | Sumber yang dipakai | negatif | `fn_inventory_perkedel_production` menulis pemakaian dan movement hasil ke Gudang dalam satu transaksi |
| `koreksi` | Sumber yang dihitung | positif atau negatif | `fn_correct_perkedel_material` mencatat penyesuaian beralasan tanpa FK ke stok produk |

`fn_correct_perkedel_material(p_actor uuid, p_source text, p_qty integer, p_reason text, p_client_ref uuid)` tersedia melalui jalur admin tepercaya dan memvalidasi bahwa actor adalah owner aktif. Gunakan selisih jumlah fisik dikurangi saldo sistem sebagai `p_qty`. Alasan setelah trim harus 5–500 karakter. Fungsi menolak selisih nol dan hasil koreksi yang akan membuat saldo negatif. Respons memuat `movement_id`, `source`, dan `qty`. Audit dapat dilakukan oleh admin dengan membaca `perkedel_material_movements` dan menelusuri `stock_movement_id` ke ledger produk.

Saat mulai memakai 0022, ledger kosong dan kedua saldo bernilai nol. Jeda alokasi, pencatatan sisa saat tutup toko, dan produksi selama hitung fisik. Owner menghitung bahan yang masih layak per sumber, lalu petugas berwenang mencatat jumlah positif masing-masing sumber lewat RPC tersebut menggunakan ID owner aktif, ref unik per sumber, dan alasan seperti `Saldo awal hasil hitung fisik`. Lewati sumber yang kosong. Cocokkan kembali view saldo dengan catatan fisik sebelum transaksi persediaan dilanjutkan. Mutasi historis sebelum 0022 tidak diimpor sebagai saldo awal.

`fn_inventory_correction_batch` menangani koreksi stok produk melalui `fn_correct_stock`. Fungsi ini mengunci dan membandingkan saldo tiap baris dengan `expected_qty` sebelum koreksi. Ketiga RPC 0022 mencatat hasil bersama mutasinya dalam transaksi yang sama. Pengulangan `client_ref` dengan actor, operasi, dan payload identik mengembalikan hasil tersimpan dengan `deduplicated: true`. Pemakaian ref dengan data berbeda ditolak.
