# Panduan Pengguna — Madani Fried Chicken

Cakupan: autentikasi dan pengaturan akun (FS-05), Menu Makanan dan Persediaan (FS-06), POS dan transaksi (FS-07).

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
- **Nonaktifkan menu:** hilangkan centang **Status Aktif** lalu simpan. Menu yang sudah nonaktif tetap terlihat di daftar Menu Makanan dengan status **Nonaktif** (gunakan filter status) dan dapat diaktifkan kembali. Menu yang masih memiliki stok tidak dapat dinonaktifkan; kosongkan stok atau catat sisa etalase saat tutup toko terlebih dahulu.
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
3. Isi **Jumlah fisik** produk yang sudah selesai dihitung. **Selisih** akan dihitung otomatis. Tekan **Simpan sementara** untuk menyimpan sebagian atau seluruh hitungan tanpa menerapkannya; baris yang masih kosong tidak menghapus hasil yang sudah tersimpan.
4. Setelah semua produk dihitung, tekan **Selesaikan hitung**, lalu konfirmasi. Selisih akan diterapkan ke stok sistem dan tidak dapat dibatalkan. Jika ada perubahan yang belum disimpan, dialog aplikasi meminta konfirmasi sebelum hitungan dimuat ulang atau jendela ditutup. Jika draf di perangkat tidak ditemukan, mulai sesi baru atau masukkan ID sesi lain.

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
- **Tutup toko:** selesaikan transaksi draft, periksa fisik semua ayam etalase yang masih bersaldo dan konfirmasi jumlahnya. Produk ayam nonaktif yang masih memiliki saldo etalase tetap muncul di form tutup toko dengan label **Nonaktif** agar sisanya dapat dicatat. Jika fisik berbeda, Owner melakukan koreksi beralasan di Persediaan; Kasir menghubungi Owner. Muat ulang data sebelum mencoba kembali.
- Sisa ayam yang sesuai dicatat sebagai bahan perkedel. Catat hasil perkedel yang benar-benar diproduksi melalui Persediaan, bukan saat tutup toko.
- **Buka kembali:** masukkan alasan minimal lima karakter untuk membuka sesi baru pada tanggal yang sama.
- Jika sesi lama tertunda, gunakan penutupan sesi tersebut sebelum memulai penjualan hari ini.

## 8. Laporan penjualan (Owner)

1. Buka **Laporan** dari navigasi Owner. Pilih periode **7 hari** atau **30 hari**.
2. Kartu ringkasan menampilkan omzet, jumlah transaksi terkonfirmasi, rata-rata nilai transaksi, kerugian pembatalan (termasuk bagian yang ditanggung kasir dan toko), dan jumlah pembatalan. Transaksi yang belum terkonfirmasi tidak masuk omzet.
3. Gunakan grafik tren untuk melihat omzet per tanggal. Bagian **Aktivitas per jam** membandingkan jumlah potongan ayam terjual dengan jumlah yang digoreng; produk kategori lain tidak dihitung dalam grafik ini.
4. Bagian **Produk terlaris** menjumlahkan penjualan seluruh produk aktif selama periode terpilih. Buka tab **Produk** untuk berpindah antara peringkat **Paling laris** dan **Kurang diminati**; daftar menampilkan lima produk per halaman dan produk aktif tanpa penjualan tetap terlihat dengan jumlah nol. Rincian harian dapat dibuka untuk melihat omzet dan transaksi setiap tanggal.
5. Tekan **Unduh CSV** untuk menyimpan rincian omzet harian. Tekan tombol perbarui untuk memuat ulang data.
6. Label **Data contoh** berarti laporan menyertakan data demonstrasi sesuai konfigurasi backend. Angka dapat berbeda dari transaksi operasional.
7. Di tab **Prediksi**, pilih tanggal untuk melihat perkiraan kebutuhan per produk. Jika tersedia beberapa versi, pilih model yang ingin dilihat; daftar diurutkan dari perkiraan tertinggi dan total perkiraan ditampilkan di atasnya. Model `ridge-v1` diberi label **Data simulasi** di dekat judul panel; hasilnya bukan saldo stok aktual, jadi periksa saldo sebenarnya di **Persediaan**. Jika tidak ada baris, prediksi belum tersedia untuk tanggal itu.
8. Bagian **Rekomendasi jadwal goreng** merangkum pola EDA DS-07 dari simulasi November. Gunakan sebagai bahan pertimbangan dan kalibrasikan dengan transaksi nyata sebelum menjadikannya jadwal operasional.
9. Tab **Ulasan** merangkum sentimen positif, negatif, dan belum dianalisis. Gunakan filter sentimen dan pagination untuk menelusuri ulasan pada periode laporan. Ulasan tetap tercatat jika analisis AI gagal. Dataset pelatihan bukan ulasan pelanggan operasional; sumber input ulasan mengikuti keputusan tim yang masih terbuka.
10. Tab **Riwayat Asisten** menampilkan pertanyaan dan jawaban chatbot Owner pada periode terpilih, beserta sumber, intent, keyakinan model, waktu respons, dan waktu catatan. Filter sumber menyaring catatan, pagination menampilkan riwayat bertahap, dan jawaban panjang dapat dibuka melalui **Selengkapnya**. Verifikasi jawaban tentang stok dengan halaman **Persediaan**.
11. Tab **Stok** menampilkan saldo saat dimuat untuk produk aktif yang melacak stok, status habis/menipis, serta riwayat mutasi pada periode terpilih. Cari produk, pilih lokasi, dan gunakan pagination lima baris. Filter jenis mutasi mengambil ulang riwayat. Saldo saat ini tidak mengikuti periode historis. Riwayat dibatasi maksimal 200 catatan terbaru per periode/jenis; pencarian dan lokasi hanya menyaring catatan yang dimuat. Riwayat dapat mencakup simulasi dan bukan rekap total operasional. Tekan **Perbarui laporan** untuk memuat ulang; CSV penjualan tidak tersedia pada tab Stok.

