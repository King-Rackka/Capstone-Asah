# Hasil Pengujian FS-05

Tanggal: 2 Desember 2026. Lingkungan: lokal. Hasil berdasarkan laporan dan konfirmasi pengembang, bukan eksekusi ulang independen.

| Pengujian | Hasil |
| --- | --- |
| Postman Automated | 80 assertion passed, 0 failed, 0 skipped, 0 errors; 1 iterasi |
| TypeScript (`npx tsc --noEmit -p tsconfig.app.json`) | Passed |
| Frontend build | Passed (3,88 detik) |
| Frontend lint | Passed (konfirmasi pengembang) |
| Backend build dan unit test | Passed (konfirmasi pengembang; jumlah tes belum dicatat) |
| Refresh token otomatis | Passed (uji manual, refresh HTTP 200) |
| Hapus karyawan dengan riwayat | Pending fixture; ekspektasi 409 USER_HAS_HISTORY |
| Hapus akun owner lain | Pending fixture; ekspektasi 403 FORBIDDEN |

Dua skenario manual belum dinyatakan lulus. Gunakan akun fixture pada database testing terpisah; jangan membuat riwayat palsu pada database operasional. Verifikasi kembali hardening refresh FS-12 setelah integrasi.

Simpan collection dan bukti pengujian yang sudah disanitasi jika diperlukan. Jangan commit environment berisi password, access token, refresh token atau data pribadi. Screenshot dan hasil ekspor mentah tidak disertakan dalam paket dokumentasi ini.
