# FS-11 — panel Prediksi, Ulasan, dan Riwayat Asisten

## Implementasi yang diperbarui

Panel laporan menyesuaikan ukuran layar dan menampilkan status memuat, gagal, dan kosong. Prediksi dapat dipilih per tanggal dan versi model, lalu diurutkan berdasarkan jumlah perkiraan; model `ridge-v1` menampilkan label Data simulasi dekat judul. Ulasan mendukung filter sentimen dan pagination. Riwayat Asisten mendukung filter sumber, pagination, buka-tutup jawaban panjang, serta metadata intent, keyakinan, dan waktu respons. Data tetap diminta ke backend `/api/v1`.

## Verifikasi DB testing (18 Desember 2026)

Sesi Owner testing pada backend lokal membaca endpoint tanpa membuat atau mengubah data. `GET /forecasts?date=2026-12-18` mengembalikan 5 baris; total pada panel 659 potong. `GET /reviews?from=2026-12-01&to=2026-12-18` mengembalikan 1 ulasan uji `[UJI FS-11]` dengan sentiment dan confidence null, berstatus belum dianalisis. `GET /chat-logs?from=2026-12-01&to=2026-12-18` mengembalikan 5 catatan. DB asli dan demo tidak dipakai.

Analisis sentimen pada ulasan tersebut tidak berhasil karena backend testing saat respons dibuat belum terhubung ke AI service (`AI service belum dikonfigurasi di backend`). Panel dengan tepat menunjukkan belum dianalisis. Screenshot menampilkan teks uji tanpa identitas pelanggan.

## Bukti layar 375 × 812

Screenshot yang ada di bawah diambil sebelum revisi terbaru pada posisi label simulasi dan metadata Riwayat Asisten; bukti layar perlu diambil ulang agar cocok dengan tampilan pada head terbaru.

![Prediksi 5 produk, total 659 potong](screenshots/prediksi-final-375.png)

![Ulasan uji belum dianalisis](screenshots/ulasan-375.png)

![Riwayat Asisten dari DB testing](screenshots/riwayat-asisten-final-375.png)

Screenshot diambil dari Chrome dengan emulasi viewport mobile, bukan perangkat fisik.

## Hasil pemeriksaan

- `npm --prefix frontend run build`: lulus (TypeScript dan Vite; ada peringatan ukuran chunk >500 kB).
- `npm --prefix frontend run lint`: lulus.
- `git diff --check`: lulus.
- Respons endpoint untuk angka di atas berasal dari DB testing. Pengambilan bukti hanya membaca data. Tidak menjalankan migrasi atau importer.
