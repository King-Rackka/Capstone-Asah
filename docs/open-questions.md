# Pertanyaan Terbuka — POS & Stok Madani Fried Chicken (A26-CS177)

19 Nov 2026 · disusun dari review rancangan database H-02 · pengusul: DS (Abdur, Anggun) · perlu jawaban: FS + ketua

**Status 19–21 Nov:** M1–M9 dan T1–T5 **ditutup bukan oleh mitra**, melainkan oleh Fawwaz (FS, pemilik H-02) atas pertanyaan yang saya susun, ditambah beberapa kesimpulan yang saya ambil sendiri. Mitra (Mas Fawad) belum mengonfirmasi apa pun kecuali yang sudah tercatat di PRD sebagai pertanyaan terbuka. Lihat kolom "Sumber" setiap baris.

**Koreksi 21 Nov:** dokumen ini sebelumnya menyebut semua jawaban sebagai "Jawaban Mas Fawad". Itu **salah atribusi** — lihat §0.

Dokumen ini **melengkapi**, bukan menggantikan, bagian "Pertanyaan terbuka dan keputusan yang belum diambil" di `docs/PRD.md`. Pertanyaan yang sudah ada di PRD tidak diulang; yang di sini muncul saat menurunkan skema database dan belum pernah dibahas di dokumen mana pun.

---

## 0. Koreksi atribusi (21 Nov)

Dokumen ini sebelumnya menulis "Jawaban Mas Fawad" pada M1–M9, padahal **tidak ada konfirmasi mitra yang tercatat**. Yang sebenarnya terjadi:

| Klaim lama | Fakta |
| --- | --- |
| "Semuanya sudah dijawab 19 Nov" (oleh Mas Fawad) | Dijawab oleh **Radit & Fawwaz (Full-Stack)** atas daftar pertanyaan yang saya susun. Mereka bukan mitra UMKM |
| **M3 "Terjawab + diputuskan"** soal stok perkedel | Tidak pernah dijawab mitra. **Diputuskan Radit & Fawwaz (21 Nov)** atas usulan saya |
| **M5** "Kasir yang mencatat sisa etalase" | Pada 19 Nov Fawwaz hanya menetapkan *siapa yang boleh tutup toko*. Rincian "kasir yang mencatat sisa etalase" adalah usulan saya yang **ditetapkan Radit & Fawwaz pada 21 Nov** |
| **M8** "kerugian **toko**" | Fawwaz menulis "kerugian" tanpa menyebut pihak. Kata "toko" adalah usulan saya yang **ditetapkan Radit & Fawwaz (21 Nov)** |
| **T1** "disetujui" | Fawwaz mendelegasikan ("percaya kepada keputusan anda"). Rumusnya usulan saya, **ditetapkan Radit & Fawwaz (21 Nov)** |
| **T4** matriks 20 baris | Fawwaz menulis tiga kalimat singkat. Matriks per kemampuan adalah usulan saya yang **ditetapkan Radit & Fawwaz (21 Nov)** |
| **M2** satu jawaban bersih | Ada **dua jawaban berbeda** dari Fawwaz: "Variannya bebas" lalu "harus ditentukan dulu, tidak boleh menentukan sendiri". Saya mendamaikannya tanpa memberi tahu; **versi kedua ditetapkan Radit & Fawwaz (21 Nov)** |

**Penetapan 21 Nov:** Fawwaz menyatakan bahwa asumsi bisnis yang saya susun boleh dipakai, dan meminta atribusinya menjadi **keputusan Radit & Fawwaz** (keduanya Full-Stack). Jadi seluruh butir desain di dokumen ini bersumber pada keputusan Radit & Fawwaz, dengan saya sebagai penyusun usulan. Hanya **nilai angka** yang masih menunggu Mas Fawad.

**Aturan mulai sekarang:** setiap klaim menyebut sumbernya salah satu dari — *keputusan Radit & Fawwaz*, *nilai dari Mas Fawad (dengan tanggal)*, atau *usulan AI yang belum ditetapkan*.

---

**Cara pakai:**

1. Bagian 1 → kirim ke Mas Fawad lewat WhatsApp bersama daftar pertanyaan di PRD.
2. Bagian 2 → dibahas di meeting tim, hasilnya dicatat di Notion.
3. Bagian 3 → wajib diputuskan FS + DS sebelum `backend/supabase/migrations/` ditulis (FS-02), karena setiap item mengubah bentuk tabel.
4. Setiap jawaban yang mengubah perilaku bisnis harus masuk PRD atau system design lewat PR, bukan hanya dicatat di sini.

Kolom **Dampak** memakai kode tugas PRD supaya jelas siapa yang tertahan.

---

## 1. Untuk Mas Fawad

Delapan pertanyaan awal, di luar sembilan yang sudah ada di PRD. **Dijawab/ditetapkan Radit & Fawwaz (19–21 Nov)**, bukan mitra. Satu jawaban memunculkan pertanyaan lanjutan (M9).

