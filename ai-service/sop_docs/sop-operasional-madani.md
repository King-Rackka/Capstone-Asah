# SOP Operasional Madani Fried Chicken (v0, draf tim)

Dokumen sumber RAG untuk intent `tanya_sop` (AI-07). Satu bagian `##` membahas satu prosedur dan bisa dibaca tanpa bagian lain, supaya potongan hasil retrieval tetap utuh.

**Status dan sumber.** Draf ini disusun ketua (DS) pada 9 Des 2026 dari tiga sumber yang sudah ada di repo:

- alur aplikasi Madani POS & Stok (`docs/user-guide.md`, FS);
- aturan bisnis dari wawancara mitra 18 Okt (`docs/PRD.md`, bagian aturan bisnis);
- keputusan FS 19 Nov (Radit & Fawwaz) yang **belum dikonfirmasi Mas Fawad**.

Isi SOP ini **belum dibaca atau disetujui Mas Fawad**. Setiap bagian mencantumkan sumbernya. Bagian bertanda *(perlu konfirmasi mitra)* bisa berubah setelah dicek ke Mas Fawad.

**Yang sengaja tidak dimuat.** Topik berikut belum ada di dokumen ini, jadi chatbot harus menjawab "informasi belum tersedia":

- resep, bumbu, marinasi, takaran tepung, nasi, dan minyak (rahasia dapur, tidak boleh masuk repo);
- suhu dan lama penyimpanan freezer, thawing, dan kebersihan dapur (belum ada data dari mitra);
- standar pelayanan, cara memeriksa uang palsu, dan serah terima shift (belum ada data dari mitra);
- kebijakan tanggung jawab kerugian, sanksi, dan penggajian (ditolak guardrail sesuai `intent-definition.md` §2.4).

---

## Peran dan hak akses di aplikasi

Aplikasi Madani POS & Stok punya tiga peran.

- **Owner**: akses penuh, termasuk Menu Makanan, Persediaan, Koreksi Stok, Stock Opname, Riwayat Mutasi, Pesanan, buka/tutup toko, Pengaturan pengguna, dashboard, dan chatbot.
- **Kasir**: mencatat pesanan dan pembayaran, melihat stok di katalog halaman **Pesanan**, membatalkan (void) transaksinya sendiri karena salah input, membatalkan pesanan ojol, serta membuka dan menutup toko.
- **Staf Dapur**: mencatat stok masuk, penggorengan, dan produksi perkedel di menu Persediaan.

Kasir tidak punya menu Persediaan dan tidak bisa mengelola persediaan. Hanya Owner yang boleh mengoreksi stok dan mengunci stock opname.

Sumber: keputusan FS 19 Nov berisi tiga kalimat: owner boleh semuanya, kasir melihat stok saja, staf dapur input stok. Rincian hak akses di atas adalah perluasan desain dari keputusan itu (`database-schema.md` §9.2), bukan pernyataan mitra *(perlu konfirmasi mitra)*. Menu per peran dari `user-guide.md`.

## Prosedur membuka toko

Toko harus dibuka di aplikasi sebelum kasir bisa mencatat pesanan.

1. Login sebagai Kasir atau Owner.
2. Tekan **Buka toko**. Pembukaan pertama di hari itu tidak perlu catatan.
3. Kalau muncul peringatan ada sesi lama yang masih terbuka, tutup dulu sesi lama tersebut (lihat prosedur menutup toko), baru buka toko hari ini.

Goreng kloter pertama biasanya dimulai sekitar pukul 07.30. Jam buka mengikuti kebijakan toko dan tidak saklek.

Sumber: `user-guide.md` §7; jam goreng dari wawancara mitra 18 Okt.

## Prosedur mencatat stok masuk (penerimaan barang)

Setiap barang yang datang dicatat oleh Staf Dapur atau Owner di menu **Persediaan**.

1. Buka **Persediaan**, tekan **Catat Stok Masuk**.
2. Pilih produk dan isi jumlahnya.
3. Ayam potong otomatis masuk ke **Freezer**. Produk lain yang stoknya dilacak (minuman kemasan, es krim, dan lainnya) masuk ke **Gudang**.
4. Kalau sebagian ayam dialokasikan untuk bahan perkedel, isi jumlah alokasinya. Stok ayam yang tercatat masuk freezer adalah jumlah bersih setelah alokasi.

Potongan kecil (biasanya Dada Bawah yang kecil) dipisahkan saat pemotongan untuk bahan perkedel, jadi tidak semua potongan dihitung layak jual.

Sumber: `user-guide.md` §5; pemisahan potongan kecil dari wawancara mitra 18 Okt.

## Alur stok ayam dua tahap (Freezer ke Etalase)

Stok ayam di Madani melewati dua tahap:

1. **Freezer**: ayam mentah setelah dibeli dan dipotong.
2. **Etalase Matang**: ayam yang sudah digoreng dan siap dijual.