## 9. Dashboard per role

Setelah login, halaman **Dashboard** menampilkan ringkasan sesuai role:

- **Owner:** status toko, omzet/transaksi/kerugian hari ini, stok yang perlu perhatian (habis atau menipis), produk terlaris, serta tombol ke Pesanan/Persediaan/Laporan.
- **Kasir:** status toko, transaksi selesai, omzet, pesanan yang perlu ditindaklanjuti, stok etalase yang perlu perhatian (habis atau menipis), dan tombol Buat pesanan.
- **Staf dapur:** ayam di freezer/etalase, stok yang perlu perhatian (habis atau menipis), alokasi/sisa bahan perkedel hari ini, dan saldo bahan lintas hari.

Data mengikuti setelan backend; label **Data contoh** muncul bila laporan owner memuat data dummy. Tekan **Muat ulang** untuk mengambil data terbaru.

## 10. Asisten Madani AI (Owner)

Tekan tombol robot bertanda **AI** di pojok kanan bawah untuk membuka panel Asisten Madani AI. Tombol tersedia untuk Owner di HP, tablet, dan desktop. Tutup panel dengan tombol **X** atau tekan area di luar panel. Tanyakan stok, omzet, prosedur operasional, atau sampaikan keluhan. Riwayat percakapan dapat dilihat dan diperbarui berdasarkan tanggal WIB di panel yang sama.

Pertanyaan sehari-hari juga bisa dipakai, misalnya "jumlah ayam ada berapa", "stok yang menipis apa aja", atau "hari ini laku berapa".

Jawaban dengan teks tebal dan langkah bernomor atau bullet ditata agar mudah dibaca. Untuk jawaban terkait stok, tekan **Lihat di Persediaan** untuk memeriksa saldo. Panel Asisten akan tertutup saat halaman Persediaan dibuka. Pemilih tanggal di panel digunakan untuk melihat riwayat pada tanggal tersebut; percakapan tetap tampil di panel, bukan halaman terpisah.

### Saat Asisten bertanya balik

Kalau pertanyaan stok atau omzet kurang jelas, Asisten bertanya balik dan menampilkan tombol pilihan. Contohnya, "cek stok dong" memunculkan pilihan **Ayam di freezer**, **Minuman**, dan lainnya.

1. Pencet salah satu tombol, lalu jawabannya langsung muncul.
2. Kalau tidak ada yang cocok, ketik pertanyaan baru yang lengkap, misalnya "stok paha atas di freezer".

Jawaban pendek yang diketik sendiri, seperti "yang atas", belum dipahami. Tombol juga hilang setelah riwayat dimuat ulang; cukup kirim lagi pertanyaannya.

## 11. Notifikasi

Ikon lonceng di kanan atas menampilkan pemberitahuan singkat sesuai role. Badge pada lonceng menunjukkan jumlah notifikasi yang perlu ditindaklanjuti (stok perlu perhatian atau peringatan sesi toko); notifikasi informasi seperti status toko biasa tetap tampil di panel tanpa menambah badge. Buka ikon untuk melihat rinciannya, lalu tekan notifikasi untuk menuju halaman terkait.

- **Stok perlu perhatian:** jumlah item habis dan menipis. Owner melihat seluruh lokasi, Kasir melihat etalase, dan Staf Dapur melihat persediaan. Produk dengan stok 0 tetap dihitung habis meskipun ambang minimum belum diatur.
- **Sesi toko:** Owner dan Kasir melihat status sesi toko: sesi lama masih terbuka, toko belum dibuka hari ini, toko sedang buka beserta tanggal/jam buka, atau toko sudah tutup beserta tanggal/jam buka dan tutup.
- Notifikasi dimuat ulang setiap panel dibuka. Tekan ikon muat ulang di panel untuk mengambil data terbaru. Notifikasi dihitung dari data terkini dan tidak disimpan sebagai riwayat terpisah.

## 12. Penanganan kendala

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

## Perbaikan kenyamanan tampilan (audit 18 Desember)

- Di Pesanan, tunggu pesan **Memuat menu...** selesai. Jika gagal, tekan **Muat ulang**; pesan menu kosong hanya muncul setelah pemuatan berhasil tanpa hasil yang sesuai filter.
- Angka **Stok perlu perhatian** di Dashboard menggabungkan stok habis dan stok di bawah minimum. Persediaan memisahkan dua kondisi tersebut, sehingga jumlah gabungannya yang dibandingkan.
- Konten halaman Owner menyediakan ruang di akhir halaman agar baris terakhir dapat digulir melewati tombol Asisten AI. Saat menggulir di tengah halaman, tombol tetap melayang di pojok kanan bawah.
- Geser grafik **Aktivitas per jam** ke samping, lalu sentuh jam yang ingin diperiksa. Tombol perbesar/perkecil tetap tersedia.
- Ringkasan **Produk terlaris** di tab Penjualan hanya menampilkan produk dengan penjualan. Produk tanpa penjualan tetap dapat diperiksa pada tab Produk.
