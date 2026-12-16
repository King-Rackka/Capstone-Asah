
# QA Report — AI-10 Sentiment API Integration

## 1. Informasi Pengujian

| Parameter | Keterangan |
| --- | --- |
| Project | Madani POS & Stok |
| Team | A26-CS177 |
| Task | AI-10 |
| Component | Sentiment API Integration |
| Tester | Meiza Zafira Angraini |
| Model Developer | Ulya Sara |
| Testing Date | 9–10 Desember 2026; default model path 14 Desember 2026 |
| Branch | `ai/AI-10-endpoint-sentiment` |
| Model | T09 |
| Implementation Checkpoint | `a193c58` |
| Testing Status | Regression, combined runtime, and default model path passed |
| Endpoint Pull Request | #44 — Draft |
| CI Status | PASS on 1f9af6c |
| Additional Model Findings | Documented; T09 retained as baseline (PR #41) |
| Official Model Integration | PASS on 1f9af6c |
| Overall Status | In Progress |

## 2. Tujuan Pengujian

AI-10 menyediakan model klasifikasi sentimen ulasan pelanggan
Madani Fried Chicken dengan dua kelas, yaitu positif dan negatif.

Sentiment API digunakan oleh backend untuk memperoleh label
sentimen dan confidence sebelum hasil analisis ditampilkan
pada dashboard owner.

Pengujian bertujuan memastikan:

- Validasi request dan response berjalan sesuai kontrak.
- Autentikasi backend-to-AI Service berjalan dengan benar.
- Model dapat dimuat dan digunakan untuk inference.
- Integritas artefak model diperiksa sebelum deserialisasi.
- Kegagalan model ditangani tanpa memberikan prediksi palsu.
- Endpoint sentimen kompatibel dengan implementasi AI-05.
- OpenAPI mendokumentasikan kedua endpoint AI Service.

## 3. Referensi

- [PRD AI-10](../../PRD.md).
- [System Design](../../system-design.md).
- [Intent Definition](../../intent-definition.md).
- [OpenAPI AI Service](../../openapi-ai-service.json).
- [AI Service Development Guidelines](../../../ai-service/AGENTS.md).
- PR #30 — Dataset sentimen DS-06.
- PR #40 — Intent Classification API AI-05.
- PR #41 — Pengembangan model sentimen T09.
- [QA Report AI-05](../AI-05/README.md).

## 4. Pembagian Pekerjaan

| Anggota | Tanggung Jawab |
| --- | --- |
| Ulya Sara | EDA, preprocessing, eksperimen, training, evaluasi, dan export model T09 |
| Meiza Zafira Angraini | Sentiment schema, inference service, model loader, autentikasi, endpoint, testing, dan dokumentasi |
| Full-Stack Team | Backend integration dan owner dashboard integration |

Keputusan integrasi C5 mengikuti koordinasi Ulya dan Fawwaz.

## 5. Implementation Checkpoints

| Commit | Description |
| --- | --- |
| `f9984c1` | Implementasi endpoint analisis sentimen |
| `56b953e` | Dokumentasi QA endpoint |
| `2ef3060` | Verifikasi serialisasi pipeline joblib |
| `9281e20` | Integrasi loader T09 dan SHA-256 verification |
| `4d01c52` | AI-05 merged ke upstream/main melalui PR #40 |
| `a193c58` | Sinkronisasi AI-10 dengan AI-05 dan shared authentication |

## 6. Testing Environment

| Component | Version / Configuration |
| --- | --- |
| Operating System | Windows |
| Python | 3.11.9 |
| FastAPI | 0.165.1 |
| Pydantic | 2.14.4 |
| Pytest | 9.2.0 |
| scikit-learn | 1.9.1 |
| numpy | 2.4.6 |
| pandas | 3.1.2 |
| joblib | 1.6.0 |
| HTTPX | 0.29.0 |
| Virtual Environment | `.venv` |
| Testing Environment | Local |
| Authentication | Dummy service token |

Pengujian menggunakan mock model, pipeline simulasi,
serta artefak asli T09 pada worktree review terpisah.

Jenis model dan environment pengujian dibedakan
pada masing-masing bagian laporan.

## 7. Model T09 Configuration

Model T09 merupakan hasil pengembangan dan evaluasi
oleh Ulya Sara melalui PR #41.

| Parameter | Specification |
| --- | --- |
| Model version | T09 |
| Artifact | `sentiment_model.joblib` |
| Feature extraction | Character TF-IDF |
| Analyzer | `char_wb` |
| N-gram range | (3, 5) |
| Classifier | Logistic Regression |
| Hyperparameter C | 5.0 |
| Maximum iterations | 2000 |
| Random state | 42 |
| Total features | 6787 |
| Artifact size | 67610 bytes |
| Classes | `negatif`, `positif` |
| External preprocessing | Not required |
| Confidence method | `predict_proba()` |
| Probability calibration | Not calibrated |

Official model SHA-256:

`41bf560c13aec6f4c2188207f60bb93f9f4fa83d2d1ea6abe28c48febe15be3d`

Configuration lock SHA-256:

`9b6037f2982c0640e4063ae5175ca9f21ec52ac7c1a3d5360326286f544224a6`

Model tidak dilatih ulang, tidak diekspor ulang,
dan tidak diubah selama integrasi endpoint.

## 8. Model Evaluation

Hasil berikut berasal dari evaluasi resmi model T09
oleh pengembang model dan telah diperiksa melalui
independent model review.

### 8.1. Dataset Distribution

| Split | Samples |
| --- | ---: |
| Training | 224 |
| Validation | 48 |
| Testing | 48 |
| Total | 320 |

### 8.2. Evaluation Results

| Metric | Training | Validation | Testing |
| --- | ---: | ---: | ---: |
| Accuracy | 100.00% | 91.67% | 87.50% |
| Macro-F1 | 100.00% | 91.65% | 87.48% |

### 8.3. Final Test Results

| Metric | Result |
| --- | ---: |
| Negative recall | 83.33% |
| Positive recall | 91.67% |
| Correct predictions | 42/48 |
| Incorrect predictions | 6/48 |

### 8.4. Confusion Matrix

Rows represent actual labels.
Columns represent predicted labels.

| Actual / Predicted | Negatif | Positif |
| --- | ---: | ---: |
| Negatif | 20 | 4 |
| Positif | 2 | 22 |

Final test tidak dijalankan ulang selama integrasi endpoint.

Hasil evaluasi model tidak boleh disamakan dengan hasil
automated testing API atau prediction agreement.

## 9. Independent Model Review

Independent review dilakukan oleh Meiza menggunakan
worktree terpisah pada commit model T09 `c84f1ba`.

| Verification | Result |
| --- | --- |
| Model fingerprint | MATCH |
| Configuration lock fingerprint | MATCH |
| Environment compatibility | MATCH |
| Independent model loading | PASS |
| Pipeline parameters | MATCH |
| Valid class labels | PASS |
| Probability shape | PASS |
| Probability range | PASS |
| Probability sum | PASS |
| Artifact fingerprint unchanged | PASS |

Model berhasil dimuat tanpa fitting ulang.

Preprocessing lowercase dan feature extraction
dilakukan melalui pipeline T09.

SentimentService hanya melakukan trimming input
sebelum meneruskan teks ke model.

## 10. Manual Model Inference Testing

### 10.1. Results

| Metric | Result |
| --- | ---: |
| Total samples | 10 |
| Correct predictions | 7 |
| Incorrect predictions | 3 |
| Positive samples correctly predicted | 4/4 |
| Negative samples correctly predicted | 3/6 |

### 10.2. Observed Misclassifications

| Review | Expected | Predicted | Confidence |
| --- | --- | --- | ---: |
| ga enak, pelayanannya lama bgt | negatif | positif | 70.96% |
| Ayamnya tidak enak sama sekali | negatif | positif | 80.15% |
| Harganya murah tapi ayamnya kurang matang | negatif | positif | 56.93% |

Temuan menunjukkan keterbatasan model dalam memahami
negasi, bahasa informal, dan ulasan dengan sentimen campuran.

Confidence model yang tinggi tidak menjamin prediksi benar.

Confidence belum dikalibrasi sebagai probabilitas
keberhasilan prediksi pada data baru.

Pengujian manual menggunakan sampel terbatas sehingga
hasil 7/10 bukan estimasi generalisasi model dan bukan
pengganti final test.

Tidak dilakukan tuning ulang berdasarkan pengujian ini.

## 11. Implementation Components

Seluruh path berikut relatif terhadap direktori `ai-service/`.

| Component | File |
| --- | --- |
| Request and response schema | `app/schemas/sentiment.py` |
| Sentiment inference | `app/services/sentiment_service.py` |
| Model loading and caching | `app/services/sentiment_model_loader.py` |
| Sentiment router | `app/routers/sentiment.py` |
| Shared authentication | `app/security.py` |
| Environment configuration | `app/config.py` |
| Application registration | `app/main.py` |

AI Service tidak mengakses database secara langsung.

Klasifikasi sentimen tidak membutuhkan Gemini API,
Ollama, atau ChromaDB.

## 12. API Contract

| Parameter | Specification |
| --- | --- |
| Method | POST |
| Endpoint | `/analyze-sentiment` |
| Content-Type | application/json |
| Authentication | Bearer AI_SERVICE_TOKEN |
| OpenAPI security scheme | AIServiceBearer |
| Request field | `text` |
| Text length | 1–2000 karakter setelah trim |
| Response label | `positif` atau `negatif` |
| Confidence | Float 0–1 |

### 12.1. Example Request

```json
{
  "text": "Ayamnya enak dan pelayanan ramah"
}
```

### 12.2. Example Response

```json
{
  "label": "positif",
  "confidence": 0.97
}
```

Response tersebut merupakan ilustrasi kontrak API,
bukan hasil inference aktual T09.

### 12.3. Request Validation

- Field `text` wajib tersedia.
- Input harus berupa string.
- Whitespace awal dan akhir dihapus.
- Panjang input setelah trim adalah 1–2000 karakter.
- Input kosong, null, angka, boolean, array, dan object
  ditolak.

### 12.4. Response Validation

- Label harus positif atau negatif.
- Confidence harus berada pada rentang 0–1.
- Confidence harus memiliki nilai finite.
- Confidence diperoleh dari probabilitas kelas hasil
  prediksi, berdasarkan urutan `classes_`.

## 13. Model Loader and Artifact Integrity

### 13.1. Loader Enhancement

| Component | Previous | Updated |
| --- | --- | --- |
| Artifact filename | `sentiment_classifier.joblib` | `sentiment_model.joblib` |
| SHA-256 verification | Not implemented | Implemented |
| Deserialization | File path | Verified bytes via BytesIO |
| Lazy loading | Available | Retained |
| Model caching | Available | Retained |
| Error handling | Available | Retained |

Model loader membaca artefak sebagai bytes,
memverifikasi SHA-256, kemudian melakukan
deserialisasi menggunakan `BytesIO`.

Bytes yang dimuat merupakan bytes yang sama
dengan bytes yang telah diverifikasi.

Checksum mismatch menyebabkan loading dibatalkan.

Verifikasi checksum tidak menggantikan kewajiban
menggunakan artefak model dari sumber tepercaya.

### 13.2. Loading and Caching

- Model dimuat ketika dibutuhkan oleh endpoint.
- Model yang berhasil dimuat disimpan dalam cache.
- Request berurutan menggunakan kembali model
  yang sudah tersedia dalam cache.
- Kegagalan loading tidak disimpan dalam cache.
- Loading dapat dicoba kembali ketika artefak tersedia
  dan valid.
- Tidak dilakukan fitting ulang saat inference.

Pengujian concurrent cold-start belum dilakukan.
Cache tidak dianggap sebagai jaminan single loading
pada seluruh kondisi concurrent requests.

### 13.3. Artifact Integrity Testing

| Scenario | Result |
| --- | --- |
| Official model filename | PASS |
| Official SHA-256 | PASS |
| Valid model loading | PASS |
| Model cache reuse | PASS |
| Single sequential model loading | PASS |
| Modified artifact rejected | PASS |
| Invalid artifact deserialization prevented | PASS |
| Checksum mismatch | HTTP 503 |
| Valid artifact recovery | HTTP 200 |
| Original artifact fingerprint | Unchanged |

Hasil pengujian berasal dari tahap persiapan integrasi
sebelum sinkronisasi AI-05.

Modified artifact testing menggunakan salinan sementara,
bukan perubahan terhadap artefak resmi T09.

## 14. Real Model Compatibility Testing

Pengujian kompatibilitas sebelumnya dilakukan dengan
artefak T09 asli pada worktree review terpisah
dan penyesuaian model path sementara.

| Verification | Result |
| --- | --- |
| Service label agreement | 10/10 |
| Service confidence agreement | 10/10 |
| Successful HTTP requests | 10/10 |
| HTTP label agreement | 10/10 |
| HTTP confidence agreement | 10/10 |
| Whitespace trimming | PASS |
| Invalid input validation | HTTP 422 |
| Missing or invalid token | HTTP 401 |
| Model unavailable | HTTP 503 |
| OpenAPI contract | PASS |
| Swagger accessibility | HTTP 200 |

Prediction agreement membuktikan konsistensi
output model dengan SentimentService dan API.

Agreement 10/10 bukan berarti akurasi klasifikasi 100%.

Pengujian artefak resmi pada branch ini dilakukan terpisah
pada 14 Desember 2026 (bagian 22).

## 15. AI-05 Integration

AI-05 telah merged ke upstream/main melalui PR #40.

Sinkronisasi AI-10 menghasilkan merge commit `a193c58`.

### 15.1. Conflict Resolution

| Component | Resolution |
| --- | --- |
| main.py | Registrasi intent dan sentiment router |
| security.py | Shared authentication AIServiceBearer |
| config.py | Satu konfigurasi AI_SERVICE_TOKEN |
| README.md | Dokumentasi kedua endpoint dipertahankan |
| system-design.md | Kontrak AI-05 dan AI-10 dipertahankan |

### 15.2. Application Lifecycle

| Model | Loading Strategy |
| --- | --- |
| E13 | FastAPI startup lifespan |
| T09 | Lazy loading dan cache |

Model E13 dimuat saat aplikasi startup.

Model T09 tidak diwajibkan tersedia pada startup
karena model loader dipanggil ketika endpoint sentimen
membutuhkan inference.

Desain tersebut memungkinkan endpoint intent tetap
berjalan ketika model sentimen belum tersedia.


Combined runtime testing berhasil memverifikasi
bahwa endpoint intent tetap menghasilkan HTTP 200
setelah endpoint sentimen mengembalikan HTTP 503
karena artefak T09 belum tersedia.

Setelah path sementara menuju artefak resmi T09
dikonfigurasi, kedua model berhasil digunakan
dalam satu FastAPI application.

Detail pengujian tersedia pada bagian 20.


### 15.3. Shared Authentication

Kedua endpoint menggunakan dependency
`require_service_token` yang sama.

Token server dibaca melalui environment variable
`AI_SERVICE_TOKEN`.

Perbandingan token menggunakan `compare_digest`.

OpenAPI menggunakan satu security scheme
bernama `AIServiceBearer`.

Implementasi mempertahankan pesan error autentikasi
AI-05 yang telah merged.

## 16. Automated Testing

### 16.1. Test Coverage

| Test File | Coverage |
| --- | --- |
| `test_sentiment_schema.py` | Request dan response validation |
| `test_sentiment_service.py` | Inference dan model output validation |
| `test_sentiment_model_loader.py` | Loading, integrity, cache, failure handling |
| `test_sentiment_endpoint.py` | HTTP endpoint dan OpenAPI |
| `test_security.py` | Shared bearer token authentication |
| `test_config.py` | Environment configuration |
| `test_intent_service.py` | Intent model regression |
| `test_predict_intent.py` | Intent endpoint regression |

### 16.2. Historical Regression Results

| Development Stage | Passed |
| --- | ---: |
| Initial Sentiment API | 158 |
| Additional joblib serialization test | 159 |
| T09 loader preparation | 163 |
| Post-AI-05 integration | 215 |

Angka 158, 159, dan 163 berasal dari dokumentasi
pengujian sebelum sinkronisasi AI-05.

Hasil terbaru yang diverifikasi adalah 215 passed.

Detail historis pengujian sebelum sinkronisasi
tersedia pada dokumentasi commit `9281e20`.

### 16.3. Post-Merge Regression Results

Tanggal pengujian: 10 Desember 2026.

| Test Suite | Passed | Failed | Duration |
| --- | ---: | ---: | ---: |
| Authentication and Configuration | 19 | 0 | 0.56 seconds |
| AI-05 Intent Classification | 46 | 0 | 3.60 seconds |
| AI-10 Sentiment Analysis | 97 | 0 | 3.62 seconds |
| Full AI Service Regression | 215 | 0 | 9.67 seconds |

Full regression testing:

```text
215 passed, 1 warning in 9.67s
```

Full regression mencakup suite pengujian terfokus
dan pengujian AI Service lainnya.

Jumlah suite terfokus tidak dijumlahkan kembali
dengan full regression.

Warning merupakan DeprecationWarning OpenTelemetry
dari dependency FastAPI.

Tidak terdapat automated test yang gagal.

### 16.4. How to Run Tests

Jalankan dari direktori `ai-service/`:

```powershell
python -m pytest tests/ -q
```

Pengujian terfokus:

```powershell
python -m pytest tests/test_config.py tests/test_security.py -q

python -m pytest tests/test_intent_service.py tests/test_predict_intent.py -q

python -m pytest tests/test_sentiment_schema.py tests/test_sentiment_service.py tests/test_sentiment_model_loader.py tests/test_sentiment_endpoint.py -q
```

Automated testing sentimen menggunakan mock model,
mock loading, pipeline pengujian, dan direktori sementara.

Hasil automated testing tidak merepresentasikan
accuracy atau F1-score model sentimen asli.

Durasi test suite bukan latency inference model.

## 17. Manual Swagger Testing

Pengujian awal dilakukan pada 9 Desember 2026.

Swagger UI:

`http://127.0.0.1:8000/docs`

| ID | Scenario | Expected | Actual | Status |
| --- | --- | --- | --- | --- |
| SW-01 | Endpoint availability | Available | Available | PASS |
| SW-02 | Request without token | 401 | 401 | PASS |
| SW-03 | Bearer authorization | Authorized | Authorized | PASS |
| SW-04 | Empty string | 422 | 422 | PASS |
| SW-05 | Whitespace-only input | 422 | 422 | PASS |
| SW-06 | Numeric input | 422 | 422 | PASS |
| SW-07 | Valid request with unavailable model | 503 | 503 | PASS |

Result: 7/7 checks passed.

HTTP 503 merupakan hasil yang diharapkan pada
pengujian awal karena artefak T09 belum tersedia.

Setelah artefak resmi tersedia, endpoint diuji ulang lewat HTTP
pada 14 Desember 2026 (bagian 22). Pemeriksaan manual lewat
Swagger UI tidak diulang.

## 18. Error Handling Verification

| HTTP Status | Condition | Verification |
| --- | --- | --- |
| 200 | Successful classification | PASS using test model |
| 401 | Missing or invalid request token | PASS |
| 422 | Invalid request | PASS |
| 500 | Inference failure or invalid output | PASS using test model |
| 503 | Model or server authentication unavailable | PASS |

Endpoint tidak memberikan label atau confidence
buatan ketika model gagal melakukan klasifikasi.

Pemetaan HTTP 500 dan 503 perlu diselaraskan
dengan mekanisme error handling backend.

## 19. OpenAPI Verification

Spesifikasi OpenAPI dihasilkan dari `app.openapi()`
dan disimpan pada:

[docs/openapi-ai-service.json](../../openapi-ai-service.json)

### 19.1. Registered Endpoints

| Method | Path | Authentication |
| --- | --- | --- |
| GET | `/` | None |
| POST | `/predict-intent` | AIServiceBearer |
| POST | `/analyze-sentiment` | AIServiceBearer |

### 19.2. Verification Results

| Verification | Status |
| --- | --- |
| FastAPI application import | PASS |
| Intent router registration | PASS |
| Sentiment router registration | PASS |
| Shared authentication scheme | PASS |
| Committed OpenAPI paths | PASS |
| Intent security declaration | PASS |
| Sentiment security declaration | PASS |

Output:

```text
SHARED AUTHENTICATION: PASSED
FASTAPI INTEGRATION: PASSED
COMMITTED OPENAPI: PASSED
```

Verifikasi tersebut memastikan registrasi endpoint
dan deklarasi autentikasi pada OpenAPI.


Kesesuaian committed OpenAPI dengan app.openapi()
juga berhasil diverifikasi pada combined runtime
testing yang didokumentasikan pada bagian 20.

Spesifikasi OpenAPI konsisten dengan aplikasi
yang menjalankan kedua endpoint.



## 20. Combined API Runtime Verification

### 20.1. Testing Configuration

Tanggal pengujian: 10 Desember 2026.

Pengujian dilakukan menggunakan FastAPI TestClient
pada branch `ai/AI-10-endpoint-sentiment`.

Model E13 menggunakan default model path, sedangkan
model T09 menggunakan path sementara menuju worktree
review PR #41 pada commit `c84f1ba`.

Kedua model menggunakan artefak asli tanpa mock
inference dan tanpa retraining.

| Parameter | Configuration |
| --- | --- |
| Intent model | E13 |
| Sentiment model | T09 |
| E13 model path | Default path |
| T09 model path | Temporary review worktree path |
| Model review commit | `c84f1ba` |
| Authentication | Dummy integration token |
| HTTP client | FastAPI TestClient |
| Inference | Real models |
| Model retraining | No |
| Final test accessed | No |

### 20.2. Combined Runtime Results

| Verification | Result |
| --- | --- |
| E13 fingerprint | MATCH |
| T09 fingerprint | MATCH |
| Committed OpenAPI matches application | PASS |
| Root endpoint | HTTP 200 |
| E13 inference | HTTP 200 |
| Missing T09 handling | HTTP 503 |
| E13 inference after T09 failure | PASS |
| Intent HTTP inference | 4/4 |
| Intent manual correctness | 4/4 |
| Sentiment HTTP inference | 8/8 |
| Sentiment model/API agreement | 8/8 |
| Shared authentication | PASS |
| Invalid input validation | PASS |
| Application lifecycle cleanup | PASS |

### 20.3. Intent Inference Results

| Input | Expected | Predicted | Confidence |
| --- | --- | --- | ---: |
| Berapa omzet toko hari ini? | cek_omzet | cek_omzet | 96.69% |
| Berapa stok potongan ayam sekarang? | cek_stok_potongan | cek_stok_potongan | 73.31% |
| Bagaimana SOP membersihkan dapur? | tanya_sop | tanya_sop | 96.55% |
| Stok ayam di freezer tidak sesuai catatan | keluhan | keluhan | 88.02% |

Seluruh empat contoh intent menghasilkan HTTP 200
dan label sesuai ekspektasi manual.

Hasil tersebut menunjukkan bahwa integrasi endpoint
sentimen tidak mengganggu inference E13 pada
skenario yang diuji.

Pengujian ini merupakan smoke testing, bukan
estimasi akurasi independen model E13.

### 20.4. Sentiment Inference Results

| Input | Manual Expected | Model Prediction | API Prediction | Confidence |
| --- | --- | --- | --- | ---: |
| Ayamnya enak dan pelayanan ramah | positif | positif | positif | 86.85% |
| Pelayanannya buruk dan sangat lama | negatif | positif | positif | 78.59% |
| Ayamnya renyah dan gurih | positif | positif | positif | 91.48% |
| Pesanan saya dingin dan tidak lengkap | negatif | positif | positif | 62.99% |
| ga enak, pelayanannya lama bgt | negatif | positif | positif | 70.96% |
| Ayamnya tidak enak sama sekali | negatif | positif | positif | 80.15% |
| Harganya murah tapi ayamnya kurang matang | negatif | positif | positif | 56.93% |
| Pelayanan sangat memuaskan | positif | positif | positif | 83.04% |

Seluruh request menghasilkan HTTP 200.

Label dan confidence API konsisten dengan direct
model inference pada seluruh delapan contoh.

Expected label ditentukan berdasarkan interpretasi
manual terhadap isi ulasan, bukan label dataset resmi.

Ulasan campuran mengenai harga murah dan ayam kurang
matang dinilai negatif karena terdapat keluhan
terhadap kualitas makanan.

### 20.5. Additional Model Error Analysis

| Metric | Result |
| --- | ---: |
| Total manual samples | 8 |
| Expected positive samples | 3 |
| Expected negative samples | 5 |
| Predicted positive samples | 8 |
| Predicted negative samples | 0 |
| Correct manual predictions | 3/8 |
| Incorrect manual predictions | 5/8 |
| Manual correctness | 37.50% |
| Positive recall on manual samples | 100% |
| Negative recall on manual samples | 0% |
| Model/API agreement | 100% |

Confusion matrix berdasarkan penilaian manual:

| Actual / Predicted | Negatif | Positif |
| --- | ---: | ---: |
| Negatif | 0 | 5 |
| Positif | 0 | 3 |

Seluruh contoh diprediksi positif oleh T09,
termasuk lima contoh yang dinilai negatif.

Temuan menunjukkan keterbatasan model terhadap
contoh ulasan negatif, negasi, bahasa informal,
dan sentimen campuran pada pengujian ini.

Konsistensi direct prediction dan API menunjukkan
bahwa kesalahan klasifikasi tersebut berasal dari
output classifier, bukan perbedaan output endpoint.

Penyebab spesifik kesalahan klasifikasi belum
ditetapkan dan memerlukan analisis lebih lanjut.

Kesalahan klasifikasi ulasan negatif menjadi positif
berpotensi menyebabkan interpretasi kepuasan
pelanggan yang terlalu optimistis pada dashboard
owner.

Hasil ini tidak menggantikan final test resmi
T09 dengan macro-F1 sebesar 87.48%.

Manual samples bersifat terbatas, mencakup contoh
yang telah digunakan pada review sebelumnya,
dan tidak representatif terhadap populasi ulasan.

Pengujian ini tidak membuktikan bahwa T09 selalu
memprediksi positif pada seluruh input.

Temuan perlu dibahas bersama pengembang model
melalui PR #41 sebelum finalisasi AI-10.

Tidak dilakukan tuning, retraining, atau perubahan
aturan klasifikasi berdasarkan hasil pengujian ini.

### 20.6. Model Cache Verification

| Parameter | Result |
| --- | ---: |
| Cache hits | 7 |
| Cache misses | 1 |
| Cache maximum size | 1 |
| Cached service instances | 1 |

Model T09 berhasil dimuat satu kali pada rangkaian
delapan request berurutan.

Tujuh request berikutnya menggunakan cached service.

Hasil tersebut belum membuktikan perilaku cache
pada concurrent cold-start requests.

### 20.7. Failure Isolation Verification

| Scenario | Expected | Actual | Status |
| --- | --- | --- | --- |
| Root endpoint available | HTTP 200 | HTTP 200 | PASS |
| E13 inference before T09 failure | HTTP 200 | HTTP 200 | PASS |
| T09 artifact unavailable | HTTP 503 | HTTP 503 | PASS |
| E13 inference after T09 failure | HTTP 200 | HTTP 200 | PASS |
| T09 inference after valid model path configured | HTTP 200 | HTTP 200 | PASS |

Ketidaktersediaan artefak T09 tidak menghentikan
FastAPI application selama artefak E13 tersedia
dan valid.

Endpoint intent tetap menghasilkan response yang
konsisten sebelum dan setelah kegagalan loading
model sentimen.

Setelah path sementara menuju artefak T09 yang valid
dikonfigurasi, endpoint sentimen berhasil melakukan
inference.

### 20.8. Shared Authentication Verification

| Endpoint | Missing Token | Invalid Token | Invalid Input |
| --- | --- | --- | --- |
| `/predict-intent` | HTTP 401 | HTTP 401 | HTTP 422 |
| `/analyze-sentiment` | HTTP 401 | HTTP 401 | HTTP 422 |

Kedua endpoint berhasil menggunakan shared
authentication AIServiceBearer.

Request tanpa token atau dengan token tidak valid
ditolak sebelum inference.

Input whitespace-only ditolak melalui request
validation.

### 20.9. Post-Testing Integrity Verification

| Verification | Result |
| --- | --- |
| E13 fingerprint unchanged | YES |
| T09 fingerprint unchanged | YES |
| Default model path restored | YES |
| Production source modified | NO |
| Model retraining performed | NO |
| Final test accessed | NO |
| Application lifecycle cleanup | PASS |

Final output:

```text
COMBINED REAL MODEL VERIFICATION: PASSED
```

Combined runtime testing berhasil membuktikan
kompatibilitas teknis kedua model dalam satu
FastAPI application pada skenario yang diuji.

Keberhasilan integrasi teknis tidak menghilangkan
keterbatasan kualitas klasifikasi model T09.

Pengujian ini memakai temporary model path. Integrasi melalui
default model path diverifikasi setelah PR #41 merge (bagian 22).


## 21. Backend Integration and Decision C5

Alur integrasi sinkron berdasarkan koordinasi C5
Ulya dan Fawwaz pada 10 Desember 2026:

1. Kasir mengirim ulasan melalui frontend.
2. Backend menyimpan review ke database.
3. Backend memanggil `/analyze-sentiment`.
4. AI Service mengembalikan label dan confidence.
5. Backend memperbarui sentiment dan confidence
   pada review yang sama jika analisis berhasil.
6. Dashboard owner dapat menampilkan hasil untuk
   kebutuhan integrasi dan demonstrasi.

Apabila AI gagal, review tetap tersimpan dengan `sentiment = null` dan `confidence = null`, disertai `analisis_gagal`.

Frontend menampilkan pesan "Gagal memuat".

| Decision | Status |
| --- | --- |
| Save review before AI inference | Agreed in C5 coordination |
| Synchronous or asynchronous processing | Synchronous |
| Sentiment update mechanism | Update the same review |
| Retry mechanism | Separate FS follow-up; pending decision |
| Backend error mapping | Documented; empty text mapped to `VALIDATION_ERROR` verified locally |
| Owner dashboard integration | PENDING |

Keputusan C5 mengikuti koordinasi Ulya dan Fawwaz pada 10 Desember 2026.

Fawwaz mengonfirmasi C5 secara tertulis pada review PR #41 tanggal 13 Desember 2026.

Pengiriman ulang melalui POST /reviews dapat membuat record review baru. Retry menggunakan ID review yang sama dan pencegahan duplikasi merupakan tindak lanjut Full Stack, bukan perubahan kontrak endpoint AI-10.

AI Service tidak melakukan penyimpanan review
atau pembaruan database secara langsung.

## 22. Official Model Integration

PR #41 sudah merge ke `main` pada 13 Desember 2026, sehingga
artefak T09 resmi tersedia di `ai-service/models/`.

Verifikasi dilakukan oleh Abdur Rachman pada 14 Desember 2026
terhadap commit `1f9af6c` (macOS, Python 3.11, uvicorn lokal,
default model path). Ulya melakukan independent review terpisah
pada commit yang sama (Windows, Python 3.11.9): technical review PASS.

| Verification | Status |
| --- | --- |
| Official T09 model artifact in upstream | PASS |
| Official artifact fingerprint on integration branch | PASS (`41bf560c…15be3d`) |
| Official loader using default path | PASS |
| Real positive sentiment inference | PASS |
| Real negative sentiment inference | PASS |
| Real model HTTP 200 response | PASS |
| E13 and T09 on one server, default path | PASS |
| Invalid input (empty, 2001 characters, non-text, malformed JSON) | HTTP 422 |
| Missing or invalid token | HTTP 401 |
| Backend `aiClient.ts` call to the endpoint | PASS |
| Full regression | 215 passed |
| OpenAPI matches application | PASS |
| First request latency (includes model loading) | 18 ms |
| Warm latency, 50 local requests | Median 0.9 ms, p95 1.1 ms |
| Manual Swagger UI run with official model | Not repeated; endpoint tested over HTTP |

Latency di atas hanya pengukuran lokal, bukan performa deployment.

Dari delapan contoh manual baru pada pengujian ini, enam
diklasifikasikan benar. Dua contoh negatif diprediksi positif:
"Rasanya tidak enak" dan "Pesanan saya salah dan tidak diganti".
Ini sesuai keterbatasan T09 pada negasi dan bukan evaluasi resmi model.

Independent model compatibility sebelumnya
telah berhasil pada worktree terpisah.

Integrasi resmi tidak membutuhkan retraining
atau pengulangan final test model T09.

## 23. PRD Acceptance Criteria

| Acceptance Criteria | Status |
| --- | --- |
| Model sentiment classification dua kelas | Merged (PR #41) |
| Endpoint POST /analyze-sentiment | Implemented |
| F1-score data uji terdokumentasi | Completed in branch documentation |
| Official model endpoint integration | PASS on 1f9af6c |
| Sentiment result displayed on owner dashboard | PENDING |

AI-10 belum dianggap selesai secara keseluruhan
sebelum hasil integrasi backend dan dashboard
owner berhasil diverifikasi.


## 24. Limitations

- Evaluasi final T09 menghasilkan macro-F1 87.48%.
- Negative recall pada final test lebih rendah
  daripada positive recall.
- Model masih mengalami kesalahan pada negasi,
  bahasa informal, dan ulasan dengan sentimen campuran.
- Confidence model belum dikalibrasi.
- Independent manual inference testing sebelumnya
  menggunakan 10 sampel dan menghasilkan 7/10
  prediksi sesuai ekspektasi manual.
- Combined runtime testing menghasilkan 8/8
  model/API agreement.
- Seluruh delapan contoh sentimen pada combined
  runtime testing diprediksi positif oleh T09.
- Lima contoh yang dinilai negatif secara manual
  tidak berhasil diklasifikasikan sebagai negatif.
- Manual correctness pada delapan contoh adalah
  37.50%, dengan negative recall 0%.
- Manual samples bersifat terbatas, sebagian telah
  digunakan pada review sebelumnya, dan bukan
  pengujian independen yang representatif.
- Prediction agreement bukan pengukuran akurasi.
- Automated API testing bukan evaluasi kualitas model.
- Kesalahan klasifikasi ulasan negatif menjadi positif
  berpotensi memengaruhi interpretasi kepuasan
  pelanggan pada dashboard owner.
- Temuan klasifikasi negatif telah didokumentasikan dalam review PR #41. T09 dipertahankan sebagai baseline sesuai keputusan ketua/DS.
- Label sentimen pada dashboard owner belum boleh digunakan sebagai dasar keputusan operasional.
- Perbaikan model melalui T10 menjadi tugas terpisah bersama AI dan Data Science.
- Pengujian kompatibilitas 10 Desember 2026 menggunakan worktree
  terpisah dan model path sementara. Default model path
  diverifikasi pada 14 Desember 2026.
- Concurrent request testing belum dilakukan.
- Sequential cache testing belum membuktikan
  single loading pada concurrent cold-start requests.
- Latency inference model asli baru diukur secara lokal.
- Pengujian deployment belum dilakukan.
- Backend dan dashboard owner belum diuji end-to-end.
- Mekanisme sinkron C5 telah disepakati. Fawwaz mengonfirmasi C5 secara tertulis pada review PR #41 tanggal 13 Desember 2026.



## 25. Integration Readiness

| Component | Status |
| --- | --- |
| Sentiment model development | Merged (PR #41) |
| Independent model review | PASS |
| Sentiment schema | Completed |
| Sentiment service | Completed |
| Model loader and SHA-256 verification | Implemented |
| Sentiment endpoint | Implemented |
| AI-05 synchronization | Completed |
| Shared authentication | PASS |
| Full regression testing | 215 passed |
| Committed OpenAPI verification | PASS |
| OpenAPI matches application | PASS |
| GitHub Actions CI | PASS on 1f9af6c |
| Combined API runtime verification | PASS using temporary T09 path |
| E13 manual correctness | 4/4 |
| T09 successful HTTP inference | 8/8 |
| T09 model/API prediction agreement | 8/8 |
| Additional manual sentiment correctness | 3/8 |
| Negative sentiment classification findings | Documented; baseline restriction established |
| T09 operational decision support | Restricted |
| T10 development | Separate AI and DS task |
| Sequential model cache verification | PASS |
| Missing model failure isolation | PASS |
| Model artifact integrity | PASS |
| Application lifecycle cleanup | PASS |
| Official T09 artifact integration | PASS on 1f9af6c |
| Final endpoint testing (HTTP) | PASS; manual Swagger UI run not repeated |
| Latency testing | Local only; deployment pending |
| C5 decision | Synchronous; confirmed by FS (13 Dec 2026) |
| Retry and duplicate prevention | Separate FS follow-up |
| Backend integration | `aiClient.ts` call verified locally; review storage E2E pending |
| Owner dashboard integration | PENDING |
| Endpoint Pull Request | Draft PR #44 |
| Final independent review | Technical review PASS (Ulya, 1f9af6c); formal approval pending |
| Pull Request merge | PENDING |



## 26. Conclusion

Implementasi Sentiment API AI-10 telah berhasil
disinkronisasi dengan Intent Classification API AI-05.

Kedua endpoint menggunakan satu FastAPI application
dan shared authentication AIServiceBearer.

Post-merge regression testing menghasilkan
215 passed, 0 failed, dan 1 DeprecationWarning.

GitHub Actions pada PR #44 berhasil melewati
job ai-service dan CI lulus pada commit `b5d94f1` dan `1f9af6c`.

Committed OpenAPI berhasil diverifikasi dan sesuai
dengan spesifikasi aplikasi.

Combined runtime testing menghasilkan:

- E13 HTTP inference 4/4.
- E13 manual correctness 4/4.
- T09 HTTP inference 8/8.
- T09 model/API agreement 8/8.
- Sequential model cache verification PASS.
- Missing model failure isolation PASS.
- Shared authentication verification PASS.
- Application lifecycle cleanup PASS.
- Model artifact integrity PASS.

Evaluasi resmi T09 menghasilkan accuracy 87.50%
dan macro-F1 87.48% pada final test.

Namun, seluruh delapan contoh ulasan pada combined
runtime testing diprediksi positif oleh T09.

Lima contoh yang dinilai negatif secara manual
tidak berhasil diklasifikasikan sebagai negatif.

Manual correctness pada contoh tersebut adalah
3/8 atau 37.50%.

Negative recall pada contoh manual adalah 0/5.

Temuan tersebut ditindaklanjuti melalui T10 sebagai
tugas terpisah dan tidak disamakan dengan kegagalan
integrasi endpoint.

Pengujian manual tidak menggantikan final test
resmi model T09.

Model E13 dan T09 tidak dilatih ulang atau diubah
selama proses integrasi.

Integrasi artefak resmi T09 melalui default model path
sudah diverifikasi pada 14 Desember 2026. Penyelesaian AI-10
masih memerlukan pengujian backend sampai dashboard owner
dan persetujuan review tim.

Status AI-10: In Progress — Draft PR #44.

## 27. Review Revision Verification

Revisi ini menindaklanjuti hasil independent review
Abdur Rachman pada PR #44.

Revision baseline: `dab6069`.

### 27.1. Source Scope Correction

| File | Revision |
| --- | --- |
| `app/config.py` | Restored to AI-05 source |
| `app/main.py` | Restored lifespan docstring and formatting |
| `app/security.py` | Restored authentication docstrings |

Sentiment router tetap terdaftar pada aplikasi.

Validasi Bearer scheme tetap dipertahankan.

Functional AST comparison sebelum dan sesudah
source scope correction: MATCH untuk ketiga file.

Model loader, sentiment schema, sentiment inference,
dan sentiment endpoint tidak diubah.

Confidence tetap menggunakan probabilitas asli
kelas hasil prediksi. Pembulatan empat desimal
tidak diterapkan karena merupakan catatan opsional.

### 27.2. Regression After Source Scope Correction

| Test group | Passed | Failed | Duration |
| --- | ---: | ---: | ---: |
| Baseline full regression | 215 | 0 | 9.08 s |
| Focused regression | 79 | 0 | 6.08 s |
| Full regression after correction | 215 | 0 | 7.23 s |

Environment: Windows, Python 3.11.9.

Setiap pengujian menghasilkan satu OpenTelemetry
dependency deprecation warning.

Focused tests mencakup configuration, security,
application setup, intent endpoint, dan sentiment endpoint.

Focused tests merupakan bagian dari full regression.

### 27.3. API Contract Documentation

Autentikasi HTTP 401 dan 503 mengikuti keputusan
kontrak AI-05 bersama Raditya pada PR #40.

Respons tersebut dipetakan oleh backend menjadi
HTTP 502 AI_ERROR sesuai kontrak antar-service.

HTTP 503 AI_UNAVAILABLE pada backend digunakan
apabila AI Service tidak dapat dihubungi atau timeout.

Dokumentasi model loader diperbarui untuk membedakan
mock testing, real model testing dengan temporary path,
dan integrasi resmi melalui default model path.

Tidak ada perubahan request atau response endpoint.

### 27.4. C5 Coordination

C5 mengikuti mekanisme analisis sentimen sinkron.

Backend menyimpan review sebelum inference dan
memperbarui sentiment serta confidence pada review
yang sama apabila inference berhasil.

Jika inference gagal, review tetap tersimpan,
sentiment dan confidence bernilai null, serta
disertai analisis_gagal.

Frontend menampilkan pesan gagal memuat.

Fawwaz mengonfirmasi C5 secara tertulis pada review PR #41 tanggal 13 Desember 2026.

Retry menggunakan review ID yang sama dan
pencegahan duplikasi merupakan tindak lanjut FS.

### 27.5. T09 Baseline and Operational Restriction

Berdasarkan keputusan ketua/DS pada PR #41,
T09 dipertahankan sebagai baseline integrasi.

| Metric | Official final test | Manual diagnostic |
| --- | ---: | ---: |
| Samples | 48 | 8 |
| Accuracy | 87.50% | 37.50% |
| Macro-F1 | 87.48% | Not reported |
| Negative recall | 83.33% | 0/5 |
| Positive recall | 91.67% | 3/3 |

Hasil diagnostic testing tidak menggantikan hasil
final test resmi dan bukan estimasi generalisasi
yang representatif.

Label sentimen pada dashboard owner belum boleh
digunakan sebagai dasar keputusan operasional.

Confidence belum dikalibrasi.

Perbaikan kualitas model dilanjutkan melalui T10
sebagai tugas terpisah bersama AI dan Data Science.

T10 menggunakan train dan development data untuk
pemilihan kandidat, configuration lock, dan fresh
independent test set untuk final evaluation.

Tidak dilakukan retraining, retuning, atau pengulangan
final test model T09.

### 27.6. Review Revision Status

| Activity | Status |
| --- | --- |
| Source scope correction | Completed |
| Functional AST verification | PASS |
| Focused regression | 79 passed |
| Full regression | 215 passed |
| HTTP error attribution | Updated |
| Real model loader documentation | Updated |
| C5 endpoint documentation | Updated |
| Written FS confirmation | Completed (Fawwaz, PR #41, 13 Dec 2026) |
| T09 usage restriction | Documented |
| T10 follow-up | Documented |
| Official T09 integration | PASS on 1f9af6c |
| Default model path verification | PASS on 1f9af6c |
| Final OpenAPI verification | PASS on 1f9af6c |
| Final endpoint testing (HTTP) | PASS; manual Swagger UI run not repeated |
| Latency testing | Local only; deployment pending |
| Backend and dashboard E2E | Pending |
| Final independent review | Technical review PASS (Ulya); formal approval pending |

Riwayat pengujian sebelumnya dipertahankan.

Status di atas diperbarui pada 14 Desember 2026 setelah
artefak model T09 dari upstream/main masuk ke branch ini.

AI-10 belum dinyatakan selesai secara keseluruhan.