| # | Pertanyaan | Jawaban / status | Dampak |
| --- | --- | --- | --- |
| M1 | Ada berapa jenis menu paket/bundle? Contoh yang kami terima: **Ayam Besar = 1 Dada + 2 Minuman + 1 Es Krim**. Apakah selain itu ada paket lain, dan apa saja isinya? | **Radit & Fawwaz, 19 Nov:** jenis paket bermacam-macam dan bisa ditambah; ada juga menu satuan (hanya nasi, hanya ayam). Stok berkurang sesuai isi paket. Contoh paket: dada + nasi + nugget. → Rancangan mengikuti: jenis paket dinamis lewat data (`products` + `paket_items`), bukan daftar di kode | FS-07, DS-03 |
| M2 | Kalau satu paket berisi **2 minuman**, minumannya varian bebas atau sudah ditentukan (mis. harus Teh, atau pilih 2 dari daftar)? | **Dua jawaban berbeda dari Fawwaz (19 Nov)** — "Variannya bebas", lalu "harus ditentukan dulu, tidak boleh menentukan sendiri". **Ditetapkan Radit & Fawwaz (21 Nov): versi kedua** — varian dikunci di resep, kasir tidak memilih | FS-07 |
| M3 | Perkedel: apakah punya **stok** yang bisa habis, atau selalu tersedia? Kalau punya stok, bahannya dari sisa ayam etalase saat tutup, atau dari Dada Bawah yang dipisah saat pemotongan? | **Keputusan Radit & Fawwaz, 21 Nov:** perkedel punya stok sendiri di gudang, dengan dua sumber bahan (`alokasi_perkedel` untuk potongan mentah, `sisa_ke_perkedel` + `produksi_perkedel` untuk sisa matang). Alasan: perkedel dipakai sebagai komponen paket, jadi harus punya saldo. **Diperbarui rapat 5 Des:** saldo bahan lintas hari, produksi lewat Persediaan (§5c) | FS-06, DS-07 |
| M4 | Dada Bawah: dijual sebagai potongan, dijadikan perkedel, atau dua-duanya (tergantung ukuran)? Bagaimana staf membedakan "layak jual" dan "untuk perkedel" saat input stok? | **Diputuskan (asumsi A1).** Satu SKU "Dada Bawah" yang dijual. Potongan tidak layak jual dicatat `alokasi_perkedel` pada request `POST /stock/in` yang sama, dengan invariant `masuk + alokasi = total potong`. **[butuh angka]** rasio potong per ekor. Bila Mas Fawad bilang Dada Bawah tidak dijual, hapus SKU-nya dan `alokasi_perkedel` jadi satu-satunya jalur | FS-06, DS-03 |
| M5 | Apakah ada proses **tutup toko** setiap hari (mis. jam 20.00 / 20.30)? Siapa yang mencatat sisa etalase dan sisa yang dijadikan perkedel? | **Radit & Fawwaz, 19–21 Nov:** ada proses tutup toko harian; owner dan kasir boleh menutup; **kasir** yang mencatat sisa etalase (bukan staf dapur); staf dapur mencatat produksi perkedel pagi. Alasan: kasir orang terakhir yang menyentuh etalase | FS-06, DS-07 |
| M6 | Transaksi yang salah input (salah potongan atau salah jumlah): dibatalkan, dikoreksi, atau tidak pernah terjadi? Apakah uang dikembalikan? | **Radit & Fawwaz, 19 Nov:** setelah dibayar, transaksi di-void, stok tidak dikembalikan, kerugian ditanggung kasir, tanpa refund. **Tambahan saya:** mekanisme `total_confirm`/`TOTAL_MISMATCH` sebelum bayar (Fawwaz tidak menyebutnya). Q3 ditutup ketua 16 Des: aturan ini dipakai untuk MVP tanpa konfirmasi mitra | FS-07, FS-09 |
| M7 | Peringatan stok menipis sebaiknya muncul di layar **siapa** dan **kapan** (saat buka aplikasi, saat kasir mau bayar, atau hanya di dasbor owner)? | **Radit & Fawwaz, 19 Nov:** tampil di layar kasir, staf dapur, owner; pelanggan tidak boleh tahu. **Tambahan saya:** konsekuensi teknisnya (tidak ada endpoint publik yang mengembalikan `qty`) | FS-13, FS-08 |
| M8 | Apakah ada pesanan yang **dibatalkan pelanggan** (WhatsApp/ojol) setelah stok dipotong? Apa yang terjadi pada stoknya? | **Radit & Fawwaz, 19–21 Nov:** pesanan COD yang dibatalkan ojol dihitung sebagai **kerugian toko** (bukan kasir), stok tidak kembali | FS-07 |
| M9 | Menu lain di luar daftar PRD — contoh yang disebut **nugget** — apakah dijual satuan, selalu bagian dari paket, atau dua-duanya? Apakah ada menu lain yang belum disebut? | **Radit & Fawwaz, 19–21 Nov:** menu dan harga bisa ditambah owner (CRUD); boleh satuan, boleh jadi isi paket; kategori `lainnya` menampung menu di luar kategori PRD. Apakah nugget satu tahap atau dua tahap belum diputuskan (lihat O4) | FS-06, DS-03 |
| M10 | Pesanan WhatsApp dan ojol (Grab/Gojek/ShopeeFood): dicatat lewat kasir yang sama, atau terpisah? | **Keputusan Radit & Fawwaz, 22 Nov:** dicatat **lewat kasir yang sama**. Bedanya hanya `channel` (`whatsapp` / `ojol`), bukan alur terpisah | FS-07, DS-07 |
| M11 | Jam tutup: 20.00 atau 20.30? Apakah jamnya saklek? | **Keputusan Radit & Fawwaz, 22 Nov:** jam tutup **mengikuti kebijakan toko**, tidak ada standar tetap. Aplikasi tetap punya status buka/tutup yang jelas supaya pelanggan dan staf tahu | FS-06 |
| M12 | Apakah warung pernah tutup lalu buka lagi di hari yang sama? | **Keputusan Radit & Fawwaz, 22 Nov:** **kemungkinan bisa terjadi.** Karena itu `closing_sessions` disimpan satu baris per siklus (`session_no`), bukan satu baris per hari (H28) | FS-06 |

