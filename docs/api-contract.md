# API Contract — Madani POS & Stok (A26-CS177)

Referensi ringkas seluruh endpoint backend. Spesifikasi lengkap (keputusan, alasan, skema
detail, spec endpoint internal, dan skema AI service) ada di
[`docs/system-design.md`](system-design.md) bagian **Kontrak API** — dokumen itu yang
menjadi sumber kebenaran bila ada perbedaan dengan halaman ini.

## Konvensi

- Semua path backend diawali `/api/v1`; JSON `snake_case`; body maksimum 1 MB.
- Timestamp UTC ISO-8601; tanggal operasional memakai `business_date` WIB.
- Envelope respons: `{ "success": true, "data": ... }` atau
  `{ "success": false, "error": { "code", "message", "details" } }`.
- Autentikasi: `Authorization: Bearer <access_token>` (Supabase Auth); role dibaca
  dari tabel `profiles` oleh backend. Endpoint `/internal/*` memakai
  `Bearer <INTERNAL_SERVICE_TOKEN>` (khusus AI service, bukan frontend).

## Endpoint backend

| Method | Path | Role | Fungsi | FS |
| --- | --- | --- | --- | --- |
| GET | /health | — | Status backend + koneksi DB | 04 |
| POST | /auth/login | publik | Login, kembalikan token + profil | 05 |
| POST | /auth/refresh | publik | Perbarui access token | 05 |
| GET | /auth/me | semua | Profil + role aktif | 05 |
| PATCH | /auth/password | semua | Ubah kata sandi sendiri, wajib kata sandi lama | 05 |
| POST | /users | owner | Buat akun staf | 05 |
| GET | /users | owner | Daftar akun dan role | 05 |
| PATCH | /users/:id | owner | Ubah nama/role/nonaktifkan | 05 |
| PATCH | /users/:id/password | owner | Reset kata sandi karyawan | 05 |
| DELETE | /users/:id | owner | Hapus karyawan tanpa riwayat aktivitas | 05 |
| GET | /products?include_inactive=true | semua (flag hanya owner) | Menu, harga, ambang, komposisi paket, ketersediaan; owner dapat menyertakan produk nonaktif | 06 |
| POST | /products | owner | Tambah menu/bahan | 06 |
| PUT | /products/:id | owner | Ubah menu/bahan | 06 |
| DELETE | /products/:id | owner | Hapus fisik (ditolak bila berjejak) | 06 |
| PUT | /paket/:id/items | owner | Ganti seluruh resep paket | 06 |
| GET | /stock?location= | semua | Saldo per produk per lokasi + status menipis | 06 |
| POST | /stock/in | staf dapur, owner | Stok masuk freezer/gudang + alokasi perkedel | 06 |
| POST | /stock/fry | staf dapur, owner | Mutasi goreng freezer → etalase | 06 |
| POST | /stock/perkedel-production | staf dapur, owner | Pakai bahan perkedel dan catat hasil ke gudang | 06 |
| GET | /stock/production-balance | staf dapur, owner | Saldo bahan perkedel lintas hari | 06 |
| GET | /stock/production-allocations | staf dapur, owner | Ringkasan alokasi bahan hari ini (WIB) | 06 |
| GET | /stock/movements?from=&to=&type= | owner | Riwayat ledger | 06 |
| PUT | /stock/thresholds | owner | Atur ambang menipis per produk per lokasi | 13 |
| POST | /stock/corrections | owner | Koreksi stok beralasan (movement `koreksi`) | 09 |
| POST | /stock/corrections-batch | owner | Koreksi stok produk berdasarkan saldo sistem dan hasil hitung fisik | 06 |
| GET | /paket-availability | semua | Jumlah paket yang bisa dijual + komponen penghambat | 07/13 |
| POST | /transactions | kasir, owner | Simpan transaksi + potong stok (idempoten `client_ref`) | 07 |
| POST | /transactions/:id/void | kasir (miliknya, hanya `salah_input`), owner | Batalkan, kerugian sesuai kode alasan | 07 |
| PATCH | /transactions/:id/payment | kasir, owner | Lunasi/gagalkan QR, atau ganti tunai | 15 |
| PATCH | /transactions/:id/loss-settled | owner | Tandai kerugian kasir lunas | 07 |
| POST | /transactions/:id/cancel-ojol | kasir, owner | Batalkan pesanan ojol (kerugian toko) | 07 |
| GET | /transactions?date= | kasir (hari ini), owner | Daftar transaksi + item | 07 |
| POST | /store/open | kasir, owner | Buka hari operasional | 06 |
| POST | /store/close | kasir, owner | Tutup toko: sisa → perkedel, kunci penjualan | 06 |
| POST | /store/reopen | kasir, owner | Buka ulang, alasan wajib (≥5 karakter) | 06 |
| GET | /store/current | kasir, owner | Status buka/tutup hari ini | 06 |
| GET | /store/closing-items | kasir, owner | Ayam bersaldo etalase (termasuk nonaktif) untuk form tutup toko | 06 |
| GET | /notifications | semua role | Notifikasi ringan: stok perlu perhatian dan status sesi toko sesuai role | 13 |
| GET | /reports/daily?date= | owner | Omzet, item terlaris, kerugian | 08 |
| GET | /reports/hourly?from=&to= | owner | Penjualan + penggorengan per jam | 08 |
| GET | /reports/losses?from=&to= | owner | Kerugian kasir vs toko per kode alasan | 08 |
| GET | /reports/cancellations?from=&to= | kasir (hari ini), owner | Buku kas pembatalan | 07/08 |
| POST | /opname | owner | Buka sesi opname (salin semua saldo) | 09 |
| GET | /opname/:id | owner | Isi opname + akurasi per kategori | 09 |
| PUT | /opname/:id | owner | Isi jumlah fisik (ditolak bila terkunci) | 09 |
| POST | /opname/:id/lock | owner | Kunci sesi; selisih jadi koreksi | 09 |
| POST | /chat | owner | Tanya chatbot (proxy AI service, simpan `chat_logs`) | 10 |
| GET | /chat-logs?from=&to=&source=&intent= | owner | Riwayat chatbot | 10 |
| POST | /reviews | kasir, owner | Simpan ulasan + minta label sentimen | 08/AI-10 |
| GET | /reviews?from=&to=&sentiment= | kasir (hari ini), owner | Daftar ulasan berlabel | 08/AI-10 |
| GET | /forecasts?date= | owner | Prediksi kebutuhan stok dari DS | 11 |
| GET | /internal/stock-summary | AI service | Data stok real-time untuk chatbot | AI-06 |
| GET | /internal/sales-summary?date= | AI service | Omzet real-time untuk chatbot | AI-06 |

