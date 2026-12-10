# Panduan Pengguna — Madani Fried Chicken

Cakupan: autentikasi dan pengaturan akun (FS-05), Menu Makanan dan Persediaan (FS-06), POS dan transaksi (FS-07), Laporan (FS-08), dan Asisten Madani AI (FS-10/AI-11).

## 1. Login dan logout

1. Buka aplikasi, masukkan email dan kata sandi akun yang diberikan pengelola.
2. Tekan tombol login. Sistem mengarahkan pengguna ke halaman sesuai role: Owner, Kasir atau Staf Dapur.
3. Untuk keluar, gunakan menu logout pada navigasi akun.

Sesi diperbarui otomatis selama token pembaruan masih valid. Jika sesi tidak dapat diperbarui, login kembali.

## 2. Pengaturan profil Owner

Buka **Pengaturan**, lalu bagian profil. Ubah nama dan simpan perubahan. Email dan role bukan bagian dari perubahan profil sendiri.

Untuk mengubah kata sandi, isi kata sandi lama, kata sandi baru (8–72 karakter, berbeda dari yang lama), dan konfirmasi. Simpan lalu login kembali jika diarahkan ke halaman login.

## 3. Manajemen pengguna (Owner)

Buka **Pengaturan** dan bagian manajemen pengguna.

- **Tambah:** masukkan nama, email, role dan kata sandi awal, kemudian simpan.
- **Edit:** pilih pengguna, ubah nama atau role yang diizinkan, kemudian simpan.
- **Reset kata sandi:** buka pengaturan pengguna yang dituju, isi kata sandi baru (8–72 karakter), lalu simpan. Gunakan cara aman untuk menyampaikan kata sandi kepada karyawan.
- **Nonaktifkan:** ubah status akun menjadi nonaktif dan simpan. Gunakan pilihan ini untuk karyawan yang memiliki riwayat aktivitas.
- **Hapus:** buka modal edit karyawan, pilih Hapus, baca konfirmasi dan setujui hanya jika akun memang tidak diperlukan. Penghapusan bersifat permanen dan ditolak jika terdapat riwayat aktivitas.

Akun owner dan akun sendiri tidak dapat dihapus atau direset melalui manajemen pengguna. Owner tidak dapat dinonaktifkan atau diturunkan role-nya melalui fitur ini.

## 4. Menu Makanan (Owner)

Buka **Menu Makanan**. Gunakan pencarian, filter kategori/status dan sorting nama atau harga. Daftar menu dan paket memiliki pagination masing-masing.

- **Tambah Menu:** isi nama, kategori, harga, satuan sesuai pilihan yang tersedia dan minimum stok jika dilacak. Stok awal dicatat melalui Persediaan.
- **Edit Menu:** tekan ikon edit, ubah data yang diizinkan dan simpan.
- **Tambah Paket:** isi nama, harga, komponen menu dan jumlah masing-masing. Paket tidak boleh berisi paket lain.
- **Edit Paket:** tekan ikon edit pada daftar paket dan perbarui data serta komposisi.
- **Hapus:** gunakan tombol Hapus pada modal edit dan baca konfirmasi. Produk dengan riwayat atau yang digunakan sebagai komponen paket dapat ditolak penghapusannya. Gunakan status nonaktif jika sesuai.

Ketersediaan paket bergantung pada komponen dan stok jual yang dilacak.

## 5. Persediaan (Owner dan Staf Dapur)

Buka **Persediaan** untuk melihat stok freezer, etalase dan gudang. Gunakan pencarian, kategori, status dan pagination.

1. **Catat Stok Masuk:** pilih produk dan jumlah. Ayam masuk freezer, produk lain yang dilacak masuk gudang. Jika ada alokasi bahan perkedel, masukkan jumlah alokasi; stok ayam masuk merupakan jumlah bersih setelah alokasi.
2. **Catat Penggorengan:** pilih ayam dan jumlah yang digoreng. Sistem mengurangi freezer dan menambah etalase dengan jumlah sama.
3. Pada **Produksi Perkedel**, periksa saldo bahan per sumber, pilih bahan yang digunakan, lalu masukkan jumlah pemakaian dan jumlah perkedel yang benar-benar dihasilkan. Stok perkedel bertambah di gudang. Gunakan bahan yang layak konsumsi.
4. Pada **Koreksi Stok (Owner)**, cari produk atau pilih lokasi, isi jumlah fisik di beberapa baris, lalu periksa ringkasan selisih. Tulis alasan dan konfirmasi perubahan. Jika saldo sudah berubah, muat ulang data dan periksa kembali jumlah fisik sebelum mencoba lagi.
5. **Riwayat Mutasi (Owner):** pilih rentang tanggal dan jenis mutasi untuk melihat perubahan stok dan petugas.

