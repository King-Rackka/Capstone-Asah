# FS-10 — Panel chatbot Owner

Owner membuka Asisten Madani AI dari tombol robot bulat bertanda **AI** di pojok kanan bawah. Tombol tersedia di HP, tablet, dan desktop. Asisten tampil sebagai panel samping dan menggunakan backend untuk `POST /chat` serta `GET /chat-logs`; tidak ada akses frontend langsung ke AI service atau database.

Timeout khusus chat 35 detik memberi ruang di atas budget backend 25 detik. Frontend tidak mengirim ulang pertanyaan otomatis. Jawaban dirender sebagai teks. Nilai confidence ditampilkan sebagai persen bila berupa angka; jika `null`, label tidak ditampilkan.

## Pemeriksaan manual

- Login sebagai Owner dan pastikan tombol AI terlihat di lebar 375 px, tablet, dan desktop. Kasir dan Staf Dapur tidak melihat tombol tersebut.
- Tekan tombol robot untuk membuka panel; tutup dengan tombol **X** dan dengan menekan area di luar panel.
- Muat riwayat tanggal WIB, ubah tanggal, dan coba muat ulang saat terjadi kegagalan. Tombol retry harus nonaktif selama chat atau pemuatan riwayat berlangsung.
- Kirim pertanyaan valid; pastikan jawaban dan riwayat tampil. Periksa confidence angka (misalnya `98%`) dan pastikan confidence `null` tidak menampilkan label.
- Coba input kosong, batas 2.000 karakter, fallback, layanan AI tidak tersedia, rate limit, dan timeout. Pastikan tidak ada kirim ulang otomatis.
- Pada HP 375 px, periksa tombol bulat, panel terbuka, dan panel saat keyboard muncul.
- Tablet menggunakan menu hamburger untuk membuka sidebar; pilihan menu menutup drawer setelah navigasi.

## Bukti tampilan

Screenshot berikut diambil dari aplikasi pada viewport HP 375 px. Screenshot menunjukkan launcher chatbot, panel percakapan, dan panel ketika keyboard terbuka.

### Launcher chatbot

![Launcher Asisten Madani AI pada viewport HP 375 px](launcher-mobile-375.png)

### Panel chatbot terbuka

![Panel Asisten Madani AI pada viewport HP 375 px](panel-mobile-375.png)

### Panel chatbot saat keyboard terbuka

![Panel Asisten Madani AI saat keyboard terbuka pada viewport HP 375 px](panel-keyboard-mobile-375.png)

## Batas verifikasi

Tes kontrak dengan mock tidak membuktikan AI service live. End-to-end dengan AI service dilakukan setelah deployment tersedia; tes tersebut tidak menghalangi merge, tetapi wajib sebelum FS-10 dinyatakan selesai.

## Usulan baris CHANGELOG untuk deskripsi PR

- [FS-10] Panel Asisten Madani AI dengan riwayat WIB, confidence, launcher kanan bawah, serta sidebar tablet yang dapat dibuka-tutup · frontend, user-guide, docs/testing/FS-10