---

## 2. Keputusan tim

Empat hal yang tidak bisa dijawab mitra. **Semuanya ditetapkan Radit & Fawwaz (19–21 Nov)** — T1 dan T4 dari usulan saya yang mereka setujui, T2 dari keputusan Fawwaz, T3 dan T5 dirumuskan lewat penalaran desain lalu ditetapkan.

| # | Pertanyaan | Jawaban / status | Dampak |
| --- | --- | --- | --- |
| T1 | **Rumus akurasi stock opname ≥ 95%** ditetapkan bagaimana? Usulan saya: `1 − (Σ\|selisih\| / Σstok sistem)`. Alternatif: `jumlah item cocok / total item`. | **Keputusan Radit & Fawwaz, 21 Nov** atas usulan saya (Fawwaz mendelegasikan "percaya kepada keputusan anda" pada 19 Nov). Rumus: `1 − (Σ\|selisih\| / Σstok sistem) × 100%`. Project Plan mewajibkan ≥ 95% tetapi tidak mendefinisikan rumusnya, jadi rumus inilah yang dipakai | FS-09, DS-11 |
| T2 | Apakah fitur **tutup toko** masuk MVP, atau cukup pencatatan manual? | **Radit & Fawwaz, 19–21 Nov:** masuk MVP; owner dan kasir boleh menutup; tabel `closing_sessions` + `fn_open_store`/`fn_close_store`; transaksi tanggal itu ditolak setelah tutup | FS-06, DS-07 |
| T3 | Kalau komponen paket berharga **0** di struk (harga di induk), bolehkan DS mengalokasikan harga paket secara proporsional ke komponen untuk EDA "tren per potongan"? Atau tren per potongan cukup dihitung dari qty? | **Ditutup (asumsi A2): qty saja, tanpa alokasi harga.** Alasan teknis: semua baris item dijumlahkan ke `total`, jadi memberi harga pada komponen akan menghitung omzet dua kali dan melanggar constraint `subtotal = qty × unit_price`. Alokasi proporsional, bila nanti diperlukan, dilakukan di notebook DS — bukan di data transaksi | DS-07, DS-08 |
| T4 | Matriks hak akses per role (staf dapur / kasir / owner) untuk setiap endpoint. | **Keputusan Radit & Fawwaz, 19–21 Nov:** owner penuh, kasir melihat stok, staf dapur mengurus persediaan. Matriks per kemampuan di `database-schema.md` §9.2 (termasuk kasir boleh transaksi, void `salah_input`, dan tutup toko) adalah rincian yang mereka tetapkan | FS-05, FS-06, FS-09 |
| T5 | **Konflik dalam jawaban no. 9.** "Kasir bisa melihat stok saja" berarti kasir tidak menulis stok, tetapi "kasir bisa tutup toko" berarti kasir menulis movement stok. Mana yang berlaku? | **Keputusan Radit & Fawwaz, 21 Nov:** kasir boleh mencatat mutasi saat tutup toko. Pada alur 0017–0022, kasir atau owner mencatat `sisa_ke_perkedel` lewat tutup toko dan dapat membuka ulang. Staf dapur atau owner mencatat `produksi_perkedel` lewat Persediaan. | FS-06, FS-09 |

---

## 3. Asumsi rancangan H-02 yang perlu dikonfirmasi

Semua item di bawah **tidak ada di PRD, Project Plan, atau system design**. Saya memutuskan sendiri agar rancangan bisa jalan. Item yang masih perlu **setuju/koreksi** ditandai di kolom tengah; yang sudah diputuskan (oleh Fawwaz atau oleh saya) dicoret.

### 3.1 Mengubah bentuk tabel (harus diputuskan sebelum migrasi)

