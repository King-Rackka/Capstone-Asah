# QA Report — AI-08 Error Handling, Failover, and Health Check

## 1. Informasi Pengujian

| Komponen | Keterangan |
| --- | --- |
| Project | Madani Fried Chicken |
| Team | A26-CS177 |
| Task PRD | AI-08 — Handling Error & Failover |
| PIC | Ulya Sara dan Fawwaz |
| Pull Request | [PR #43](https://github.com/rachmankirin/Capstone-Asah/pull/43) |
| Branch | `ai/AI-08-error-failover` |
| Tanggal pengujian | 10 Desember 2026 |
| Environment | Windows — Local Development |
| Python | 3.11.9 |
| Pytest | 9.2.0 |
| API Framework | FastAPI |
| API Testing | Swagger UI dan TestClient |
| Generation Provider | Gemini API dan Ollama SLM |

## 2. Tujuan Pengujian

Pengujian AI-08 bertujuan untuk memverifikasi:

- Penanganan kegagalan generation provider.
- Application timeout sesuai keputusan C1.
- Mekanisme failover Gemini ke Ollama.
- Static fallback ketika kedua provider gagal.
- Propagasi cancellation.
- Health check generation engine.
- Autentikasi antar-service pada endpoint `/health`.
- Kompatibilitas dengan implementasi AI-05.
- Konsistensi spesifikasi OpenAPI.
- Tidak adanya regresi pada komponen AI Service sebelumnya.

Pengujian ini mencakup komponen independen AI-08.

Integrasi chatbot, retrieval SOP, dan acceptance testing
end-to-end bersama Full Stack belum termasuk dalam
hasil pengujian ini.

## 3. Referensi Kontrak

| Kontrak | Ketentuan |
| --- | --- |
| C1 | Gemini 8 detik, Ollama 8 detik, retrieval dan overhead 4 detik |
| D4 | Gemini sebagai primary engine dan Ollama sebagai secondary engine |
| C6 | Health check dan kebijakan akses AI Service |
| Service Authentication | Bearer `AI_SERVICE_TOKEN` |

Referensi:

- [System Design](../../system-design.md)
- [Open Questions](../../open-questions.md)
- [OpenAPI AI Service](../../openapi-ai-service.json)
- [AI Service README](../../../ai-service/README.md)

## 4. Implementasi yang Diuji

| Komponen | File |
| --- | --- |
| Asynchronous Ollama | `app/services/ollama_service.py` |
| Failover Service | `app/services/failover_service.py` |
| Health Service | `app/services/health_service.py` |
| Health Router | `app/routers/health.py` |
| Health Response Schema | `app/schemas/health.py` |
| Shared Authentication | `app/security.py` |
| Application Integration | `app/main.py` |

## 5. Sinkronisasi Repository

AI-08 direbase ke upstream/main setelah implementasi
AI-05 melalui PR #40 berhasil di-merge.

| Komponen | Commit |
| --- | --- |
| AI-08 sebelum rebase | `1963990` |
| Upstream AI-05 | `4d01c52` |
| AI-08 setelah rebase | `9de7693` |

Resolusi konflik mempertahankan:

- Lifecycle model intent E13.
- Intent router AI-05.
- Health router AI-08.
- Root endpoint.
- Dokumentasi AI-05 dan AI-08.
- Kontrak API sebelumnya.

## 6. Automated Testing

### 6.1. Ringkasan Regression Testing

| Tahapan | Passed | Failed |
| --- | ---: | ---: |
| Implementasi awal AI-08 | 124 | 0 |
| Setelah rebase dengan AI-05 | 176 | 0 |
| Setelah implementasi autentikasi C6 | 183 | 0 |
| Setelah implementasi generation validator | 192 | 0 |
| Setelah sinkronisasi AI-10 dan rebase validator | 296 | 0 |

### 6.2. Final Regression Testing

Perintah pengujian dari direktori `ai-service/`:

```powershell
python -m pytest tests -v
```

Hasil:

```text
183 passed, 1 warning in 5.88s
```

| Test Suite | Passed | Failed |
| --- | ---: | ---: |
| Setup Testing | 6 | 0 |
| Configuration Testing | 12 | 0 |
| Backend Client | 14 | 0 |
| Dynamic Product Context | 33 | 0 |
| Intent Service | 19 | 0 |
| Predict Intent Endpoint | 27 | 0 |
| Ollama Error Handling | 18 | 0 |
| Failover Service | 19 | 0 |
| Health Service | 18 | 0 |
| Health Endpoint | 17 | 0 |
| **Total** | **183** | **0** |

Satu warning berasal dari DeprecationWarning
OpenTelemetry pada dependency FastAPI dan tidak
menyebabkan kegagalan pengujian.

### 6.3. Targeted Health Endpoint Testing

```powershell
python -m pytest tests/test_health_endpoint.py -v
```

Hasil:

```text
17 passed, 1 warning in 1.56s
```

| Kelompok Pengujian | Passed |
| --- | ---: |
| Kombinasi status Gemini dan Ollama | 9 |
| Missing dan invalid request token | 4 |
| Server token tidak dikonfigurasi | 2 |
| Root endpoint tanpa token | 1 |
| OpenAPI dan security scheme | 1 |
| **Total** | **17** |

Request yang gagal autentikasi telah diverifikasi
tidak menjalankan provider health check.

Seluruh automated test menggunakan mock dan dummy
configuration yang sesuai dengan skenario pengujian.

## 7. Actual Failover Testing

### 7.1. Konfigurasi

| Parameter | Nilai |
| --- | --- |
| Primary Engine | Gemini |
| Secondary Engine | Ollama |
| Gemini Timeout | 8 detik |
| Ollama Timeout | 8 detik |
| Automatic Retry | Tidak diterapkan |
| Ollama Model | qwen3:4b-instruct |
| Quantization | Q4_K_M |
| Context Window | 4096 |
| Keep Alive | 5 menit |

### 7.2. Hasil Pengujian

Pengujian menggunakan konteks SOP simulasi:

- Konteks: Cuci tangan sebelum bekerja.
- Pertanyaan: Apa yang harus dilakukan sebelum bekerja?

| ID | Skenario | Engine Aktual | Fallback | Latency | Status |
| --- | --- | --- | --- | ---: | --- |
| FO-01 | Gemini normal | gemini | False | 1.115 s | PASS |
| FO-02 | Gemini API key tidak valid | None | True | 8.466 s | FAIL |
| FO-02 Retest | Gemini API key tidak valid | ollama | False | 7.472 s | PASS |
| FO-03 | Gemini API key dan model Ollama tidak valid | None | True | 0.945 s | PASS |

Percobaan awal FO-02 mengalami timeout Ollama.
Sistem tetap mengembalikan static fallback tanpa crash.

Pengujian ulang berhasil menghasilkan jawaban dari
Ollama sesuai konteks.

Kegagalan awal tetap dipertahankan sebagai bagian
dari hasil pengujian.

FO-03 menggunakan konfigurasi provider yang tidak valid.
Pengujian dengan mematikan proses Ollama secara langsung
masih diperlukan pada acceptance testing bersama FS-12.

### 7.3. Generation Response Contract

| Kondisi | Engine | Source | Fallback |
| --- | --- | --- | --- |
| Gemini berhasil | gemini | rag | False |
| Gemini gagal dan Ollama berhasil | ollama | rag | False |
| Kedua provider gagal | None | fallback | True |

Static fallback response:

> Mohon maaf, layanan AI sedang mengalami gangguan. Silakan coba kembali beberapa saat lagi.

Field `engine` digunakan secara internal dan tidak
menambah field pada response contract `/chat`.

## 8. Warm Model Performance Testing

Pengujian dilakukan ketika model Ollama telah dimuat
ke memori.

| Percobaan | Latency | Status |
| --- | ---: | --- |
| 1 | 1.491 s | PASS |
| 2 | 1.296 s | PASS |
| 3 | 1.949 s | PASS |
| 4 | 1.647 s | PASS |
| 5 | 1.842 s | PASS |

### Ringkasan

| Metrik | Hasil |
| --- | --- |
| Successful Tests | 5/5 |
| Observed Success Rate | 100% |
| Mean Latency | 1.645 s |
| Minimum Latency | 1.296 s |
| Maximum Latency | 1.949 s |
| Timeout | 0 |
| Runtime Memory | 3.2 GB |
| Processor | 100% GPU |

Hasil menunjukkan indikasi bahwa pemuatan model
memengaruhi latency generation.

Namun, pengujian masih terbatas pada lima percobaan
dengan prompt simulasi yang sama.

Cold start belum terbukti sebagai satu-satunya
penyebab timeout pada percobaan awal.

Preloading model direkomendasikan sebelum demo.
Automatic warm-up belum diimplementasikan.

## 9. Actual Health Check — Sebelum Revisi C6

Pengujian awal dilakukan melalui Swagger UI
menggunakan provider aktual.

| Pemeriksaan | Hasil |
| --- | --- |
| HTTP Status | 200 |
| AI Service | ok |
| Gemini | up |
| Ollama SLM | up |
| Gemini Model | gemini-3.5-flash-lite |
| Service Version | 0.1.0 |
| Health Check Latency | 785.9113 ms |

Bukti pengujian:

[Initial Swagger Health Check](AI-08-health-swagger-success.jpeg)

Screenshot tersebut merupakan bukti historis sebelum
implementasi autentikasi C6.

Latency tersebut merupakan satu pengukuran health check,
bukan latency generation chatbot.

## 10. Actual Authentication and Regression Testing

### 10.1. Konfigurasi Pengujian

Pengujian dilakukan melalui Uvicorn dan Swagger UI
menggunakan dummy service token.

Endpoint `/health` menggunakan dependency autentikasi
bersama `require_service_token` dari AI-05.

Endpoint root `/` tetap terbuka untuk pemeriksaan dasar
aplikasi dan deployment health probe.

### 10.2. Hasil Pengujian

| ID | Skenario | Expected HTTP | Actual HTTP | Status |
| --- | --- | ---: | ---: | --- |
| HC-01 | Root tanpa token | 200 | 200 | PASS |
| HC-02 | Health tanpa token | 401 | 401 | PASS |
| HC-03 | Health dengan token salah | 401 | 401 | PASS |
| HC-04 | Health dengan token valid | 200 | 200 | PASS |
| HC-05 | Predict intent dengan token valid | 200 | 200 | PASS |
| **Total** | **5 skenario** | | | **5/5 PASS** |

### 10.3. HC-01 — Root Public

Request:

```text
GET /
```

Actual HTTP status: `200`

Response:

```json
{
  "message": "MFC AI Service is running"
}
```

Bukti:

![HC-01 Root Public](HC-01-root-public.png)

### 10.4. HC-02 — Missing Service Token

Request:

```text
GET /health
```

Authorization header tidak disertakan.

Actual HTTP status: `401`

Response:

```json
{
  "detail": "Invalid or missing service token."
}
```

Bukti:

![HC-02 Missing Token](HC-02-health-missing-token.png)

### 10.5. HC-03 — Invalid Service Token

Request:

```text
GET /health
Authorization: Bearer wrong-token
```

Actual HTTP status: `401`

Response:

```json
{
  "detail": "Invalid or missing service token."
}
```

Bukti:

![HC-03 Invalid Token](HC-03-health-invalid-token.png)

### 10.6. HC-04 — Valid Service Token

Request:

```text
GET /health
Authorization: Bearer local-test-token
```

Actual HTTP status: `200`

Response:

```json
{
  "status": "ok",
  "gemini": "up",
  "slm": "up",
  "model": "gemini-3.5-flash-lite",
  "version": "0.1.0"
}
```

Bukti:

![HC-04 Valid Token](HC-04-health-valid-token.png)

Status `up` menunjukkan pemeriksaan akses dan
ketersediaan model berhasil.

Status tersebut tidak menjamin generation selalu
berhasil dalam budget timeout.

### 10.7. HC-05 — AI-05 Regression Smoke Test

Request:

```text
POST /predict-intent
Authorization: Bearer local-test-token
```

Request body:

```json
{
  "text": "paha atas di freezer sisa berapa?"
}
```

Actual HTTP status: `200`

Response:

```json
{
  "intent": "cek_stok_potongan",
  "confidence": 0.9801
}
```

Bukti:

![HC-05 Predict Intent Regression](HC-05-predict-intent-regression.png)

Hasil konsisten dengan smoke test AI-05 sebelumnya.

Tidak ditemukan regresi pada skenario klasifikasi
intent yang diuji.

Confidence classifier belum terkalibrasi dan tidak
menjamin ketepatan prediksi.

## 11. Authentication Contract Verification

| Skenario | Expected | Verification |
| --- | --- | --- |
| Token valid | HTTP 200 | Automated dan Swagger |
| Token tidak tersedia | HTTP 401 | Automated dan Swagger |
| Token tidak valid | HTTP 401 | Automated dan Swagger |
| Authentication scheme salah | HTTP 401 | Automated |
| Bearer tanpa isi token | HTTP 401 | Automated |
| Server token belum dikonfigurasi | HTTP 503 | Automated |
| Kedua engine down dengan token valid | HTTP 200 | Automated |
| Root tanpa token | HTTP 200 | Automated dan Swagger |
| Unauthorized provider check | Tidak dijalankan | Automated |

Seluruh token yang ditampilkan dalam laporan dan
screenshot merupakan dummy token pengujian lokal.

Tidak ada kredensial production yang diperlukan
untuk pengujian autentikasi tersebut.

## 12. OpenAPI Verification

Spesifikasi OpenAPI telah diperbarui berdasarkan
implementasi aktual FastAPI.

| Endpoint | Method | Authentication |
| --- | --- | --- |
| `/` | GET | Public |
| `/predict-intent` | POST | AIServiceBearer |
| `/health` | GET | AIServiceBearer |

| Pemeriksaan | Status |
| --- | --- |
| Health endpoint registered | PASS |
| HealthResponse schema | PASS |
| HTTP 200 response | PASS |
| HTTP 401 response | PASS |
| HTTP 503 response | PASS |
| Bearer security scheme | PASS |
| Root endpoint remains public | PASS |

Spesifikasi tersedia pada:

[OpenAPI AI Service](../../openapi-ai-service.json)

## 13. Independent Reviewer Verification

Berdasarkan review ketua pada PR #43 terhadap
commit `1963990`, implementasi awal AI-08 berhasil
diuji ulang menggunakan environment macOS.

| Pemeriksaan | Hasil |
| --- | --- |
| Automated Testing | 124 passed |
| Ollama simulasi tidak tersedia | Static fallback berhasil |
| Ollama simulasi lambat | Timeout sesuai konfigurasi pengujian |
| Ollama simulasi tersedia | Generation melalui Ollama berhasil |
| Health Check Timeout | 3 detik |
| Cancellation Propagation | Sesuai |

Pengujian reviewer menggunakan server Ollama simulasi
untuk memverifikasi perilaku koneksi dan timeout.

Hasil tersebut berlaku untuk commit sebelum rebase
dan sebelum penambahan autentikasi C6.

Re-review terhadap revisi terbaru masih diperlukan.

## 14. Acceptance Criteria AI-08

| Acceptance Criteria | Status |
| --- | --- |
| String kosong menghasilkan HTTP 422 pada `/chat` | Pending |
| Gemini gagal dan Ollama memberikan jawaban | PASS pada pengujian service dan uji ulang |
| Kedua engine gagal dan static fallback tanpa crash | PASS pada pengujian service |
| Health check dengan token valid | PASS |
| Health check menolak token tidak valid | PASS |
| Root endpoint tetap terbuka | PASS |
| Combined full regression testing | 296/296 PASS |
| Combined endpoint smoke testing | 10/10 PASS |
| Combined OpenAPI consistency | MATCH |
| E13 and T09 artifact integrity | MATCH |
| Validator regression | 9/9 PASS |
| Failover regression | 28/28 PASS |
| AI-07 cross-branch compatibility | 6/6 PASS |
| AI-07 adapter regression | 25/25 PASS |
| Actual Swagger testing | 5/5 PASS |
| Integrasi failover ke `/chat` | Pending AI-06 dan AI-07 |
| Budget generation 20 detik end-to-end | Pending |
| Pengujian dengan proses Ollama dihentikan | Pending |
| Pengujian end-to-end bersama FS-12 | Pending |
| Finalisasi kontrak C6 | Agreed via WhatsApp; later confirmed by Fawwaz in PR #43 |
| CI dan final reviewer approval | Pending |

AI-08 belum memenuhi seluruh acceptance criteria
end-to-end pada tahap ini.

## 15. Keterbatasan

- Pengujian dilakukan pada environment lokal.
- Pengujian deployment production belum dilakukan.
- Concurrent request testing belum dilakukan.
- Percobaan awal failover Ollama mengalami timeout.
- Warm model testing terbatas pada lima percobaan.
- Automatic warm-up belum diimplementasikan.
- Status health check tidak menjamin generation berhasil.
- Health check tidak memeriksa seluruh komponen AI Service.
- Total budget generation 20 detik belum divalidasi
  melalui pipeline chatbot lengkap.
- Pengujian HTTP 503 autentikasi dilakukan melalui
  automated testing.
- Integrasi backend dan frontend aktual belum diverifikasi.
- Autentikasi C6 telah diimplementasikan dan diuji
  secara lokal. Kebijakan akses telah disepakati oleh
  Ulya (AI) dan Fawwaz (FS) melalui WhatsApp.
  Konfirmasi tertulis pada PR #43 telah diberikan
  oleh Fawwaz.
- Compatibility testing generation validator dengan AI-07
  menggunakan mock retrieval dan generation provider.
- Kebijakan propagasi unexpected validator exception
  masih memerlukan review bersama pengembang AI-07.

## 16. Tindak Lanjut

| Pekerjaan | PIC | Status |
| --- | --- | --- |
| Kesepakatan kebijakan akses C6 | Ulya dan Fawwaz | Completed via WhatsApp |
| Finalisasi dokumentasi C6 | Ulya | Completed |
| Konfirmasi C6 pada PR #43 | Fawwaz | Selesai |
| Generation validator | Ulya | Completed |
| AI-07 compatibility testing | Ulya | PASS |
| Validator contract review | Ulya dan Meiza | Pending |
| Integrasi Failover Service ke chatbot | Tim AI | Pending |
| Application timeout 20 detik pada pipeline chatbot | Tim AI | Pending |
| Verifikasi failover dengan Ollama dihentikan | Ulya dan Fawwaz | Pending |
| Acceptance testing bersama FS-12 | AI dan FS | Pending |
| Review AI | Meiza | Pending |
| Review FS | Fawwaz | Pending |
| Final Review | Ketua | Pending |
| Pencatatan pada monitoring QA tim | PIC terkait | Pending |

## 17. Kesimpulan

Implementasi komponen independen AI-08 telah berhasil
diverifikasi melalui automated testing, actual provider
testing, dan actual Swagger testing.

Hasil pengujian terbaru menunjukkan:

- Combined full regression testing: 296/296 PASS.
- Combined endpoint smoke testing: 10/10 PASS.
- Combined OpenAPI consistency: MATCH.
- E13 and T09 artifact integrity: MATCH.
- Validator regression: 9/9 PASS.
- Failover regression: 28/28 PASS.
- AI-07 cross-branch compatibility: 6/6 PASS.
- AI-07 adapter regression: 25/25 PASS.
- Health endpoint testing: 17/17 PASS.
- Actual Swagger testing: 5/5 PASS.
- Warm model testing: 5/5 PASS.
- Shared service authentication berhasil digunakan.
- Smoke test endpoint AI-05 tetap berhasil.
- OpenAPI telah diperbarui.
- Tidak terdapat kegagalan automated testing.

Mekanisme failover Gemini ke Ollama dan static fallback
tetap dipertahankan setelah sinkronisasi dengan AI-05.

Kebijakan C6 telah disepakati oleh Ulya (AI) dan Fawwaz
(FS) melalui koordinasi WhatsApp dan didokumentasikan
pada 14 Desember 2026.

Konfirmasi tertulis C6 telah diberikan oleh Fawwaz pada PR #43.
Implementasi independen AI-08 telah merged melalui PR #43.
Integrasi chatbot dan final acceptance testing tetap menjadi
tindak lanjut bersama tim.

## 18. Validator-aware Generation Verification

### 18.1. Testing Information

| Component | Value |
| --- | --- |
| Testing date | 14 December 2026 |
| Tester | Ulya Sara |
| Operating system | Windows |
| Python | 3.11.9 |
| pytest | 9.2.0 |
| AI-08 baseline | `582a8ee` |
| AI-07 snapshot | `89ffc4b` |
| Environment | Isolated Git worktree |
| Development method | RED–GREEN regression testing |

Pengujian dilakukan untuk memastikan generation failover
AI-08 mendukung grounding validator AI-07 tanpa mengubah
kontrak HTTP dan perilaku pemanggilan sebelumnya.

### 18.2. Regression Testing

| Verification | Passed | Failed |
| --- | ---: | ---: |
| Baseline full regression | 183 | 0 |
| RED validator testing | 0 | 9 (expected) |
| GREEN validator testing | 9 | 0 |
| Complete failover regression | 28 | 0 |
| Final full regression | 192 | 0 |

Final full regression selesai dalam 6.71 detik dengan
satu DeprecationWarning OpenTelemetry.

### 18.3. Validator Scenarios

| ID | Scenario | Result |
| --- | --- | --- |
| VAL-01 | Gemini candidate accepted | PASS |
| VAL-02 | Valid unavailable response | PASS |
| VAL-03 | Gemini rejected, Ollama accepted | PASS |
| VAL-04 | Both candidates rejected | PASS |
| VAL-05 | Skip validator for invalid provider output | PASS |
| VAL-06 | Non-callable validator rejected | PASS |
| VAL-07 | Cancellation propagation | PASS |
| VAL-08 | Unexpected validator exception propagation | PASS |
| VAL-09 | Gemini timeout and Ollama rejection | PASS |

Validator menerima kandidat ketika callback selesai tanpa
exception, termasuk ketika callback mengembalikan `None`.

`ValueError` memicu failover ke provider berikutnya.
Unexpected exceptions dan cancellation diteruskan ke caller.
Static fallback tidak diperiksa menggunakan grounding validator.

### 18.4. AI-07 Cross-branch Compatibility

Pengujian menggunakan grounding service, generation adapter,
RAG service, dan RAG provider asli AI-07 pada commit `89ffc4b`
serta revisi lokal Failover Service AI-08.

Pengujian dilakukan pada temporary workspace tanpa merge
antar-branch.

| ID | Scenario | Selected Engine | Result |
| --- | --- | --- | --- |
| INT-01 | Gemini grounded answer | Gemini | PASS |
| INT-02 | Gemini valid unavailable | Gemini | PASS |
| INT-03 | Gemini invalid JSON | Ollama | PASS |
| INT-04 | Gemini invalid evidence, Ollama unavailable | Ollama | PASS |
| INT-05 | Both candidates rejected | None (static fallback) | PASS |
| INT-06 | Gemini timeout, Ollama grounded answer | Ollama | PASS |

| Verification | Result |
| --- | --- |
| Cross-branch integration | 6/6 PASS |
| Complete adapter regression | 25/25 PASS |
| Temporary workspace cleanup | PASS |
| Post-integration full regression | 192/192 PASS |
| OpenAPI consistency | MATCH |
| Git whitespace check | PASS |

Adapter regression mencakup 19 existing tests AI-07 dan
enam integration tests tambahan. Pengujian sementara ini
tidak termasuk dalam 192 permanent regression tests AI-08.

### 18.5. Limitations and Conclusion

- Retrieval dan external generation menggunakan mock.
- Integrasi Gemini, Ollama, dan ChromaDB aktual pada pipeline
  RAG belum diuji secara end-to-end.
- Kebijakan unexpected validator exception masih memerlukan
  review bersama pengembang AI-07.
- Kontrak HTTP, konfigurasi timeout, model, dataset,
  dan dependency tidak berubah.

Generation validator berhasil melewati seluruh regression
tests dan compatibility testing AI-07 pada skenario yang diuji.

Final acceptance tetap menunggu integrasi `/chat`,
pengujian bersama FS-12, sinkronisasi repository,
CI, dan review tim.

## 19. Post-Rebase Combined Verification

### 19.1. Testing Information

| Component | Value |
| --- | --- |
| Testing date | 14 December 2026 |
| Tester | Ulya Sara |
| Operating system | Windows |
| Python | 3.11.9 |
| pytest | 9.2.0 |
| Upstream main | `5d66db6` |
| Synchronization commit | `5623270` |
| Previous validator checkpoint | `d40d620` |
| Post-rebase technical checkpoint | `9cccfb4` |

Konflik pada `system-design.md` dan `open-questions.md`
diselesaikan dengan mempertahankan keputusan C5 terbaru
dari main dan dokumentasi kesepakatan C6 melalui WhatsApp.

Production code dan regression tests validator tetap
identik dengan checkpoint sebelum rebase.

### 19.2. Combined Regression Results

| Verification | Result |
| --- | --- |
| Dependency consistency | PASS |
| Failover regression | 28/28 PASS |
| Combined full regression | 296/296 PASS |
| Test failures | 0 |
| Regression duration | 8.52 seconds |
| Warnings | 1 DeprecationWarning |
| Combined OpenAPI consistency | MATCH |
| Git whitespace check | PASS |

### 19.3. Combined Endpoint Smoke Testing

| ID | Scenario | Actual Result |
| --- | --- | --- |
| SM-01 | Public root endpoint | HTTP 200 PASS |
| SM-02 | Missing service token | HTTP 401 PASS |
| SM-03 | Invalid service token | HTTP 401 PASS |
| SM-04 | Authenticated health check | HTTP 200 PASS |
| SM-05 | Both generation engines down | HTTP 200 PASS |
| SM-06 | Actual E13 inference | PASS |
| SM-07 | Actual T09 inference | 2/2 PASS |
| SM-08 | Missing server token | HTTP 503 PASS |
| SM-09 | Swagger accessibility | PASS |
| SM-10 | Combined OpenAPI consistency | MATCH |

Result: 10/10 PASS.

### 19.4. Model and Runtime Verification

| Verification | Result |
| --- | --- |
| E13 inference | `cek_omzet`, confidence 0.9669 |
| T09 positive inference | `positif`, confidence 0.8157 |
| T09 negative inference | `negatif`, confidence 0.8797 |
| E13 SHA-256 | MATCH |
| T09 SHA-256 | MATCH |
| T09 sequential cache | 1 miss, 1 hit |
| Application lifespan cleanup | PASS |

Tidak dilakukan retraining, perubahan artefak model,
atau pengulangan official final test dataset.

### 19.5. Conclusion and Limitations

Sinkronisasi AI-08 dengan AI-05 dan AI-10 berhasil
melewati seluruh combined regression dan smoke tests
pada skenario yang diuji.

Pengujian menggunakan FastAPI TestClient, artefak E13
dan T09 asli, dummy service token, serta mock pemeriksaan
eksternal Gemini dan Ollama.

Hasil ini membuktikan kompatibilitas lokal pada lingkup
endpoint yang diuji, bukan acceptance testing deployment
atau pipeline `/chat` secara end-to-end.

Pada tahap pengujian ini, finalisasi PR masih memerlukan
CI terbaru dan re-review tim. Konfirmasi tertulis C6
kemudian telah diberikan oleh Fawwaz pada PR #43.

## 20. Ollama Structured Output and Runtime Integration

### 20.1. Testing Information

- Date: 19 December 2026.
- Integration base: `38a71fa87d564a964dff3d02eabe18908820cc33`.
- Upstream includes PR #85 and PR #91.
- Python 3.11.9 and pytest 9.2.0.
- Retriever: R3 BM25.
- Ollama model: `qwen3:4b-instruct`.
- Actual diagnostic runtime: Ollama 0.40.24.
- Production provider timeout: 8 seconds.

### 20.2. Automated Regression

| Verification | Result |
| --- | --- |
| Structured output targeted regression | 105/105 PASS |
| Structured output new tests | 14/14 PASS |
| Structured output full regression | 1685/1685 PASS |
| Authentication targeted regression | 169/169 PASS |
| Authentication new tests | 36/36 PASS |
| Authentication full regression | 1721/1721 PASS |
| Security targeted regression | 215/215 PASS |
| Security new tests | 46/46 PASS |
| Security full regression | 1767/1767 PASS |
| Latest upstream integrated regression | 1839/1839 PASS |

Latest integrated regression covered 58 test files,
with zero failures, errors, or skipped tests.

- pytest duration: 21.52 seconds.
- Runner wall duration: 21.78 seconds.
- Blocked network attempts: 0.
- Internal asynchronous socketpairs: 590.
- Fingerprinted inventory: 510 files, unchanged.

The runner removed inherited provider configuration,
used a Python socket-level network guard, and explicitly
loaded the AnyIO pytest plugin.

No actual provider inference was requested.
The network guard is not an operating-system firewall.

Two non-failing warnings were observed: an AnyIO
assertion rewrite warning caused by runner import order,
and a FastAPI/OpenTelemetry deprecation warning.

### 20.3. Actual Local Structured SOP Failover

| Verification | Result |
| --- | --- |
| Gemini failure | Simulated |
| Actual Gemini generation requests | 0 |
| Actual Ollama generation requests | 1 |
| CPU-only placement | Requested, not independently verified |
| Diagnostic timeout | 180 seconds |
| Production timeout retained | 8 seconds |
| Selected engine | Ollama |
| Response source | RAG |
| Static fallback used | No |
| Structured JSON | Accepted |
| Grounding validation | PASS |
| Retrieved chunks | SOP-005, SOP-001, SOP-003 |
| Actual failover wall time | 85.77 seconds |
| Production latency requirement | NOT MET |

The response described the fried chicken recording
workflow and corresponding freezer and cooked-display
stock changes.

A subsequent semantic review found the evaluated claims
supported by the SOP, with a minor omission concerning
immediate recording for each batch.

This is a single-case diagnostic, not an independent
human evaluation or comprehensive semantic benchmark.

The diagnostic timeout does not change the production
timeout contract.

### 20.4. Authenticated Tunnel and Health

| Verification | Result |
| --- | --- |
| Authenticated tunnel acceptance | 9/9 PASS |
| Local and remote health acceptance | 5/5 PASS |
| Health-only rate limit acceptance | 8/8 PASS |

The diagnostic tunnel used HTTPS and Basic Authentication.
A Host header compatibility issue was resolved through
the tunnel policy.

The health acceptance covered local access, valid remote
authentication, incorrect credentials, missing credentials,
and a nonexistent model.

Rate limiting used a capacity of three requests per
60 seconds on GET `/api/version`. The fourth valid
request received HTTP 429.

Remote generation was not authorized or tested.
Rate limit recovery, generation concurrency, payload
limits, and server-side cancellation remain unverified.

The tunnel transcript recorded the overall 9/9 result
but omitted individual case output. Individual results
were subsequently transcribed from terminal output.

### 20.5. Controlled Runtime

Controlled startup used process-scoped configuration
for loopback binding, disabled Vulkan discovery,
limited parallelism, loaded models and queue capacity,
and disabled cloud functionality.

| Verification | Result |
| --- | --- |
| Controlled startup | PASS |
| HTTP and model inventory | 4/4 PASS |
| Idle telemetry | 5/5 PASS |
| Full GPU inference stability | NOT VERIFIED |

Earlier GPU diagnostics included recovery, a minimal
GPU smoke test, and GPU discovery watchdog timeouts.

Successful startup and idle telemetry do not establish
sustained GPU inference stability.

The controlled runtime and tunnel were stopped before
final candidate integration.

### 20.6. Evidence References

These identifiers refer to locally retained engineering
evidence. Raw evidence is not included in this patch.

| Evidence | Filename |
| --- | --- |
| Security summary | `Ollama-security-final-summary-20261219-021123.json` |
| Local failover summary | `Ollama-local-failover-final-summary-20261219-022028.json` |
| Tunnel health summary | `Ollama-tunnel-health-final-summary-20261219-022639.json` |
| Rate limit summary | `Ollama-rate-limit-final-summary-20261219-024314.json` |
| Controlled runtime summary | `Ollama-controlled-runtime-final-summary-20261219-024931.json` |
| Integrated regression summary | `Ollama-integrated-regression-20261219-025700.json` |
| Integrated JUnit XML | `Ollama-integrated-regression-20261219-025700.xml` |

Integrated JUnit XML SHA-256:

```text
1a01c561fb06b28e7cdfdecb461fdff07934ab168827d3dfa72d3e33b2098ad6
```

Private credentials, actual tunnel URLs, and private
tunnel policies are intentionally excluded.

### 20.7. Acceptance and Remaining Limitations

| Acceptance area | Status |
| --- | --- |
| Structured output implementation | PASS |
| Authentication and URL validation regression | PASS |
| Latest upstream integrated regression | PASS |
| Actual local structured SOP functionality | PASS, single case |
| Actual local production latency | NOT MET |
| Authenticated remote health | PASS, diagnostic client |
| Remote generation | NOT VERIFIED |
| Full GPU inference stability | NOT VERIFIED |
| Render-to-Ollama integration | NOT VERIFIED |
| Production chatbot end-to-end | NOT VERIFIED |
| Generation security gateway | DEFERRED |
| Credential rotation | Requires confirmation |
| Production readiness | HOLD |

The results support implementation review but do not
establish production readiness.

Gemini remains the primary provider. Ollama remote
generation requires further security, latency, runtime
stability, credential rotation, and deployment acceptance.
