# Panduan Pengguna — Madani Fried Chicken

Cakupan: autentikasi dan pengaturan akun (FS-05), Menu Makanan dan Persediaan (FS-06).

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
3. **Produksi Perkedel:** masukkan jumlah perkedel yang benar-benar dihasilkan. Stok perkedel bertambah di gudang; hasil tidak otomatis disamakan dengan alokasi bahan.
4. **Koreksi Stok (Owner):** pilih produk dan lokasi, masukkan jumlah fisik dan alasan koreksi. Periksa selisih sebelum menyimpan.
5. **Riwayat Mutasi (Owner):** pilih rentang tanggal dan jenis mutasi untuk melihat perubahan stok dan petugas.

Kasir tidak memiliki akses tindakan pengelolaan persediaan tersebut. Stock opname merupakan cakupan FS-09.

## 6. Penanganan kendala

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
| Minimum stok gagal disimpan setelah menu tersimpan | Edit menu yang sudah ada; jangan membuat duplikat. |

Screenshot tampilan HP untuk PR disiapkan dari aplikasi aktual dengan data sensitif disamarkan.
