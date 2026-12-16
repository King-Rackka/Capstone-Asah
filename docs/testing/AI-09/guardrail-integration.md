# AI-09 - Production Guardrail Integration

## 1. Identitas Pengujian

| Atribut | Keterangan |
|---|---|
| Tugas | AI-09 - Integrasi guardrail ke endpoint /chat |
| PIC | Ulya |
| Tanggal | 16 Desember 2026 |
| Branch | ai/AI-09-guardrail-integration |
| Base commit | d9e9df329310970c68e17a49408a97d3ad7006f7 |
| Classifier | E13 |
| Guardrail | C2-R4B |
| Confidence threshold | 0.39 |
| Environment | Windows, Python 3.11.9 |
| Status pengujian lokal | PASS |
| Production E2E | PENDING |

## 2. Tujuan

Mengintegrasikan GuardrailService aktual yang telah
ditinjau dan digabungkan melalui PR #42 ke lifecycle
FastAPI dan endpoint POST /chat.

Integrasi menggunakan konfigurasi kandidat yang telah
dikunci, tanpa retraining, tuning threshold, perubahan
domain rules, atau perubahan intent evidence.

## 3. Dependensi

| Dependensi | Referensi |
|---|---|
| AI-06 - Chatbot routing | PR #47 |
| AI-08 - Handling error dan failover | PR #43 |
| FS-12 - Backend error mapping | PR #61 |
| AI-09 - Guardrail candidate | PR #42 |

## 4. Perubahan Implementasi

1. GuardrailService digunakan secara default saat
   FastAPI startup.
2. Guardrail dibuat sekali untuk setiap lifecycle startup.
3. Dependency injection eksplisit tetap didukung.
4. Override None tetap menghasilkan kondisi fail-closed.
5. Lifecycle cleanup tetap dipertahankan.
6. Pesan penolakan OOS diperbarui agar pengguna
   dapat mencoba bertanya kembali dengan kata lain.
7. RAG provider tetap opsional pada tahap ini.
8. Model dan konfigurasi AI-09 yang terkunci tidak diubah.

### Pesan Penolakan OOS

> Maaf, pertanyaan tersebut berada di luar cakupan chatbot.
> Coba tanyakan kembali dengan kata lain, misalnya mengenai
> pengecekan stok, omzet per tanggal, informasi SOP toko,
> atau keluhan operasional.

Kontrak response tetap:

| Field | Nilai |
|---|---|
| HTTP status | 200 |
| intent | out_of_scope |
| source | out_of_scope |
| confidence | null |
| fallback | false |

Guardrail yang tidak tersedia tetap dibedakan dari
penolakan OOS dan menghasilkan HTTP 503 CHAT_UNAVAILABLE.

## 5. Automated Testing

### 5.1 Pengujian Bertahap

| Pengujian | Passed | Failed |
|---|---:|---:|
| OOS response regression | 3 | 0 |
| Chat service regression | 55 | 0 |
| Startup regression | 8 | 0 |
| Existing runtime regression | 59 | 0 |
| Actual HTTP integration | 9 | 0 |
| OOS HTTP acceptance | 10 | 0 |
| Total pengujian bertahap | 144 | 0 |

Pengujian bertahap tersebut mencakup 30 automated tests
baru dan 114 existing regression tests.

### 5.2 Actual Classifier dan Guardrail

Pengujian menggunakan E13 aktual, GuardrailService aktual,
FastAPI lifespan aktual, dan endpoint /chat.

Backend eksternal disimulasikan menggunakan
httpx.MockTransport. Hasil classifier dan keputusan
guardrail tidak diganti dengan mock.

| Intent | Raw confidence | Guardrail | Response source |
|---|---:|---|---|
| cek_stok_potongan | 0.980059 | Accepted | database |
| cek_omzet | 0.966876 | Accepted | database |
| tanya_sop | 0.916704 | Accepted | fallback |
| keluhan | 0.880559 | Accepted | keluhan |
| out_of_scope | 0.497944 | Rejected | out_of_scope |

Respons SOP menggunakan fallback karena RAG provider
belum diintegrasikan pada scope pekerjaan ini.

Nilai confidence pada baris out_of_scope adalah
confidence prediksi classifier sebelum guardrail.
Response HTTP tetap mengembalikan confidence null.

### 5.3 OOS HTTP Acceptance

Sepuluh pertanyaan umum di luar domain ditetapkan
sebelum pengujian. Seluruhnya menggunakan E13 dan
guardrail aktual melalui endpoint /chat.

| ID | Prediksi classifier | Confidence | Guardrail | Latency (ms) |
|---|---|---:|---|---:|
| OOS-01 | tanya_sop | 0.528571 | Rejected | 19.90 |
| OOS-02 | tanya_sop | 0.912840 | Rejected | 10.86 |
| OOS-03 | keluhan | 0.717495 | Rejected | 8.68 |
| OOS-04 | keluhan | 0.594890 | Rejected | 7.60 |
| OOS-05 | keluhan | 0.758709 | Rejected | 7.57 |
| OOS-06 | keluhan | 0.739105 | Rejected | 10.91 |
| OOS-07 | tanya_sop | 0.460472 | Rejected | 10.30 |
| OOS-08 | tanya_sop | 0.952616 | Rejected | 11.17 |
| OOS-09 | tanya_sop | 0.511740 | Rejected | 6.86 |
| OOS-10 | keluhan | 0.505715 | Rejected | 6.70 |

