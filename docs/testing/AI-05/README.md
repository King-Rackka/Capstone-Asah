# QA Report — AI-05: Intent Classification API

## 1. Informasi Pengujian

| Parameter | Keterangan |
| --- | --- |
| Project | Madani POS & Stok |
| Team ID | A26-CS177 |
| Task PRD | AI-05 |
| Fitur | Intent Classification API |
| Tester | Ulya Sara |
| Tanggal | 9 Desember 2026 |
| Branch | `ai/AI-05-predict-intent` |
| Endpoint | `POST /predict-intent` |
| Model | E13 — TF-IDF + Logistic Regression |
| Environment | Local development |
| Status Pengujian Teknis | PASS |
| Status Review dan Merge | Pending |

## 2. Tujuan Pengujian

Pengujian dilakukan untuk memastikan:

- Classifier E13 berhasil diintegrasikan ke FastAPI.
- Integritas artefak model tetap terjaga.
- Preprocessing sesuai konfigurasi AI-04.
- Endpoint menghasilkan salah satu dari empat label intent.
- Confidence sesuai probabilitas kelas hasil prediksi.
- Request dan response mengikuti kontrak API.
- Autentikasi antar-service berfungsi.
- Endpoint dapat diuji melalui Swagger UI.
- HTTP response time memenuhi target kurang dari 2 detik.
- Implementasi tidak menyebabkan kegagalan regression test.

## 3. Environment Pengujian

| Komponen | Versi atau Konfigurasi |
| --- | --- |
| Operating System | Windows |
| Python | 3.11.9 |
| FastAPI | 0.165.1 |
| Uvicorn | 0.55.0 |
| Pydantic | 2.14.4 |
| scikit-learn | 1.9.1 |
| joblib | 1.6.0 |
| NumPy | 2.4.6 |
| HTTPX | 0.29.0 |
| Pytest | 9.2.0 |
| Server | 127.0.0.1:8000 |
| Authentication | HTTP Bearer |
| Virtual Environment | Python venv |

Pengujian menggunakan token dummy lokal dan tidak
memerlukan token production, API key Gemini,
koneksi backend aktual, atau layanan Ollama.

## 4. Model Artifact Verification

Artefak yang digunakan:

`ai-service/models/intent_e13.joblib`

SHA-256:

`7d172d7acd1a9554b717cb5d9b381bd1e54b3c0d4e3ed554b095b8eb2e27b5df`

| Pemeriksaan | Status |
| --- | --- |
| Model artifact tersedia | PASS |
| SHA-256 sesuai artefak resmi | PASS |
| Model loading | PASS |
| Empat label intent sesuai kontrak | PASS |
| Preprocessing consistency | PASS |
| Confidence validation | PASS |
| Model lifecycle | PASS |
| Model instance reuse | PASS |
| Model refitting | NOT PERFORMED |
| Final intent testing ulang | NOT PERFORMED |
| Final OOS testing | NOT PERFORMED |

Model dimuat sekali per proses aplikasi melalui
FastAPI lifespan.

Model tidak dilatih ulang dan konfigurasi classifier
hasil finalisasi AI-04 tetap dipertahankan.

## 5. Automated Testing

### 5.1 Intent Service

Perintah:

```powershell
python -m pytest tests/test_intent_service.py -v
```

| Test Group | Passed |
| --- | ---: |
| Model existence, loading, dan labels | 3 |
| Text preprocessing | 6 |
| Four intent predictions | 4 |
| Prediction consistency | 1 |
| Empty input validation | 3 |
| Missing model artifact | 1 |
| Invalid artifact checksum | 1 |
| Total | 19 |

Hasil:

```text
19 passed in 2.29s
```

### 5.2 Predict Intent Endpoint

Perintah:

```powershell
python -m pytest tests/test_predict_intent.py -v
```

| Test Group | Passed |
| --- | ---: |
| Four intent predictions | 4 |
| Invalid request HTTP 422 | 10 |
| Valid text boundaries | 3 |
| Unauthorized request HTTP 401 | 4 |
| Unconfigured service token HTTP 503 | 2 |
| Preprocessing consistency | 1 |
| Confidence rounding | 1 |
| Model instance reuse | 1 |
| Swagger and OpenAPI | 1 |
| Total | 27 |

Hasil:

```text
27 passed, 1 warning in 3.03s
```

### 5.3 Configuration Testing

Perintah:

```powershell
python -m pytest tests/test_config.py -v
```

| Test Group | Passed |
| --- | ---: |
| Existing configuration tests | 6 |
| Missing AI_SERVICE_TOKEN | 1 |
| Blank AI_SERVICE_TOKEN | 3 |
| Valid AI_SERVICE_TOKEN | 1 |
| Token whitespace normalization | 1 |
| Total | 12 |

Hasil:

```text
12 passed in 0.13s
```

### 5.4 Combined AI-05 Testing

Perintah:

```powershell
python -m pytest tests/test_intent_service.py tests/test_predict_intent.py tests/test_config.py -q
```

