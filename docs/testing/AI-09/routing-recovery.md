# AI-09 - Pemulihan Pertanyaan yang Jelas

| Atribut | Keterangan |
|---|---|
| Penyusun | Abdur (ketua) |
| Tanggal | 18 Desember 2026 |
| Base commit | `0b01641` |
| Classifier dan guardrail | E13 dan C2-R4B, tidak berubah |
| Lingkungan | Lokal (macOS, Python 3.11), backend disimulasikan |
| Review AI | Ulya menyatakan F85-01 dan F85-03 selesai pada `bd56845` dan meminta perbaikan F85-04, sudah direvisi; menunggu review ulang Ulya dan review Meiza |

## Masalah di web demo

Audit 18 Desember di URL publik menemukan pertanyaan wajar yang salah jalur:

| Pertanyaan | Jawaban di web demo |
|---|---|
| jumlah ayam ada berapa | di luar topik |
| hari ini laku berapa | di luar topik |
| bagaimana cara mencatat penggorengan? | di luar topik |
| jumlah ayam di freezer | dicatat sebagai keluhan |
| cara opname stok | dicatat sebagai keluhan |
| minyak diganti kapan | dicatat sebagai keluhan |
| stok yang menipis apa aja | produk belum terdaftar |

Ketujuhnya sekarang masuk jalur yang benar di pengujian lokal. Aturannya ada di [intent-definition.md](../../intent-definition.md) §6.2.1.

## Hasil

Angka adalah jumlah pesan yang masuk jalur yang benar.

| Data | Jumlah | Sebelum | Sesudah |
|---|---:|---:|---:|
| `intent_train.csv` | 560 | 551 | 551 |
| `intent_val.csv` | 135 | 122 | 124 |
| `oos_dev.csv` | 60 | 53 | 53 |
| `oos_val.csv` | 25 | 21 | 21 |
| Pertanyaan audit (dipakai menyusun aturan) | 81 | 46 | 80 |
| Pertanyaan baru (tidak dipakai menyetel aturan) | 31 | 19 | 27 |

### Pertanyaan di luar toko (F85-01)

Review Ulya menemukan versi pertama (`a04e60f`) menerima lagi pertanyaan yang sudah ditolak guardrail, misalnya "Berapa jumlah ayam di kebun binatang?". Angka adalah jumlah yang ditolak dengan benar.

| Data | Jumlah | `main` | Versi pertama | Revisi |
|---|---:|---:|---:|---:|
| Temuan Ulya | 4 | 4 | 0 | 4 |
| Tempat atau hal lain (dipakai menyusun revisi) | 15 | 12 | 1 | 12 |
| Tempat atau hal lain (tidak dipakai menyetel) | 12 | 10 | 0 | 10 |

Sekarang satu kata yang tidak dikenal sebagai istilah toko atau nama produk cukup untuk membatalkan pemulihan. Lima pertanyaan yang masih lolos sudah diterima guardrail di `main`, jadi bukan akibat perubahan ini.

- Tidak ada pesan di keempat dataset yang berubah dari benar menjadi salah.
- Kalimat validation tidak dipakai untuk menambah kata kunci. `intent_test.csv`, `oos_test.csv`, dan blind set tidak dibuka.
- Regresi: 1.703 tes lulus, termasuk 72 tes baru. `test_setup.py` dan `test_sop_hybrid_retrieval.py` tidak dijalankan lokal karena butuh `chromadb`.

Pertanyaan audit, pertanyaan baru, dan pertanyaan di luar toko (selain temuan Ulya) disusun penulis perubahan ini, jadi hasilnya bukan ukuran akurasi resmi.

## Stok menipis saat data tidak lengkap (F85-04)

Versi `bd56845` menjawab "Tidak ada stok yang habis" walaupun saldonya tidak bisa dibaca. Sekarang kesimpulannya mengikuti data yang tersedia:

| Data stok | Jawaban untuk "stok yang menipis apa aja" |
|---|---|
| Tidak ada saldo yang bisa dicek | Belum ada data stok yang bisa dicek, jadi belum bisa dipastikan apakah ada yang habis atau menipis. |
| Sebagian saldo tidak bisa dibaca | Dari data yang bisa dicek, tidak ada stok yang habis atau di bawah batas minimum. |
| Semua saldo terbaca | Tidak ada stok yang habis atau di bawah batas minimum. |

Catatan "sebagian data stok belum dapat ditampilkan" tetap muncul jika produk yang bermasalah termasuk kategori yang ditanyakan. Produk yang stoknya tidak dicatat, misalnya minuman, juga tidak lagi dijawab "tidak ada yang habis". Pengujian memakai data sintetis.

## Keterbatasan

- Empat dari 31 pertanyaan baru masih salah jalur: "berapa banyak ayam yang siap dijual", "dada bawah masih banyak ga", "total duit hari ini berapa", dan "gimana kalau pembayaran qris gagal".
- Aturan kata dikenal membuat pertanyaan wajar dengan kata lain tetap ditolak, misalnya "Paket Hemat masih bisa dipesan berapa porsi?" (`intent_val.csv`; benar di versi pertama, salah di `main` dan revisi).
- Pertanyaan di luar toko yang diterima guardrail sebagai keluhan masih bisa diarahkan ke SOP, misalnya "cara opname di rumah sakit".
- "jualan hari ini dapat berapa" masuk jalur omzet, tetapi masih dijawab "cakupan omzet belum jelas".
- `confidence` pada pesan yang diarahkan ulang adalah nilai mentah classifier untuk tebakan awalnya.
- "Bagaimana prosedur stock opname?" yang jatuh ke jawaban cadangan di web demo (3 dari 3) tidak ditangani di perubahan ini.
- Belum diuji di URL publik. Uji ulang dilakukan setelah AI service di-deploy ulang.
