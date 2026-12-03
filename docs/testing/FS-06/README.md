# Pengujian FS-06 — Menu dan Persediaan

## Lingkungan

Postman, backend lokal dan database pengujian terisolasi. Jangan menjalankan skenario mutasi pada database operasional.

## Hasil pengujian API

| Tahap | Assertions | Lulus | Gagal |
| --- | ---: | ---: | ---: |
| Sebelum perbaikan | 247 | 241 | 6 |
| Setelah perbaikan | 247 | 247 | 0 |

Hasil akhir yang dilaporkan: 0 skipped, 0 errors, durasi 37,978 detik, rata-rata respons 442 ms.

## Temuan dan perbaikan

- Produksi perkedel sebelumnya menerima produk kategori minuman; validasi kategori diperbaiki.
- Batch stok masuk dan penggorengan sebelumnya dapat menyimpan sebagian perubahan saat item berikutnya gagal; migration 0016 dan service stok memperbaiki atomicity.
- Pengujian ulang menghasilkan 247 assertions lulus, termasuk penolakan akses role yang tidak berwenang.

## Verifikasi frontend

CRUD menu/paket, persediaan, sorting dan pagination dilaporkan berjalan normal. Catat hasil pemeriksaan akhir lokal:

- `npx tsc --noEmit -p tsconfig.app.json`
- `npm run lint`
- `npm run build`
- Tampilan desktop/HP, hak akses dan konsistensi stok setelah mutasi.

## Bukti pengujian

Lampirkan screenshot Postman dan tampilan desktop/HP aktual pada PR atau folder dokumentasi ini. Samarkan data sensitif. Bukti gambar belum disertakan.

Stock opname (FS-09) dan transaksi POS (FS-07) tidak dinyatakan selesai berdasarkan pengujian ini.