Hasil:

```text
58 passed, 1 warning in 4.38s
```

Sebanyak 52 test merupakan pengujian baru AI-05
dan enam test merupakan pengujian konfigurasi sebelumnya.

### 5.5 Full Regression Testing

Perintah:

```powershell
python -m pytest tests -v
```

| Test Group | Passed | Failed |
| --- | ---: | ---: |
| Existing AI Service baseline | 59 | 0 |
| Intent Service | 19 | 0 |
| Predict Intent Endpoint | 27 | 0 |
| Additional Token Configuration | 6 | 0 |
| Total | 111 | 0 |

Hasil aktual:

```text
111 passed, 1 warning in 13.33s
```

Warning berasal dari DeprecationWarning
`opentelemetry._logs` pada dependency FastAPI.

Warning tersebut juga muncul sebelum implementasi
AI-05 dan tidak menyebabkan kegagalan pengujian.

## 6. Manual Swagger Testing

### 6.1 Cara Pengujian

Jalankan dari direktori `ai-service/`:

```powershell
$env:AI_SERVICE_TOKEN = "local-test-token"

python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Buka:

http://127.0.0.1:8000/docs

Gunakan tombol Authorize dan masukkan token dummy.

Pilih endpoint POST /predict-intent, klik Try it out,
masukkan request JSON, lalu klik Execute.

### 6.2 Hasil Pengujian

| ID | Input | Expected Intent | Actual Intent | Confidence | HTTP | Status |
| --- | --- | --- | --- | ---: | ---: | --- |
| SW-01 | Berapa jumlah dada atas yang tersedia di freezer? | cek_stok_potongan | cek_stok_potongan | 0.9012 | 200 | PASS |
| SW-02 | Berapa omzet toko hari ini? | cek_omzet | cek_omzet | 0.9669 | 200 | PASS |
| SW-03 | Bagaimana cara melakukan penutupan kasir? | tanya_sop | tanya_sop | 0.9456 | 200 | PASS |
| SW-04 | Kemasan pesanan pelanggan rusak | keluhan | keluhan | 0.8301 | 200 | PASS |
| SW-05 | Empty string | Validation error | string_too_short | - | 422 | PASS |

Total skenario: 5.

Passed: 5.

Failed: 0.

### 6.3 Contoh Respons Aktual

Cek stok:

```json
{
  "intent": "cek_stok_potongan",
  "confidence": 0.9012
}
```

Cek omzet:

```json
{
  "intent": "cek_omzet",
  "confidence": 0.9669
}
```

Tanya SOP:

```json
{
  "intent": "tanya_sop",
  "confidence": 0.9456
}
```

Keluhan:

```json
{
  "intent": "keluhan",
  "confidence": 0.8301
}
```

Input kosong (HTTP 422):

```json
{
  "detail": [
    {
      "type": "string_too_short",
      "loc": [
        "body",
        "text"
      ],
      "msg": "String should have at least 1 character",
      "input": "",
      "ctx": {
        "min_length": 1
      }
    }
  ]
}
```

Keempat contoh klasifikasi menghasilkan label yang
sesuai dengan confidence rata-rata 91,10%.

Hasil tersebut merupakan smoke test integrasi,
bukan pengukuran akurasi classifier pada dataset baru.

## 7. HTTP Latency Testing

### 7.1 Metodologi

| Parameter | Konfigurasi |
| --- | --- |
| Endpoint | POST /predict-intent |
| Server | Uvicorn localhost |
| HTTP Client | HTTPX Client |
| Timer | time.perf_counter() |
| Client Timeout | 10 detik |
| Warm-up Request | 4 |
| Intent | 4 |
| Repetitions per Intent | 10 |
| Measured Requests | 40 |
| Request Execution | Sequential |
| Target | < 2000 ms per request |

Pengujian menggunakan empat contoh dari smoke test
Swagger dengan label dan confidence yang telah
diverifikasi.

Setiap request memvalidasi HTTP status 200,
label intent, dan confidence hasil prediksi.

Waktu pengukuran dimulai sebelum pemanggilan
HTTPX POST dan berakhir setelah respons HTTP diterima.

Warm-up request dicatat secara terpisah dan tidak
dimasukkan dalam statistik utama.

HTTP client dan model digunakan kembali selama
pengujian berlangsung.

### 7.2 Warm-up Results

| Intent | Latency |
| --- | ---: |
| cek_stok_potongan | 13,53 ms |
| cek_omzet | 7,44 ms |
| tanya_sop | 6,77 ms |
| keluhan | 4,95 ms |

### 7.3 Latency per Intent

Seluruh nilai latency dalam milidetik.

| Intent | Requests | Min | Mean | P95 | Max |
| --- | ---: | ---: | ---: | ---: | ---: |
| cek_stok_potongan | 10 | 7,38 | 11,38 | 22,71 | 29,47 |
| cek_omzet | 10 | 6,60 | 9,56 | 15,52 | 17,54 |
| tanya_sop | 10 | 6,15 | 10,82 | 17,45 | 17,95 |
| keluhan | 10 | 6,88 | 10,26 | 13,35 | 14,03 |

### 7.4 Overall Summary

| Metric | Actual Result |
| --- | ---: |
| Total Measured Requests | 40 |
| Correct Expected Predictions | 40 |
| Minimum Latency | 6,15 ms |
| Mean Latency | 10,50 ms |
| Median Latency | 8,98 ms |
| P95 Latency | 17,56 ms |
| Maximum Latency | 29,47 ms |
| Maximum Warm-up Latency | 13,53 ms |
| Requests Under 2000 ms | 40/40 |
| Failed Requests | 0 |

Output ringkasan terminal:

```text
=== OVERALL SUMMARY ===
Total measured requests: 40
Correct predictions: 40
Min latency: 6.15 ms
Mean latency: 10.50 ms
Median latency: 8.98 ms
P95 latency: 17.56 ms
Max latency: 29.47 ms
Max warm-up latency: 13.53 ms
Requests under 2000 ms: 40/40

