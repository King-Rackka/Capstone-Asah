# Hasil Pengujian FS-06 — Inventory Enhancement

## 1. Informasi Pengujian

- Tanggal: 7 Desember 2026
- Branch: `fs/FS-06-inventory-enhancement`
- Database: Supabase Testing
- Migration: `0022_inventory_enhancement.sql`
- Tools: Postman, Vitest, ESLint, Vite, Supabase SQL Editor

### Verifikasi revisi PR #23

| Pengujian | Hasil |
| --- | --- |
| Backend TypeScript typecheck | Lulus |
| Validasi Joi FS-06 | 11/11 lulus, termasuk total bahan 0 dan 1.000 serta nilai stok aktual di luar batas |
| Suite backend | 57/57 lulus |
| Migrasi 0001–0022 di PostgreSQL lokal sementara | Lulus, termasuk penerapan 0022 setelah ada alokasi historis |
| Saldo awal dan koreksi bahan | Owner aktif mencatat 5 potong pemotongan dan 2 potong sisa goreng. Replay tidak menambah saldo. Koreksi staf dapur dan saldo negatif ditolak. |
| Mutasi dummy dan produksi | Dummy tetap tercatat dan saldo tidak berubah. Produksi mengurangi bahan per sumber, menambah stok jadi, dan dapat direplay tanpa mutasi ganda. |
| Regresi ACL database | Tiga query mengembalikan 0 baris. Sequence ledger dan RPC tidak dapat diakses langsung oleh klien. |
| Ekspor Postman V2 | 58 request dan 126/126 assertion lulus terhadap Express dan PostgreSQL sementara dengan simulasi lokal Supabase Auth dan PostgREST. Hasil Postman Desktop pada Supabase Testing berasal dari pengujian sebelumnya. |

Bagian 4–7 memuat hasil pengujian Supabase Testing sebelum ledger direvisi, termasuk saldo historis 27 dan 7.

## 2. Tujuan Pengujian

Pengujian dilakukan untuk memastikan perubahan fitur persediaan berjalan sesuai kebutuhan operasional Madani Fried Chicken, khususnya koreksi stok beberapa produk sekaligus dan pengelolaan bahan produksi perkedel.

Pengujian juga bertujuan memastikan validasi input, hak akses pengguna, konsistensi stok, atomicity, dan idempotency pada operasi persediaan.

## 3. Metode Pengujian

Pengujian dilakukan menggunakan beberapa metode:

- **Unit Testing:** Memeriksa fungsi dan logika backend menggunakan Vitest.
- **Static Testing:** Memeriksa kesalahan TypeScript dan kualitas kode menggunakan typecheck dan ESLint.
- **Build Testing:** Memastikan frontend dapat dikompilasi untuk production.
- **Integration Testing:** Menguji komunikasi API backend dengan database menggunakan Postman Collection V2.
- **Manual Testing:** Memeriksa tampilan dan interaksi pengguna melalui browser.
- **Database Integrity Testing:** Memeriksa kondisi akhir database menggunakan SQL Editor Supabase.

Seluruh pengujian yang melibatkan perubahan data dilakukan pada database Testing yang terisolasi.

### Menjalankan koleksi Postman V2

Impor [koleksi](postman/FS06-Enhancement-v2.postman_collection.json) dan [environment](postman/FS06-Enhancement-v2.postman_environment.json). Jalankan backend lokal di port 3000 dengan Supabase Testing terisolasi yang sudah memakai 0022. Pastikan etalase kosong serta sesi toko dan transaksi draft sudah selesai.

Isi email dan password akun uji owner, kasir, dan staf dapur pada environment lokal. Setelah konfigurasi database backend dikonfirmasi, set `allow_test_writes` dan `isolated_db_confirmed` ke `YES`, lalu jalankan seluruh collection dari folder Preflight. Environment bawaan memblokir request sampai kedua nilai disetel dan `base_url` menunjuk ke backend lokal. Isi login dan token hasil run hanya di environment lokal.