| # | Asumsi | Risiko kalau salah | Dampak |
| --- | --- | --- | --- |
| H1 | ~~"Paket Besar" dan "menu paket" dua hal berbeda~~ → **Keputusan Radit & Fawwaz, 19–21 Nov:** paket bermacam-macam dan bisa ditambah; menu satuan juga ada; komposisi tetap lewat `paket_items`; istilah "bundle" diganti "paket" | — | FS-07, DS-03 |
| H2 | Nama lokasi ketiga adalah **`gudang`** | Dokumen hanya menyebut "satu tahap"; salah nama = ubah enum, view, dan seluruh seed | Semua |
| H3 | ~~`masuk_freezer` dipakai untuk barang masuk ke gudang juga~~ → **Diterapkan:** tipe di-rename jadi `masuk` | — | FS-06, DS-03 |
| H4 | ~~`alokasi_perkedel` tidak mengubah saldo~~ → **Diterapkan** dan **diberi whitelist**: hanya `masuk, goreng, jual, sisa_ke_perkedel, produksi_perkedel, koreksi` yang mengubah saldo. `v_stock_reconciliation` dibuat agar selisih palsu ini bisa dideteksi (DS-12) | — | FS-06, DS-07 |
| H5 | Satuan stok ayam = **potong**; konversi kg → potong di luar database | PRD menyebut "50 kg" *dan* "50 ekor" — tidak konsisten | DS-03, FS-06 |
| H6 | ~~Baris `stock_balances` dibuat lazily~~ → **Diperbaiki:** semua kombinasi produk × lokasi dibuat di muka dengan saldo 0 lewat trigger (§9.3 `database-schema.md`). Bug opname tidak terhitung sudah hilang | — | FS-02, FS-09 |
| H7 | ~~`is_below_min = qty <= min_stock`~~ → **Diganti:** ambang pindah ke `stock_thresholds` per lokasi; `min_stock` nullable, `is_below_min = min_stock is not null and qty <= min_stock` | — | FS-13 |
| H8 | ~~Produk "dihapus" = selalu soft delete~~ → **Diterapkan:** hapus fisik bila tanpa jejak, `409 PRODUCT_HAS_HISTORY` bila ada jejak (§9.4). Jejak = `stock_movements`, `transaction_items`, `paket_items`, `opname_items`, `stock_forecasts` | — | FS-06 |
| H9 | ~~`products.paket_mode` wajib terisi untuk `kategori = 'paket'`~~ → **Dihapus.** Kolom dan enum `paket_mode` tidak ada lagi; penanda paket cukup `kategori = 'paket'` + `unit = 'paket'`, dan "paket wajib punya resep" ditegakkan `fn_create_transaction` (§5.2, §5.7) | — | FS-06 |
| H10 | Tabel `stock_forecasts` menyimpan beberapa `model_version` untuk tanggal yang sama (PK 3 kolom) | Kalau hanya satu prediksi resmi, kolom `model_version` cukup jadi atribut | DS-08, FS-11 |
| H11 | Ulasan pelanggan **diketik kasir/owner** ke aplikasi | Kalau ulasan datang dari form pelanggan atau hasil ekspor, tabel dan alur berubah | AI-10, FS-08 |
| H24 | Resep paket **tidak boleh bersarang** (komponen tidak boleh paket) | Kalau owner ingin paket berisi paket, trigger validasi harus dibuang | FS-06 |
| H25 | Menu di luar kategori yang ada masuk `kategori = 'lainnya'` dan berada di `gudang` | **Keputusan Radit & Fawwaz, 19–21 Nov:** menu bisa ditambah bebas (CRUD), `lainnya` dipakai, menu baru disimpan di gudang. Nugget masih terbuka (lihat O4) | FS-06, DS-03 |
| H26 | **Batas qty per baris transaksi 1–99** | Kalau kasir memang bisa menjual >99 dalam satu baris (mis. pesanan katering), batasnya dinaikkan | FS-07 |
| H27 | ~~Reason void minimal 10 karakter~~ → **Dikoreksi jadi 5 karakter** (lihat H36); 10 tidak menambah nilai audit | — | FS-07 |
| H28 | ~~Satu hari satu sesi tutup toko~~ → **Keputusan Radit & Fawwaz, 22 Nov:** toko **bisa** tutup lalu buka lagi di hari yang sama (kemungkinan terjadi). `closing_sessions` jadi satu baris per siklus (`session_no`), bukan satu baris per hari. Jam tutup mengikuti kebijakan toko, tanpa standar saklek | — | FS-06 |
| H29 | ~~Kasir hanya boleh menulis stok lewat `fn_close_store`~~ → **Diterapkan**, T5 ditutup | — | FS-06 |
| H30 | **Lokasi diturunkan dari kategori**, bukan kolom `storage_location` | Diuji dan ditolak: satu kolom skalar tidak bisa menyatakan "ayam ada di freezer **dan** etalase". Menambahkannya menciptakan sumber kebenaran kedua yang bisa bertentangan dengan trigger saldo | FS-06 |
| H31 | **Buka toko tidak wajib** sebelum transaksi; hanya `closed` yang memblokir | Memaksa buka toko bisa membuat kasir tidak bisa berjualan hanya karena lupa menekan tombol; memblokir setelah tutup sudah cukup | FS-06 |
| H32 | **Stok awal produk baru = 0**; owner mengisi lewat `POST /stock/in` | Menu baru belum punya stok sampai dihitung. Wajib disebut di README dan UI agar demo tidak gagal saat owner membuat menu baru | FS-06 |
| H33 | **Nama produk di laporan mengikuti data master** (tanpa snapshot nama di `transaction_items`) | MVP tidak mencetak ulang struk lama; menambah kolom snapshot menambah data yang dijaga tanpa manfaat demo | FS-08 |
| H34 | **`produksi_perkedel` tidak wajib `closing_session_id`** (boleh dicatat pagi oleh staf dapur lewat `POST /stock/perkedel-production`) | M5 menyebut pengolahan bisa pagi. **Audit 19 Nov memperbaiki ini:** versi sebelumnya mewajibkan sesi tutup, sehingga perkedel tidak punya stok sebelum tutup pertama dan Paket Besar tidak bisa dijual di hari pertama. Konsekuensi: rasio melintasi dua tanggal, harus dijelaskan di data dictionary | FS-06, DS-07 |
| H37 | **Penutupan toko auto-koreksi bila sisa fisik > saldo sistem** (bukan menolak dengan `STOCK_INSUFFICIENT`) | Audit 19 Nov: menolak membuat kasir tidak bisa menutup toko pada jam 20.00 hanya karena satu penjualan luput dicatat. Selisih dicatat sebagai `koreksi` beralasan dan dikembalikan sebagai `warnings[]` | FS-06 |
| H38 | **Transaksi QR `pending` berstatus `draft`, tidak masuk omzet** sampai `PATCH /transactions/:id/payment` menandainya lunas | Audit 19 Nov: versi sebelumnya memberi `status='confirmed'` walau uang belum masuk, sehingga dashboard melaporkan pendapatan yang tidak diterima | FS-07, FS-15 |
| H39 | **Akun dibuat owner lewat `POST /users`** (Supabase Auth + baris `profiles`); user tidak dihapus, hanya dinonaktifkan | Audit 19 Nov: sebelumnya tidak ada jalur membuat user sama sekali, sehingga demo tidak bisa login sebagai kasir/staf dapur | FS-05 |
| H35 | **Nasi dilacak per `porsi`** di gudang, bukan kg | Porsi lebih mudah dihitung kasir; kg menambah konversi yang tidak perlu | FS-06, DS-03 |
| H36 | **Void reason minimal 5 karakter**, hanya divalidasi di Joi | Satu sumber aturan; "salah" sudah cukup sebagai jejak audit | FS-07 |
| H40 | **Pembatalan wajib menyertakan kode alasan** (`cancel_reason_code`: `salah_input`, `pelanggan_batal`, `ojol_batal`, `stok_habis`, `lainnya`) **dan narasi** minimal 5 karakter | Permintaan 21 Nov: pembukuan harus bisa menjawab *kenapa* pesanan dibatalkan. Kode bisa dijumlahkan untuk melihat pola; narasi menjelaskan kasus yang tidak tertangkap kode. Keduanya disimpan di baris transaksi, bukan tabel terpisah | FS-07, FS-08 |
| H41 | **Penanggung kerugian ditentukan dari kode alasan**, bukan dipilih bebas kasir (`salah_input` → kasir, sisanya → toko); hanya owner boleh menimpa | Tanpa aturan ini kasir bisa memilih `salah_input` untuk pembatalan kurir agar tanggungannya pindah ke toko. Ojol dipaksa `ojol_batal` oleh fungsi, bukan dikirim bebas | FS-07 |