Kasir hanya memotong stok Etalase Matang. Minuman dan es krim cukup satu tahap. Stok di tahap mana pun tidak boleh negatif. Kalau jumlahnya tidak cukup, aplikasi menolak pencatatan.

Sumber: aturan bisnis wawancara mitra 18 Okt (`PRD.md`).

## Prosedur mencatat penggorengan (mutasi freezer ke etalase)

Setiap kali ayam digoreng, Staf Dapur mencatatnya supaya stok freezer dan etalase tetap cocok.

1. Buka **Persediaan**, tekan **Catat Penggorengan**.
2. Pilih jenis potongan ayam dan isi jumlah yang digoreng.
3. Simpan. Stok Freezer berkurang dan stok Etalase Matang bertambah dengan jumlah yang sama.

Kalau etalase habis sebelum pukul 20.00, dapur menggoreng lagi dari freezer dan mencatatnya dengan cara yang sama. Catat setiap kloter sesaat setelah digoreng, karena waktu pencatatan dipakai untuk analisis jam sibuk penggorengan.

Sumber: `user-guide.md` §5; aturan goreng ulang dari wawancara mitra 18 Okt.

## Prosedur produksi perkedel

Perkedel dibuat dari sisa ayam etalase saat tutup toko dan potongan kecil yang dialokasikan saat stok masuk. Sisa ayam tidak dibuang.

1. Buka **Persediaan**, bagian **Produksi Perkedel**.
2. Periksa saldo bahan per sumber (sisa etalase atau alokasi stok masuk).
3. Pilih bahan yang dipakai dan isi jumlah pemakaiannya.
4. Isi jumlah perkedel yang **benar-benar dihasilkan**, bukan perkiraan.
5. Simpan. Stok perkedel bertambah di Gudang.

Gunakan hanya bahan yang layak konsumsi. Pencatatan produksi dilakukan di Persediaan, bukan saat tutup toko.

Sumber: `user-guide.md` §5 dan §7; sisa ayam jadi perkedel dari wawancara mitra 18 Okt. Siapa yang mencatat adalah asumsi desain FS *(perlu konfirmasi mitra)*.

## Prosedur mencatat transaksi penjualan di kasir

Semua penjualan, termasuk pesanan WhatsApp dan ojol, dicatat lewat halaman **Pesanan** di aplikasi.

1. Pastikan toko sudah dibuka.
2. Buka **Pesanan**, pilih menu atau paket yang tersedia, lalu atur jumlahnya di keranjang. Tambahkan catatan kalau perlu.
3. Pilih **kanal penjualan**: offline (beli langsung), WhatsApp, atau ojol.
4. Pilih **metode pembayaran**: tunai atau QR (QRIS).
5. Periksa total, lalu konfirmasi.

Setelah dikonfirmasi, stok Etalase Matang dan produk lain di pesanan terpotong otomatis, baik bayar tunai maupun QR. Pesanan tunai langsung selesai dan masuk omzet. Pesanan QR masih menunggu pembayaran dan baru masuk omzet setelah pembayarannya diselesaikan (lihat prosedur pembayaran tunai dan QRIS). Kalau stok sudah di bawah batas minimum, produk ditandai **Menipis** di katalog kasir.

Sumber: `user-guide.md` §6; pencatatan WhatsApp/ojol lewat kasir yang sama diputuskan FS 19 Nov.

## Prosedur pesanan WhatsApp dan ojol

Pesanan dari WhatsApp dan ojol (GrabFood, GoFood, ShopeeFood) dicatat lewat kasir yang sama dengan pesanan langsung.

1. Catat pesanan di halaman **Pesanan** seperti biasa.
2. Pilih kanal **WhatsApp** atau **ojol**.
3. Untuk ojol, tulis nama platformnya (mis. GrabFood) di catatan pesanan.

Kalau pesanan ojol dibatalkan oleh pihak ojol, gunakan prosedur membatalkan pesanan ojol, bukan void biasa.

Sumber: keputusan FS 19 Nov dan `database-schema.md` *(perlu konfirmasi mitra)*.

## Prosedur pembayaran tunai dan QRIS

- **Tunai**: periksa jumlah uang yang diterima dan kembalian yang tampil di layar sebelum konfirmasi. Transaksi tunai langsung berstatus selesai dan masuk omzet.
- **QRIS**: mengonfirmasi pesanan **belum** berarti pembayarannya selesai. Setelah pesanan QR dikonfirmasi, stok sudah terpotong, tetapi transaksi masih berstatus **menunggu pembayaran** dan belum masuk omzet.
  1. Periksa bukti pembayaran di perangkat merchant.
  2. Kalau sudah masuk, buka transaksi di riwayat dan tekan **Konfirmasi bayar**. Transaksi menjadi selesai dan masuk omzet.
  3. Aplikasi tidak memverifikasi pembayaran otomatis lewat payment gateway, jadi jangan menandai berhasil sebelum bukti terlihat.
