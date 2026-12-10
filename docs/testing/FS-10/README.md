# FS-10 — Frontend asisten owner

Halaman `/owner/chatbot` menggunakan POST `/chat` dan GET `/chat-logs` melalui klien backend yang sudah ada. Timeout khusus chat 35 detik memberi ruang di atas budget backend 25 detik; tidak ada retry otomatis selain mekanisme autentikasi klien yang sudah ada. Jawaban dirender sebagai teks, bukan HTML. Kontrak API tidak diubah.

## Pemeriksaan manual sebelum PR

- Owner dapat membuka asisten dari navbar; kasir/staf dapur tidak dapat membuka route owner.
- Input kosong ditolak, maksimal 2.000 karakter; selama pengiriman tombol dinonaktifkan.
- Jawaban sukses tampil dan tersedia kembali melalui riwayat tanggal WIB.
- Fallback diberi label; 429, AI tidak tersedia, dan timeout menampilkan error tanpa menghapus pertanyaan.
- Periksa riwayat sebelum mengulang request timeout untuk menghindari catatan ganda.
- Tanggal berbeda menampilkan riwayat terkait; kegagalan riwayat dapat dicoba ulang.
- Uji lebar HP 375 px, navigasi keyboard, dan lampirkan screenshot sebelum PR.

Uji end-to-end AI/database serta screenshot browser belum dilakukan. Jangan menyatakan FS-10 selesai sebelum verifikasi tersebut.

## Usulan baris CHANGELOG untuk deskripsi PR

- [FS-10] Halaman asisten owner dengan pengiriman pertanyaan melalui backend, riwayat tanggal WIB, penanda fallback, dan penanganan error/timeout · README, user-guide, docs/testing/FS-10