### 3.2 Kosmetik atau perluasan enum (bisa diubah tanpa merusak struktur)

| # | Asumsi | Catatan |
| --- | --- | --- |
| H12 | `product_unit` berisi `potong, buah, porsi, botol, gelas, scoop` | "Scoop" untuk es krim saya karang; bisa jadi cup/cone/papan |
| H13 | `payment_method` berisi `tunai, qr, transfer` | `transfer` tidak disebut di dokumen mana pun |
| H14 | Tunai langsung `payment_status = 'paid'`; QR mulai `pending` | Kesimpulan saya, bukan kutipan |
| H15 | QR pembayaran adalah **simulasi** (status diubah manual), belum provider sungguhan | Kalau integrasi nyata: butuh kolom provider, callback, signature |
| H16 | `stock_movements.id` memakai **`bigserial`**, tabel lain memakai `uuid` | Untuk urutan kronologis dan indeks kecil; beda dari tabel lain |
| H17 | Hanya boleh **satu sesi opname `draft`** dalam satu waktu, mencakup semua lokasi | Kalau mau per lokasi atau paralel, unique index harus dibuang |
| H18 | Nama produk unik hanya di antara produk aktif | Produk lama yang nonaktif tidak memblokir nama yang dipakai ulang |
| H19 | `stock_forecasts.predicted_qty` boleh desimal | Kalau prediksi harus bulat (potong), tipe kolom jadi integer |
| H20 | Tidak ada diskon, pajak, atau service charge di transaksi | **Keputusan Radit & Fawwaz, 19–21 Nov:** owner mengatur harga sendiri lewat menu; tidak ada diskon/pajak terpisah |
| H21 | Pembelian dari supplier tidak dicatat; stok masuk diinput manual | Kalau perlu, tabel supplier + purchase baru |
| H22 | Tidak ada tabel notifikasi/riwayat peringatan; hanya view `is_below_min` | Kalau butuh riwayat "kapan menipis, siapa menangani", tabel baru |
| H23 | Hanya `profiles` yang boleh dibaca langsung frontend (RLS) | Turunan keputusan D2, detailnya pilihan saya |