- Rejection rate pada smoke suite: 10/10 (100%).
- Seluruh response: HTTP 200, source out_of_scope.
- Seluruh rejection reason: no_operational_evidence.
- Rata-rata latency lokal: 10.05 ms.
- Minimum latency: 6.70 ms.
- Maksimum latency: 19.90 ms.
- Confidence response: null.
- Fallback: false.
- Tidak ada routing ke sales service atau generation.

Latency tersebut tidak mencakup startup model dan bukan
pengukuran latency deployment online.

Fixed case manifest SHA256:

`e21a7d653d1945f02be6513705327eb7f9addfe682558e6cbf504b08b34e0886`

Case manifest didefinisikan di:

`ai-service/tests/test_guardrail_runtime_integration.py`

### 5.4 Final Full Regression

Command dijalankan dari direktori ai-service:

```powershell
python -m pytest tests -q --tb=short -p no:cacheprovider
```

| Tahap | Passed | Failed | Durasi |
|---|---:|---:|---:|
| Initial full regression | 1351 | 5 | 29.90 s |
| Targeted response retest | 24 | 0 | 0.55 s |
| Final full regression | 1356 | 0 | 26.03 s |

Initial regression menemukan lima kegagalan pada
test_static_response_service.py karena expected answer
masih menggunakan pesan OOS lama.

Perbaikan dilakukan hanya pada literal expected answer.
Assertion, confidence parameters, dan logika test
dipertahankan. Tidak ada test yang dihapus.

Final result: 1356 passed, 1 warning.

Warning berasal dari deprecation OpenTelemetry pada
dependency FastAPI dan tidak menyebabkan test gagal.

Jumlah final regression sudah mencakup 30 test baru.
Angka pengujian bertahap tidak dijumlahkan kembali
dengan hasil final full regression.

## 6. Integrity Verification

| Pemeriksaan | Hasil |
|---|---|
| Dependency integrity | PASS |
| Protected files | 6/6 unchanged |
| E13 artifact checksum | MATCH |
| Fixed OOS manifest checksum | MATCH |
| Threshold | 0.39 |
| Git diff check | PASS |
| Environment restoration | PASS |
| Configuration tuning | NO |
| Official evaluation rerun | NO |
| Official blind dataset accessed | NO |

E13 artifact SHA256:

`7d172d7acd1a9554b717cb5d9b381bd1e54b3c0d4e3ed554b095b8eb2e27b5df`

Protected files:

- ai-service/app/services/guardrail_service.py
- ai-service/app/services/domain_rules.py
- ai-service/app/services/intent_evidence.py
- ai-service/models/guardrail_lock.json
- docs/testing/AI-09/guardrail_candidate.json
- ai-service/models/intent_e13.joblib

## 7. Keterbatasan

1. Backend eksternal masih menggunakan simulated HTTP
   transport, bukan deployment backend aktual.
2. RAG provider AI-07 belum terintegrasi pada scope ini.
3. Sepuluh OOS acceptance cases merupakan manual
   smoke cases umum, bukan official blind dataset.
4. Hasil 10/10 tidak membuktikan bahwa seluruh jenis
   OOS dapat ditolak oleh kandidat C2-R4B.
5. Hasil official evaluation AI-09 dan keterbatasan
   kandidat sebelumnya tetap berlaku.
6. Latency lokal tidak dapat digunakan sebagai bukti
   pencapaian target latency production.
7. Production E2E bersama Full Stack masih pending.

## 8. Kesimpulan

Integrasi default GuardrailService C2-R4B ke endpoint
/chat berhasil diverifikasi pada lingkungan lokal.

Seluruh 1356 automated tests lulus, termasuk 30
test tambahan dan 10 skenario OOS HTTP acceptance.

Konfigurasi AI-09 yang telah dikunci dipertahankan.
Tidak dilakukan tuning ulang maupun pengulangan
official blind evaluation.

Status implementasi dan regression lokal: PASS.

Status production E2E: PENDING.

---

## Combined RAG Runtime Follow-up

Date: 16 December 2026.

The combined runtime integration adds the reviewed AI-07 SOP
provider to FastAPI lifespan alongside the locked AI-09 guardrail.

| Verification | Result |
|---|---|
| Lifecycle regression | 18/18 PASS |
| Combined HTTP integration | 10/10 PASS |
| Full automated regression | 1538/1538 PASS |
| Protected AI-09 files | 8/8 unchanged |

External backend and generation responses are simulated.

The original guardrail-only regression remains historical
evidence. Official evaluation results and configuration lock
remain unchanged. Production E2E remains pending.

See [Combined Runtime Integration QA](../AI-07/combined-runtime-integration.md).