Koleksi membuat produk fixture lewat API dan meninggalkan stok pengujian. Mutasinya berstatus operasional di database Testing, sehingga perubahan saldo bahan dapat diperiksa. Isolasi seed yang bertanda `is_dummy` dan koreksi bahan lewat RPC diperiksa pada pengujian SQL.

## 4. Skenario Pengujian

### 4.1 Pemeriksaan Kondisi Awal

Pengujian dilakukan sebelum menjalankan operasi persediaan untuk memastikan backend dan database berada dalam kondisi yang sesuai.

| Skenario | Hasil yang diharapkan |
|---|---|
| Health check API | Backend dan database terhubung |
| Login Owner, Kasir, dan Staf Dapur | Autentikasi berhasil |
| Pemeriksaan kondisi toko | Tidak ada sesi toko terbuka |
| Pemeriksaan etalase | Tidak ada stok tersisa |
| Pembuatan produk dummy | Produk pengujian berhasil dibuat |
| Pemeriksaan saldo awal bahan | Saldo awal berhasil diperoleh |

**Hasil:** Pemeriksaan kondisi awal berhasil dilewati pada pengujian Collection V2.

### 4.2 Koreksi Stok Batch

Pengujian dilakukan dengan mengirimkan beberapa perubahan stok dalam satu request melalui endpoint `POST /stock/corrections-batch`.

| Skenario | Hasil yang diharapkan |
|---|---|
| Koreksi beberapa produk sekaligus | Seluruh perubahan stok tersimpan |
| Penambahan stok aktual | Stok bertambah sesuai selisih |
| Pengurangan stok aktual | Stok berkurang sesuai selisih |
| Stok aktual sama dengan stok sistem | Baris tidak dikirim oleh UI. Jika dikirim ke API, batch ditolak karena selisih nol. |
| Produk atau lokasi duplikat | Request ditolak |
| Data stok sudah berubah | Koreksi menggunakan data lama ditolak |
| Salah satu item tidak valid | Tidak terjadi koreksi parsial |
| Koreksi oleh role yang tidak berwenang | Akses ditolak |

**Hasil:** Pengujian Collection V2 lulus seluruh assertion yang dijalankan. Pemeriksaan saldo akhir produk dummy juga menunjukkan hasil sesuai target.

### 4.3 Produksi Perkedel

Pengujian dilakukan untuk memastikan produksi perkedel dapat menggunakan bahan dari pemotongan ayam, sisa ayam goreng, maupun kombinasi keduanya.

Jumlah hasil produksi tidak menggunakan rasio tetap terhadap jumlah bahan yang digunakan.

| Skenario | Hasil yang diharapkan |
|---|---|
| Alokasi bahan dari stok masuk | Saldo bahan pemotongan bertambah |
| Alokasi sisa ayam saat tutup toko | Saldo bahan sisa ayam goreng bertambah |
| Produksi dari pemotongan ayam | Saldo bahan pemotongan berkurang |
| Produksi dari sisa ayam goreng | Saldo bahan sisa ayam goreng berkurang |
| Produksi kombinasi | Kedua saldo bahan berkurang sesuai penggunaan |
| Pencatatan hasil produksi | Stok perkedel di gudang bertambah |
| Penggunaan bahan melebihi saldo | Request ditolak |
| Produksi dengan input tidak valid | Request ditolak tanpa perubahan stok |

**Hasil:** Pengujian integrasi berhasil. Stok akhir perkedel dummy tercatat sebanyak 18 buah sesuai target, dengan saldo bahan perkedel tetap tidak negatif.

### 4.4 Validasi Input

Pengujian dilakukan untuk memastikan backend tidak menerima nilai yang berada di luar ketentuan validasi.

| Skenario | Hasil yang diharapkan |
|---|---|
| Jumlah stok negatif | Ditolak |
| Jumlah stok berupa desimal | Ditolak |
| Jumlah stok melebihi batas | Ditolak |
| Selisih koreksi melebihi batas | Ditolak |
| Alasan koreksi tidak memenuhi ketentuan | Ditolak |
| Format client_ref tidak valid | Ditolak |
| Penggunaan bahan melebihi saldo tersedia | Ditolak |