---

## 4. Ringkasan: apa yang tertahan

| Kalau ini belum dijawab | Yang tidak bisa dikerjakan |
| --- | --- |
| **Nilai angka dari Mas Fawad**: harga jual, `min_stock` per produk per lokasi, rasio potong per ekor | Seed DS-03, isi awal `products` + `stock_thresholds`, dan FS-13 baru bisa benar-benar berbunyi. **Tidak memblokir** migrasi FS-02 |
| H2, H5, H12, H30, H35 | Seed DS-03 (nama lokasi, satuan, potong per ekor, porsi nasi) |
| H9, H31–H34, H26, H28, H36 | Tidak ada — semuanya keputusan desain yang sudah diterapkan; hanya perlu dikoreksi bila ketua/FS keberatan |

**Sudah ditutup (bukan semua oleh mitra):** M1, M2, M4, M5, M6, M7, M8, M9, T1–T5, H1, H3, H4, H6, H7, H8, H29. **M3 masih terbuka.** Rincian sumber per baris ada di tabel di atas; lihat juga §0 untuk daftar koreksi atribusi.

---

## 5. Keputusan terbuka dari review H-02 (Revisi-01, 21 Nov)

Butir di bawah **sudah diterapkan strukturnya** di dokumen, tetapi isinya butuh keputusan manusia. Yang **tidak** termasuk: R1, R2, R3, R4, R6, K1–K7, A1–A6, D4 — semuanya sudah diperbaiki dan tidak butuh persetujuan bisnis.

| # | Keputusan | Pilihan | Pemilik | Tenggat |
| --- | --- | --- | --- | --- |
| Q1 | Komposisi "Paket Besar" untuk demo — ada tiga versi berbeda: PRD ("2 potongan besar bebas"), jawaban Fawwaz 19 Nov (1 Dada + 2 Minuman + 1 Es Krim), dan contoh di dokumen (Dada ×2 + Es Teh ×2 + Perkedel ×2). Memblokir seed `paket_items` | **Diputuskan ketua, 25 Nov:** mengikuti poster/brosur menu Madani — Paket Besar Dada Atas / Paha Atas = Nasi + 1 potongan (Rp16.500), ditambah Paket Hemat, Paket Sayap, dan Mix Platter. Resep lengkap di `data-dictionary.md` §2B; PRD diperbarui | Ketua | selesai |
| Q2 | Strategi seed: project Supabase terpisah, atau satu database dengan filter `is_dummy` | **Diputuskan 28 Nov (ketua, disetujui FS lewat review PR):** project demo terpisah berisi seed DS, backend demo memakai `INCLUDE_DUMMY_DATA=true`; `stock_balances` di project demo wajib sama dengan ledger setelah impor, caranya ditentukan FS (`database-schema.md` §8) | Ketua + FS + DS | selesai |
| Q3 / D2 | Apakah "stok tidak kembali saat void" berlaku untuk semua kasus, atau hanya bila makanan sudah disiapkan? Kalau tidak semua, butuh `stock_returned` + movement `void_kembali` | **Arah diputuskan ketua, 28 Nov:** stok **tidak selalu** hilang saat void, jadi `stock_returned` + `void_kembali` dibutuhkan. Rincian tidak pernah dikirim ke FS, sehingga FS-07 menerapkan aturan Radit & Fawwaz 19 Nov (stok tidak kembali). **Ditutup ketua, 16 Des:** untuk MVP stok **tidak kembali** saat void di semua kasus; `stock_returned` + `void_kembali` dan rincian Q3 tidak dilanjutkan (Minggu 4 hanya pengujian dan perbaikan). Konfirmasi ke Mas Fawad tidak dilanjutkan untuk MVP; perubahan aturan ini masuk saran pengembangan | Ketua | selesai |
| O1 | Siapa boleh mencatat goreng? Sekarang hanya staf dapur/owner; kasir kena `STOCK_INSUFFICIENT` bila staf telat mencatat. Usul: kasir juga boleh, dengan `created_by` tercatat | **Diputuskan ketua, 28 Nov:** tetap staf dapur (dan owner); kasir tidak mencatat goreng. Matriks hak akses §9.2 tidak berubah | Ketua | selesai |
| O4 | Kategori nugget: `potongan_ayam` (boleh dua tahap, tapi namanya salah) atau kategori baru (perlu migrasi enum + logika dua tahap) | **Diputuskan ketua, 28 Nov:** usulan FS dipakai — `kategori = 'lainnya'` + satu tahap `gudang` + `track_stock = true`; lauk digoreng saat dibutuhkan dan penggorengannya tidak dicatat (seperti memasak nasi) | Ketua | selesai |
| Q4 | Kasir tidak bisa void non-`salah_input` saat owner tidak di tempat (§7.2.2 langkah 3). Perlu jalur `POST /transactions/:id/void-request` + persetujuan owner dari HP? | Ketua + FS | 25 Nov |
| R1 (reminder) | QR: simulasi (status diubah manual) atau provider sungguhan (butuh webhook + signature, dan `fn_settle_payment` jadi owner-only) | FS | sebelum FS-15 |

