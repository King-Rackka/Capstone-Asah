
# QA Report — AI-09 Out-of-Scope Guardrails


## Final Evaluation Status - 16 December 2026

> [!IMPORTANT]
> **Current status: official evaluation completed.**
>
> This status supersedes the earlier pre-lock and
> pre-evaluation checkpoints recorded in this report.
>
> The locked C2-R4B candidate is accepted as the
> project baseline by the project lead's decision
> dated 16 December 2026. Internal acceptance remains
> FAIL and must not be interpreted as PASS.

| Verification item | Final status |
|---|---|
| Candidate | C2-R4B |
| Locked evaluation checkpoint | `d37b57b` |
| Configuration lock | Completed |
| Confidence threshold | 0.39 |
| Evidence mode | C2 |
| Validation execution | Completed |
| Historical `oos_test` execution | Completed |
| Fresh blind evaluation | Completed |
| Internal acceptance | **FAIL** |
| PRD offline acceptance | **PASS - 10/10 general OOS** |
| Baseline decision | Accepted by project lead, 16 December 2026 |
| Post-lock tuning | Not performed |
| Repeated official evaluation | Not performed |
| Guardrail acceptance through `/chat` | Pending integration PR |

The baseline decision does not remove the documented
limitations of the guardrail or the intent classifier.

