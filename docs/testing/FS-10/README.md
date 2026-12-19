# FS-10 — Panel chatbot Owner

Owner membuka Asisten Madani AI dari tombol robot bulat bertanda **AI** di pojok kanan bawah. Tombol tersedia di HP, tablet, dan desktop. Asisten tampil sebagai panel samping dan menggunakan backend untuk `POST /chat` serta `GET /chat-logs`; tidak ada akses frontend langsung ke AI service atau database.

Timeout khusus chat 35 detik memberi ruang di atas budget backend 25 detik. Frontend tidak mengirim ulang pertanyaan otomatis. Jawaban mendukung penekanan tebal/miring/kode, paragraf, daftar bernomor/bullet, serta ringkasan stok yang mudah dibaca. Hanya jawaban terkait stok dari data toko yang menyediakan tautan **Lihat di Persediaan**; memilihnya menutup panel dan membuka halaman Persediaan. Confidence tersedia di tab Riwayat Asisten pada halaman Laporan, bukan di panel percakapan.

## Pemeriksaan manual

- Login sebagai Owner dan pastikan tombol AI terlihat di lebar 375 px, tablet, dan desktop. Kasir dan Staf Dapur tidak melihat tombol tersebut.
- Tekan tombol robot untuk membuka panel; tutup dengan tombol **X** dan dengan menekan area di luar panel.
- Muat riwayat tanggal WIB, ubah tanggal, dan coba muat ulang saat terjadi kegagalan. Tombol retry harus nonaktif selama chat atau pemuatan riwayat berlangsung.
- Kirim pertanyaan valid; pastikan jawaban dan riwayat tampil. Buka tab Riwayat Asisten di halaman Laporan; periksa confidence angka (misalnya `98%`) dan pastikan confidence `null` tidak menampilkan label.
- Coba input kosong, batas 2.000 karakter, fallback, layanan AI tidak tersedia, rate limit, dan timeout. Pastikan tidak ada kirim ulang otomatis.
- Pada HP 375 px, periksa tombol bulat, panel terbuka, dan panel saat keyboard muncul.
- Pastikan saran pertanyaan tampil saat riwayat tanggal kosong; pilih satu saran lalu pastikan pertanyaan diproses.
- Periksa jawaban SOP berisi langkah bernomor berurutan tanpa memecah angka kuantitas, jawaban stok dalam daftar/kartu, dan tombol **Lihat di Persediaan**. Pastikan tombol hanya muncul untuk jawaban terkait stok; saat ditekan, panel tertutup dan halaman Persediaan terbuka.
- Tablet menggunakan menu hamburger untuk membuka sidebar; pilihan menu menutup drawer setelah navigasi.

## Bukti tampilan

Screenshot berikut diambil dari aplikasi pada viewport HP 375 px. Screenshot menunjukkan launcher chatbot, panel percakapan, dan panel ketika keyboard terbuka.

### Launcher chatbot

![Launcher Asisten Madani AI pada viewport HP 375 px](launcher-mobile-375.png)

### Panel chatbot terbuka

![Panel Asisten Madani AI pada viewport HP 375 px](panel-mobile-375.png)

### Panel chatbot saat keyboard terbuka

![Panel Asisten Madani AI saat keyboard terbuka pada viewport HP 375 px](panel-keyboard-mobile-375.png)

### Format jawaban chatbot

![Jawaban SOP dengan daftar bernomor dan penekanan tebal](chatbot-jawaban-sop-bernomor.png)

![Jawaban stok dalam bentuk daftar](chatbot-jawaban-stok-daftar.png)

![Jawaban stok berbentuk kartu dengan tautan ke Persediaan](chatbot-jawaban-stok-kartu-dan-tautan.png)

![Contoh jawaban stok yang tetap ditampilkan sebagai teks](chatbot-jawaban-stok-teks.png)

## Batas verifikasi

Tes kontrak dengan mock tidak membuktikan AI service live. End-to-end dengan AI service dilakukan setelah deployment tersedia; tes tersebut tidak menghalangi merge, tetapi wajib sebelum FS-10 dinyatakan selesai.

## Usulan baris CHANGELOG untuk deskripsi PR

- [FS-10] Panel Asisten Madani AI dengan riwayat WIB, confidence, launcher kanan bawah, serta sidebar tablet yang dapat dibuka-tutup · frontend, user-guide, docs/testing/FS-10