Kasir tidak memiliki akses tindakan pengelolaan persediaan tersebut.

**Hitung Stok Fisik (Owner)** membantu mencocokkan jumlah barang yang benar-benar tersedia dengan catatan stok di sistem (stock opname). Lakukan sebelum toko buka atau setelah toko tutup agar stok tidak berubah saat sedang dihitung. Tekan ikon bantuan di samping judul untuk membaca penjelasan fitur.

1. Di **Persediaan**, tekan **Stock Opname**. Jika ada hitungan yang belum selesai di perangkat ini, tekan **Lanjutkan hitungan**. Jika belum ada, tekan **Mulai hitung**; sistem menampilkan jumlah stok saat ini sebagai pembanding.
2. Untuk melanjutkan hitungan dari perangkat lain, buka pilihan **Lanjutkan dengan ID dari perangkat lain**, masukkan ID hitungan, lalu tekan **Buka sesi**. ID hitungan tersimpan otomatis di perangkat tempat sesi dimulai.
3. Isi **Jumlah fisik** untuk setiap produk dan lokasi. **Selisih** akan dihitung otomatis dari jumlah di sistem. Tekan **Simpan sementara** untuk menyimpan hitungan tanpa menerapkannya.
4. Setelah semua produk dihitung, tekan **Selesaikan hitung**, lalu konfirmasi. Selisih akan diterapkan ke stok sistem dan tidak dapat dibatalkan. Tombol **Perbarui data** memuat ulang hitungan yang sedang dibuka.

Saldo bahan perkedel tersedia lintas hari. Saat mulai memakai ledger atau menemukan selisih bahan, Owner menghitung bahan fisik per sumber dan mengoordinasikan pencatatan koreksi beralasan dengan tim FS.

## 6. Pesanan dan pembayaran (Owner dan Kasir)

1. Buka **Pesanan** dan pastikan toko sudah dibuka.
2. Pilih menu atau paket yang tersedia, atur jumlah di keranjang dan isi catatan bila diperlukan.
3. Periksa total, pilih kanal penjualan dan metode pembayaran, lalu konfirmasi.
4. Untuk tunai, periksa uang yang diterima dan kembalian. Untuk QRIS, periksa bukti pembayaran pada perangkat merchant sebelum menandai berhasil. Sistem tidak memverifikasi pembayaran melalui payment gateway.
5. Jika pembayaran QR gagal, selesaikan dengan mengganti ke tunai atau membatalkan sesuai kondisi sebenarnya. Jangan membuat transaksi duplikat untuk pembayaran yang sama.
6. Gunakan riwayat transaksi untuk melihat detail dan status. Pembatalan membutuhkan kode alasan dan alasan minimal lima karakter. Kasir hanya dapat melakukan void transaksi sendiri karena salah input; Owner memiliki akses sesuai aturan. Pembatalan tidak mengembalikan stok atau uang secara otomatis. Owner dapat mencatat pelunasan kerugian kasir.

## 7. Buka dan tutup toko (Owner dan Kasir)

- **Buka toko:** pembukaan pertama tidak mewajibkan catatan. Jika sesi lama masih terbuka, selesaikan sesi tersebut dahulu.
- **Tutup toko:** selesaikan transaksi draft, periksa fisik semua ayam etalase yang masih bersaldo dan konfirmasi jumlahnya. Jika fisik berbeda, Owner melakukan koreksi beralasan di Persediaan; Kasir menghubungi Owner. Muat ulang data sebelum mencoba kembali.
- Sisa ayam yang sesuai dicatat sebagai bahan perkedel. Catat hasil perkedel yang benar-benar diproduksi melalui Persediaan, bukan saat tutup toko.
- **Buka kembali:** masukkan alasan minimal lima karakter untuk membuka sesi baru pada tanggal yang sama.
- Jika sesi lama tertunda, gunakan penutupan sesi tersebut sebelum memulai penjualan hari ini.