## 5a. Keputusan dari review H-04 (24 Nov)

| # | Keputusan | Status / pilihan | Pemilik | Tenggat |
| --- | --- | --- | --- | --- |
| I1 | Nama label stok | **Diputuskan ketua:** tetap `cek_stok_potongan` (skenario uji Project Plan bagian F), cakupan semua produk | Ketua | selesai |
| I2 | Jawaban untuk produk tidak terdaftar, lokasi tidak sah, dan periode omzet yang belum didukung | **Diputuskan ketua:** tetap intent stok/omzet dengan `source: database`, bukan OOS; lihat tabel di bawah kontrak AI service | Ketua | selesai |
| I3 | Isi respons `/internal/stock-summary`: stok per produk per lokasi (dari `v_stock_current`) **dan** ketersediaan paket (dari `v_paket_availability`)? Parameter filter `product`/`location`, atau AI service menyaring sendiri? | **Diputuskan FS (25 Nov):** lihat § Kontrak API di system design — `items` per produk × lokasi dari `v_stock_current` + `paket_availability` dari `v_paket_availability`; filter `product_id` dan `location` | Fawwaz (+ Ulya review) | selesai |
| I4 | Contoh intent untuk nugget menunggu O4 (lokasi nugget) | **Ikut O4 (diputuskan 28 Nov):** nugget, French fries, dan sosis hanya di `gudang`; pertanyaan "nugget di etalase" dijawab sebagai kombinasi produk–lokasi tidak mungkin | Ketua | selesai |
| I5 | Engine generation | **Mengikuti Project Plan revisi 19 Nov:** Gemini API utama, Ollama cadangan; D4 diperbarui | Ketua | selesai |
| I6 | Project Plan revisi bagian A menulis chatbot mengambil stok/omzet "secara langsung dari Supabase" | Dibaca sebagai "data real-time dari database"; implementasi tetap D3 (lewat endpoint internal, AI service tanpa kredensial DB) | Ketua | selesai |

## 5b. Keputusan terbuka kontrak API (H-01, 25 Nov)

Rincian lengkap ada di `docs/system-design.md` § Kontrak API, tabel "Status keputusan kontrak (C1-C7)" (C1–C7).

| # | Keputusan | Pilihan | Pemilik | Tenggat |
| --- | --- | --- | --- | --- |
| C1 | Timeout dan budget generation | **Disepakati FS dan AI, 28 Nov:** jalur database < 5 dtk (internal 2 dtk, tanpa retry timeout, jawaban pakai template); generation Gemini 8 + Ollama 8 + retrieval/overhead 4 = budget 20 dtk; backend 25 dtk | Ulya + Fawwaz | selesai |
| C2 | Guardrail di `/predict-intent` | **Disepakati:** Raditya pada 9 Des 2026 melalui PR #40; Ulya dan Fawwaz pada 13 Des 2026 melalui review PR #47. `/predict-intent` tetap classifier-only; guardrail hanya pada `/chat`. Evaluasi guardrail aktual dilanjutkan pada AI-09. | Ulya + Fawwaz | keputusan selesai |
| C3 | `confidence` jawaban non-model | **Disepakati Ulya dan Fawwaz, 13 Des 2026:** `confidence` wajib hadir; `null` khusus `out_of_scope`, numerik 0-1 untuk empat intent valid termasuk keluhan. Implementasi dan OpenAPI diperbarui pada 14 Des 2026. | Ulya + Fawwaz | keputusan selesai |
| C4 | Respons `/chat` saat data backend gagal | **Penyelarasan 14 Des 2026:** mengikuti implementasi PR #61 dan rekomendasi ketua, `503 BACKEND_UNAVAILABLE` dan `503 CHAT_UNAVAILABLE` sama-sama dipetakan menjadi `503 AI_UNAVAILABLE`, termasuk timeout/network failure. Error autentikasi dan 5xx lain tetap `502 AI_ERROR`. Konfirmasi final FS dan acceptance lintas service masih diperlukan. | Ulya + Fawwaz | mapping diselaraskan; konfirmasi FS dan integrasi pending |
| C5 | Sinkron/asinkron sentimen | **Disepakati Ulya (AI) dan Fawwaz (FS), 10 Des 2026:** analisis sentimen sinkron; backend menyimpan review terlebih dahulu, memanggil `/analyze-sentiment`, lalu memperbarui `sentiment` dan `confidence` pada review yang sama. Jika analisis gagal, review tetap tersimpan dengan nilai sentimen dan confidence `null`, disertai `analisis_gagal`; frontend menampilkan pesan gagal memuat. | Ulya + Fawwaz | selesai |
| C6 | Bentuk `/health`, status HTTP, dan kebijakan akses | **Disepakati Ulya (AI) dan Fawwaz (FS) melalui WhatsApp:** `/health` menggunakan Bearer `AI_SERVICE_TOKEN` dengan format `{status, gemini, slm, model, version}`. Status engine menggunakan `up`, `down`, atau `unknown`. HTTP `200` untuk health check yang berhasil diselesaikan, termasuk ketika kedua engine down; `401` untuk token request tidak tersedia atau tidak valid; `503` untuk konfigurasi token server yang tidak tersedia. Root `/` tetap public dan service token tidak diteruskan ke frontend. Implementasi dan pengujian lokal telah selesai. | Ulya + Fawwaz | Disepakati; dikonfirmasi Fawwaz pada PR #43 |
| C7 | Review DS untuk `chat_logs` dan `reviews` | Libatkan DS sejak H-01 vs cukup FS + AI | Ketua + DS | sebelum DS-04 |

