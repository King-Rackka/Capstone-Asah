# AI-13 — Chatbot bertanya balik

Diuji 13–17 Desember 2026 di macOS, Python 3.11. Angka di bawah adalah hasil uji ulang di `main` setelah #53 di-merge (`e635f30`, 17 Desember 2026), jadi sudah termasuk guardrail dan RAG (#72) serta tes integrasi AI-11 (#66). Snapshot sebelumnya (14 Desember: 1.017 tes AI service, 85 tes backend) diganti angka ini.

## Uji otomatis

| Bagian | Perintah | Hasil |
| --- | --- | --- |
| AI service | `python -m pytest` | 1.657 lulus |
| Backend | `npm run typecheck && npm test` | 123 lulus (21 file tes) |
| Frontend | `npx tsc -b && npx eslint src && npx vite build` | Lulus (CI `main` di `e635f30`) |

`test_every_option_leads_to_an_answer` mengirim ulang teks setiap pilihan ke classifier E13 dan penyusun jawaban. Semua pilihan terjawab dan tidak ada yang ditanya balik lagi.

## Uji dengan guardrail C2-R4B

Dijalankan di salinan lokal bersama guardrail #42 (`d37b57b`), dengan katalog 44 produk dari manifest #42 serta jumlah stok dan kategori contoh. Val dan test set tidak dipakai.

| Data | Hasil |
| --- | --- |
| `intent_train.csv` (560) | Bertanya balik pada 13 pertanyaan omzet dan 0 pertanyaan stok; semua pilihannya diterima guardrail dan terjawab |
| `oos_dev.csv` (60) | 53 ditolak, sama seperti sebelum AI-13; dari 7 yang lolos, tidak ada yang ditanya balik |

## Perbaikan setelah review

| Temuan | Perbaikan |
| --- | --- |
| SALES-03 (Meiza, 13 Des): pilihan untuk "omzet qris minggu ini" menghilangkan filter QRIS | Permintaan dengan filter yang dikenali tidak diberi pilihan; label pilihan menyebut "Total omzet" |
| Typo produk dengan beberapa lokasi tidak ditanya balik (Meiza, 13 Des) | Daftar lokasi dibaca sebagai satu permintaan, dan semua lokasinya dipertahankan |
| Panjang `label` belum dibatasi di backend (Fawwaz, 14 Des) | Batas 120 karakter, sama dengan skema AI service |
| Penjelasan field `clarification` ambigu (Fawwaz, 14 Des) | Perilaku AI service dan backend ditulis terpisah di system-design dan OpenAPI |
| Sisa SALES-03 R14–R16 (Meiza, 16 Des): "omzet per produk/pahas/cabang serang minggu ini" masih dapat pilihan total harian | Cakupan dicek ulang tanpa kata periode: typo produk, kata rincian (per, produk, menu, kategori), dan lokasi lain (cabang, outlet, gerai) tidak diberi pilihan; pertanyaan total yang informal tetap diberi pilihan |
| IR53-01 (Ulya, 16 Des): "omzet delivery/dine in/takeaway minggu ini" masih dapat pilihan total harian | Jenis layanan (delivery, antar, dine in, makan di tempat, takeaway, bungkus, pickup) dianggap rincian, jadi tidak diberi pilihan |
| IR53-02 (Ulya, 16 Des): "cek stok dong" tidak ditanya balik padahal jawabannya 12 baris karena ada produk dengan data stok tidak valid | Batas 10 baris dihitung dari jawaban stok yang sebenarnya, termasuk produk tidak valid dan catatan |

Setelah F47-01, F47-08, dan F47-09 di #47, "dada ayam masih ada?", "stok paket dada", dan "stok paha, dada, sayap" langsung dijawab, jadi tidak lagi ditanya balik.

Filter dikenali dari daftar kata, katalog produk (termasuk typo), kata rincian atau lokasi, dan jenis layanan. Filter yang tidak tertangkap semua cara itu masih bisa mendapat pilihan, tetapi labelnya tetap menyebut "Total omzet".

## Uji tampilan 375 px

Panel dijalankan dengan `ChatService`, E13, dan guardrail asli, tetapi backend dan datanya tiruan. Tombol yang diklik dua kali hanya mengirim satu pertanyaan.

![Pilihan jawaban di layar 375 px](pilihan-375px.jpg)

## Belum diuji

End-to-end dengan backend, Supabase, dan AI service yang sudah di-deploy. Ini menunggu AI-06, AI-09, dan FS-10 di-merge.
