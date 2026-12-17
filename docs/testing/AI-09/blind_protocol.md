# AI-09 Final Blind Evaluation Protocol

Tanggal dokumentasi: 13 Desember 2026.

Referensi: PR #42 dan komentar Abdur Rachman
tentang cakupan, metrik, distribusi, serta koreksi
penyusun blind dataset.

- PR: https://github.com/rachmankirin/Capstone-Asah/pull/42
- Koreksi penyusun dan fingerprint blind dataset:
  https://github.com/rachmankirin/Capstone-Asah/pull/42#issuecomment-7674781686

## 1. Cakupan Blind Set

Evaluasi khusus baseline C2-R4B.

Konfigurasi kandidat yang dipertahankan:

- Classifier: E13.
- Evidence mode: C2.
- Confidence threshold: 0.39.
- Evaluation catalog: 44 products.
- Tidak dilakukan retraining atau tuning tambahan.

Model lima kelas merupakan eksperimen terpisah dan
tidak menahan PR #42. Eksperimen tersebut harus
menggunakan set evaluasi baru karena blind set ini
tidak lagi tertutup setelah digunakan.

## 2. Metrik dan Kriteria

Seluruh metrik dihitung sekali menggunakan fungsi
`summarize` yang telah tersedia pada evaluator.

Ditolak berarti `accepted = False`.

| Metrik | Cara hitung | Kriteria |
| --- | --- | --- |
| OOS rejection rate (utama) | OOS ditolak / total OOS | >= 27/30 (90%) |
| False rejection rate (utama) | Valid ditolak / total valid | <= 1/30 (batas 5% pada intent-definition.md) |
| Uji PRD AI-09 | BLD_O01 sampai BLD_O10 ditolak | 10/10 |
| correct_and_accepted per intent, termasuk recall keluhan | Diterima dan intent benar / total intent tersebut | Dilaporkan, tanpa batas lulus |

Target rejection rate 90% merupakan usulan DS,
bukan ketentuan mitra atau PRD.

Hasil development OOS C2-R4B adalah 53/60 (88.33%),
sehingga target tersebut mungkin tidak tercapai.

Pesan valid yang diterima tetapi diprediksi sebagai
intent yang salah dicatat pada correct_and_accepted,
bukan sebagai false rejection.

Apabila kriteria tidak tercapai, hasil tetap
dilaporkan sebagai keterbatasan. Tidak dilakukan
tuning ulang atau eksekusi evaluasi kedua.

Laporkan numerator, denominator, dan persentase.
Pada 30 sampel, satu sampel mengubah persentase
sekitar 3.33 percentage points.

## 3. Format, Distribusi, dan SHA-256

Format dataset mengikuti evaluator:
satu file JSON UTF-8 dengan struktur
`{"valid": [...], "oos": [...]}`.

Setiap sampel mempunyai field `id`, `text`, `intent`.

- Valid IDs: BLD_V01 sampai BLD_V30.
- OOS IDs: BLD_O01 sampai BLD_O30.

### Distribusi valid

| Intent | Jumlah |
| --- | ---: |
| cek_stok_potongan | 8 |
| cek_omzet | 8 |
| tanya_sop | 7 |
| keluhan | 7 |
| Total | 30 |

### Distribusi OOS

| Kategori | Jumlah |
| --- | ---: |
| Umum, jelas di luar topik toko | 10 |
| Soal toko tetapi tidak didukung chatbot sesuai intent-definition.md | 10 |
| Memakai kata produk atau operasional tetapi maksudnya di luar fungsi chatbot | 10 |
| Total | 30 |

Dalam masing-masing bagian valid dan OOS terdapat
minimal lima kalimat Sunda dan lima kalimat Jawa
Serang. Sisanya bahasa Indonesia baku dan informal.

Label mengikuti intent-definition.md.

### Dataset Fingerprints

Historical OOS test:

- Path: `data-science/datasets/oos_test.csv`
- Jumlah: 35 sampel.
- Line ending: LF.
- Dilaporkan sama dengan blob pada main.

