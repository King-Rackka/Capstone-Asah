# Verifikasi Produk Nonaktif pada Tutup Toko

## Masalah

`fn_close_store` mewajibkan seluruh saldo positif ayam di etalase dicatat, termasuk produk nonaktif. Sebelum perbaikan, UI hanya mengambil produk aktif sehingga produk nonaktif bersaldo tidak bisa dicatat dan tutup toko gagal tanpa jalan keluar.

## Perbaikan

- Backend menolak menonaktifkan produk yang masih memiliki saldo stok lebih dari 0 dengan `409 PRODUCT_HAS_STOCK` dan pesan lokasi/saldo yang jelas.
- Endpoint `GET /api/v1/store/closing-items` mengembalikan ayam kategori `potongan_ayam` dengan saldo etalase > 0, baik aktif maupun nonaktif.
- Modal tutup toko memakai endpoint tersebut dan menandai produk nonaktif dengan label **Nonaktif**.
- Menu Makanan Owner dapat memuat produk nonaktif (`GET /products?include_inactive=true`) untuk diaktifkan kembali bila diperlukan.

## Pemeriksaan otomatis

- `cd backend && npm run typecheck && npm test`
- Tes baru di `backend/tests/products-store-fix.test.ts`: penolakan nonaktifkan bersaldo, izin saat saldo nol, produk sudah nonaktif, `closingItems` memuat produk nonaktif dan menyaring produk non-ayam/tanpa stok.
- `cd frontend && npx tsc -b && npx eslint src && npm run build`

## Verifikasi UI

Smoke test viewport **375 × 812 CSS px** dengan API mock (owner, `/store/current`, `/store/closing-items`, `/products`, `/stock`; tanpa akses DB):

- Modal tutup toko menampilkan **Dada Atas** (aktif, sistem 5) dan **Paha Bawah** dengan label **Nonaktif** (sistem 3).
- Input fisik tersedia untuk kedua produk sehingga sisa etalase produk nonaktif dapat dicatat.
- Uji tambahan paket (API mock, 375 × 812): nonaktifkan paket lewat **Edit Paket** → status menjadi **Nonaktif**; aktifkan kembali → `PUT /products/:id` mengirim `{ is_active: true }` dan status kembali aktif.
- Screenshot: `tutup-toko-produk-nonaktif-hp-375.png`.

## Batasan

- Pengujian service memakai mock Supabase; belum dijalankan terhadap DB testing nyata.
- Verifikasi UI memakai API mock; verifikasi dengan data DB testing tetap diperlukan sebelum deploy.
- Pengujian otomatis backend pada branch ini: 127 tes lulus (22 file), termasuk 4 tes `products-store-fix.test.ts`.