## Kode error

| HTTP | Kode | Kapan |
| --- | --- | --- |
| 400 | VALIDATION_ERROR | Input gagal validasi Joi di backend |
| 401 | UNAUTHORIZED | Token tidak ada/kedaluwarsa, atau token internal salah |
| 403 | FORBIDDEN | Role tidak berhak atas endpoint |
| 404 | NOT_FOUND | Data tidak ditemukan |
| 409 | STOCK_INSUFFICIENT | Aksi akan membuat saldo negatif |
| 409 | TOTAL_MISMATCH | Total database ≠ total dikonfirmasi kasir |
| 409 | OPNAME_LOCKED | Mengubah sesi opname yang sudah terkunci |
| 409 | STORE_CLOSED | Transaksi baru untuk tanggal yang sudah ditutup; **void/cancel-ojol transaksi milik sesi tanggal yang sudah ditutup** |
| 409 | STORE_NOT_OPEN | Membuka opname di luar kondisi yang sah |
| 409 | STORE_ALREADY_OPEN | Membuka toko padahal masih ada sesi `open` |
| 409 | STORE_ALREADY_CLOSED | Menutup toko yang sesinya sudah `closed` |
| 409 | STORE_OPEN | Membuka opname padahal toko sedang melayani |
| 409 | OPNAME_ALREADY_OPEN | Sesi opname `draft` masih ada |
| 409 | TRANSACTION_CANCELLED | Membatalkan transaksi yang sudah dibatalkan |
| 409 | PRODUCT_HAS_HISTORY | Menghapus/ubah produk yang sudah berjejak |
| 409 | PRODUCT_HAS_STOCK | Menonaktifkan produk yang masih memiliki stok lebih dari 0 |
| 422 | (Pydantic) | Input ditolak AI service → dipetakan `VALIDATION_ERROR` |
| 429 | RATE_LIMITED | Terlalu banyak percobaan login/refresh dari satu IP |
| 502 | AI_ERROR | AI service gagal memproses atau respons tidak sesuai kontrak |
| 503 | AI_UNAVAILABLE | AI service tidak bisa dihubungi / timeout; `/chat` yang membalas 503 dengan `detail.code` `BACKEND_UNAVAILABLE` atau `CHAT_UNAVAILABLE` dipetakan ke 503 `AI_UNAVAILABLE` |

## Bentuk payload utama