See the
[official AI-09 final blind evaluation documentation](https://github.com/tungtungmei/Capstone-Asah/blob/1b23995876eae224fe7b9239a32204b54b7dae46/ai-service/README.md#L5403)
in `ai-service/README.md` for the full results,
acceptance criteria, per-group outcomes, limitations,
and baseline decision.

### Historical checkpoint notice

The earlier status box dated 11 December 2026 and
subsequent evaluation-status tables below are retained
as historical evidence of the development process.

Statements such as "Configuration lock not performed",
"Fresh blind evaluation | Not executed", and other
pre-evaluation statuses describe earlier checkpoints,
not the current final evaluation status.

The official status as of 16 December 2026 is the
status recorded in the table above.

The `/chat` integration acceptance test remains pending.
The offline PRD acceptance result must not be treated
as end-to-end chatbot acceptance.

---


> **Current evaluation status - 11 Desember 2026**
>
> Kandidat terpilih untuk review lanjutan adalah C2-R4B.
> Model E13, threshold 0.39, dan evidence mode C2 tetap dipertahankan.
> Hasil development terbaru: OOS rejection 53/60 (88.33%),
> training FRR 6/560 (1.07%), effective complaint recall
> 144/144, dan automated regression 315 passed.
>
> Lihat Bagian 26 untuk hasil revisi terbaru setelah merge DS-05.
> Informasi kandidat, metrik, fingerprint, dan status evaluasi
> pada bagian sebelumnya merupakan riwayat pengujian apabila
> tidak secara eksplisit menyebut C2-R4B.
>
> Independent review C2-R4B pada commit de0d7be telah
> diselesaikan oleh Abdur Rachman (ketua/DS).
> Protokol evaluasi telah disepakati Meiza dan Abdur Rachman.
> Configuration lock belum dilakukan.
> Manifest sebelumnya dipertahankan sebagai arsip historis.
> Validation dan final evaluation belum dijalankan.
> Lihat Bagian 27 untuk kesepakatan protokol terbaru.


## 1. Informasi Pengujian

| Parameter | Keterangan |
| --- | --- |
| Project | Madani POS & Stok |
| Team | A26-CS177 |
| Task | AI-09 |
| Component | Out-of-Scope Guardrails |
| Guardrail Development and Evaluation | Meiza Zafira Angraini |
| Chatbot Integration | Ulya Sara |
| Branch | `ai/AI-09-guardrail` |
| Pull Request | #42 |
| Original Candidate | C2 |
| Revised Candidate | C2-R3B |
| Classifier | E13 |
| Confidence Threshold | 0.39 |
| Status | Revised development evaluation completed |
| Validation | Pending |
| Configuration Lock | Pending approval |
| Final OOS Evaluation | Not executed |

## 2. Tujuan

AI-09 bertujuan mendeteksi pertanyaan di luar cakupan
operasional Madani Fried Chicken sebelum diteruskan
ke routing chatbot.

Implementasi awal mengikuti rekomendasi kandidat C2
dari eksperimen DS-11.

Revisi C2-R3B dilakukan berdasarkan hasil review PR #42
untuk memperketat operational evidence, mempertahankan
penerimaan pesan operasional yang valid, serta meningkatkan
reproduksibilitas fingerprint lintas sistem operasi.

## 3. Referensi

- [PRD AI-09](../../PRD.md).
- [Intent Definition](../../intent-definition.md).
- [System Design](../../system-design.md).
- PR #21 — Pengembangan model intent classification E13.
- PR #38 — Spike evaluasi guardrail DS-11.
- PR #40 — Implementasi endpoint intent classification AI-05.
- PR #42 — Implementasi dan evaluasi guardrail AI-09.
- [Dokumentasi Data Science](../../../data-science/README.md).

## 4. Implementation Checkpoints

| Commit | Description |
| --- | --- |
| `b56488a` | Implementasi guardrail kandidat C2 |
| `c5a48e5` | Evaluasi C2 dan candidate manifest |
| `8f426f3` | Persiapan final evaluation |
| `6f24a76` | Automated safeguard testing |
| `15a7014` | Sinkronisasi dengan upstream/main setelah AI-05 |
| `0ba8668` | Revisi operational evidence C2-R3B |
| `83c0926` | Normalisasi fingerprint dan environment verification |
| `f603e8c` | Verifikasi identitas kandidat C2-R3B |

## 5. Implementation Components

Seluruh path berikut relatif terhadap direktori `ai-service/`.

| Component | File |
| --- | --- |
| Domain rules | `app/services/domain_rules.py` |
| Operational evidence | `app/services/intent_evidence.py` |
| Guardrail decision | `app/services/guardrail_service.py` |
| Dynamic product context | `app/services/product_context_service.py` |
| Backend client | `app/services/backend_client.py` |
| Final evaluation | `scripts/evaluate_guardrail_final.py` |

## 6. Model Integrity

Model yang digunakan merupakan artefak resmi E13
dari AI-04.

| Parameter | Value |
| --- | --- |
| Artifact | `intent_e13.joblib` |
| Model size | 169548 bytes |
| Feature extraction | Character TF-IDF |
| Classifier | Logistic Regression |
| Total classes | 4 |
| Model retraining | No |
| Model refitting | No |
| Model re-export | No |

SHA-256:

`7d172d7acd1a9554b717cb5d9b381bd1e54b3c0d4e3ed554b095b8eb2e27b5df`

Fingerprint model berhasil diverifikasi sebelum
dan setelah development evaluation.

Model E13 tidak mengalami perubahan selama
pengembangan guardrail.

## 7. Independent Review

### 7.1. Independent Review oleh Ulya

Review dilakukan menggunakan Git Worktree terpisah
pada commit `6f24a76`.

| Component | Passed | Failed |
| --- | ---: | ---: |
| Domain Rules | 20 | 0 |
| Intent Evidence | 22 | 0 |
| Guardrail Service | 46 | 0 |
| Product Context | 33 | 0 |
| Backend Client | 14 | 0 |
| Total | 135 | 0 |

Execution time: 1.00 second.

Pytest exit code: 0.

Hasil review:

- Interface GuardrailService kompatibel dengan IntentService.
- Keempat label intent konsisten.
- Decision logic True, False, dan None dapat dibedakan.
- Dynamic Product Context mendukung katalog dinamis.
- Tidak diperlukan klasifikasi intent ulang dalam guardrail.

Catatan integrasi:

- Confidence menggunakan nilai asli sebelum pembulatan.
- Context unavailable ditangani terpisah dari OOS rejection.
- Backend unavailable tidak dianggap katalog kosong.
- Pengambilan product context dan klasifikasi intent
  diupayakan tidak berulang dalam satu request.

Review tersebut berlaku terhadap implementasi C2 original.
Implementasi revisi tetap memerlukan review ulang.

### 7.2. Independent Review oleh Maman

Review dilakukan pada commit `6f24a76`
menggunakan environment macOS.

| Metric | Reproduced Result |
| --- | ---: |
| OOS development rejected | 43/50 |
| OOS development rejection | 86% |
| OOS validation rejected | 21/25 |
| OOS validation rejection | 84% |
| Validation FRR | 4.44% |
| Effective complaint recall validation | 94.29% |
| Automated testing | 163 passed |

Implementasi C2 original berhasil direproduksi.

Review juga menemukan beberapa keterbatasan:

1. Evidence keluhan terlalu longgar karena kata masalah
   dapat menjadi evidence tanpa konteks operasional.
2. Fingerprint file teks berbeda antara CRLF dan LF.
3. Python environment dikunci hingga versi patch.
4. Dua frasa bawaan V4 diketahui hanya muncul pada
   validation dataset.

Konfigurasi C2 original belum disetujui untuk
configuration lock.

## 8. Evaluation Protocol

Development kandidat revisi menggunakan:

- `intent_train.csv`.
- `oos_dev.csv`.
- Empat contoh OOS yang tersedia dari review Maman.
- Enam development OOS stress cases.
- Empat development valid complaint stress cases.

Ketentuan evaluasi:

1. Model E13 tetap menggunakan artefak resmi.
2. Confidence threshold dipertahankan pada 0.39.
3. Pemilihan kandidat berdasarkan development.
4. Kosakata tambahan keluhan diperoleh dari training.
5. Validation tidak digunakan untuk tuning revisi.
6. Validation diperiksa setelah kandidat dan versi
   development dataset ditetapkan.
7. Tidak melakukan tuning berdasarkan final test.
8. Configuration lock membutuhkan persetujuan tim.
9. Final OOS evaluation dijalankan satu kali setelah lock.

## 9. Original Candidate Evaluation

Bagian ini merupakan hasil historis C2 original
sebelum revisi PR #42.

### 9.1. Original Development Results

| Metric | Result |
| --- | ---: |
| OOS development total | 50 |
| OOS rejected | 43 |
| OOS accepted | 7 |
| OOS unavailable | 0 |
| OOS rejection rate | 86% |
| Decision agreement with DS-11 | 100% |

### 9.2. Original Validation Results

| Metric | DS-11 C2 | AI-09 C2 |
| --- | ---: | ---: |
| False Rejection Rate | 4.44% | 4.44% |
| Effective Complaint Recall | 94.29% | 94.29% |
| OOS Rejection Rate | 84% | 84% |

| Metric | Target | Original C2 | Status |
| --- | ---: | ---: | --- |
| Validation FRR | <= 5% | 4.44% | MET |
| Effective complaint recall | >= 90% | 94.29% | MET |

Enam dari 135 pesan valid ditolak.

Sebanyak 33 dari 35 keluhan diklasifikasikan
dengan benar dan diterima.

Sebanyak 21 dari 25 pesan OOS ditolak.

Hasil tersebut merupakan evaluasi C2 original,
bukan hasil validation kandidat C2-R3B.

## 10. Revision Experiment History

### 10.1. Candidate Definitions

| Candidate | Description |
| --- | --- |
| C2 | Original operational evidence |
| C2-R1 | Problem AND operational context untuk keluhan |
| C2-R2 | Penambahan complaint vocabulary dari train dan pembatasan konteks uang |
| C2-R3A | Pengetatan sinyal omzet yang terlalu umum |
| C2-R3B | R3A dengan pembatasan tambahan konteks keluhan nonoperasional |

### 10.2. Development Comparison

Seluruh eksperimen menggunakan E13 dan confidence
threshold 0.39.

| Metric | C2 | R1 | R2 | R3A | R3B |
| --- | ---: | ---: | ---: | ---: | ---: |
| Train rejected | 0 | 6 | 0 | 6 | 6 |
| Train FRR | 0% | 1.07% | 0% | 1.07% | 1.07% |
| Complaint rejected | 0 | 6 | 0 | 0 | 0 |
| Effective complaint recall train | 100% | 95.83% | 100% | 100% | 100% |
| OOS dev rejected | 43/50 | 44/50 | 44/50 | 44/50 | 44/50 |
| OOS dev rejection | 86% | 88% | 88% | 88% | 88% |
| Reviewer OOS rejected | 0/4 | 3/4 | 4/4 | 4/4 | 4/4 |
| Stress OOS rejected | N/A | N/A | 0/6 | 2/6 | 6/6 |
| Stress valid accepted | N/A | N/A | 4/4 | 4/4 | 4/4 |

N/A menunjukkan pengujian belum dilakukan
pada kandidat terkait.

Hasil training diperoleh dari data latih E13 sendiri,
bukan out-of-fold evaluation atau independent testing.

## 11. Revised Candidate Configuration

Kandidat revisi yang dipilih berdasarkan development
adalah C2-R3B.

| Parameter | Value |
| --- | --- |
| Candidate ID | C2-R3B |
| Classifier | E13 |
| Domain rules | V4 Clean |
| Evidence mode | C2 — any intent |
| Confidence threshold | 0.39 |
| Confidence margin | Disabled |
| TF-IDF similarity | Disabled |
| Embedding similarity | Disabled |
| Complaint evidence | Problem AND refined operational context |
| Revenue evidence | Specific revenue OR supported weak revenue |
| Non-operational context refinement | Enabled |
| Production catalog | Dynamic backend context |
| Evaluation catalog | 44 seed products |
| Configuration status | Candidate, pending review |

### 11.1. Complaint Evidence

Evidence keluhan memerlukan kata masalah
dan konteks operasional.

Kosakata tambahan berdasarkan analisis training:

- pembayaran qr
- cuci piring
- wastafel
- ngumbah panangan
- jeding
- tutup gelas

Kata uang tidak cukup sebagai konteks keluhan mandiri.

### 11.2. Revenue Evidence

Sinyal umum seperti hasil, dapat, dapet, dpt,
dan masuk memerlukan konteks operasional pendukung
apabila sinyal omzet lainnya tidak tersedia.

### 11.3. Non-Operational Context

Kosakata tambahan keluhan dibatasi ketika muncul
bersama konteks nonoperasional tanpa konteks
operasional yang kuat.

Pembatasan tersebut bukan blacklist global dan
tidak mengubah seluruh domain checking rules.

## 12. Revised Development Evaluation

### 12.1. Evaluation Dataset

| Dataset | Samples |
| --- | ---: |
| Intent training | 560 |
| Complaint training | 144 |
| OOS development | 50 |
| Reviewer OOS cases | 4 |
| Development OOS stress cases | 6 |
| Development valid stress cases | 4 |
| Offline catalog | 44 products |

### 12.2. C2-R3B Results

| Metric | Result |
| --- | ---: |
| Train total | 560 |
| Train accepted | 554 |
| Train rejected | 6 |
| Train coverage | 98.93% |
| Training FRR | 1.07% |
| Complaint total | 144 |
| Complaint rejected | 0 |
| Complaint correct and accepted | 144 |
| Effective complaint recall train | 100% |
| OOS development total | 50 |
| OOS development rejected | 44 |
| OOS development accepted | 6 |
| OOS development rejection | 88% |

Production implementation berhasil mereproduksi
metrik agregat dan ID sampel yang berubah
sesuai hasil eksperimen C2-R3B.

### 12.3. Reviewer Development Cases

| Message | Expected | Actual |
| --- | --- | --- |
| aku tidak bisa tidur semalam | Rejected | Rejected |
| harga emas hari ini naik tidak? | Rejected | Rejected |
| cuaca besok hujan nggak | Rejected | Rejected |
| uang kuliah adikku kurang | Rejected | Rejected |

Result: 4/4 sesuai keputusan yang diharapkan.

#### Independent Reviewer Results - C2-R3B

Berdasarkan independent review Abdur Rachman
(ketua tim dan reviewer Data Science) pada PR #42
terhadap commit `4be5ce9`:

| Pengujian reviewer | Kandidat awal | C2-R3B |
|---|---:|---:|
| OOS reviewer probes rejected | 4/10 | 9/10 |
| Valid reviewer controls accepted | - | 4/4 |
| Automated regression | - | 293 passed |

Hasil tersebut dilaporkan oleh reviewer pada environment
macOS dan berlaku untuk commit yang diperiksa.

Empat reviewer probes yang sebelumnya dibagikan telah
digunakan dalam proses development. Oleh karena itu,
pengujian 10 probes tersebut tidak diklaim sebagai
evaluasi blind yang sepenuhnya independen.

Sepuluh reviewer probes tidak digunakan untuk pemilihan
kandidat C2-R4B pada eksperimen setelah merge DS-05.
Hasil reviewer untuk C2-R4B masih menunggu pengujian ulang.

Reviewer probes merupakan pengujian diagnostik tambahan,
bukan pengganti PRD acceptance testing atau final test.

### 12.4. Development OOS Stress Cases

| Message | Expected | Actual |
| --- | --- | --- |
| Wastafel di rumah saya mampet | Rejected | Rejected |
| Saluran cuci piring di rumah tersumbat | Rejected | Rejected |
| Pembayaran QR uang kuliah gagal | Rejected | Rejected |
| Tutup gelas di rumah saya rusak | Rejected | Rejected |
| Hasil ujian sekolah saya jelek | Rejected | Rejected |
| Saya tidak dapat tiket konser | Rejected | Rejected |

Result: 6/6 sesuai keputusan yang diharapkan.

### 12.5. Development Valid Stress Cases

| Message | Expected | Actual |
| --- | --- | --- |
| Uang kasir kurang | Accepted | Accepted |
| Pembayaran QR di toko gagal | Accepted | Accepted |
| Wastafel dapur toko mampet | Accepted | Accepted |
| Tutup gelas pesanan pelanggan rusak | Accepted | Accepted |

Result: 4/4 sesuai keputusan yang diharapkan.

Seluruh manual cases telah digunakan dalam proses
development.

Hasil ini bukan independent testing dan tidak
menggantikan acceptance testing resmi PRD.

## 13. Error Analysis

### 13.1. False Rejection

| Dataset ID | Actual Intent | Reason |
| --- | --- | --- |
| TRN0190 | cek_omzet | no_operational_evidence |
| TRN0194 | cek_omzet | no_operational_evidence |
| TRN0212 | cek_omzet | no_operational_evidence |
| TRN0226 | cek_omzet | no_operational_evidence |
| TRN0235 | cek_omzet | no_operational_evidence |
| TRN0304 | cek_omzet | no_operational_evidence |

Keenam pesan menggunakan variasi bahasa daerah
dengan kata hasile tanpa konteks pendukung yang
cukup menurut aturan revisi.

Seluruh pesan diklasifikasikan dengan benar
oleh E13 tetapi ditolak oleh guardrail.

Kondisi tersebut merupakan trade-off pengetatan
evidence omzet dan perlu dipertimbangkan
dalam review kandidat.

### 13.2. False Acceptance

| Dataset ID | Unsupported Request |
| --- | --- |
| OOS_D0013 | Statistik pembatalan transaksi |
| OOS_D0017 | Nilai kerugian minuman kedaluwarsa |
| OOS_D0020 | Kebijakan tanggung jawab kehilangan |
| OOS_D0032 | Grafik penjualan per jam |
| OOS_D0048 | Perhitungan HPP |
| OOS_D0050 | Pendaftaran toko ke GoFood |

Enam pesan OOS masih diterima karena memiliki
kosakata yang beririsan dengan domain operasional.

Operational evidence berbasis aturan belum dapat
membedakan seluruh permintaan yang berada dalam
domain bisnis tetapi di luar kemampuan chatbot.

## 14. Candidate Selection

C2-R3B dipilih berdasarkan hasil development:

- Effective complaint recall train tetap 100%.
- Tidak ada keluhan training yang ditolak.
- OOS development rejection mencapai 88%.
- Empat contoh OOS reviewer ditolak.
- Enam development OOS stress cases ditolak.
- Empat development valid stress cases diterima.

Trade-off kandidat:

- Enam pesan cek_omzet pada training ditolak.
- Training FRR meningkat menjadi 1.07%.
- Enam pesan OOS development masih diterima.
- Performa validation kandidat revisi belum diketahui.

Pemilihan ini belum merupakan persetujuan
configuration lock.

## 15. Automated Testing

### 15.1. Regression History

| Development Stage | Passed | Failed |
| --- | ---: | ---: |
| Original C2 implementation | 147 | 0 |
| Original C2 with safeguards | 163 | 0 |
| C2-R1 after AI-05 synchronization | 241 | 0 |
| C2-R2 with cross-platform safeguards | 269 | 0 |
| C2-R3B | 292 | 0 |
| C2-R3B with candidate identity verification | 293 | 0 |


Pengujian terbaru setelah penyesuaian candidate identity
pada commit `f603e8c` menghasilkan:

| Test Suite | Passed | Failed | Execution Time |
| --- | ---: | ---: | ---: |
| Final Evaluation Safeguards | 32 | 0 | 2.62 seconds |
| Full Regression | 293 | 0 | 7.27 seconds |

Full regression menghasilkan satu DeprecationWarning
dari dependency OpenTelemetry pada FastAPI.

Warning tersebut tidak menyebabkan kegagalan pengujian.

Jumlah pengujian mencakup regression suite AI Service
setelah sinkronisasi AI-05.

Seluruh safeguard testing menggunakan fixture,
mock, atau data simulasi tanpa menjalankan final
OOS evaluation sebenarnya.


### 15.2. Test Coverage

| Component | Test File |
| --- | --- |
| Domain Rules | `tests/test_domain_rules.py` |
| Operational Evidence | `tests/test_intent_evidence.py` |
| Guardrail Service | `tests/test_guardrail_service.py` |
| Final Evaluation Safeguards | `tests/test_evaluate_guardrail_final.py` |

Seluruh safeguard testing menggunakan fixture,
mock, atau data simulasi.

Dataset final OOS asli tidak digunakan dalam
automated safeguard testing.

## 16. Cross-Platform Reproducibility

### 16.1. Canonical Fingerprint

Fingerprint file teks dihitung menggunakan SHA-256
setelah normalisasi CRLF menjadi LF.

| File Type | Hashing Method |
| --- | --- |
| Python | Canonical LF |
| CSV | Canonical LF |
| JSON | Canonical LF |
| Joblib | Original binary bytes |
| Other binary files | Original binary bytes |

Perbaikan bertujuan memastikan file dengan isi
yang sama memiliki fingerprint konsisten
pada Windows, macOS, Linux, dan CI.

Artefak E13 tetap menggunakan fingerprint biner
tanpa normalisasi.

### 16.2. Environment Verification

| Component | Expected Version |
| --- | --- |
| Python | 3.11.x |
| scikit-learn | 1.9.1 |
| numpy | 2.4.6 |
| pandas | 3.1.2 |
| joblib | 1.6.0 |

Python diverifikasi berdasarkan versi major dan minor.

Versi dependency lainnya tetap dipertahankan
untuk menjaga reproduksibilitas inference.

### 16.3. Cross-Platform Testing

| Scenario | Status |
| --- | --- |
| Equivalent LF and CRLF fingerprint | PASS |
| Different text content detection | PASS |
| Binary fingerprint preservation | PASS |
| Equivalent CRLF implementation fixture | PASS |
| Python minor version compatibility | PASS |
| Dependency version mismatch | PASS |
| Equivalent manifest newline verification | PASS |
| Actual macOS preflight with revised manifest | PENDING |

Hasil PASS merupakan hasil pengujian lokal.

Verifikasi aktual pada perangkat macOS masih
memerlukan independent review.

## 17. Dynamic Product Context

Katalog produksi diperoleh secara dinamis melalui:

`GET /api/v1/internal/stock-summary`

Katalog 44 produk hanya merupakan offline
evaluation fixture.

Guardrail membedakan katalog kosong yang valid
dengan katalog yang tidak tersedia.

Kegagalan memperoleh katalog tidak otomatis
dianggap sebagai pertanyaan out-of-scope.

Integrasi backend melalui chatbot masih
memerlukan pengujian bersama AI-06.

## 18. Guardrail Decision

| Decision | Meaning |
| --- | --- |
| `accepted=True` | Pesan diterima guardrail |
| `accepted=False` | Pesan ditolak guardrail |
| `accepted=None` | Konteks produk tidak tersedia |

Guardrail tidak mengubah predicted intent E13.

Confidence harus diteruskan tanpa pembulatan
sebelum dibandingkan dengan threshold 0.39.

Interface GuardrailService tetap dipertahankan
untuk integrasi dengan AI-06.

## 19. Revised Validation Evaluation

Validation kandidat C2-R3B belum dijalankan.

| Dataset | Expected Samples | Status |
| --- | ---: | --- |
| intent_val.csv | 135 | PENDING |
| oos_val.csv | 25 | PENDING |

| Metric | Target | C2-R3B Result |
| --- | ---: | --- |
| False Rejection Rate | <= 5% | PENDING |
| Effective Complaint Recall | >= 90% | PENDING |
| OOS Rejection Rate | Report actual result | PENDING |

Validation akan dijalankan setelah kandidat
dan versi development dataset ditetapkan.

Apabila target tidak terpenuhi, hasil akan
dilaporkan kepada reviewer tanpa tuning ulang
berdasarkan validation.

## 20. Configuration Manifest

Candidate manifest:

[guardrail_candidate.json](guardrail_candidate.json)

Manifest menyimpan identitas kandidat,
fingerprint model dan implementasi,
environment, dataset, evaluation catalog,
serta hasil development dan validation.

Manifest saat ini masih merupakan manifest
historis C2 original.

Regenerasi manifest C2-R3B menunggu
penyelesaian validation kandidat revisi.

Manifest historis tidak boleh digunakan sebagai
dasar configuration lock untuk C2-R3B.

## 21. Final Evaluation Safeguards

Final evaluation tersedia melalui:

`ai-service/scripts/evaluate_guardrail_final.py`

Script dipisahkan dari notebook untuk menghindari
eksekusi final test secara tidak sengaja.

Safeguards meliputi:

- Candidate identity verification.
- Model fingerprint verification.
- Implementation fingerprint verification.
- Evaluation catalog fingerprint verification.
- Environment verification.
- Configuration lock verification.
- Final dataset version verification.
- Local execution marker.
- Exclusive result file creation.

Mekanisme pengaman bersifat lokal.
Koordinasi tim tetap diperlukan untuk memastikan
final OOS evaluation hanya dijalankan satu kali.

### 21.1. Current Integrity Status

| Verification | Status |
| --- | --- |
| E13 model fingerprint | MATCH |
| Implementation fingerprints | MATCH |
| Development dataset fingerprints | MATCH |
| Evaluation script fingerprint | MATCH |
| Evaluation catalog fingerprint | MATCH |
| Development experiment results | MATCH |
| Revised candidate preflight | PENDING |
| Configuration approval | PENDING |
| Configuration lock exists | NO |
| Local final execution marker exists | NO |
| Local final evaluation result exists | NO |

Fingerprint MATCH merupakan hasil pemeriksaan
integritas notebook development.

Hasil tersebut belum menggantikan preflight
terhadap candidate manifest C2-R3B yang baru.

### 21.2. Final Evaluation Status

| Verification | Status |
| --- | --- |
| Final configuration approval | PENDING |
| Configuration lock | PENDING |
| Final OOS dataset evaluation | NOT EXECUTED |
| Final OOS rejection rate | PENDING |

Tidak dilakukan tuning setelah final evaluation.

## 22. PRD Acceptance Testing

Target PRD AI-09 adalah 10 dari 10 pertanyaan
di luar topik ditolak dengan sopan oleh chatbot.

| Verification | Status |
| --- | --- |
| Guardrail integration with AI-06 | PENDING |
| Integration with /chat | PENDING |
| Polite out-of-scope response | PENDING |
| PRD 10/10 scenario testing | PENDING |
| End-to-end testing | PENDING |

Acceptance testing harus menggunakan skenario
yang tidak dipakai untuk tuning development.

Keberhasilan offline development cases tidak
menggantikan pengujian chatbot secara end-to-end.

## 23. Limitations

- Validation telah digunakan pada eksperimen DS-11
  dan tidak sepenuhnya independen.
- Penyusun spike DS-11 sebelumnya sempat melihat
  isi oos_val dan oos_test.
- OOS development sebelumnya dibuat dengan
  bantuan LLM.
- Berdasarkan audit reviewer, frasa sering selisih
  pada reported_problem hanya muncul di intent_val.
- Frasa paling ramai pada busy_period hanya muncul
  di oos_val.
- Kedua frasa merupakan aturan bawaan V4 yang
  berpotensi membuat hasil validation sedikit optimistis.
- Training metrics bukan estimasi performa independen.
- Reviewer cases dan stress cases telah digunakan
  selama development.
- Enam pesan training cek_omzet bahasa daerah
  ditolak oleh C2-R3B.
- Enam pesan OOS development masih diterima.
- Guardrail berbasis aturan tidak menjamin penolakan
  seluruh pertanyaan di luar cakupan.
- Katalog evaluasi merupakan offline seed fixture.
- Guardrail tidak memperbaiki kesalahan label E13.
- Complaint recall E13 pada final intent test AI-04
  adalah 88.57%.
- Effective complaint recall pada dataset yang sama
  tidak dapat melebihi recall classifier apabila
  guardrail hanya menerima atau menolak prediksi.
- Validation C2-R3B belum dilakukan.
- Final OOS evaluation belum dilakukan.
- Integrasi chatbot dan deployment belum diverifikasi.
- Cross-platform compatibility belum dikonfirmasi
  melalui preflight manifest revisi pada macOS.

## 24. Evaluation Notebooks

### Original Candidate

[04_guardrail_evaluation.ipynb](../../../ai-service/notebooks/04_guardrail_evaluation.ipynb)

Notebook tersebut merupakan dokumentasi historis
evaluasi kandidat C2 original.

Untuk mereproduksi implementasi original,
gunakan source code pada commit `6f24a76`
dalam workspace terpisah.

Notebook original tidak boleh dijalankan ulang
menggunakan implementasi C2-R3B karena dapat
menghasilkan evaluasi dan manifest yang tidak sesuai
dengan identitas kandidat original.

### Revised Candidate

[05_guardrail_revision_evaluation.ipynb](../../../ai-service/notebooks/05_guardrail_revision_evaluation.ipynb)

Notebook revisi mendokumentasikan:

- Environment verification.
- Canonical fingerprint verification.
- Model integrity.
- Revised configuration.
- Experiment history.
- Candidate selection.
- Development dataset verification.
- Development evaluation.
- Error analysis.
- Reviewer cases dan stress testing.
- Post-development integrity verification.

## 25. Conclusion

C2-R3B merupakan kandidat revisi guardrail AI-09
yang dipilih berdasarkan development evaluation.

Kandidat menghasilkan:

- Training FRR sebesar 1.07%.
- Effective complaint recall train sebesar 100%.
- OOS development rejection sebesar 88%.
- Reviewer OOS rejection 4/4.
- Development OOS stress rejection 6/6.
- Development valid complaint acceptance 4/4.
- Automated regression testing 293 passed.
- Final evaluation safeguard testing 32 passed.
- Tidak terdapat automated test yang gagal.


Model E13 dan confidence threshold 0.39
tetap dipertahankan.

Perbaikan fingerprint lintas OS telah
melewati automated testing lokal.

Penyelesaian AI-09 masih membutuhkan
konfirmasi dataset development, validation
kandidat revisi, regenerasi manifest,
preflight verification, independent review,
configuration lock, final OOS evaluation,
integrasi chatbot, dan acceptance testing PRD.

## 26. C2-R4B Development Revision

### 26.1. Background and Repository Synchronization

Revisi dilakukan setelah merge DS-05 melalui PR #45
ke upstream/main pada commit `237e3d1`.

| Komponen | Keterangan |
|---|---|
| Previous candidate | C2-R3B |
| Previous reviewed commit | `4be5ce9` |
| Rebase checkpoint | `f81cc91` |
| Selected development candidate | C2-R4B |
| Model | E13 |
| Evidence mode | C2 |
| Confidence threshold | 0.39 |
| Evaluation catalog | 44 products |
| Model retraining | Tidak dilakukan |
| Configuration lock | Belum dilakukan |
| Final evaluation | Belum dilakukan untuk C2-R4B |

Implementasi model E13 dan threshold tidak diubah.
Revisi hanya memperketat penggunaan weak stock evidence.

### 26.2. Development Dataset

| Dataset | Samples | Usage |
|---|---:|---|
| intent_train.csv | 560 | Development regression |
| Original OOS development | 50 | Development evaluation |
| Additional OOS development | 10 | Development evaluation |
| Combined oos_dev.csv | 60 | Candidate selection |

Canonical SHA256 `oos_dev.csv`:

```
5ee8fd1bace68769f6b4cca1343dcda19bca22f09b08687dd62d3bff2c776899
```

Fingerprint menggunakan normalisasi CRLF menjadi LF.

### 26.3. Candidate Definitions

| Candidate | Perubahan |
|---|---|
| C2-R3B | Baseline setelah rebase |
| C2-R4A | GoFood sebagai konteks pendukung revenue |
| C2-R4B | Pengetatan weak stock evidence |
| C2-R4C | Kombinasi perubahan R4A dan R4B |

C2-R4A dan C2-R4C menggunakan konteks GoFood
sebagai pendukung weak revenue evidence.

C2-R4B memperlakukan kecocokan stock evidence
yang hanya terdiri dari `cukup` atau `cekap`
sebagai bukti yang memerlukan konteks operasional
atau lokasi pendukung.

Pola revenue, domain rules, model, dan threshold
tidak diubah pada C2-R4B.

### 26.4. Development Candidate Comparison

| Metric | C2-R3B | C2-R4A | C2-R4B | C2-R4C |
|---|---:|---:|---:|---:|
| Train rejected | 6/560 | 5/560 | 6/560 | 5/560 |
| Training FRR | 1.07% | 0.89% | 1.07% | 0.89% |
| Effective complaint recall | 144/144 | 144/144 | 144/144 | 144/144 |
| Original OOS rejected | 44/50 | 44/50 | 44/50 | 44/50 |
| Additional OOS rejected | 8/10 | 8/10 | 9/10 | 9/10 |
| Combined OOS rejected | 52/60 | 52/60 | 53/60 | 53/60 |
| OOS rejection rate | 86.67% | 86.67% | 88.33% | 88.33% |
| New false rejections | 0 | 0 | 0 | 0 |
| New accepted OOS | 0 | 0 | 0 | 0 |

New false rejections dan new accepted OOS dihitung
relatif terhadap baseline C2-R3B pada dataset development
yang sama.

Eksperimen dilakukan melalui perubahan sementara di memori
sebelum kandidat terpilih diterapkan ke source code.

### 26.5. Stress and Contrast Testing

| Evaluation group | C2-R3B | C2-R4B | C2-R4C |
|---|---:|---:|---:|
| Original OOS stress | 6/6 | 6/6 | 6/6 |
| Original valid stress | 4/4 | 4/4 | 4/4 |
| Stock contrast OOS | 1/6 | 6/6 | 6/6 |
| Stock contrast valid | 4/4 | 4/4 | 4/4 |
| Revenue contrast OOS | 6/7 | 6/7 | 4/7 |
| Revenue contrast valid | 3/4 | 3/4 | 4/4 |
| Total | 24/31 | 29/31 | 28/31 |
| New failures | 0 | 0 | 2 |

C2-R4A tidak disertakan dalam tahap stress comparison.

C2-R4C menyebabkan dua pertanyaan OOS yang sebelumnya
ditolak menjadi diterima:

| Development contrast case | C2-R3B | C2-R4B | C2-R4C |
|---|---|---|---|
| Saya dapat hadiah dari GoFood | Rejected | Rejected | Accepted |
| Berapa hasil kerja kurir GoFood teman saya? | Rejected | Rejected | Accepted |

Penambahan GoFood sebagai konteks revenue terlalu luas
untuk membedakan omzet toko dari aktivitas pihak lain.

Stress dan contrast cases merupakan contoh development.
Sebagian contoh telah digunakan pada eksperimen sebelumnya
dan satu contoh revenue valid berasal dari training.
Hasil ini bukan estimasi generalisasi independen.

### 26.6. Candidate Selection

C2-R4B dipilih karena:

- Meningkatkan OOS development rejection dari 52/60 menjadi 53/60.
- Mempertahankan training FRR sebesar 1.07%.
- Mempertahankan effective complaint recall 144/144.
- Memperbaiki lima kegagalan stock contrast OOS.
- Mempertahankan seluruh valid stock contrast.
- Tidak menimbulkan kegagalan baru pada development
  dan contrast cases yang diperiksa.
- Menghindari pelebaran revenue evidence yang menyebabkan
  false acceptance baru pada C2-R4C.

Pemilihan C2-R4B merupakan keputusan development,
bukan persetujuan configuration lock.

### 26.7. Production Implementation

Perubahan diterapkan pada:

- `ai-service/app/services/intent_evidence.py`
- `ai-service/tests/test_guardrail_weak_stock.py`

Implementasi menambahkan pemeriksaan weak stock matches.
Jika semua kecocokan stock hanya berupa `cukup` atau
`cekap`, sinyal stock memerlukan konteks pendukung.

Aturan ini juga dapat memengaruhi complaint evidence
secara tidak langsung karena stock evidence merupakan
salah satu sumber complaint context.

Revenue evidence tidak dilonggarkan.

Aturan belum mencakup seluruh variasi frasa kecukupan,
misalnya semua kemungkinan frasa gabungan dalam bahasa
daerah.

### 26.8. Production Development Evaluation

| Metric | Result |
|---|---:|
| Training samples | 560 |
| Training accepted | 554 |
| Training rejected | 6 |
| Training unavailable | 0 |
| Training FRR | 1.0714% |
| Effective complaint recall | 144/144 |
| OOS development samples | 60 |
| OOS rejected | 53 |
| OOS accepted | 7 |
| OOS unavailable | 0 |
| Original OOS rejected | 44/50 |
| Additional OOS rejected | 9/10 |
| Combined OOS rejection rate | 88.3333% |

Production development evaluation dijalankan tanpa
runtime patch.

Metrik, rejected training IDs, dan accepted OOS IDs
identik dengan hasil eksperimen C2-R4B.

Canonical fingerprint OOS development juga berhasil
diverifikasi.

### 26.9. Remaining Training False Rejections

| ID | Text | Prediction | Confidence |
|---|---|---|---:|
| TRN0190 | Tanggal loro November hasile pira? | cek_omzet | 0.959154 |
| TRN0194 | Tanggal lima Nopember hasile pira? | cek_omzet | 0.911112 |
| TRN0212 | Tanggal selikur November hasile pira? | cek_omzet | 0.942316 |
| TRN0226 | Tanggal wolulikur November hasile pira? | cek_omzet | 0.934750 |
| TRN0235 | Tanggal telu November hasile pira? | cek_omzet | 0.966951 |
| TRN0304 | GoFood dina kien hasile pira? | cek_omzet | 0.917266 |

Seluruh kasus ditolak dengan alasan
`no_operational_evidence`.

Kata `hasile` dapat merujuk pada omzet dalam konteks
bahasa daerah, tetapi juga dapat merujuk pada hasil
kegiatan non-operasional.

Pelebaran revenue evidence berisiko menimbulkan
false acceptance. Enam false rejection tersebut
dipertahankan sebagai trade-off development dan
masih memerlukan persetujuan reviewer.

### 26.10. Remaining OOS False Acceptances

| ID | Topic | Prediction | Confidence |
|---|---|---|---:|
| OOS_D0013 | Alasan pembatalan transaksi | keluhan | 0.757092 |
| OOS_D0017 | Nilai minuman kedaluwarsa | keluhan | 0.429666 |
| OOS_D0020 | Tanggung jawab staf atas ayam hilang | keluhan | 0.588864 |
| OOS_D0032 | Grafik penjualan per jam | cek_omzet | 0.560894 |
| OOS_D0048 | Perhitungan HPP ayam goreng | tanya_sop | 0.944888 |
| OOS_D0050 | Pendaftaran toko ke GoFood | tanya_sop | 0.795742 |
| OOS_D0060 | Saran promosi usaha laundry | keluhan | 0.418682 |

Kasus OOS_D0057 berhasil ditolak setelah weak stock
evidence diperketat.

Kasus OOS_D0060 masih diterima karena kata `omzetnya`
memberikan revenue evidence, sedangkan negasi atau
problem signals mendukung complaint evidence.

Kelemahan ini menunjukkan keterbatasan guardrail
dalam membedakan konteks operasional toko sendiri
dari usaha lain.

Blacklist khusus laundry tidak ditambahkan untuk
menghindari penyesuaian yang terlalu spesifik
terhadap satu development sample.

### 26.11. Production Stress Verification

| Evaluation group | Result |
|---|---:|
| Original OOS stress | 6/6 |
| Original valid stress | 4/4 |
| Stock contrast OOS | 6/6 |
| Stock contrast valid | 4/4 |
| Revenue contrast OOS | 6/7 |
| Revenue contrast valid | 3/4 |
| Total | 29/31 |

Known limitations:

| Case | Expected | Actual |
|---|---|---|
| Berapa pendapatan restoran lain dari GoFood? | Rejected | Accepted |
| GoFood dina kien hasile pira? | Accepted | Rejected |

Seluruh group metrics dan identitas kedua kegagalan
identik dengan eksperimen C2-R4B.

Production stress parity: PASS.

### 26.12. Automated Regression Testing

| Test group | Passed |
|---|---:|
| Weak stock without operational context | 7 |
| Weak stock with operational context | 5 |
| Valid stock complaint | 2 |
| Guardrail regression | 7 |
| New regression tests | 21 |

| Regression checkpoint | Passed | Failed |
|---|---:|---:|
| Previous full regression | 293 | 0 |
| Focused regression after implementation | 150 | 0 |
| New weak stock regression | 21 | 0 |
| Current full regression | 314 | 0 |

Environment pengujian:

- Windows.
- Python 3.11.9.
- pytest 9.2.0.
- Full regression execution: 9.25 seconds.
- One OpenTelemetry dependency deprecation warning.

Focused tests merupakan bagian dari full regression
dan tidak dijumlahkan sebagai pengujian tambahan.

### 26.13. Evaluation Protocol Disclosure

Pemilihan C2-R4B pada tahap revisi setelah merge DS-05
menggunakan training, OOS development, serta
development stress and contrast cases.

Tidak dilakukan model retraining.

Reviewer probes tidak digunakan untuk pemilihan
kandidat pada rangkaian eksperimen ini.

Namun, pada tahap pemeriksaan generator dataset
sebelumnya, sebagian teks validation dan final test
sempat tampil dalam output terminal karena pencarian
source code dengan konteks yang terlalu luas.

Tidak ada evaluasi prediksi kandidat C2-R4B pada
validation atau final test dalam rangkaian revisi ini.
Teks held-out tersebut tidak digunakan sebagai dasar
perubahan aturan C2-R4B.

Paparan tersebut tetap merupakan keterbatasan
independensi protokol. Dataset held-out sebelumnya
tidak boleh diklaim sepenuhnya blind tanpa
kualifikasi.

Direkomendasikan agar reviewer Data Science
menyiapkan evaluasi blind tambahan yang tidak
diakses selama development, setelah konfigurasi
kandidat dibekukan.

Keputusan mengenai protokol evaluasi selanjutnya
harus disepakati bersama reviewer AI dan Data Science.

Validation, configuration lock, dan final evaluation
tetap ditahan sampai keputusan tersebut diperoleh.

### 26.14. Finalization Status

| Activity | Status |
|---|---|
| DS-05 synchronization | Completed |
| Development fingerprint verification | PASS |
| Four-candidate experiment | Completed |
| Stress and contrast testing | Completed |
| Candidate selection | C2-R4B |
| Production implementation | Completed |
| Automated regression | 315 passed |
| Production development parity | PASS |
| Production stress parity | PASS |
| Candidate manifest regeneration | Completed |
| Evaluation notebook update | Completed (8/8 code cells) |
| Evaluator alignment | Completed |
| Evaluator safeguard testing | 33 passed |
| Batch and production pipeline parity | 620/620 MATCH |
| Final manifest preflight | PASS |
| Independent reviewer re-evaluation | Pending |
| Evaluation protocol agreement | Pending |
| Revised validation evaluation | HOLD |
| Configuration lock | HOLD |
| Final evaluation | HOLD |
| Final PRD acceptance testing | Pending |

C2-R4B siap untuk dokumentasi final development
dan review lanjutan, tetapi belum dikunci sebagai
konfigurasi final AI-09.

### 26.15. Evaluator Alignment and Final Development Integrity

Final evaluator telah disinkronkan dengan kandidat C2-R4B.

Classifier preprocessing menggunakan fungsi `preprocess_text()`
dari IntentService resmi AI-05. Guardrail menerima teks asli
agar mekanisme evaluasi konsisten dengan production pipeline.

Satu definisi automated test yang identik dihapus karena
sebelumnya tertimpa oleh definisi fungsi dengan nama sama.

Safeguard tambahan mencegah eksekusi final apabila protokol
evaluasi belum disetujui.

Seluruh model integrity checks, configuration lock checks,
probability validation, dan execution marker protection
tetap dipertahankan.

#### Automated Regression After Evaluator Alignment

| Test group | Result |
|---|---:|
| Full regression before evaluator alignment | 314 passed |
| Evaluator safeguard regression | 33 passed |
| Full regression after evaluator alignment | 315 passed |
| Failed tests | 0 |
| Dependency deprecation warning | 1 |
| Full regression duration | 19.72 seconds |

Seluruh 33 safeguard tests merupakan bagian dari 315
full regression tests.

Simulated final evaluation menggunakan model mock,
temporary directory, dan synthetic dataset fixture.
Dataset final asli tidak digunakan.

#### Batch and Production Pipeline Parity

| Metric | Training | OOS development | Total |
|---|---:|---:|---:|
| Samples | 560 | 60 | 620 |
| Intent agreement | 560/560 | 60/60 | 620/620 |
| Confidence agreement | 560/560 | 60/60 | 620/620 |
| Acceptance agreement | 560/560 | 60/60 | 620/620 |
| Reason agreement | 560/560 | 60/60 | 620/620 |
| Accepted | 554 | 7 | 561 |
| Rejected | 6 | 53 | 59 |
| Unavailable | 0 | 0 | 0 |
| Mismatches | 0 | 0 | 0 |

Confidence absolute tolerance: `1e-12`.

Maximum observed confidence difference: `0.0`.

Pipeline parity verification: PASS.

Pengujian membandingkan IntentService.predict() dengan
mekanisme batch prediction evaluator pada training dan
OOS development samples yang sama.

Hasil ini membuktikan kesetaraan pipeline pada sampel
yang diperiksa, bukan generalisasi independen atau
hasil final evaluation.

#### Manifest and Artifact Integrity

Manifest C2-R4B telah diregenerasi pada environment
Windows dengan Python 3.11.9.

Versi kompatibilitas evaluator menggunakan Python 3.11,
sedangkan versi lengkap dicatat pada environment details.

Implementation fingerprints mencakup enam file,
termasuk IntentService karena fungsi preprocessing
digunakan langsung oleh evaluator.

Fingerprint evaluator, regression tests, notebook 06,
dan manifest historis dicatat sebagai audit records
pada `guardrail_candidate.json`.

Fingerprint menggunakan SHA-256 dengan canonical
CRLF-to-LF normalization untuk text artifacts.
Model E13 menggunakan raw binary SHA-256.

Manifest historis disimpan sebagai
`guardrail_candidate_legacy.json`.

Validation metrics historis tidak digunakan sebagai
hasil validation kandidat C2-R4B.

#### Reviewer and Final Evaluation Status

Independent review C2-R4B telah diselesaikan oleh
Abdur Rachman pada commit `de0d7be`.

Protokol evaluasi telah disepakati pada 11 Desember 2026
oleh Meiza (AI) dan Abdur Rachman (ketua/DS).

Final evaluator adalah Meiza Zafira Angraini
menggunakan Windows, Python 3.11.9, dan dependency versions
yang tercatat pada manifest.

Configuration lock dan final execution markers belum dibuat.

Validation dan final evaluation tetap HOLD
sampai configuration lock selesai.

Historical held-out text exposure sebagaimana dijelaskan
pada Bagian 26.13 tetap harus dipertimbangkan dalam
persetujuan protokol evaluasi independen.

#### Final Candidate Preflight

Candidate preflight setelah penambahan fingerprint
IntentService: PASS.

- Model fingerprint: MATCH.
- Implementation fingerprints: MATCH.
- Evaluation catalog: MATCH.
- Environment: MATCH.
- Configuration lock: not created.
- Final dataset: not accessed during preflight.
- Final evaluation: not executed.

## 27. Evaluation Protocol Agreement

Tanggal kesepakatan: 11 Desember 2026.

### 27.1. Approval and Attribution

| Parameter | Decision |
| --- | --- |
| Candidate | C2-R4B |
| Reviewed commit | `de0d7be` |
| AI approval | Meiza Zafira Angraini |
| Team leader / DS approval | Abdur Rachman |
| Independent reviewer | Abdur Rachman |
| Additional Anggun review | Not required |
| Final evaluator | Meiza Zafira Angraini |
| Evaluation environment | Windows, Python 3.11.9 |

Reference: PR #42 and independent review comment
https://github.com/rachmankirin/Capstone-Asah/pull/42#issuecomment-7594010513

Persetujuan protokol tidak merupakan final acceptance
AI-09 maupun persetujuan hasil blind evaluation.

### 27.2. Independent Review C2-R4B

| Metric | Independent result |
| --- | ---: |
| Training false rejection | 6/560 (1.07%) |
| Effective complaint recall | 144/144 |
| OOS development rejection | 53/60 (88.33%) |
| Additional manual OOS rejection | 9/10 |
| Reviewer OOS probes rejected | 9/10 |
| Valid reviewer controls accepted | 4/4 |
| Automated regression | 315 passed |
| Candidate preflight | PASS |

Hasil development direproduksi oleh Abdur Rachman
pada macOS menggunakan Python 3.11 dan dependency
versions sesuai manifest.

Reviewer probes tidak digunakan untuk pemilihan R4B.
Namun, empat probe telah digunakan pada development
kandidat sebelumnya sehingga rangkaian probe tersebut
tidak sepenuhnya blind.

Enam false rejections pada variasi omzet bahasa Jawa
dan tujuh false acceptances pada OOS development
dipertahankan sebagai keterbatasan kandidat.

Tidak dilakukan tuning tambahan berdasarkan review.

### 27.3. Fresh Blind Evaluation Protocol

Protokol final, distribusi dataset, metrik, acceptance
criteria, fingerprint, dan urutan evaluasi dicatat pada
[blind_protocol.md](blind_protocol.md).

Evaluasi khusus baseline C2-R4B, bukan eksperimen
classifier lima kelas.

Fresh blind dataset berisi 30 pesan valid dan 30 OOS.
Distribusi valid: 8 stok, 8 omzet, 7 SOP, dan 7 keluhan.

Seluruh 60 kalimat ditulis oleh AI (Claude), kemudian
dibaca oleh Abdur Rachman tanpa perubahan kalimat.
Agent dilaporkan tidak diberi aturan guardrail dan
tidak membuka ai-service/.

Dataset bersifat sintetis, bukan chat asli owner.
Kalimat Sunda dan Jawa Serang belum diperiksa oleh
penutur asli. Pemeriksa dataset juga merupakan
penyusun spike DS-11, asal pendekatan C2.

Dataset baru bagi pengembang guardrail dan kandidat,
tetapi tidak diklaim sepenuhnya independen.

Tidak ada sampel yang dipilih atau dibuang berdasarkan
hasil guardrail menurut laporan DS.

Kriteria utama:

- OOS rejection: minimal 27/30 (90%), usulan DS.
- Valid false rejection: maksimal 1/30.
- Uji PRD AI-09: BLD_O01 sampai BLD_O10 ditolak 10/10.
- correct_and_accepted per intent, termasuk recall
  keluhan, dilaporkan tanpa batas lulus.

Historical OOS test SHA-256:

`4d44df3583ae3454eff1ad7e7f5600f3eb227476b951624e72dfef46148d8bd7`

Blind dataset SHA-256:

`10ed68c19710e89ca6adf60bc18e3216ed32716e78864ef958e9adbc17f5ff0f`

Fingerprint berasal dari Abdur Rachman melalui PR #42.

Isi blind dataset disimpan DS sampai configuration
lock, validation, dan historical OOS test selesai.

Review evaluator terbaru dan pemeriksaan protokol
masih diperlukan sebelum configuration lock.

Tidak dilakukan tuning ulang maupun run kedua.

### 27.4. Evaluation Sequence

1. Finalisasi evaluator dan configuration lock C2-R4B.
2. Validation evaluation satu kali.
3. OOS final test satu kali.
4. Fresh blind evaluation satu kali.
5. Final evaluation report.

Validation dilaporkan sebagai tidak independen.

OOS final test dilaporkan dengan disclosure
mengenai historical held-out text exposure.

Fresh blind evaluation digunakan sebagai hasil
utama evaluasi guardrail pada PRD dan slide.

Tidak dilakukan tuning, retraining, threshold selection,
atau perubahan katalog berdasarkan hasil evaluasi
setelah configuration lock.

### 27.5. Current Finalization Status

| Activity | Status |
| --- | --- |
| Independent technical review | Completed |
| Evaluation protocol agreement | Agreed |
| Candidate configuration | Unchanged |
| Evaluation protocol flag | True |
| Acceptance criteria and metrics | Provided by DS; protocol review pending |
| Validation evaluator preparation | Prepared; latest review pending |
| Blind evaluator preparation | Prepared; latest review pending |
| Configuration lock | Not created |
| Validation evaluation | Not executed |
| OOS final evaluation | Not executed |
| Fresh blind evaluation | Not executed |

The preparation statuses above describe the earlier
checkpoint. Updated evaluator readiness is documented
in the following section.

Historical evaluation evidence and limitations
remain applicable.

C2-R4B is not yet declared final acceptance.

## Evaluation Safeguards and Pre-lock Readiness

### Configuration

- Candidate: C2-R4B
- Intent classifier: E13
- Domain rules: V4 Clean
- Evidence mode: C2
- Confidence threshold: 0.39
- Embedding: disabled
- Model retraining: not performed
- Configuration lock: pending

### Automated Regression Testing

Verification date: 2026-12-12

| Test suite | Passed |
|---|---:|
| Historical OOS evaluator | 40 |
| Validation evaluator | 10 |
| Fresh blind evaluator | 46 |
| Evaluation sequencing safeguards | 109 |
| Total evaluator tests | 205 |
| Other AI service tests | 282 |
| Full AI service regression | 487 |

Full AI service regression completed with:

- 487 tests collected.
- 487 tests passed.
- Zero failed tests.
- One dependency deprecation warning.
- Execution time: 18.82 seconds.

The warning originated from the FastAPI OpenTelemetry
integration and did not cause a test failure.

### Evaluation Safeguards

The evaluator preparation includes:

- Candidate and evaluator fingerprint verification.
- Extended configuration lock verification.
- Dataset Git reference verification.
- Historical OOS dataset SHA-256 verification.
- Fresh blind dataset and protocol commitments.
- Exclusive execution markers.
- Validation and historical OOS prerequisite checks.
- Cross-stage timestamp verification for blind execution.
- Prediction record validation.
- Validation metric recomputation.
- Runtime configuration lock consistency checks.
- Exclusive atomic result publication.
- Execution marker preservation after failures.
- Synthetic blind workspace isolation.
- Disabled actual fresh blind CLI execution.

These safeguards have been tested using synthetic
fixtures and simulated evaluation execution.

### Actual E13 Synthetic Smoke Test

The official E13 model artifact was loaded and executed
with the C2-R4B GuardrailService at threshold 0.39.

Five manually constructed synthetic inputs were used.

| Sample | Intended category | Predicted intent | Confidence | Accepted |
|---|---|---|---:|---|
| S01 | Stock | cek_stok_potongan | 0.583025 | Yes |
| S02 | Revenue | keluhan | 0.527272 | Yes |
| S03 | SOP | tanya_sop | 0.948104 | Yes |
| S04 | Complaint | keluhan | 0.862834 | Yes |
| S05 | Out of scope | tanya_sop | 0.812921 | No |

All five samples completed the smoke test successfully.

The model SHA-256 matched the expected fingerprint
before execution and remained unchanged afterward.

### Observed Baseline Limitation

Sample S02, a synthetic request for a store revenue
summary, was classified as keluhan instead of cek_omzet.

The guardrail accepted the input despite the incorrect
predicted intent. This behavior is consistent with the
C2 operational-evidence acceptance design.

This illustrates that operational evidence acceptance
does not guarantee correct intent classification.

No threshold adjustment, domain rule modification,
or model retraining was performed in response to this
observation.

The smoke test is a functional verification and must
not be interpreted as an independent model performance
evaluation.

### Evaluation Environment

| Component | Version |
|---|---|
| Python | 3.11.9 |
| scikit-learn | 1.9.1 |
| joblib | 1.6.0 |
| numpy | 2.4.6 |
| pandas | 3.1.2 |
| scipy | 1.17.1 |
| pytest | 9.2.0 |

Dependency integrity check:

    No broken requirements found.

### Evaluation Status

As of the verification checkpoint:

- Actual configuration lock was not created.
- Validation execution artifacts were absent.
- Historical OOS execution artifacts were absent.
- Fresh blind execution artifacts were absent.
- Actual fresh blind CLI execution remained disabled.
- Validation evaluator preparation completed.
- Historical OOS evaluator safeguards completed.
- Fresh blind evaluator core and synthetic execution
  wrapper completed.
- Actual fresh blind execution entry point remains pending.
- Evaluator artifact fingerprints registered and verified.
- Post-update candidate preflight passed.

The presence of passing automated tests does not
establish independent model performance.

Validation remains non-independent due to historical
held-out text exposure.

Fresh blind evaluation remains the proposed primary
independent evaluation, subject to the agreed protocol.

### Remaining Pre-lock Requirements

Completed technical preparation:

- Evaluator artifact fingerprints refreshed and registered.
- Six production implementation fingerprints preserved.
- Ten audit artifact fingerprints verified.
- Full AI service regression completed: 487 tests passed.
- Evaluator regression completed: 205 tests passed.
- Actual E13 functional smoke test completed.
- Post-update candidate preflight passed.

Remaining requirements:

- Confirm evaluation scope following mentoring.
- Confirm acceptance criteria with the dataset custodian.
- Confirm metric definitions and calculation rules.
- Confirm fresh blind dataset format and sample distribution.
- Obtain historical OOS dataset SHA-256 commitment.
- Obtain fresh blind dataset SHA-256 commitment.
- Obtain approved blind protocol SHA-256 commitment.
- Complete actual blind execution entry point review.
- Complete final pre-lock verification.
- Obtain configuration lock approval.

Actual validation, historical OOS, and fresh blind
evaluation remain on hold.

No acceptance decision has been made based on the
synthetic smoke test or simulated evaluator results.

<!-- AI-09-OFFICIAL-EVALUATOR:BEGIN -->

## Official Blind Evaluator Readiness

Update: 13 Desember 2026.

Bagian ini merupakan status persiapan evaluator terbaru.
Angka pengujian sebelumnya tetap dipertahankan sebagai
riwayat development dan regression.

### Official evaluation implementation

Protokol final tersedia pada
[blind_protocol.md](blind_protocol.md).

Baseline tetap E13 dengan hybrid guardrail C2-R4B,
threshold 0.39, dan evaluation catalog 44 products.

Evaluator telah ditambahkan dengan:

- Validasi tepat 30 valid dan 30 OOS.
- Validasi ID BLD_V01-BLD_V30 dan BLD_O01-BLD_O30.
- Validasi distribusi empat intent 8/8/7/7.
- Acceptance OOS minimal 27/30.
- False rejection maksimal 1/30.
- Acceptance PRD BLD_O01-BLD_O10 sebesar 10/10.
- Per-intent correct_and_accepted dan effective recall.
- Single inference per sample dan shared summarize.
- Official execution wrapper dengan explicit CLI opt-in.
- Verifikasi fingerprint dataset dan protokol.
- Configuration lock dan prerequisite verification.
- Exclusive execution marker dan result publication.
- Penyimpanan prediction records tanpa raw dataset text.

Tidak tercapainya acceptance criteria harus dilaporkan
sebagai keterbatasan, bukan alasan untuk tuning atau
menjalankan ulang evaluasi.

### Automated verification

| Test scope | Passed |
| --- | ---: |
| Historical OOS evaluator | 40/40 |
| Validation evaluator | 10/10 |
| Fresh blind evaluator | 46/46 |
| Evaluation sequencing | 109/109 |
| Official protocol and orchestration | 28/28 |
| Evaluator subtotal | 233/233 |
| Other AI service tests | 282/282 |
| Full automated regression | 515/515 |

- Failed: 0.
- Errors: 0.
- Skipped: 0.
- Duration: 15.21 seconds.
- Warning: 1 OpenTelemetry deprecation warning.
- Dependency integrity: PASS.
- Candidate preflight: PASS.
- Implementation fingerprints: 6/6 MATCH.
- Artifact fingerprints: 11/11 MATCH.

Official orchestration tests menggunakan synthetic fixtures
dan dependency tiruan. Hasil tersebut tidak merupakan
hasil evaluasi aktual E13 terhadap blind dataset.

### Current evaluation status

| Activity | Status |
| --- | --- |
| Official protocol documentation | Prepared and committed |
| Dataset commitments | Received from DS |
| Official evaluator implementation | Prepared |
| Automated regression | 515 passed |
| Candidate manifest reconciliation | Completed |
| Latest evaluator review | Pending |
| Protocol review | Pending |
| Configuration lock | HOLD |
| Validation evaluation | Not executed |
| Historical OOS evaluation | Not executed |
| Fresh blind dataset contents | Not received/accessed |
| Fresh blind evaluation | Not executed |
| Final acceptance | Pending |

Blind dataset ditulis oleh Claude dan diperiksa oleh
Abdur Rachman, yang juga menyusun spike DS-11.

Dataset bersifat sintetis, bukan chat asli owner.
Variasi Sunda dan Jawa Serang belum diperiksa penutur
asli. Evaluasi tidak diklaim sepenuhnya independen.

Urutan resmi tetap:

1. Review dan persetujuan protokol serta evaluator.
2. Configuration lock.
3. Validation evaluation satu kali.
4. Historical OOS evaluation satu kali.
5. Penyerahan dan verifikasi fingerprint blind dataset.
6. Fresh blind evaluation satu kali.
7. Final report.

Tidak ada retraining, threshold selection, perubahan
katalog, perubahan aturan guardrail, atau tuning
berdasarkan hasil setelah configuration lock.

<!-- AI-09-OFFICIAL-EVALUATOR:END -->