- **QR gagal**: tandai gagal, lalu pilih **Ganti tunai** kalau pelanggan membayar tunai, atau batalkan transaksinya sesuai kondisi sebenarnya. Jangan membuat transaksi baru untuk pembayaran yang sama, supaya tidak tercatat dobel dan stok tidak terpotong dua kali.
- Transaksi QR yang belum diselesaikan akan muncul sebagai peringatan saat menutup toko.

Sumber: `user-guide.md` §6; status pembayaran QR dari `database-schema.md` §7.2 dan §7.2.5.

## Prosedur membatalkan transaksi (void)

Transaksi bisa dibatalkan dari riwayat transaksi. Prosedur ini untuk pembatalan biasa. Pesanan ojol yang dibatalkan pihak ojol memakai prosedur membatalkan pesanan ojol.

1. Buka riwayat transaksi dan pilih transaksi yang mau dibatalkan, lalu tekan **Batalkan transaksi**.
2. Pilih **kategori alasan**. Kasir hanya bisa memilih **salah input** dan hanya untuk transaksinya sendiri. Owner bisa memilih alasan lain: pelanggan batal, stok habis, atau lainnya.
3. Tulis alasan singkat minimal 5 karakter. Kalau memilih "lainnya", jelaskan kejadiannya di alasan.
4. Baca peringatan yang muncul, lalu konfirmasi.

Yang perlu diingat:

- Pembatalan **tidak mengembalikan stok** dan tidak mengembalikan uang secara otomatis.
- Transaksi dari sesi toko yang sudah ditutup tidak bisa dibatalkan lagi.

Sumber: `user-guide.md` §6 dan `database-schema.md` §7.2.2 (fungsi void); aturan stok tidak kembali diputuskan FS 19 Nov *(perlu konfirmasi mitra)*.

## Prosedur membatalkan pesanan ojol

Dipakai kalau pesanan ojol (GrabFood, GoFood, ShopeeFood) dibatalkan oleh pihak ojol setelah dicatat. Jalurnya berbeda dari void biasa.

1. Buka riwayat transaksi dan pilih pesanan berkanal **ojol**, lalu tekan **Batalkan pesanan Ojol**.
2. Isi nama platform (boleh dikosongkan).
3. Tulis alasan singkat minimal 5 karakter, lalu konfirmasi.

Yang perlu diingat:

- Kasir boleh membatalkan pesanan ojol tanpa persetujuan Owner. Jalur ini hanya berlaku untuk pesanan berkanal ojol; pesanan offline atau WhatsApp ditolak.
- Kode alasan otomatis **ojol batal**. Kerugiannya dicatat sebagai kerugian toko, bukan kesalahan kasir.
- Stok **tidak dikembalikan**, karena makanan sudah disiapkan.

Sumber: `database-schema.md` §7.2.3 dan §9.2; pembatalan ojol sebagai kerugian toko diputuskan Radit & Fawwaz (FS) 19 dan 21 Nov, bukan jawaban mitra. Stok tidak kembali untuk pesanan yang belum sempat dimasak *(perlu konfirmasi mitra)*.

## Prosedur mengecek stok

- **Owner dan Staf Dapur**: buka **Persediaan** untuk melihat stok Freezer, Etalase, dan Gudang. Gunakan pencarian, filter kategori, dan status.
- **Kasir**: Kasir tidak punya menu Persediaan. Stok terlihat di katalog halaman **Pesanan**: tiap produk menampilkan sisa stok di lokasi jualnya (Etalase untuk ayam, Gudang untuk produk lain) dan label **Menipis** atau **Habis**.
- **Lewat chatbot (Owner)**: tanya langsung, misalnya "Paha atas di freezer sisa berapa?". Jawaban diambil dari data stok saat itu.

Batas minimum stok berlaku **per produk dan per lokasi**. Ayam punya batas sendiri untuk Freezer dan untuk Etalase: Freezer menipis berarti perlu belanja atau potong lagi, sedangkan Etalase menipis berarti perlu goreng kloter baru. Owner mengatur batasnya lewat tombol **Minimum Stok** di Persediaan (pilih lokasinya); batas lokasi jual juga bisa diisi saat menambah menu di **Menu Makanan**. Kalau batas belum diatur, produk itu tidak pernah ditandai menipis. Label menipis hanya tampil untuk Kasir, Staf Dapur, dan Owner, tidak untuk pelanggan.

Sumber: `user-guide.md` §4–6 dan `database-schema.md` §5.3.1; aturan peringatan dari keputusan FS 19 Nov. Nilai batas minimum per produk per lokasi *(perlu konfirmasi mitra)*.

