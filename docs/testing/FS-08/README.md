# Pengujian FS-08 — Laporan penjualan

## Cakupan

FS-08 menampilkan omzet dan jumlah transaksi terkonfirmasi, aktivitas penjualan/penggorengan ayam per jam, peringkat produk, kerugian pembatalan, serta keadaan memuat/kosong/gagal. Hasil prediksi dan ulasan tetap mengikuti integrasi tugas DS/AI terkait.

## Pemeriksaan otomatis

Dijalankan lokal pada 14 Desember 2026:

| Pemeriksaan | Hasil |
| --- | ---: |
| Backend Vitest | 62/62 tes lulus (12 file) |
| Frontend ESLint | Lulus |
| Frontend TypeScript dan Vite build | Lulus; ada peringatan bundle JavaScript >500 KB |
| `git diff --check` | Lulus |

Tes laporan backend di `backend/tests/reports-opname.test.ts` mencakup agregasi penjualan dan penggorengan per jam untuk produk potongan ayam, pengecualian kategori lain, pengurutan peringkat produk termasuk produk tanpa penjualan, dan pagination saat hasil melewati 1.000 baris.

## Rekonsiliasi database testing

Pemeriksaan berikut dilakukan pada database testing, hanya dengan query baca-saja. Periode: 15 November sampai 14 Desember 2026 WIB; transaksi dummy dikecualikan (`is_dummy = false`).

| Sumber | Hasil |
| --- | ---: |
| Transaksi terkonfirmasi | 21 transaksi; omzet Rp387.000 |
| Rincian harian | 3 Desember: 9 transaksi / Rp189.000; 5 Desember: 12 transaksi / Rp198.000 |
| Penjualan kategori potongan ayam per jam | 21 potong; omzet Rp165.000 |
| Penggorengan kategori potongan ayam per jam | 119 potong |

Jumlah/omzet kartu ringkasan menghitung seluruh kategori. Grafik aktivitas per jam hanya menghitung kategori `potongan_ayam`, sehingga total omzet di grafik per jam memang tidak sama dengan omzet seluruh penjualan. Jam penjualan tertinggi seri pada 13.00, 14.00, dan 18.00 dengan masing-masing 6 potong. Jam penggorengan tertinggi adalah 14.00 dengan 29 potong.

Respons laporan yang diperiksa mengembalikan `data_contoh: false` dan hasil query DB menunjukkan baris yang cocok berstatus `is_dummy = false`; karena tidak ada baris dummy dalam respons, label “Data contoh” tidak tampil. Filter data yang boleh masuk respons tetap mengikuti konfigurasi backend.

### Query dan hasil

Jalankan query berikut hanya pada SQL Editor **DB testing**. Keempat query bersifat `SELECT`; tidak mengubah data.

**1. Jumlah transaksi dan omzet seluruh kategori**

```sql
select
  t.is_dummy,
  count(*) as jumlah_transaksi,
  coalesce(sum(t.total), 0) as total_omzet
from public.transactions t
where t.status = 'confirmed'
  and t.created_at >= timestamptz '2026-11-15 00:00:00+07'
  and t.created_at <  timestamptz '2026-12-15 00:00:00+07'
group by t.is_dummy
order by t.is_dummy;
```

Hasil yang diterima: `is_dummy = false`, **21 transaksi**, omzet **Rp387.000**.

**2. Rincian omzet dan transaksi per hari**

```sql
select
  (t.created_at at time zone 'Asia/Jakarta')::date as tanggal,
  count(*) as jumlah_transaksi,
  coalesce(sum(t.total), 0) as total_omzet
from public.transactions t
where t.status = 'confirmed'
  and t.is_dummy = false
  and t.created_at >= timestamptz '2026-11-15 00:00:00+07'
  and t.created_at <  timestamptz '2026-12-15 00:00:00+07'
group by 1
order by 1;
```

Baris yang ada pada hasil: **2026-12-03 — 9 transaksi / Rp189.000** dan **2026-12-05 — 12 transaksi / Rp198.000**. Tanggal lain tanpa transaksi tidak menghasilkan baris.

**3. Penjualan per jam untuk kategori potongan ayam**

```sql
select
  jam,
  sum(qty) as potong_terjual,
  sum(omzet) as omzet
from public.v_hourly_sales
where tanggal between date '2026-11-15' and date '2026-12-14'
  and is_dummy = false
  and product_id in (
    select id
    from public.products
    where kategori = 'potongan_ayam'
  )
group by jam
order by jam;
```