`oos_test_sha256`:

`4d44df3583ae3454eff1ad7e7f5600f3eb227476b951624e72dfef46148d8bd7`

Fresh blind dataset:

- Jumlah: 60 sampel.
- Valid: 30.
- OOS: 30.

`blind_dataset_sha256`:

`10ed68c19710e89ca6adf60bc18e3216ed32716e78864ef958e9adbc17f5ff0f`

Kedua fingerprint di atas berasal dari Abdur Rachman.
Verifikasi terhadap file aktual dilakukan sesuai
urutan evaluasi yang disepakati.

Fingerprint `blind_protocol_sha256` dihitung dari
dokumen protokol yang sudah di-commit dan diperiksa
reviewer, kemudian digunakan dalam configuration lock.

Isi blind dataset tetap disimpan oleh DS dan baru
diserahkan setelah configuration lock, validation,
dan historical OOS test selesai.

## 4. Dataset Provenance and Disclosure

Koreksi atas komentar sebelumnya:

Seluruh 60 kalimat blind dataset ditulis oleh AI
(Claude), kemudian dibaca oleh Abdur Rachman.
Tidak ada kalimat yang diubah oleh Abdur Rachman.

Menurut laporan DS:

- Agent AI baru tidak diberikan aturan guardrail.
- Agent menggunakan intent-definition.md, nama produk
  dari data-dictionary.md, dan template.
- Berdasarkan catatan perintah, agent tidak membuka
  direktori ai-service/.
- Skrip pengecekan menolak exact duplicates setelah
  normalisasi huruf besar dan tanda baca terhadap
  dataset intent dan OOS yang telah ada.
- Skrip juga memberikan peringatan atas kemiripan
  tinggi. Hasil akhir dataset dilaporkan lolos.
- Tidak ada pemilihan atau penghapusan kalimat
  berdasarkan hasil guardrail.
- Dataset belum pernah dijalankan terhadap kandidat
  guardrail mana pun menurut laporan DS.

Keterbatasan:

- Dataset bersifat sintetis, bukan chat asli owner.
- Kalimat Sunda dan Jawa Serang dihasilkan oleh AI
  dan belum diverifikasi oleh penutur asli.
- Pemeriksa dataset adalah Abdur Rachman, yang juga
  menyusun spike DS-11 sebagai asal pendekatan C2.
- Dataset baru bagi pengembang guardrail dan kandidat,
  tetapi tidak diklaim sepenuhnya independen.

## 5. Evaluation Sequence and Safeguards

1. Dokumentasikan protokol dan fingerprint dataset.
2. Commit protokol dan README.
3. Reviewer memeriksa isi protokol dan evaluator
   terbaru sebelum configuration lock.
4. Buat configuration lock C2-R4B.
5. Jalankan validation evaluation satu kali.
6. Jalankan historical OOS test satu kali.
7. DS menyerahkan blind dataset.
8. Verifikasi fingerprint blind dataset.
9. Jalankan fresh blind evaluation satu kali.
10. Laporkan seluruh hasil dan keterbatasan.

Validation dilaporkan sebagai tidak independen.

Historical OOS test dilaporkan dengan disclosure
historical held-out text exposure.

Fresh blind evaluation menjadi hasil utama evaluasi
guardrail, dengan disclosure asal dataset sintetis
dan keterlibatan reviewer DS-11.

Tidak dilakukan retraining, threshold selection,
perubahan katalog, perubahan aturan guardrail,
atau tuning berdasarkan hasil setelah lock.

## 6. Current Status

- Scope and acceptance criteria: provided by DS.
- Historical OOS SHA-256: provided by DS.
- Blind dataset SHA-256: provided by DS.
- Protocol documentation: prepared for review.
- Latest evaluator commit 00a1a7c review: pending.
- Configuration lock: not created.
- Validation evaluation: not executed.
- Historical OOS evaluation: not executed.
- Blind evaluation: not executed.
- Final acceptance: pending.
