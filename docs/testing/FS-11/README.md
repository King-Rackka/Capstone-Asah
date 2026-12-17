# FS-11 — Verifikasi tampilan hasil DS dan ringkasan Owner

## Cakupan

Verifikasi manual untuk tab Prediksi, Ulasan, dan Riwayat Asisten pada `/owner/reports`, termasuk rekomendasi jadwal goreng dari EDA DS-07. Seluruh request frontend lewat backend `/api/v1`; halaman tidak mengakses Supabase atau AI service langsung.

## Prasyarat aman

- Jalankan frontend dan backend lokal dengan environment DB **testing**.
- Login menggunakan akun Owner testing. Jangan menaruh email, kata sandi, token, atau URL rahasia di screenshot maupun file dokumentasi.
- Jangan mengirim data pribadi pelanggan ke endpoint ulasan.
- Endpoint yang dipakai: `GET /api/v1/forecasts?date=YYYY-MM-DD`, `GET /api/v1/reviews?from=YYYY-MM-DD&to=YYYY-MM-DD`, dan `GET /api/v1/chat-logs?from=YYYY-MM-DD&to=YYYY-MM-DD`.
- `GET /reviews` dan `GET /chat-logs` membaca hingga 200 baris terbaru. UI menampilkan paling banyak 20 baris teratas.
- CSV prediksi DS-08 tersedia di `data-science/datasets/stock_forecasts_202612_w1.csv`. Importer `backend/supabase/seed/seed_forecasts_desember.mjs` menyediakan dry-run dan `--apply`; jalankan hanya setelah `backend/.env` menunjuk DB testing/demo yang benar. Jangan jalankan importer pada DB asli.

```bash
node backend/supabase/seed/seed_forecasts_desember.mjs          # dry-run, tidak menulis
node backend/supabase/seed/seed_forecasts_desember.mjs --apply  # tulis ke DB testing/demo saja
```

Sesudah impor, pastikan tanggal yang dipilih punya baris di `stock_forecasts` sebelum verifikasi UI.
- Sumber input operasional ulasan masih menjadi pertanyaan terbuka di PRD. Tab ini hanya menampilkan ulasan yang sudah ada di backend; dataset latih sentimen tidak ditampilkan sebagai ulasan pelanggan.

## Skenario verifikasi manual

| Tab | Langkah | Hasil yang diharapkan |
| --- | --- | --- |
| Prediksi | Buka tab, pilih tanggal yang memiliki output DS-08 | Daftar nama produk, perkiraan jumlah, tanggal, dan versi model dimuat dari endpoint. Data `ridge-v1` ditandai sebagai simulasi dan bukan saldo aktual. |
| Prediksi | Pilih tanggal tanpa output | Pesan kosong menjelaskan bahwa forecast belum dimuat untuk tanggal itu; tidak ada angka contoh yang ditampilkan. |
| Rekomendasi | Buka bagian jadwal goreng | Lima kloter dan puncak EDA muncul bersama penjelasan bahwa sumbernya simulasi dan harus dikalibrasi dengan transaksi nyata. |
| Ulasan | Pilih periode yang memiliki ulasan di DB testing | Ringkasan sentimen cocok dengan ulasan yang dikembalikan backend; ulasan dummy diberi label; confidence ditampilkan sebagai persen hanya jika berupa angka. |
| Ulasan | Pilih periode tanpa ulasan atau dengan analisis AI gagal | Empty state atau status “Belum dianalisis” tampil. Kegagalan analisis tidak menghapus ulasan. |
| Riwayat Asisten | Buka tab dengan periode yang memiliki log | Pertanyaan, jawaban, source, intent, confidence, dan latency tampil; filter source memuat ulang daftar. |
| Riwayat Asisten | Gunakan baris log yang `answer` atau `intent`-nya `null`, bila tersedia | Jawaban menampilkan “Jawaban tidak tersedia.”; pill intent disembunyikan tanpa membuat panel kosong. |
| Semua tab | Hentikan backend sementara lalu coba muat ulang | Pesan gagal dan aksi “Coba lagi” tampil; tab lain tetap dapat dibuka. |

## Hasil eksekusi

Belum dijalankan di browser atau DB pada saat dokumen ini ditulis. Setelah verifikasi, catat tanggal, environment testing, jumlah baris yang dibandingkan, dan screenshot HP. Jangan menjalankan skenario yang menulis data pada DB asli.
