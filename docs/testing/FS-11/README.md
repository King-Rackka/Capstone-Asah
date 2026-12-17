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

Pemeriksaan baca langsung pada DB yang dikonfigurasi backend (17 Desember 2026): tabel `stock_forecasts`, `reviews`, dan `chat_logs` tersedia, masing-masing berisi 0 baris. Tabel `transactions` berisi 30 baris. Tidak ada migrasi maupun tindakan tulis pada pemeriksaan ini.

Dry-run `seed_forecasts_desember.mjs` berhasil memvalidasi 155 baris (5 produk × 31 tanggal, 1–31 Desember 2026, `ridge-v1`) dan menemukan pemetaan produk; baris forecast yang sudah tersimpan: 0. Importer belum dijalankan dengan `--apply`.

Konfigurasi backend lokal pada saat pemeriksaan belum mengisi `AI_SERVICE_URL`, `AI_SERVICE_TOKEN`, dan `INTERNAL_SERVICE_TOKEN`. Untuk menghasilkan riwayat melalui `POST /chat` dan analisis sentimen melalui `POST /reviews`, backend perlu dihubungkan ke AI service dengan pasangan token yang sesuai. Ulasan yang gagal dianalisis tetap bisa tersimpan dengan sentimen null sesuai alur C5. Dataset train/validation/test sentimen bukan data operasional untuk diimpor ke `reviews`.

## Bukti tampilan terbaru dari pengguna

Screenshot berasal dari emulasi iPhone 16 Pro Max; belum dinyatakan memenuhi viewport 375 CSS px.

- [Prediksi dengan data](prediksi-data-mobile.png): 17 Desember 2026, ridge-v1, 5 produk, total 611 potong (97 + 103 + 71 + 173 + 167), label Data simulasi terlihat.
- [Jadwal goreng dengan data](jadwal-goreng-data-mobile.png): lima kloter dan keterangan sumber simulasi DS-07.
- [Jadwal goreng awal](jadwal-goreng-mobile.png).
- [Ulasan belum dianalisis](ulasan-belum-dianalisis-mobile.png): positif 0, negatif 0, menunggu analisis 1, teks uji tampil.
- [Riwayat Asisten kosong](riwayat-asisten-kosong-mobile.png): bukti empty state; belum membuktikan pemuatan log.

## Pengujian Postman oleh pengguna ? 17 Desember 2026

Environment: backend lokal dengan DB testing menurut pengguna. Login sebagai Owner testing, lalu gunakan access token login di Authorization ? Bearer Token.

```http
POST http://localhost:3000/api/v1/reviews
Content-Type: application/json
```

Body ? raw ? JSON:

```json
{
  "isi": "[UJI FS-11] Pelayanan cepat dan ayamnya enak."
}
```

Respons aktual yang dibagikan pengguna:

```json
{
  "success": true,
  "data": {
    "id": "2a2ddc1d-0d7d-497b-93d1-41d0111966b2",
    "isi": "[UJI FS-11] Pelayanan cepat dan ayamnya enak.",
    "sentiment": null,
    "confidence": null,
    "created_at": "2026-12-17T09:50:02.528028+00:00",
    "analisis_gagal": "AI service belum dikonfigurasi di backend"
  }
}
```

Hasil: penyimpanan ulasan dan penayangan status Belum dianalisis berhasil berdasarkan respons dan screenshot pengguna. Analisis sentimen belum diuji berhasil. Status HTTP tidak disertakan pada bukti respons yang dibagikan. Endpoint menyimpan is_dummy=false; teks diawali [UJI FS-11] dan hanya digunakan di DB testing.

Pemeriksaan DB dan dry-run di atas adalah hasil awal sebelum pengujian pengguna; screenshot terbaru menunjukkan forecast dan ulasan sudah tampil. Belum ada bukti riwayat berisi data, uji log nullable, serta screenshot 375 CSS px. PR tetap Draft sampai verifikasi yang diminta reviewer lengkap.