## Prosedur menutup toko (tutup kasir)

Toko ditutup setiap hari oleh Kasir atau Owner. Setelah toko ditutup, transaksi baru ditolak.

1. Selesaikan semua transaksi yang masih draft, termasuk pembayaran QR yang belum dikonfirmasi. Aplikasi memberi peringatan kalau masih ada.
2. Tekan **Tutup toko**.
3. Hitung fisik semua ayam di etalase yang masih ada saldonya, lalu konfirmasi jumlahnya di aplikasi.
4. Kalau jumlah fisik berbeda dari aplikasi: Owner melakukan koreksi stok beralasan di Persediaan, sedangkan Kasir menghubungi Owner. Muat ulang data sebelum mencoba menutup lagi.
5. Sisa ayam etalase yang sesuai otomatis dicatat sebagai bahan perkedel.

Hasil perkedel dicatat terpisah lewat Produksi Perkedel, bukan saat tutup toko.

Sumber: `user-guide.md` §7; proses tutup toko harian diputuskan FS 19 Nov; kasir yang mencatat sisa etalase adalah asumsi desain *(perlu konfirmasi mitra)*.

## Prosedur membuka kembali toko di hari yang sama

Toko boleh dibuka lagi di tanggal yang sama setelah ditutup.

1. Tekan **Buka toko**.
2. Isi alasan membuka kembali, minimal 5 karakter.

Kalau ada sesi dari hari sebelumnya yang belum ditutup, tutup sesi itu dulu sebelum mulai berjualan hari ini.

Sumber: `user-guide.md` §7; keputusan FS 19 Nov.

## Prosedur stock opname

Stock opname dipakai Owner untuk mencocokkan stok fisik dengan saldo di aplikasi. Opname hanya bisa dimulai **sebelum toko dibuka atau setelah toko ditutup**.

1. Buka **Persediaan**, tekan **Stock Opname**, lalu **Mulai sesi baru**. Aplikasi menyalin saldo semua produk ke sesi opname.
2. Catat ID sesi yang tampil. Kalau jendela tertutup, sesi draft tidak hilang. Lanjutkan dengan memasukkan ID sesi lalu tekan **Buka sesi**.
3. Isi jumlah fisik setiap produk per lokasi (Freezer, Etalase, Gudang). Kolom **Selisih** menunjukkan beda dengan saldo aplikasi. Tekan **Simpan draft** untuk menyimpan sementara.
4. Setelah semua terisi, tekan **Kunci hasil** lalu konfirmasi.

Setelah dikunci, selisih otomatis diterapkan sebagai koreksi stok dan hasil opname **tidak bisa diubah atau dibatalkan**. Hanya Owner yang bisa melakukan opname.

Sumber: `user-guide.md` §5; angka opname terkunci dari wawancara mitra 18 Okt.

## Prosedur koreksi stok

Koreksi stok dipakai Owner kalau stok fisik berbeda dengan aplikasi di luar sesi opname, misalnya saat tutup toko.

1. Buka **Persediaan**, bagian **Koreksi Stok**.
2. Cari produk atau pilih lokasi, lalu isi jumlah fisik di baris yang perlu dikoreksi.
3. Periksa ringkasan selisih.
4. Tulis alasan koreksi, lalu konfirmasi.

Kalau muncul pesan saldo sudah berubah, muat ulang data dan hitung ulang jumlah fisik sebelum mencoba lagi. Semua koreksi tercatat di **Riwayat Mutasi** beserta petugas dan waktunya.

Sumber: `user-guide.md` §5.

## Prosedur melaporkan masalah operasional

Masalah operasional, misalnya stok tidak sesuai catatan, kemasan rusak, aplikasi error, atau keluhan pelanggan, bisa dilaporkan ke chatbot. Laporan disimpan di riwayat chat supaya bisa ditinjau Owner.

Untuk kendala di aplikasi:

| Kendala | Yang dilakukan |
| --- | --- |
| Lupa kata sandi atau akun nonaktif | Hubungi Owner |
| Sesi login berakhir | Login kembali |
| Koneksi gagal | Periksa jaringan, lalu coba lagi |
| Stok tidak cukup saat mencatat | Periksa stok di lokasi asal sebelum mengulang |
| Toko belum dibuka atau ada sesi lama tertunda | Tutup sesi lama bila ada, lalu buka toko |
| Stok fisik berbeda saat tutup toko | Owner mengoreksi stok dengan alasan; Kasir menghubungi Owner |
| Pembayaran QR masih menunggu | Periksa bukti di perangkat merchant, lalu tekan Konfirmasi bayar atau Ganti tunai |
| Pesanan ojol dibatalkan pihak ojol | Pakai Batalkan pesanan Ojol, bukan void biasa |

Sumber: `user-guide.md` §8; pencatatan keluhan di riwayat chat dari PRD AI-06.