**Hasil:** Backend terbukti menolak format `client_ref` yang tidak valid dengan `VALIDATION_ERROR`. Seluruh assertion validasi yang dijalankan pada Collection V2 berhasil dilewati.

### 4.5 Atomicity dan Idempotency

Atomicity digunakan untuk memastikan operasi batch tidak menyebabkan perubahan sebagian apabila salah satu item gagal.

Idempotency digunakan untuk mencegah pengulangan request yang sama menyebabkan mutasi stok ganda.

| Skenario | Hasil yang diharapkan |
|---|---|
| Salah satu item dalam batch tidak valid | Seluruh batch dibatalkan |
| Koreksi menggunakan saldo yang sudah berubah | Request ditolak tanpa koreksi parsial |
| Replay dengan client_ref dan payload identik | Operasi dideduplikasi |
| Client_ref sama dengan payload berbeda | Request ditolak |
| Client_ref digunakan oleh actor berbeda | Request ditolak |
| Produksi gagal karena saldo tidak cukup | Tidak terjadi perubahan stok parsial |

**Hasil aktual yang terverifikasi:**

- Replay koreksi stok identik menghasilkan HTTP 201 dengan indikator deduplikasi.
- Konflik payload pada koreksi stok menghasilkan HTTP 400.
- Pemeriksaan saldo akhir produk dummy sesuai dengan target.
- Seluruh assertion pada Collection V2 berhasil dilewati.

Pengujian request paralel secara bersamaan belum dilakukan secara terpisah.

### 4.6 Hak Akses Pengguna

Pengujian dilakukan menggunakan akun Owner, Kasir, dan Staf Dapur untuk memastikan operasi persediaan hanya dapat dilakukan oleh role yang memiliki hak akses.

| Fitur | Owner | Staf Dapur | Kasir |
|---|---|---|---|
| Melihat persediaan | Diizinkan | Diizinkan | Diizinkan |
| Mencatat stok masuk | Diizinkan | Diizinkan | Ditolak |
| Mencatat penggorengan | Diizinkan | Diizinkan | Ditolak |
| Koreksi stok batch | Diizinkan | Ditolak | Ditolak |
| Produksi perkedel | Diizinkan | Diizinkan | Ditolak |

**Hasil:** Autentikasi ketiga role berhasil. Seluruh assertion otorisasi yang dijalankan dalam Collection V2 berhasil dilewati.

### 4.7 Manual Testing Frontend

Pengujian manual dilakukan melalui browser untuk memeriksa perubahan tampilan dan interaksi pengguna pada halaman persediaan.

| Komponen | Pemeriksaan | Status |
|---|---|---|
| Form koreksi stok | Menampilkan daftar produk dan lokasi | Terverifikasi |
| Form koreksi stok | Menampilkan stok sistem, aktual, dan selisih | Terverifikasi |
| Form koreksi stok | Search, filter, dan pagination | Diimplementasikan |
| Form koreksi stok | Ringkasan jumlah data yang dikoreksi | Terverifikasi |
| Form produksi perkedel | Menampilkan saldo bahan tersedia | Terverifikasi |
| Form produksi perkedel | Pilihan sumber bahan | Terverifikasi |
| Form produksi perkedel | Ringkasan penggunaan bahan | Terverifikasi |
| Input jumlah stok | Pembatasan nilai input | Diimplementasikan |
| Responsive layout | Tampilan desktop dan mobile | Diperiksa secara manual |
| Persistensi input | Perubahan tetap ada saat berpindah halaman dan filter | Perlu verifikasi lanjutan |

Perbaikan dilakukan pada tinggi modal, area scroll, susunan kartu ringkasan, pagination, serta tampilan form produksi perkedel agar lebih mudah digunakan.

## 5. Rekapitulasi Pengujian Sebelum Revisi Ledger