### Tindak lanjut FS — Retry analisis sentimen dan pencegahan duplikasi review

Temuan dari backend integration review AI-10 (PR #44, 10 Desember 2026): implementasi `createReview()` menyimpan review baru sebelum memanggil AI Service. Pengiriman ulang ulasan setelah analisis gagal berpotensi membuat record review baru, bukan memperbarui review yang sebelumnya sudah tersimpan. Temuan ini masih berdasarkan static code review dan memerlukan runtime verification bersama Full Stack.

| Aspek | Usulan tindak lanjut |
| --- | --- |
| Pemilik tindak lanjut | Full Stack (Fawwaz dan Raditya) |
| Retry analisis | Jika diperlukan, gunakan ID review yang sudah tersimpan |
| Retry berhasil | Perbarui sentiment dan confidence pada review yang sama |
| Retry gagal | Pertahankan review sebelumnya tanpa insert tambahan |
| Pencegahan duplikasi | Evaluasi mekanisme penyimpanan dan pengiriman ulang review |
| Status | Pending keputusan Full Stack |
| Scope | Tindak lanjut terpisah dari kontrak C5 |

Mekanisme retry, pencegahan duplikasi, dan kebutuhan endpoint analisis ulang belum menjadi keputusan final. Kontrak `POST /analyze-sentiment` tidak perlu diubah untuk usulan mekanisme tersebut karena pengelolaan ID review merupakan tanggung jawab backend.

Sesuai arahan ketua pada PR #41 tanggal 10 Desember 2026, tindak lanjut ini bukan blocker untuk merge model baseline T09 dan tidak mengubah keputusan C5 yang telah disepakati.

## 5c. Penerapan ledger bahan perkedel (FS-06, PR #23)

**Keputusan rapat koordinasi tim, 5 Des 2026 (dipimpin ketua):** perkedel dibuat dari dua sumber bahan, yaitu potongan mentah yang dipisah saat stok masuk (`alokasi_perkedel`) dan sisa ayam goreng etalase saat tutup toko (`sisa_ke_perkedel`). Saldo kedua bahan tidak di-reset setiap hari (lintas hari). Produksi dicatat staf dapur atau owner lewat Persediaan dengan jumlah bahan terpakai per sumber dan jumlah perkedel yang benar-benar jadi (rasio tidak dipatok); produksi ditolak bila saldo bahan kurang. Kasir tidak mencatat produksi, termasuk saat tutup toko (sejak 0018). Diterapkan di PR #23 (migrasi 0022) dan seed DS di PR #25. Keputusan ini memperbarui M3.

| Butir | Status | Pemilik |
| --- | --- | --- |
| Saldo awal dan selisih setelah hitung fisik | Implementasi 0022 memakai koreksi beralasan oleh owner aktif per sumber. Saldo awal berasal dari jumlah bahan layak yang dihitung saat pergantian sistem. Jadwal hitung fisik dan penerapan operasional menunggu koordinasi. | Owner + FS + ketua |
| Pengaruh seed (Q2) | Mutasi bertanda `is_dummy = true` tercatat di ledger sejak 0022 dan dikeluarkan dari saldo bahan, termasuk saat laporan demo menampilkan data dummy. | FS + DS |
| Umur simpan dan pembuangan bahan (M3) | Kebijakan kelayakan bahan, batas umur simpan, dan penanganan bahan yang harus dibuang masih perlu konfirmasi Mas Fawad. | Ketua + Mas Fawad |

---

## 6. Catatan

- Penomoran `M*`, `T*`, `H*` hanya untuk pelacakan di dokumen ini; tidak perlu dicantumkan di Notion.
- Setelah dijawab, asumsi yang **dikoreksi** harus dipindahkan ke `docs/database-schema.md` dan `docs/system-design.md` di PR yang sama, plus satu baris CHANGELOG di deskripsi PR sesuai aturan PRD bagian "Perubahan dan fitur baru".
- Pertanyaan yang menyangkut kontrak API atau skema DB memerlukan review 1 FS + 1 DS sebelum merge.