Hasil: jam **13 — 6 potong / Rp45.000**, **14 — 6 / Rp45.000**, **15 — 3 / Rp30.000**, dan **18 — 6 / Rp45.000**. Total **21 potong / Rp165.000**. Puncak penjualan seri pada jam 13, 14, dan 18.

**4. Penggorengan per jam untuk kategori potongan ayam**

```sql
select
  jam,
  sum(qty_goreng) as potong_digoreng
from public.v_hourly_frying
where tanggal between date '2026-11-15' and date '2026-12-14'
  and is_dummy = false
  and product_id in (
    select id
    from public.products
    where kategori = 'potongan_ayam'
  )
group by jam
order by jam;
```

Hasil: jam **0 — 13**, **13 — 20**, **14 — 29**, **18 — 26**, **19 — 3**, **20 — 10**, dan **21 — 18** potong; total **119 potong**. Puncak penggorengan ada pada jam 14.

## Pemeriksaan UI dan bukti

Screenshot mobile yang diberikan sudah disimpan di folder ini. Gambar diambil pada 14 Desember 2026 dan menampilkan laporan periode 30 hari.

### Ringkasan laporan

![Ringkasan laporan pada tampilan mobile](ringkasan-laporan-mobile.png)

### Tren penjualan

![Grafik tren penjualan pada tampilan mobile](tren-penjualan-mobile.png)

### Aktivitas per jam

![Grafik aktivitas per jam pada tampilan mobile](aktivitas-per-jam-mobile.png)

### Peringkat produk

![Peringkat produk pada tampilan mobile](peringkat-produk-mobile.png)

Catatan: screenshot aktivitas diambil sebelum label puncak penjualan diperbaiki untuk menampilkan semua jam yang seri. Hasil rekonsiliasi datanya tetap sesuai query pada bagian sebelumnya. Screenshot tab juga memperlihatkan navigasi horizontal; geser tab ke samping untuk membuka pilihan lainnya.

Screenshot tidak menampilkan token atau kredensial. Kartu ringkasan menunjukkan 21 transaksi/Rp387.000 dan grafik aktivitas memakai data DB testing yang direkonsiliasi di atas.


## Batas pengujian

- Query rekonsiliasi tidak menulis atau mengubah data dan tidak menjalankan migrasi.
- Tes backend menggunakan fixture/mock; tes tersebut bukan pengganti rekonsiliasi database testing.
- Screenshot membuktikan tampilan, bukan interaksi lengkap semua kontrol. Hasil klik/filter/unduh CSV perlu dicatat terpisah bila diuji.

## Dashboard ringkasan per role

Dashboard halaman awal diuji visual pada viewport **375 × 812** dengan API mock untuk memastikan layout, hierarki, dan state data tampil benar.

| Role | File | Hasil |
| --- | --- | --- |
| Owner | `dashboard-owner-375.png` | Omzet, transaksi, kerugian, stok menipis, produk terlaris |
| Owner — data contoh | `dashboard-owner-data-contoh-375.png` | Badge **“Data contoh”** tampil saat `data_contoh: true` dan baris `is_dummy: true` |
| Owner — non-contoh | `dashboard-owner-non-contoh-375.png` | Badge tidak tampil saat `data_contoh: false` dan baris `is_dummy: false` |
| Kasir | `dashboard-kasir-375.png` | Status toko, transaksi selesai, omzet, perlu tindakan, stok etalase |
| Staf dapur | `dashboard-staf_dapur-375.png` | Ayam freezer/etalase, stok menipis, bahan perkedel |

Catatan pengujian:
- API yang dimock: `/store/current`, `/reports/daily`, `/stock`, `/transactions`, `/stock/production-balance`, `/stock/production-allocations`.
- Tidak ada mutasi database pada smoke test ini.
- Skenario F63-04 diverifikasi pada viewport 375 × 812: respons `/reports/daily` dengan `data_contoh: true` dan `is_dummy: true` menampilkan badge “Data contoh”; respons dengan `data_contoh: false` dan `is_dummy: false` tidak menampilkannya.
- Data pada screenshot dashboard adalah data mock untuk verifikasi tampilan, bukan angka demo/produksi.
- Validasi kode: `npx tsc -b`, `npx eslint src`, dan `npx vite build` lulus.

### Bukti UI F63-04

![Dashboard Owner dengan label Data contoh](dashboard-owner-data-contoh-375.png)

![Dashboard Owner tanpa label Data contoh](dashboard-owner-non-contoh-375.png)