| Pengujian | Hasil | Status |
|---|---|---|
| Backend TypeScript typecheck | Tidak ada error | Passed |
| Backend unit testing | 46/46 tests | Passed |
| Frontend ESLint | Tidak ada error | Passed |
| Frontend production build | Build berhasil | Passed |
| Postman Integration Testing V2 | 126/126 assertions | Passed |

### Hasil Postman Collection V2

| Keterangan | Jumlah |
|---|---:|
| Total assertions | 126 |
| Passed | 126 |
| Failed | 0 |
| Skipped | 0 |
| Errors | 0 |
| Success rate | 100% |

### Bukti Pengujian

![Hasil Postman Integration Testing](inventory-enhancement-result.png)

## 6. Verifikasi Integritas Database Sebelum Revisi Ledger

Setelah integration testing selesai, dilakukan pemeriksaan langsung terhadap database Testing menggunakan SQL Editor.

### 6.1 Saldo Bahan Perkedel

| Jenis bahan | Saldo akhir |
|---|---:|
| Bahan pemotongan ayam | 27 potong |
| Bahan sisa ayam goreng | 7 potong |
| Total saldo bahan | 34 potong |

Tidak ditemukan saldo bahan perkedel yang bernilai negatif.

### 6.2 Verifikasi Stok Akhir Produk Dummy

| Produk | Lokasi | Target | Aktual | Status |
|---|---|---:|---:|---|
| Ayam 1 | Freezer | 12 | 12 | Passed |
| Ayam 1 | Etalase | 0 | 0 | Passed |
| Ayam 2 | Freezer | 8 | 8 | Passed |
| Ayam 2 | Etalase | 0 | 0 | Passed |
| Perkedel | Gudang | 18 | 18 | Passed |

Seluruh saldo akhir produk dummy pada pengujian terbaru sesuai dengan target.

### 6.3 Pemeriksaan Kondisi Database

| Pemeriksaan | Hasil | Status |
|---|---:|---|
| Stok negatif | 0 | Passed |
| Sesi toko terbuka | 0 | Passed |
| Transaksi draft | 0 | Passed |
| Stock opname draft | 0 | Passed |
| Trigger credit_perkedel_material | Aktif | Passed |
| Referensi koreksi stok | 4 record kumulatif | Tercatat |
| Referensi produksi perkedel | 5 record kumulatif | Tercatat |

Jumlah referensi merupakan data kumulatif sampai pengujian sebelum revisi ledger.

## 7. Kendala dan Perbaikan Selama Pengujian

| Kendala | Penyebab | Penyelesaian |
|---|---|---|
| ECONNREFUSED | Backend lokal belum berjalan | Menjalankan backend |
| Preflight etalase gagal | Terdapat stok dummy tersisa | Mengosongkan stok dummy melalui koreksi stok |
| Invalid GUID pada client_ref | Kesalahan generator UUID pada Postman Collection | Memperbaiki generator UUID pada Collection V2 |
| Unauthorized pada request manual | Token tidak tersedia atau tidak valid | Melakukan login ulang |
| Warning JavaScript bundle | Ukuran bundle melebihi 500 kB | Dicatat untuk optimasi selanjutnya |

Setelah perbaikan Postman Collection, integration testing berhasil dijalankan dengan hasil 126/126 assertions passed.

## 8. Pengujian Lanjutan

Beberapa pengujian berikut masih perlu dilakukan untuk memperluas cakupan pengujian:

- Concurrency testing dengan beberapa request produksi dan koreksi secara paralel.
- Persistensi saldo bahan perkedel pada pergantian hari aktual.
- Regression testing POS dan seluruh fitur persediaan secara menyeluruh.
- Verifikasi persistensi perubahan input saat berpindah halaman dan filter.
- Pengujian responsif pada variasi ukuran layar dan perangkat.

Penerapan migrasi 0022 di database operasional memerlukan koordinasi hitung fisik dan review tim sebagaimana dijelaskan di [system design](../../system-design.md#penerapan-migrasi-fs-06).