PRD latency target: PASS
```

Seluruh request memenuhi target response time
kurang dari 2 detik pada environment pengujian lokal.

Latency maksimum sebesar 29,47 ms menggunakan
sekitar 1,47% dari batas waktu 2000 ms.

Hasil tersebut tidak membuktikan performa production,
cold start, atau concurrent requests.

## 8. OpenAPI Verification

Spesifikasi OpenAPI:

[openapi-ai-service.json](../../openapi-ai-service.json)

| Pemeriksaan | Hasil |
| --- | --- |
| OpenAPI Version | 3.1.0 |
| API Version | 0.1.0 |
| POST /predict-intent | Available |
| GET / | Available |
| HTTP Response Codes | 200, 401, 422, 503 |
| Security Scheme | AIServiceBearer |
| Authentication Type | HTTP Bearer |
| Export | PASS |

Spesifikasi dihasilkan langsung menggunakan
`app.openapi()` tanpa menulis ulang schema secara manual.

## 9. PRD Acceptance Criteria

| Acceptance Criteria | Evidence | Status |
| --- | --- | --- |
| Endpoint POST /predict-intent tersedia | FastAPI dan OpenAPI | PASS |
| Model intent terintegrasi | Intent Service testing | PASS |
| Endpoint dapat diuji di Swagger | 5/5 skenario | PASS |
| Response time kurang dari 2 detik | Maximum 29,47 ms | PASS |

Kriteria teknis endpoint AI-05 terpenuhi pada
environment pengujian lokal.

Status penyelesaian resmi tetap mengikuti review,
persetujuan kontrak, CI, merge, dan pencatatan QA tim.

## 10. Keterbatasan dan Pending Review

- Implementasi belum diuji pada environment deployment.
- Concurrent request dan cold start belum diuji.
- Pengujian latency menggunakan empat contoh berulang.
- Smoke test bukan pengganti evaluasi final classifier.
- Confidence classifier belum terkalibrasi.
- Recall keluhan pada final testing AI-04 sebesar 88,57%.
- Confidence skenario keluhan resmi AI-04 sebesar 57,21%.
- Kedua keterbatasan evaluasi tersebut tetap berlaku.
- Guardrail produksi belum diintegrasikan.
- Final OOS testing belum dilakukan dan dilanjutkan pada AI-09.
- Integrasi routing chatbot dan backend aktual dilanjutkan pada AI-06.
- Batas body request 1 MB masih berupa usulan dan belum diterapkan.
- Perilaku autentikasi HTTP 401 dan 503 memerlukan review FS.
- Keputusan C2 masih menunggu konfirmasi Fawwaz dan Raditya.

Usulan C2 adalah mempertahankan `/predict-intent`
sebagai endpoint classifier-only dan menjalankan
guardrail out_of_scope pada `/chat`.

## 11. Kesimpulan

Implementasi dan pengujian teknis lokal AI-05 berhasil.

Ringkasan:

- Automated testing AI-05: 58 passed.
- Full regression testing: 111 passed.
- Manual Swagger testing: 5/5 PASS.
- HTTP latency testing: 40/40 PASS.
- Mean HTTP latency: 10,50 ms.
- Maximum HTTP latency: 29,47 ms.
- OpenAPI export: PASS.

Classifier E13 digunakan tanpa fitting ulang
dan tanpa perubahan konfigurasi model.

AI-05 siap diajukan untuk review tim setelah
pemeriksaan akhir dokumentasi dan source code.

Status resmi AI-05 belum dinyatakan selesai
sebelum proses review dan merge terpenuhi.

## 12. Referensi

- [PRD](../../PRD.md)
- [System Design](../../system-design.md)
- [Intent Definition](../../intent-definition.md)
- [Open Questions](../../open-questions.md)
- [OpenAPI Specification](../../openapi-ai-service.json)
- [AI Service README](../../../ai-service/README.md)