## 8. Penanganan kendala

| Kendala | Tindakan |
| --- | --- |
| Email atau kata sandi salah | Periksa kembali kredensial; hubungi owner jika perlu reset. |
| Akun nonaktif | Hubungi owner. |
| Sesi berakhir | Login kembali. |
| Kata sandi lama salah | Masukkan kata sandi yang benar. |
| Pengguna memiliki riwayat | Nonaktifkan akun, jangan hapus. |
| Koneksi gagal | Periksa jaringan dan coba kembali. |
| Terlalu banyak percobaan | Tunggu sebelum mencoba lagi. |
| Stok tidak mencukupi | Periksa stok lokasi asal sebelum mengulangi aksi. |
| Produk memiliki riwayat atau digunakan dalam paket | Gunakan nonaktif jika sesuai. |
| Toko belum dibuka atau sesi lama tertunda | Selesaikan sesi lama bila ada, lalu buka toko. |
| Stok fisik berbeda saat tutup | Owner melakukan koreksi beralasan; Kasir menghubungi Owner. |
| Pembayaran QR pending | Periksa bukti pembayaran dan selesaikan status transaksi. |
| Minimum stok gagal disimpan setelah menu tersimpan | Edit menu yang sudah ada; jangan membuat duplikat. |

Screenshot tampilan HP untuk PR disiapkan dari aplikasi aktual dengan data sensitif disamarkan.

## 9. Laporan penjualan (Owner)

Buka **Laporan** untuk melihat ringkasan penjualan. Pilih periode **7 hari terakhir** atau **30 hari terakhir**. Empat kartu di bagian atas menampilkan omzet, jumlah transaksi, rata-rata nilai transaksi, dan jumlah pesanan yang dibatalkan. Pesanan batal tidak dihitung sebagai omzet.

- Tab **Penjualan** berisi tren omzet harian, rincian transaksi per tanggal, dan aktivitas per jam. Grafik aktivitas per jam membandingkan jumlah potong yang terjual dengan jumlah yang digoreng pada jam yang sama; bagian ini menjadi satu dengan laporan penjualan agar mudah melihat hubungan permintaan dan persiapan stok.
- Bagian **Produk terlaris** menampilkan peringkat pada tanggal terakhir dalam periode yang dipilih.
- Tombol **Unduh CSV** mengunduh rincian transaksi dan omzet per hari.
- Tab lain memberi tahu jika datanya belum tersedia melalui API laporan. Angka untuk bagian yang belum tersedia tidak ditampilkan sebagai data nyata.

Ringkasan hanya memakai transaksi yang sudah dikonfirmasi dan tidak memasukkan data dummy. Jika laporan gagal dimuat, periksa koneksi lalu pilih **Coba lagi** atau tombol perbarui.

## 10. Asisten Madani AI (Owner)

1. Tekan **Asisten Madani AI** di navbar. Panel percakapan terbuka dari sisi kanan; halaman yang sedang dibuka tetap terlihat di belakangnya.
2. Pilih tanggal di bagian **Riwayat** untuk melihat percakapan pada tanggal tersebut. Gunakan tombol perbarui untuk mengambil ulang catatan dari backend.
3. Ketik pertanyaan di kolom bawah, lalu tekan tombol kirim atau Enter. Gunakan Shift+Enter untuk membuat baris baru. Panel menampilkan status ketika riwayat dimuat dan ketika jawaban sedang diproses.
4. Jika permintaan gagal, baca pesan yang tampil. Untuk kesalahan server, periksa riwayat sebelum mencoba ulang agar tidak mengirim pertanyaan yang mungkin telah tercatat dua kali. Jika masalah berulang, kirim waktu kejadian dan status respons kepada tim pengelola agar log backend dapat diperiksa.
5. Tutup panel dengan tombol **X**, klik area di luar panel, atau tekan Escape. Pada layar HP, isi percakapan dapat digulir dan kolom pertanyaan tetap berada di bagian bawah panel.

Riwayat chat hanya tersedia bagi Owner dan berasal dari data yang disimpan melalui backend.