```jsonc
// POST /auth/login
{ "email": "owner-seed@madani.local", "password": "..." }
// → { "success": true, "data": { "access_token", "expires_in",
//      "token_type": "bearer", "user": { "id", "nama", "role" } } }
//   + Set-Cookie: madani_rt=<refresh token> (HttpOnly, SameSite=Lax, Secure di produksi,
//     path /api/v1/auth). Refresh token TIDAK dikirim di body — frontend tidak menyimpannya.

// POST /auth/refresh
{} // body kosong; refresh token dibaca dari cookie HttpOnly (body refresh_token masih
   // diterima untuk kompatibilitas klien lama)
// → { "success": true, "data": { "access_token", "expires_in", "token_type": "bearer" } }
//   + Set-Cookie: madani_rt=<refresh token baru (rotasi)>

// POST /transactions (kasir)
{
  "client_ref": "<uuid v4, dibuat frontend saat keranjang dibuka>",
  "total_confirm": 38000,
  "channel": "offline",
  "payment_method": "tunai",
  "items": [
    { "product_id": "<uuid Paket Besar Dada Atas>", "qty": 2 },
    { "product_id": "<uuid Nasi>", "qty": 1 }
  ]
}
// → { "success": true, "data": { "transaction", "items", "low_stock",
//      "available_paket", "deduplicated": false } }

// POST /stock/in (staf dapur) — invariant: qty + alokasi_perkedel = total_potong
// client_ref WAJIB: retry dengan ref sama → deduplicated: true (stok tidak dobel).
{ "client_ref": "<uuid v4, baru per submit>",
  "items": [ { "product_id": "<uuid>", "qty": 400, "alokasi_perkedel": 100, "total_potong": 500 } ], "note": "belanja pagi" }

// POST /stock/fry — client_ref wajib dan product_id unik dalam items.
{ "client_ref": "<uuid v4>", "items": [ { "product_id": "<uuid>", "qty": 10 } ] }

// POST /stock/perkedel-production (owner, staf dapur)
{ "client_ref": "<uuid v4>", "used_cut": 5, "used_left": 2,
  "items": [ { "product_id": "<uuid produk perkedel>", "qty": 10 } ] }

// POST /stock/corrections-batch (owner)
{ "client_ref": "<uuid v4>", "reason": "Hasil hitung fisik",
  "items": [ { "product_id": "<uuid>", "location": "freezer", "expected_qty": 10, "actual_qty": 8 } ] }

// POST /store/close (kasir)
{ "sisa_etalase": [ { "product_id": "<uuid>", "qty_sisa": 3 } ],
  "hasil_perkedel": [] }

// POST /chat (owner)
{ "text": "Paha atas di freezer sisa berapa?" }
// → { "success": true, "data": { "intent", "confidence", "answer", "source", "fallback", "latency_ms", "chat_log_id", "clarification" } }
//   clarification: null, atau { "options": [{ "label", "text" }] } saat chatbot bertanya balik (AI-13)
```

Bentuk lengkap endpoint internal dan skema AI service: `system-design.md` bagian
**Endpoint internal backend** dan **AI service (FastAPI)**.


### FS-06 — Koreksi stok dan saldo bahan perkedel

- `POST /stock/corrections-batch` menerima 1–200 pasangan produk dan lokasi yang unik. `expected_qty` adalah saldo yang dilihat owner (0–2.147.483.647), `actual_qty` hasil hitung fisik (0–9.999), dan selisih absolut wajib 1–999 per baris. Panjang `reason` setelah trim adalah 5–500 karakter. Respons 201 berisi `data: { dikoreksi }`. Jika saldo sudah berbeda dari `expected_qty`, seluruh batch ditolak dengan 409 `STOCK_INSUFFICIENT`.
- `GET /stock/production-balance` mengembalikan 200 dengan `data: { alokasi_perkedel, sisa_ke_perkedel, since }`. Dua angka ini adalah saldo bahan lintas hari yang mengecualikan mutasi `is_dummy = true`. `since` menandai waktu mulai ledger (migrasi 0022).
- `GET /stock/production-allocations` mengembalikan `data: { date, alokasi_perkedel, sisa_ke_perkedel }` dari mutasi alokasi dan sisa pada tanggal WIB tersebut. Jumlah pemakaian dan koreksi bahan tercermin di endpoint saldo.
- `POST /stock/perkedel-production` mewajibkan `used_cut` dan `used_left` berupa integer nonnegatif dengan total 1–999. `items` memuat tepat satu produk perkedel aktif dengan pencatatan stok dan `qty` hasil 1–999. `note` opsional, maksimal 500 karakter. Jumlah hasil dicatat sesuai produksi aktual. Respons 201 berisi `data: { diproduksi: 1, used_cut, used_left }`. Bahan yang kurang pada salah satu sumber membatalkan produksi dengan 409 `STOCK_INSUFFICIENT`.
- Kedua endpoint POST membutuhkan UUID `client_ref` baru per operasi. Pengulangan dengan actor, operasi, dan payload yang sama mengembalikan 201 dengan hasil tersimpan dan `data.deduplicated: true`. Penggunaan ref yang sama untuk permintaan berbeda mengembalikan 400 `VALIDATION_ERROR`.
- Saldo awal hasil hitung fisik dan koreksi bahan dicatat melalui RPC internal `fn_correct_perkedel_material` dengan actor owner aktif. Prosedur dan audit trail dijelaskan di [skema database](database-schema.md#fs-06--ledger-bahan-perkedel-dan-koreksi-persediaan).
