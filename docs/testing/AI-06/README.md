
# QA Report — AI-06 Routing Intent

## 1. Informasi Pengujian

| Parameter | Keterangan |
| --- | --- |
| Project | Madani POS & Stok |
| Team | A26-CS177 |
| Task | AI-06 |
| Priority | Wajib |
| AI Engineer | Meiza Zafira Angraini |
| Collaborator | Ulya |
| Testing Date | 10 Desember 2026 |
| Branch | `ai/AI-06-routing-intent` |
| Base Commit | `4d01c52` |
| Operating System | Windows |
| Python | 3.11.9 |
| Pytest | 9.2.0 |
| Overall Status | In Progress |

## 2. Tujuan

AI-06 bertujuan mengintegrasikan klasifikasi intent,
guardrail, dan routing chatbot Madani Fried Chicken.

Routing mencakup empat intent resmi:

- cek_stok_potongan
- cek_omzet
- tanya_sop
- keluhan

Pesan di luar cakupan ditangani melalui guardrail
sebagai out_of_scope, bukan sebagai kelas kelima
pada model classifier.

Dokumentasi tahap ini berfokus pada implementasi
Classification Service dan SOP Connector oleh Meiza.

## 3. Referensi

- [PRD](../../PRD.md)
- [System Design](../../system-design.md)
- [Intent Definition](../../intent-definition.md)
- [API Contract](../../api-contract.md)
- [Open Questions](../../open-questions.md)
- [AI Service README](../../../ai-service/README.md)

## 4. Pembagian Pekerjaan

| Component | PIC |
| --- | --- |
| Classification Service | Meiza |
| E13 classifier integration | Meiza |
| Guardrail dependency injection | Meiza |
| Out-of-scope routing decision | Meiza |
| Confidence validation | Meiza |
| SOP Connector | Meiza |
| Endpoint POST /chat | Ulya |
| Chat request and response schema | Ulya |
| Stock routing | Ulya |
| Revenue routing | Ulya |
| Complaint routing | Ulya |
| Final routing integration | Meiza dan Ulya |

Integrasi chatbot ke website melalui AI-11 dan
FS-10 dilakukan oleh Meiza bersama Raditya.

## 5. Implementation Scope

### 5.1. New Production Files

| File | Function |
| --- | --- |
| `app/services/classification_service.py` | Integrasi classifier dan guardrail |
| `app/services/sop_service.py` | Penghubung routing SOP ke RAG |

### 5.2. New Test Files

| File | Total Tests |
| --- | ---: |
| `tests/test_classification_integration.py` | 40 |
| `tests/test_sop_integration.py` | 22 |
| Total | 62 |

## 6. Classification Service

Classification Service menggunakan IntentService
E13 yang telah tersedia dari AI-05.

Model tidak dimuat ulang oleh Classification Service.

Classifier dan guardrail diberikan melalui
dependency injection.

Interface:

```python
service = ClassificationService(
    intent_service=intent_service,
    guardrail_service=guardrail_service,
)

result = service.classify(
    text=text,
    product_names=product_names,
)
```

### 6.1. Classification Result

| Field | Type | Description |
| --- | --- | --- |
| predicted_intent | str | Original E13 prediction |
| confidence | float | Original classifier confidence |
| accepted | bool or None | Guardrail decision |
| routing_intent | str or None | Intent for routing |
| reason | str | Guardrail decision reason |

Field tersebut merupakan interface internal
antarservice, bukan tambahan field kontrak HTTP.

### 6.2. Classification Validation

- Input wajib berupa string.
- Input di-trim sebelum diproses.
- Panjang input 1-2000 karakter.
- Prediksi wajib termasuk empat label resmi.
- Confidence wajib numerik dan finite.
- Confidence berada pada rentang 0 sampai 1.
- Confidence tidak dibulatkan sebelum guardrail.
- Tidak ada threshold tambahan pada Classification Service.

Pembulatan confidence dilakukan pada response API
dengan maksimal empat angka desimal.

### 6.3. Guardrail Decision Handling

| Accepted | Routing Intent | Behavior |
| --- | --- | --- |
| True | Original predicted intent | Continue routing |
| False | out_of_scope | Polite rejection handler |
| None | None | Service unavailable handling |

Kondisi accepted None tidak dianggap sebagai
out_of_scope.

Bentuk response HTTP untuk kondisi tersebut
mengikuti kontrak error handling Chat Service.

### 6.4. Product Context

| Product Names | Meaning |
| --- | --- |
| Non-empty list | Available product catalog |
| Empty list | Available but empty catalog |
| None | Product catalog unavailable |

Classification Service meneruskan konteks produk
ke guardrail tanpa mengganti None menjadi
empty list.

Pengambilan katalog produk dilakukan melalui
komponen backend integration.

### 6.5. Guardrail Integration Status

Interface telah diselaraskan bersama Ulya.

Guardrail aktual AI-09 belum diintegrasikan
pada tahap pengujian ini.

Kandidat C2-R3B masih menunggu proses validasi,
review, dan configuration lock.

Tidak dilakukan perubahan threshold, domain rules,
atau model training melalui AI-06.

Mock guardrail hanya digunakan dalam automated
testing dan bukan sebagai production guardrail.

## 7. SOP Connector

SopService menyediakan interface penghubung antara
Chat Service AI-06 dan RAG provider AI-07.

Interface:

```python
service = SopService(
    rag_provider=None,
)

result = await service.answer(text)
```

### 7.1. SOP Result

| Field | Type |
| --- | --- |
| answer | str |
| source | rag or fallback |
| fallback | bool |

### 7.2. Response Behavior

| Scenario | Source | Fallback |
| --- | --- | --- |
| RAG provider unavailable | rag | false |
| Information not found | rag | false |
| Grounded RAG response | rag | false |
| Ollama succeeds after Gemini failure | rag | false |
| Both engines fail and fallback returned | fallback | true |

Pada kondisi RAG provider belum tersedia atau
informasi tidak ditemukan, service mengembalikan:

> Maaf, informasi SOP yang Anda tanyakan belum
> tersedia dalam dokumen SOP toko.

Intent tetap tanya_sop dan tidak diubah menjadi
out_of_scope karena dokumen SOP belum tersedia.

Source rag pada kondisi tersebut menunjukkan
jalur pemrosesan SOP, bukan bukti keberhasilan
retrieval dokumen.

### 7.3. SOP Provider Validation

Service memverifikasi:

- Response berupa SopResult.
- Answer berupa string yang tidak kosong.
- Source termasuk rag atau fallback.
- Fallback menggunakan tipe boolean.
- Source dan fallback flag konsisten.

Exception dari RAG provider diteruskan ke pemanggil.

### 7.4. SOP Integration Limitation

Dokumen SOP resmi Madani belum tersedia.

RAG provider aktual belum diintegrasikan.

Tidak dilakukan retrieval ChromaDB maupun
generation menggunakan Gemini atau Ollama
dalam pengujian tahap ini.

Seluruh jawaban RAG yang digunakan dalam
automated testing merupakan fixture simulasi.

## 8. Classification Integration Testing

Test file:

`ai-service/tests/test_classification_integration.py`

| Scenario Group | Tests | Result |
| --- | ---: | --- |
| Accepted intent routing | 4 | PASS |
| Out-of-scope decision | 1 | PASS |
| Product context unavailable | 1 | PASS |
| Empty product catalog | 1 | PASS |
| Text trimming | 1 | PASS |
| Invalid input | 5 | PASS |
| Invalid classifier intent | 3 | PASS |
| Invalid confidence | 8 | PASS |
| Valid confidence forwarding | 4 | PASS |
| Invalid guardrail decision | 3 | PASS |
| Invalid guardrail reason | 3 | PASS |
| Classifier failure | 1 | PASS |
| Guardrail failure | 1 | PASS |
| Real E13 integration | 4 | PASS |
| Total | 40 | PASS |

Real E13 integration menggunakan artefak model
resmi dengan guardrail yang disimulasikan.

Pengujian memverifikasi konsistensi output
classifier dan Classification Service.

Pengujian tidak digunakan untuk mengukur
akurasi independen model atau guardrail.

## 9. SOP Integration Testing

Test file:

`ai-service/tests/test_sop_integration.py`

| Scenario Group | Tests | Result |
| --- | ---: | --- |
| SOP without RAG provider | 1 | PASS |
| Information not found | 1 | PASS |
| Successful RAG response | 1 | PASS |
| Generation fallback response | 1 | PASS |
| Question whitespace trimming | 1 | PASS |
| Answer whitespace trimming | 1 | PASS |
| Invalid SOP input | 5 | PASS |
| Maximum input length | 1 | PASS |
| Invalid RAG response | 9 | PASS |
| RAG provider failure | 1 | PASS |
| Total | 22 | PASS |

Focused test result:

```text
22 passed in 0.40s
```

## 10. Combined Integration Testing

Combined test files:

- `tests/test_classification_integration.py`
- `tests/test_sop_integration.py`

Result:

```text
62 passed in 5.26s
```

Seluruh automated tests tambahan AI-06 berhasil
pada environment pengujian lokal.

## 11. Full Regression Testing

| Component | Tests |
| --- | ---: |
| Existing AI Service tests | 111 |
| Classification integration | 40 |
| SOP integration | 22 |
| Total | 173 |

Final regression result:

```text
173 passed, 1 warning in 11.79s
```

Tidak terdapat failed test.

Warning berasal dari deprecation pada dependency
OpenTelemetry yang digunakan FastAPI.

Durasi automated test suite bukan pengukuran
latency endpoint chatbot aktual.

## 12. E13 Model Integrity

| Parameter | Result |
| --- | --- |
| Artifact | `models/intent_e13.joblib` |
| Model | E13 |
| SHA-256 verification | MATCH |
| Model retraining | No |
| Model artifact modification | No |
| Final dataset evaluation | Not performed |

Expected and verified SHA-256:

```text
7d172d7acd1a9554b717cb5d9b381bd1e54b3c0d4e3ed554b095b8eb2e27b5df
```

Tidak dilakukan fitting ulang atau perubahan
artefak model selama implementasi AI-06.

## 13. Interface Coordination

Classification Service telah diselaraskan bersama
Ulya untuk digunakan dalam Chat Service.

Kesepakatan:

- Routing menggunakan ClassificationResult.
- Accepted True diteruskan ke routing intent.
- Accepted False diarahkan ke out_of_scope.
- Accepted None ditangani sebagai service unavailable.
- Confidence dibulatkan pada response API.
- Guardrail menggunakan dependency injection.

Interface SopService disiapkan untuk dikonsumsi
oleh routing tanya_sop.

Integrasi aktual kedua service pada POST /chat
masih memerlukan sinkronisasi dengan pekerjaan Ulya.

## 14. Planned Deployment

Tim AI menyepakati Render Free Tier sebagai
platform staging dan integration testing awal.

| Configuration | Planned Value |
| --- | --- |
| Platform | Render Web Service |
| Runtime | Python |
| Python Version | 3.11.9 |
| Root Directory | ai-service |
| Workers | 1 |
| Health Probe | GET / |
| AI authentication | AI_SERVICE_TOKEN |
| Backend internal authentication | INTERNAL_SERVICE_TOKEN |

AI_SERVICE_TOKEN dan INTERNAL_SERVICE_TOKEN
merupakan dua token berbeda.

Token asli disimpan melalui environment dan
tidak dimasukkan ke repository.

Deployment aktual belum dilakukan dalam
checkpoint pengujian ini.

Pengujian RAM, cold start, latency, dan strategi
persistensi ChromaDB masih diperlukan.

## 15. Limitations

- Guardrail integration testing menggunakan mock.
- Konfigurasi final AI-09 belum dikunci.
- SOP resmi belum tersedia.
- RAG provider aktual belum diintegrasikan.
- Gemini dan Ollama failover belum diuji
  melalui SOP Connector aktual.
- Endpoint POST /chat belum diuji secara terintegrasi.
- Routing stok dan omzet belum diuji bersama
  kedua service pada tahap ini.
- Data backend aktual belum diverifikasi.
- Deployment belum dilakukan.
- Pengujian latency aktual belum dilakukan.
- End-to-end testing AI-11 belum dilakukan.
- Keputusan kontrak API yang masih terbuka
  mengikuti hasil koordinasi tim AI dan FS.

## 16. Integration Readiness

| Component | Status |
| --- | --- |
| E13 Intent Service | Available |
| Classification Service | Implemented |
| Classifier validation | PASS |
| Guardrail interface | Implemented |
| Out-of-scope decision handling | Implemented |
| Product context unavailable handling | Implemented |
| Classification interface coordination | Agreed |
| SOP Connector | Implemented |
| SOP unavailable response | PASS |
| Classification integration tests | 40 passed |
| SOP integration tests | 22 passed |
| Combined integration tests | 62 passed |
| Full regression | 173 passed |
| Model fingerprint | MATCH |
| Actual AI-09 integration | PENDING |
| Actual AI-07 RAG integration | PENDING |
| SOP interface coordination | Pending confirmation |
| Chat Service synchronization | PENDING |
| Real backend routing tests | PENDING |
| Staging deployment | PENDING |
| Latency verification | PENDING |
| PRD acceptance testing | PENDING |
| Final review and merge | PENDING |

## 17. Conclusion

Classification Service dan SOP Connector AI-06
berhasil diimplementasikan dan diuji pada
environment lokal.

Model E13 digunakan kembali tanpa retraining
dan tanpa perubahan artefak.

Classification Service menyediakan interface
untuk integrasi guardrail serta penanganan
keputusan accepted True, False, dan None.

SOP Connector menyediakan penghubung ke
RAG provider serta respons informasi belum
tersedia ketika dokumen SOP belum tersedia.

Sebanyak 62 automated tests tambahan berhasil.

Full regression menghasilkan 173 passed,
0 failed, dan 1 warning.

Hasil tersebut menunjukkan kesiapan komponen
Classification Service dan SOP Connector
untuk integrasi tahap berikutnya.

AI-06 belum dinyatakan selesai karena integrasi
POST /chat, guardrail aktual, routing backend,
dan acceptance testing masih diperlukan.

Status AI-06: In Progress.

## 18. Checkpoint Integrasi Routing dan Endpoint — Ulya

Bagian ini melengkapi laporan awal Meiza pada bagian 1–17 (10 Desember 2026). Status dan hasil pada bagian sebelumnya merupakan bukti historis checkpoint tersebut, bukan hasil pengujian terbaru. Status AI-06 secara keseluruhan tetap **In Progress**.

### 18.1. Informasi checkpoint

| Parameter | Keterangan |
| --- | --- |
| AI Engineer | Ulya Sara |
| Collaborator | Meiza Zafira Angraini |
| Tanggal pengujian | 11 Desember 2026 |
| Branch | `ai/AI-06-chat-routing` |
| Base setelah rebase | `bc240cd` (PR #46) |
| Implementation commit | `ef4596b` |
| Checkpoint sebelum rebase | `96e6e1a` |
| Environment | Windows, Python 3.11.9, pytest 9.2.0 |

### 18.2. Implementation scope

| File (relatif terhadap `ai-service/`) | Fungsi |
| --- | --- |
| `app/schemas/chat.py` | Validasi request dan response chatbot |
| `app/services/stock_service.py` | Validasi snapshot dan jawaban stok deterministik |
| `app/services/sales_service.py` | Resolusi tanggal WIB dan jawaban omzet deterministik |
| `app/services/static_response_service.py` | Respons keluhan dan OOS |
| `app/services/chat_service.py` | Orkestrasi Classification Service, routing stok, omzet, SOP, keluhan, OOS |
| `app/routers/chat.py` | Endpoint POST /chat dan pemetaan error sementara |
| `app/services/chat_runtime.py` | Dependency injection dan lifecycle HTTP client backend |
| `app/main.py` | Registrasi router dan lifecycle chatbot dengan E13 yang telah tersedia |

Classification Service dan SOP Connector milik Meiza dipertahankan. Keputusan penolakan OOS tetap berasal dari guardrail, bukan dari template respons Ulya atau kelas kelima pada classifier.

### 18.3. Kontrak HTTP yang diimplementasikan

- `POST /chat` menggunakan shared Bearer authentication (`AI_SERVICE_TOKEN`).
- Request: `text` (1–2000 karakter setelah trim) dan `user_role` (`owner`).
- Response: `intent`, `confidence`, `answer`, `source`, `fallback`.
- Confidence classifier diteruskan ke guardrail sebelum pembulatan pada response.
- Katalog stok diambil maksimal sekali per request dan digunakan kembali untuk jawaban stok. Katalog kosong dibedakan dari katalog unavailable.
- Stok dan omzet tidak menggunakan LLM. SOP didelegasikan kepada SOP Connector; keluhan dan OOS menggunakan template statis.
- Keluhan tidak mengklaim bahwa penyimpanan ke database telah berhasil. Penyimpanan chat log merupakan tanggung jawab backend.

| Kondisi | Status HTTP | Perilaku |
| --- | --- | --- |
| Routing berhasil atau penolakan eksplisit guardrail | 200 | `ChatResponse` |
| Token request hilang/tidak valid | 401 | Shared authentication |
| Request tidak valid, termasuk role selain owner | 422 | Validasi request |
| Konfigurasi autentikasi server tidak tersedia | 503 | Shared authentication |
| Stock/sales service unavailable | 503 | `detail.code = BACKEND_UNAVAILABLE` (sementara) |
| Chat runtime belum tersedia atau guardrail tidak dapat memutuskan | 503 | `detail.code = CHAT_UNAVAILABLE` (sementara) |
| Internal error tidak terduga | 500 | Error default FastAPI; detail internal tidak dikembalikan dalam pengujian |

Pemetaan C4 di atas masih bersifat sementara; bentuk error FastAPI untuk autentikasi/validasi tidak diseragamkan menjadi envelope C4. Spesifikasi OpenAPI dihasilkan dari aplikasi, bukan pengganti kesepakatan API dengan Full Stack.

C2 (lokasi guardrail) telah disetujui Raditya (FS) pada 9 Desember 2026 melalui review [PR #40](https://github.com/rachmankirin/Capstone-Asah/pull/40), poin 3: `/predict-intent` tetap classifier-only dan guardrail `out_of_scope` diterapkan pada `/chat`. Finalisasi C2 masih menunggu konfirmasi Fawwaz.

C3 (confidence pada keluhan/OOS) dan C4 (error backend) masih memerlukan konfirmasi Full Stack. Implementasi C3 saat ini mempertahankan confidence classifier untuk keluhan/OOS.

### 18.4. Automated testing

| Test suite | Passed |
| --- | ---: |
| `tests/test_chat_schema.py` | 84 |
| `tests/test_stock_service.py` | 50 |
| `tests/test_sales_service.py` | 79 |
| `tests/test_static_response_service.py` | 28 |
| `tests/test_chat_service.py` | 28 |
| `tests/test_chat_endpoint.py` | 27 |
| `tests/test_chat_runtime.py` | 17 |
| `tests/test_chat_integration.py` | 9 |
| Total tambahan Ulya | 322 |
| Tambahan Meiza (Classification 40 + SOP 22) | 62 |
| Baseline AI Service | 111 |
| Full regression | 495 |

Jalankan dari direktori `ai-service/` dengan virtual environment aktif:

```powershell
python -m pytest tests -q
```

Hasil lokal sebelum rebase:

```text
495 passed, 1 warning in 11.95s
```

Focused E13 integration: 9 passed, 1 warning in 3.42s. Combined focused testing (6 test suites Classification, SOP, Chat Service, Endpoint, Runtime, Integration): 143 passed, 1 warning in 4.32s.

Hasil lokal setelah rebase:

```text
495 passed, 1 warning in 14.02s
```

Tidak ada failed tests. Warning berasal dari deprecation OpenTelemetry pada dependency FastAPI. Durasi suite bukan ukuran latency request produksi.

### 18.5. Integritas model dan perubahan Git

SHA-256 aktual `models/intent_e13.joblib` setelah rebase:

```text
7D172D7ACD1A9554B717CB5D9B381BD1E54B3C0D4E3ED554B095B8EB2E27B5DF
```

Fingerprint MATCH dengan artefak resmi AI-04. Tidak ada retraining atau perubahan artefak dalam checkpoint ini. Rebase ke `bc240cd` berhasil tanpa konflik; `git range-diff` menunjukkan keempat patch tetap setara. Perbandingan dengan upstream pada checkpoint: 4 ahead, 0 behind; working tree clean.

### 18.6. Integration readiness dan batasan

| Komponen | Status pada checkpoint |
| --- | --- |
| Routing, schema, endpoint, authentication dan lifecycle | Implemented; automated tests PASS |
| Integrasi E13 aktual melalui HTTP TestClient | PASS (smoke/integration cases) |
| Combined local testing Ulya + Meiza | PASS, dijalankan oleh Ulya |
| Guardrail final AI-09 | PENDING; keputusan simulasi digunakan dalam tests |
| SOP AI-07 | Draf SOP v0 tersedia melalui PR #46; RAG provider aktual belum terintegrasi |
| Failover AI-08 melalui pipeline SOP | PENDING |
| Backend Full Stack dan penyimpanan chat logs aktual | PENDING; mock backend digunakan |
| C2 - Guardrail placement | Disetujui Raditya (FS), 9 Desember 2026, PR #40; menunggu Fawwaz |
| C3 - Confidence pada keluhan/OOS | PENDING confirmation |
| C4 - Backend error handling | PENDING confirmation |
| Budget generation 20 detik dan latency aktual | Belum diverifikasi |
| Independent review Meiza dan Full Stack | PENDING |
| Deployment, AI-11 dan acceptance PRD | PENDING |

Runtime secara sengaja tidak mengaktifkan Chat Service tanpa dependency guardrail aktual dan konfigurasi backend valid. Tanpa guardrail, endpoint dengan token valid dan request valid mengembalikan HTTP 503. RAG provider opsional memakai respons informasi belum tersedia dari SOP Connector. Tidak ada accept-all guardrail atau mock provider yang digunakan sebagai default produksi.

### 18.7. Kesimpulan checkpoint

Implementasi routing chatbot Ulya telah terintegrasi secara lokal dengan Classification Service dan SOP Connector Meiza. Full regression 495/495 dan combined focused testing 143/143 lulus pada lingkungan pengujian yang dijelaskan di atas. Hasil ini mendukung review Draft PR, bukan klaim kelulusan acceptance atau kesiapan produksi. Status AI-06 tetap In Progress sampai dependency aktual, kontrak, dan pengujian bersama selesai.


## 19. Follow-up Independent Review — F47-01

### 19.1. Review Finding

- Related PR: #47.
- Reviewed commit: `1404ea3`.
- Finding: F47-01 — Partial Product Matching.
- Reviewer: Abdur Rachman (Ketua/DS).
- Implementation and testing: Ulya Sara (AI).
- Testing date: 11 December 2026.

Stock Service sebelumnya hanya mendukung pencocokan nama produk lengkap dan alias yang tersedia melalui Product Context Service.

Pertanyaan menggunakan nama produk sebagian, seperti "paha sisa berapa?" dan "stok dada", dapat menghasilkan respons bahwa produk belum terdaftar, meskipun produk terkait tersedia dalam katalog backend.

### 19.2. Implementation

Perbaikan dilakukan pada:

- `ai-service/app/services/stock_service.py`
- `ai-service/tests/test_stock_service.py`

Perubahan implementasi:

- Menambahkan fungsi `_category_words()`.
- Menambahkan fungsi `_match_partial_stock_names()`.
- Menggunakan partial matching berbasis kata utuh dari katalog dinamis.
- Memprioritaskan exact product matching dan alias yang sudah tersedia.
- Menjalankan partial matching hanya ketika exact matching tidak menghasilkan produk.
- Memisahkan pencocokan produk reguler dan paket.
- Mempertahankan filter lokasi stok.
- Mempertahankan qualifier pada partial matching untuk menghindari pencocokan produk yang tidak sesuai.
- Mempertahankan respons produk tidak terdaftar apabila pencocokan tidak ditemukan.
- Mempertahankan penanganan produk tanpa stock tracking.
- Mempertahankan validasi snapshot dan mekanisme backend request yang sudah tersedia.

Partial matching diimplementasikan pada Stock Service tanpa mengubah shared Product Context matcher.

### 19.3. Matching Behavior

| Priority | Matching Strategy | Behavior |
| ---: | --- | --- |
| 1 | Exact product name | Menggunakan nama produk lengkap |
| 2 | Existing alias | Menggunakan alias yang sudah tersedia |
| 3 | Partial product name | Mencocokkan kata utuh dari katalog dinamis |
| 4 | Category or general query | Mempertahankan routing kategori dan stok umum |
| 5 | Unknown product | Menampilkan informasi bahwa produk belum terdaftar berdasarkan pencocokan |

Partial matching tidak menggunakan fuzzy matching, substring karakter yang tidak lengkap, maupun daftar nama produk tambahan yang di-hardcode.

### 19.4. Test Environment

| Component | Environment |
| --- | --- |
| Operating System | Windows |
| Python | 3.11.9 |
| Pytest | 9.2.0 |
| Branch | `ai/AI-06-chat-routing` |
| Baseline commit | `1404ea3` |
| Test data | Synthetic backend responses |
| Tester | Ulya Sara |

Tidak digunakan dataset validation maupun final test intent classification untuk menyusun regression tests F47-01.

### 19.5. Baseline Testing

Sebelum implementasi:

```powershell
python -m pytest tests/test_stock_service.py -q
```

Result:

```text
50 passed in 2.93s
```

Baseline Stock Service berhasil diverifikasi sebelum perubahan source code.

### 19.6. RED Testing

Sepuluh regression tests ditambahkan untuk mereproduksi finding F47-01 dan memastikan perilaku sebelumnya tetap dipertahankan.

```powershell
python -m pytest tests/test_stock_service.py -k "f47_01" -v --tb=short
```

Result:

```text
6 failed, 4 passed, 50 deselected in 0.97s
```

| Test Scenario | RED Result | Expected |
| --- | :---: | :---: |
| Partial paha | FAIL | FAIL |
| Partial dada | FAIL | FAIL |
| Partial product with location | FAIL | FAIL |
| Dynamic partial product | FAIL | FAIL |
| Partial untracked product | FAIL | FAIL |
| Partial package | FAIL | FAIL |
| Exact match priority | PASS | PASS |
| Unknown product behavior | PASS | PASS |
| Word boundary | PASS | PASS |
| Category behavior | PASS | PASS |

Seluruh hasil RED testing sesuai ekspektasi.

Keenam kegagalan mereproduksi keterbatasan partial product matching sebelum implementasi.

### 19.7. GREEN Testing

Setelah implementasi partial matching:

```powershell
python -m pytest tests/test_stock_service.py -k "f47_01" -v --tb=short
```

Result:

```text
10 passed, 50 deselected in 0.66s
```

Initial regression verification:

| Test Suite | Passed | Failed | Duration |
| --- | ---: | ---: | ---: |
| F47-01 focused | 10 | 0 | 0.66 s |
| Stock Service | 60 | 0 | 2.73 s |
| Stock and Product Context | 93 | 0 | 2.80 s |
| Full regression | 505 | 0 | 25.28 s |

Tidak terdapat kegagalan setelah implementasi.

### 19.8. Code Cleanup

Perubahan format source code yang tidak berkaitan dengan finding F47-01 dikembalikan ke format baseline.

Fungsi partial matching dan perubahan routing yang diperlukan tetap dipertahankan.

Post-cleanup verification:

```text
F47-01 cleanup: SUCCESS
Partial matching helpers: PRESERVED
Python syntax verification: PASS
```

Combined regression setelah cleanup:

```text
93 passed in 2.48s
```

### 19.9. Additional Edge-case Testing

Delapan regression cases tambahan digunakan untuk memeriksa qualifier yang tidak dikenal, suffix matching, case normalization, location alias, partial package matching, dan existing alias priority.

| No. | Test Query | Expected Behavior | Result |
| ---: | --- | --- | :---: |
| 1 | stok paha jumbo | Unknown product | PASS |
| 2 | stok dada fillet | Unknown product | PASS |
| 3 | stok paket besar jumbo | Unknown product | PASS |
| 4 | stok sirup mangga | Unknown product | PASS |
| 5 | stok melon | Match Sirup Melon | PASS |
| 6 | STOK PAHA DI FREZER | Match paha products in freezer | PASS |
| 7 | stok paket besar di gudang | Package availability with location explanation | PASS |
| 8 | stok paha luhur di freezer | Existing alias priority | PASS |

Final focused result:

```text
18 passed, 50 deselected in 0.32s
```

### 19.10. Final Regression Verification

Commands:

```powershell
python -m pytest tests/test_stock_service.py -k "f47_01" -v --tb=short

python -m pytest tests/test_stock_service.py tests/test_product_context.py -q --tb=short

python -m pytest tests -q --tb=short
```

Results:

| Test Suite | Passed | Failed | Duration |
| --- | ---: | ---: | ---: |
| F47-01 regression | 18 | 0 | 0.32 s |
| Stock and Product Context | 101 | 0 | 2.56 s |
| Full AI Service regression | 513 | 0 | 12.44 s |

Final pytest output:

```text
513 passed, 1 warning in 12.44s
```

Test count reconciliation:

| Component | Total Tests |
| --- | ---: |
| Existing AI-06 regression baseline | 495 |
| Initial F47-01 regression | 10 |
| Additional F47-01 edge cases | 8 |
| Total additional F47-01 tests | 18 |
| **Final full regression** | **513** |

The warning originates from the existing OpenTelemetry deprecation warning in the FastAPI dependency.

There were no failed automated tests.

### 19.11. Scope and Integrity Verification

| Verification | Result |
| --- | --- |
| Stock Service implementation | Updated |
| Stock Service tests | Updated |
| Product Context Service | Unchanged |
| Classification Service | Unchanged |
| SOP Connector | Unchanged |
| E13 model artifact | No file changes |
| API request and response schema | Unchanged |
| Guardrail configuration | Unchanged |
| Snapshot validation policy | Unchanged |
| Git whitespace verification | PASS |

Implementation and test diff before documentation updates:

```text
2 files changed, 400 insertions(+), 1 deletion(-)
```

The Git LF-to-CRLF notification is related to Windows newline handling and is not a whitespace verification failure.

### 19.12. Remaining Limitations

- Partial matching is implemented on the stock answer layer.
- The actual AI-09 guardrail may still reject certain partial product queries before stock routing.
- Partial matching does not support fuzzy spelling correction beyond existing aliases.
- Multiple incomplete product names in a single query are not covered by this revision.
- Unknown qualifier protection is verified for the partial matching path; this revision does not redesign the existing exact matcher.
- Invalid stock row isolation is not included and will be handled separately under F47-04.
- Actual backend integration and PRD acceptance testing remain pending.

No changes were made to the AI-09 candidate configuration or evaluation protocol.

### 19.13. Conclusion

| Acceptance Item | Status |
| --- | :---: |
| Finding reproduced through RED testing | PASS |
| Partial product matching implementation | PASS |
| Exact and existing alias priority | PASS |
| Dynamic catalog behavior | PASS |
| Stock location behavior | PASS |
| Package matching | PASS |
| Unknown qualifier regression | PASS |
| Product Context regression | PASS |
| Full automated regression | PASS |
| Independent re-review | Pending |
| Actual guardrail integration | Pending |

F47-01 implementation and local regression verification are complete.

The finding remains subject to independent re-review and actual chatbot integration testing.

PR #47 remains Draft while the remaining review findings and integration dependencies are being addressed.

## 20. Follow-up Independent Review — F47-04

### 20.1. Review Finding

- Related PR: #47.
- Original reviewed commit: `1404ea3`.
- Implementation baseline: `79fb9fe`.
- Finding: F47-04 — Stock Snapshot Validation.
- Reviewer: Abdur Rachman (Ketua/DS).
- Implementation and testing: Ulya Sara (AI).
- Testing date: 12 December 2026.

Stock Service sebelumnya menolak seluruh stock snapshot apabila terdapat satu baris saldo dengan lokasi yang tidak sesuai kategori produk.

Kondisi tersebut menyebabkan data produk lain yang sebenarnya valid tidak dapat digunakan. Katalog produk juga tidak dapat diteruskan ke guardrail karena stock snapshot gagal divalidasi.

### 20.2. Root Cause Analysis

Pemeriksaan dilakukan terhadap:

- `ai-service/app/services/stock_service.py`
- `ai-service/app/services/chat_service.py`
- `ai-service/app/services/product_context_service.py`
- `ai-service/app/services/classification_service.py`
- `backend/src/services/internal.service.ts`
- `backend/src/services/products.service.ts`
- `backend/src/routes/products.ts`
- `backend/src/routes/internal.ts`
- `backend/tests/internal.service.test.ts`

Pada backend, `updateProduct()` mendukung perubahan kategori produk melalui update pada tabel products.

Fungsi `buildStockSummaryItems()` menggunakan kategori produk saat ini dan lokasi saldo dari data stok backend.

Pada implementasi service backend yang diperiksa, belum terdapat pemeriksaan khusus terhadap ketidaksesuaian kategori baru dengan lokasi saldo lama.

Perlindungan tambahan pada database dan kebijakan perubahan kategori produk masih memerlukan konfirmasi Full Stack.

### 20.3. Coordination with Full Stack

Koordinasi awal dilakukan dengan Fawwaz mengenai penanganan defensif terhadap ketidaksesuaian kategori dan lokasi stok.

Penanganan dilakukan pada AI Service dengan tetap mempertahankan fungsi CRUD frontend dan kontrak API backend.

Produk yang mengalami ketidaksesuaian data tidak diberikan angka stok yang tidak dapat dipastikan.

Keputusan mengenai pencegahan perubahan kategori produk atau penanganan saldo lama pada backend masih menunggu konfirmasi Full Stack.

### 20.4. Implementation

Files updated:

- `ai-service/app/services/stock_service.py`
- `ai-service/tests/test_stock_service.py`
- `ai-service/tests/test_chat_service.py`

Implementation changes:

- Menambahkan `_allowed_locations()` sebagai aturan lokasi berdasarkan kategori.
- Memisahkan validasi struktur data menggunakan `_StockRow`.
- Mempertahankan validasi kategori dan lokasi pada `StockItem`.
- Menambahkan `UnavailableStockProduct` untuk metadata produk yang diisolasi.
- Menambahkan `unavailable_products` pada struktur internal `StockSnapshot`.
- Mengisolasi seluruh saldo produk berdasarkan `product_id`.
- Mempertahankan katalog produk untuk classification dan guardrail.
- Mempertahankan exact matching, existing aliases, dan partial matching F47-01.
- Menambahkan pemeriksaan konsistensi identitas produk.
- Menampilkan pesan data stok belum tersedia untuk produk terisolasi.
- Menambahkan warning logging tanpa mencatat angka saldo.
- Memastikan isolasi hanya berlaku pada snapshot yang sedang diproses.

Tidak ada perubahan pada shared Product Context matcher, Classification Service, Chat Service orchestration, model E13, maupun konfigurasi guardrail AI-09.

### 20.5. Validation Policy

| Data Condition | Handling |
| --- | --- |
| Valid stock row | Normal processing |
| Known location incompatible with product category | Product-level isolation |
| Another balance belonging to an isolated product | Withheld |
| Unaffected valid product | Normal stock answer |
| Negative quantity | Reject snapshot |
| Null quantity for tracked product | Reject snapshot |
| Invalid quantity type | Reject snapshot |
| Unknown location enum | Reject snapshot |
| Duplicate stock row | Reject snapshot |
| Inconsistent identity for the same product ID | Reject snapshot |
| Invalid minimum stock status | Reject snapshot |
| Invalid package quantity | Reject snapshot |
| Invalid backend envelope | Reject snapshot |

Seluruh raw stock rows tetap melalui validasi struktur sebelum isolasi produk dilakukan.

Isolasi tidak digunakan untuk menyembunyikan kesalahan struktur, tipe data, duplikasi, atau ketidakkonsistenan identitas.

### 20.6. Expected Answer Behavior

| Scenario | Expected Behavior |
| --- | --- |
| Query unaffected product | Menampilkan saldo valid dari backend |
| Query isolated product | Menyatakan data stok belum tersedia |
| Query partial product name | Tetap mengenali produk yang diisolasi |
| Query all stock | Menampilkan data valid disertai keterangan data tidak lengkap |
| Query by category | Mempertahankan filter kategori |
| Query by location | Mempertahankan filter lokasi |
| Corrected subsequent snapshot | Kembali memberikan respons normal |

Produk yang diisolasi tidak dianggap sebagai produk yang belum terdaftar.

AI Service tidak mengubah saldo invalid menjadi nol dan tidak menyampaikan saldo parsial untuk produk yang mengalami ketidaksesuaian.

### 20.7. Package Availability Policy

Endpoint internal stock summary mengirimkan informasi paket berupa:

- `paket_product_id`
- `paket_nama`
- `available`
- `komponen_penghambat`

Respons tersebut tidak memuat daftar lengkap komposisi setiap paket.

AI Service tidak dapat menentukan secara andal seluruh paket yang bergantung pada produk terisolasi berdasarkan snapshot tersebut saja.

Sebagai kebijakan defensif sementara, informasi ketersediaan seluruh paket ditahan apabila terdapat produk yang diisolasi pada snapshot.

Kebijakan ini juga berlaku untuk paket dengan `available: null`, sehingga chatbot tidak menyatakan paket tersedia tanpa batas ketika integritas data komponennya belum dapat dipastikan.

Konsekuensinya, paket yang sebenarnya tidak terdampak juga dapat menerima respons data ketersediaan belum tersedia.

Kebijakan ini merupakan usulan implementasi konservatif dan masih memerlukan independent review serta konfirmasi Full Stack.

Tidak dilakukan perubahan pada kontrak API maupun perhitungan paket di backend.

### 20.8. Test Environment

| Component | Environment |
| --- | --- |
| Operating System | Windows |
| Python | 3.11.9 |
| Pytest | 9.2.0 |
| Branch | `ai/AI-06-chat-routing` |
| Baseline commit | `79fb9fe` |
| Test data | Synthetic backend responses |
| HTTP backend | MockTransport |
| Classifier and guardrail in new Chat Service tests | Simulated dependencies |
| Tester | Ulya Sara |

Regression tests F47-04 tidak menggunakan dataset validation, final test, maupun blind evaluation AI-09.

### 20.9. Baseline Testing

Command:

```powershell
python -m pytest tests/test_stock_service.py tests/test_product_context.py tests/test_chat_service.py tests/test_classification_integration.py -q --tb=short
```

Result:

```text
169 passed in 13.27s
```

Full regression baseline setelah F47-01 adalah 513 passed.

### 20.10. RED Testing

Lima belas regression tests ditambahkan sebelum implementasi perbaikan.

Satu existing validation case diubah dari lokasi `gudang` menjadi `rak` untuk mempertahankan pengujian penolakan lokasi di luar enum.

Ketidaksesuaian kategori dan lokasi yang dikenal diuji secara terpisah melalui F47-04.

Command:

```powershell
python -m pytest tests/test_stock_service.py tests/test_chat_service.py -k "f47_04" -v --tb=short
```

Result:

```text
12 failed, 3 passed, 96 deselected in 2.57s
```

| Test Group | Passed | Failed |
| --- | ---: | ---: |
| Stock Service regression | 3 | 9 |
| Chat Service regression | 0 | 3 |
| Total | 3 | 12 |

Combined focused RED testing:

```text
12 failed, 172 passed in 12.31s
```

Seluruh kegagalan sesuai dengan ekspektasi reproduksi finding F47-04.

Tiga kontrol yang lulus mempertahankan penolakan stok negatif, baris duplikat, dan jumlah paket invalid.

### 20.11. GREEN Testing

Setelah implementasi product-level isolation:

```text
15 passed, 96 deselected in 0.74s
```

| Test Suite | Passed | Failed | Duration |
| --- | ---: | ---: | ---: |
| F47-04 regression | 15 | 0 | 0.74 s |
| F47-01 regression | 18 | 0 | 0.33 s |
| Combined focused testing | 184 | 0 | 4.55 s |
| Full AI Service regression | 528 | 0 | 12.14 s |

Seluruh regression tests awal F47-04 berhasil lulus.

Perbaikan F47-01 juga tetap lulus seluruh pengujian.

### 20.12. Additional Integrity and Recovery Testing

Sepuluh automated test cases tambahan digunakan untuk memverifikasi integritas dan pemulihan snapshot.

| No. | Scenario | Result |
| ---: | --- | :---: |
| 1 | Same product ID with different name | PASS |
| 2 | Same product ID with different category | PASS |
| 3 | Same product ID with different unit | PASS |
| 4 | Same product ID with different tracking configuration | PASS |
| 5 | Null quantity on affected product | PASS |
| 6 | Unknown location enum | PASS |
| 7 | Invalid minimum stock status | PASS |
| 8 | Isolation warning logging and metadata integrity | PASS |
| 9 | All products isolated | PASS |
| 10 | Recovery on corrected snapshot | PASS |

Pengujian recovery juga memastikan parsing tidak mengubah payload backend asli.

Seluruh kasus tambahan tercakup dalam final combined dan full regression testing.

### 20.13. Final Regression Verification

Commands:

```powershell
python -m pytest tests/test_stock_service.py tests/test_product_context.py tests/test_chat_service.py tests/test_classification_integration.py -q --tb=short

python -m pytest tests -q --tb=short
```

Results:

| Test Suite | Passed | Failed | Duration |
| --- | ---: | ---: | ---: |
| Combined focused testing | 194 | 0 | 4.58 s |
| Full AI Service regression | 538 | 0 | 10.77 s |

Final pytest output:

```text
538 passed, 1 warning in 10.77s
```

Hasil verifikasi setelah cleanup:

| Test Suite | Passed | Failed | Duration |
| --- | ---: | ---: | ---: |
| Final F47-04 focused regression | 25 | 0 | 0.73 s |
| Final full AI Service regression | 538 | 0 | 12.10 s |

Ketiga file Python yang diubah telah dirapikan agar memiliki newline pada akhir file.

Pemeriksaan sintaks Python dan Git whitespace berhasil tanpa error.

Peringatan LF-to-CRLF berkaitan dengan penanganan newline pada Windows dan tidak memengaruhi hasil pengujian.

Test count reconciliation:

| Component | Total Tests |
| --- | ---: |
| Original AI-06 regression baseline | 495 |
| Additional F47-01 tests | 18 |
| Initial F47-04 regression tests | 15 |
| Additional F47-04 integrity and recovery tests | 10 |
| Total additional F47-04 tests | 25 |
| Total additional review regression tests | 43 |
| Final full regression | 538 |

The existing warning originates from OpenTelemetry deprecation within the FastAPI dependency.

No automated tests failed.

Automated test suite duration is not a production request latency measurement.

### 20.14. Scope and Integrity Verification

| Verification | Result |
| --- | --- |
| Stock Service implementation | Updated |
| Stock Service tests | Updated |
| Chat Service tests | Updated |
| Chat Service orchestration | Unchanged |
| Product Context Service | Unchanged |
| Classification Service | Unchanged |
| SOP Connector | Unchanged |
| E13 model artifact | SHA-256 matched |
| API request and response schemas | Unchanged |
| AI-09 guardrail configuration | Unchanged |
| Backend source code | Unchanged |
| Frontend source code | Unchanged |

E13 artifact SHA-256:

```text
7D172D7ACD1A9554B717CB5D9B381BD1E54B3C0D4E3ED554B095B8EB2E27B5DF
```

The artifact fingerprint matches the previously verified E13 model.

### 20.15. Remaining Limitations

- Product-level isolation is limited to known stock locations that are incompatible with the product category.
- Other structural validation failures still invalidate the entire snapshot.
- Package availability withholding is conservative because complete package composition is not available in the internal stock summary.
- Package withholding policy still requires reviewer confirmation.
- Backend category-change prevention remains a separate Full Stack concern.
- Warning logging records the number of isolated products, not detailed product balances.
- Actual backend integration and production data behavior remain unverified.
- Actual guardrail acceptance remains subject to AI-09 integration.
- PRD acceptance testing and production latency verification remain pending.

### 20.16. Conclusion

| Acceptance Item | Status |
| --- | :---: |
| Finding reproduced through RED testing | PASS |
| Product-level isolation | PASS |
| Unaffected product availability | PASS |
| Protection against incomplete affected balances | PASS |
| Catalog preservation | PASS |
| Partial matching regression | PASS |
| Category and location behavior | PASS |
| Strict structural validation | PASS |
| Isolation logging | PASS |
| Snapshot recovery | PASS |
| Combined focused regression | PASS |
| Full automated regression | PASS |
| E13 artifact integrity | PASS |
| Independent re-review | Pending |
| Package withholding policy confirmation | Pending |
| Actual backend and guardrail integration | Pending |

F47-04 implementation and local automated regression verification are complete.

The defensive package availability policy and backend category-change handling remain subject to team review.

PR #47 remains Draft while the remaining review findings and integration dependencies are being addressed.


## 21. Follow-up Independent Review — Additional Stock Matching

### 21.1. Background

| Field | Description |
|---|---|
| Task | AI-06 — Chat Routing |
| Pull request | #47 |
| Related finding | F47-01 — Additional Stock Matching |
| Independent reviewer | Meiza Zafira Angraini (AI) |
| Implementation and testing | Ulya Sara (AI) |
| Implementation date | 12 December 2026 |
| Original reviewed commit | `1404ea3` |
| Implementation baseline | `bc64cbf` |
| Environment | Windows, Python 3.11.9 |
| Testing framework | pytest 9.2.0 |

Independent review yang dilakukan oleh Meiza pada PR #47
mengidentifikasi beberapa keterbatasan tambahan pada pencocokan
nama produk dalam Stock Service.

Temuan tersebut berkaitan dengan permintaan beberapa produk
dalam satu pertanyaan serta variasi bahasa informal pada
pertanyaan stok umum.

Implementasi partial product matching dari F47-01 dan stock
snapshot isolation dari F47-04 tetap dipertahankan sebagai
baseline regression testing.

Perbaikan ini merupakan tindak lanjut terhadap temuan tambahan
independent review, bukan penggantian implementasi F47-01
dan F47-04 sebelumnya.

### 21.2. Reproduction Testing

Reproduction testing dilakukan menggunakan synthetic stock
snapshot tanpa mengakses database production, backend aktual,
atau external generation provider.

| ID | Query | Observed behavior before the fix |
|---|---|---|
| STOCK-01 | `stok paha atas dan dada berapa` | Hanya menampilkan stok Paha Atas |
| STOCK-02 | `stok paha atas sama minyak goreng berapa` | Permintaan minyak goreng diabaikan tanpa pemberitahuan |
| STOCK-03 | `stok ada berapa sih` | Menghasilkan respons produk belum terdaftar |
| STOCK-04 | `stok masih ada nggak` | Menghasilkan respons produk belum terdaftar |

Control probes yang digunakan:

| ID | Query | Result |
|---|---|---|
| CONTROL-01 | `stok paha atas di freezer` | PASS |
| CONTROL-02 | `paha sisa berapa` | PASS |
| CONTROL-03 | `stok dada` | PASS |
| CONTROL-04 | `berapa stok semua produk sekarang` | PASS |
| CONTROL-05 | `stok minyak goreng` | PASS |
| CONTROL-06 | `stok pahas di freezer` | PASS |

Hasil reproduction testing:

- Existing control probes: 6/6 PASS.
- Additional findings reproduced: 4/4.
- Seluruh temuan tambahan berhasil direproduksi pada commit
  `bc64cbf`.
- Tidak terdapat perubahan source code selama reproduction testing.

Hasil tersebut menunjukkan bahwa implementasi F47-01 sebelumnya
tetap berfungsi pada skenario yang telah didukung, tetapi masih
memiliki keterbatasan dalam menangani coordinated product
requests dan pertanyaan stok informal.

### 21.3. Root Cause Analysis

Pemeriksaan dilakukan terhadap file berikut:

- `ai-service/app/services/stock_service.py`
- `ai-service/app/services/product_context_service.py`
- `ai-service/tests/test_stock_service.py`

Berdasarkan pemeriksaan source code dan reproduction testing,
terdapat empat penyebab utama.

#### 21.3.1. Exact Matching Prevents Partial Matching

Partial matching sebelumnya hanya dijalankan apabila exact
matching dan alias matching tidak menemukan produk.

```python
if not matched:
    matched = _match_partial_stock_names(
        normalized,
        snapshot,
        categories,
    )
```

Pada pertanyaan yang mengandung kombinasi nama produk lengkap
dan nama produk parsial, keberhasilan exact matching terhadap
satu produk menyebabkan partial matching untuk produk lainnya
tidak dijalankan.

Sebagai contoh, pertanyaan `stok paha atas dan dada berapa`
hanya menghasilkan stok Paha Atas karena exact matching sudah
berhasil menemukan produk tersebut.

#### 21.3.2. Unresolved Product Requests Are Silently Omitted

Pemeriksaan nama produk yang tidak ditemukan sebelumnya hanya
dilakukan apabila tidak terdapat produk yang berhasil dicocokkan.

Pada pertanyaan `stok paha atas sama minyak goreng berapa`,
Paha Atas berhasil ditemukan sehingga permintaan minyak goreng
tidak diperiksa lebih lanjut.

Kondisi tersebut menyebabkan jawaban terlihat berhasil meskipun
tidak seluruh permintaan pengguna telah ditangani.

#### 21.3.3. Multiple Partial Product Names

Beberapa nama produk parsial dalam satu pertanyaan sebelumnya
diproses sebagai satu requested phrase.

Sebagai contoh, pertanyaan `stok paha dan dada di freezer`
menghasilkan pencarian frasa gabungan yang tidak sesuai dengan
nama produk pada katalog.

Pencocokan perlu dilakukan secara independen terhadap
masing-masing permintaan produk.

#### 21.3.4. Informal General-stock Expressions

Kata informal seperti `sih` dan ekspresi `ada nggak` belum
ditangani dengan tepat oleh mekanisme ekstraksi kata pada
Stock Service.

Akibatnya, pertanyaan stok umum tanpa nama produk eksplisit
dapat dianggap sebagai permintaan produk yang tidak terdaftar.

Berdasarkan pemeriksaan tersebut, perbaikan diperlukan pada
mekanisme request resolution dalam Stock Service.

Tidak diperlukan perubahan terhadap model E13 maupun konfigurasi
guardrail untuk menangani masalah deterministik tersebut.

### 21.4. RED Testing

Sebelum mengubah source code produksi, delapan regression tests
ditambahkan pada `tests/test_stock_service.py`.

Pengujian mencakup empat temuan tambahan independent review,
dua skenario tambahan, dan dua control cases untuk memastikan
perilaku existing tetap dipertahankan.

| Test case | Expected RED | Actual RED |
|---|---|---|
| Exact and partial product matching | FAIL | FAIL |
| Known and unknown product matching | FAIL | FAIL |
| Informal quantity question | FAIL | FAIL |
| Informal availability question | FAIL | FAIL |
| Multiple partial product names | FAIL | FAIL |
| Mixed matching with isolated product | FAIL | FAIL |
| Multiple exact product names | PASS | PASS |
| Dynamic product name with conjunction | PASS | PASS |

Command:

```bash
python -m pytest tests/test_stock_service.py -k "f47_01_additional" -v
```

Result:

```text
6 failed, 2 passed, 90 deselected in 1.10s
```

Seluruh enam kegagalan merupakan `AssertionError` yang berkaitan
dengan perilaku stock matching yang belum sesuai dengan target
pengujian.

Tidak ditemukan kegagalan akibat syntax error, dependency error,
maupun fixture error.

Dua control cases berhasil lulus sebelum implementasi dilakukan.

Hasil RED testing berhasil membuktikan bahwa perubahan diperlukan
pada mekanisme pencocokan produk dalam Stock Service.

### 21.5. Implementation

Perubahan source code produksi dilakukan pada:

```text
ai-service/app/services/stock_service.py
```

Implementasi dilakukan dengan mempertahankan shared Product
Context Service serta mekanisme stock snapshot validation
yang telah dikembangkan sebelumnya.

#### 21.5.1. Request Resolution Helpers

Helper functions yang ditambahkan:

| Helper | Responsibility |
|---|---|
| `_requested_stock_words()` | Mengekstraksi kata yang diminta pengguna dan menangani ekspresi ketersediaan stok informal |
| `_requested_locations()` | Mengidentifikasi lokasi stok yang disebutkan pengguna |
| `_split_stock_requests()` | Memisahkan coordinated product requests tanpa memecah nama produk yang valid |
| `_resolve_stock_request()` | Menyelesaikan exact matching, alias matching, partial matching, category matching, dan unresolved product requests |

Fungsi `build_product_variants()` yang telah tersedia pada
shared Product Context Service digunakan kembali tanpa
mengubah implementasi service tersebut.

#### 21.5.2. Independent Product Request Resolution

Setiap permintaan produk dalam coordinated product request
diproses secara independen.

Exact matching dan alias matching tetap memiliki prioritas
tertinggi dalam masing-masing permintaan produk.

Partial matching dijalankan apabila exact matching dan alias
matching tidak berhasil menemukan produk pada bagian permintaan
yang sedang diproses.

Dengan pendekatan tersebut, keberhasilan exact matching terhadap
satu produk tidak lagi menghalangi partial matching terhadap
produk lain yang diminta secara terpisah.

#### 21.5.3. Unresolved Product Reporting

Nama produk yang tidak berhasil dicocokkan tidak lagi diabaikan
apabila terdapat produk lain yang berhasil ditemukan.

Stock Service tetap menampilkan informasi stok yang valid dan
memberikan keterangan mengenai nama produk yang tidak ditemukan
berdasarkan pencocokan nama pada katalog.

Apabila seluruh nama produk yang diminta tidak berhasil
dicocokkan, Stock Service tetap menghasilkan respons produk
belum terdaftar.

Permintaan produk yang tidak ditemukan tidak boleh berubah
menjadi jawaban seluruh katalog stok.

#### 21.5.4. Informal General-stock Handling

Kata `sih` ditambahkan pada `GENERAL_WORDS` untuk mendukung
variasi bahasa informal.

Ekspresi `ada nggak` ditangani secara kontekstual melalui
helper `_requested_stock_words()`.

Kata negasi `nggak` tidak dihapus secara global karena dapat
memiliki makna yang berbeda pada konteks pertanyaan lainnya.

Pertanyaan stok umum yang tidak menyebutkan nama produk tetap
menghasilkan ringkasan stok sesuai cakupan yang didukung.

#### 21.5.5. Catalog Name Protection

Pemisahan coordinated product requests mendukung kata
penghubung `dan`, `sama`, dan `atau`.

Nama produk lengkap dan alias yang tersedia pada katalog
dilindungi agar kata penghubung yang merupakan bagian dari
nama produk tidak dipisahkan secara tidak sengaja.

Sebagai contoh, nama produk sintetis `Roti dan Selai`
dipertahankan sebagai satu identitas produk apabila nama tersebut
tersedia dalam katalog.

Tidak terdapat penambahan hardcoded product names pada
source code produksi.

#### 21.5.6. Conservative Location and Category Handling

Lokasi yang digunakan bersama oleh beberapa produk dapat
diproses dalam cakupan yang telah didukung.

Apabila pengguna menyebutkan lokasi yang berbeda untuk setiap
produk atau terdapat ketidakjelasan cakupan lokasi, Stock
Service memberikan respons klarifikasi.

Permintaan yang menggabungkan nama produk eksplisit dan kategori
produk juga ditangani secara konservatif melalui klarifikasi.

Pendekatan tersebut digunakan untuk menghindari pemberian
informasi stok dengan cakupan produk atau lokasi yang salah.

Dukungan penuh terhadap independent per-product location parsing
belum menjadi bagian dari implementasi ini.

### 21.6. Preservation of F47-01 and F47-04

Perbaikan Additional Stock Matching tetap mempertahankan
perilaku existing yang telah dikembangkan pada F47-01 dan
F47-04.

| Existing behavior | Verification |
|---|---|
| Dynamic product catalog matching | PASS |
| Exact product-name priority | PASS |
| Existing product aliases | PASS |
| Whole-word partial matching | PASS |
| Regular product and package separation | PASS |
| Unknown-product protection | PASS |
| Strict stock snapshot validation | PASS |
| Product-level category-location isolation | PASS |
| Preservation of isolated product identities | PASS |
| Invalid stock balance withholding | PASS |
| Conservative package availability withholding | PASS |

Produk yang mengalami ketidaksesuaian kategori dan lokasi tetap
dapat dikenali melalui identitas katalog.

Namun, saldo produk yang telah diisolasi tidak boleh kembali
ditampilkan melalui exact matching, alias matching, maupun
partial matching.

Produk valid yang tidak terdampak tetap dapat memberikan
informasi stok.

Kebijakan penahanan ketersediaan paket pada F47-04 tetap
dipertahankan karena internal stock summary belum menyediakan
informasi komposisi paket secara lengkap.

Kebijakan tersebut masih memerlukan konfirmasi reviewer dan
Full Stack.

Tidak terdapat perubahan terhadap mekanisme backend stock
snapshot validation pada implementasi Additional Stock Matching.

### 21.7. GREEN Testing

Setelah implementasi selesai, seluruh Stock Service tests
dijalankan untuk memverifikasi regression tests baru dan
perilaku existing.

Command:

```bash
python -m pytest tests/test_stock_service.py -q
```

Result:

```text
98 passed in 2.64s
```

Hasil pengujian menunjukkan:

- Additional regression tests: 8/8 PASS.
- Existing Stock Service tests: 90/90 PASS.
- Failed automated tests: 0.

Initial combined regression kemudian dilakukan terhadap
komponen yang berkaitan dengan stock routing.

Command:

```bash
python -m pytest tests/test_stock_service.py tests/test_product_context.py tests/test_chat_service.py tests/test_classification_integration.py -q
```

Result:

```text
202 passed in 8.03s
```

| Test suite | Result |
|---|---|
| Stock Service | 98/98 PASS |
| Product Context | 33/33 PASS |
| Chat Service | 31/31 PASS |
| Classification Integration | 40/40 PASS |
| **Total** | **202/202 PASS** |

Hasil initial GREEN testing menunjukkan bahwa delapan regression
tests baru berhasil lulus tanpa menyebabkan kegagalan pada
existing automated regression tests yang dijalankan.

### 21.8. Additional Edge-case Verification

Setelah initial GREEN testing, sepuluh defensive regression
cases tambahan dibuat untuk memverifikasi kombinasi produk,
lokasi, kategori, alias, dan stock snapshot isolation.

Skenario tersebut merupakan pengujian tambahan dari implementer,
bukan temuan baru yang dilaporkan oleh independent reviewer.

| ID | Scenario | Expected behavior | Result |
|---|---|---|---|
| EDGE-01 | Different per-product locations | Memberikan klarifikasi lokasi | PASS |
| EDGE-02 | Ambiguous location scope | Memberikan klarifikasi lokasi | PASS |
| EDGE-03 | Shared explicit location | Menampilkan produk pada lokasi bersama | PASS |
| EDGE-04 | Multiple locations for a single product | Menampilkan lokasi stok yang diminta | PASS |
| EDGE-05 | Mixed explicit product and category | Memberikan klarifikasi cakupan | PASS |
| EDGE-06 | Multiple unresolved products | Tidak menampilkan seluruh katalog | PASS |
| EDGE-07 | Unknown partial-name qualifier | Mempertahankan nama produk yang tidak ditemukan | PASS |
| EDGE-08 | Alias combined with partial matching | Mempertahankan alias priority dan partial matching | PASS |
| EDGE-09 | Dynamic product name containing a conjunction | Mempertahankan nama produk lengkap | PASS |
| EDGE-10 | Valid product combined with withheld package availability | Menampilkan stok valid dan menahan ketersediaan paket | PASS |

Command:

```bash
python -m pytest tests/test_stock_service.py -k "f47_01_edge" -v
```

Result:

```text
10 passed, 98 deselected in 0.65s
```

Seluruh edge cases berhasil lulus.

Pengujian gabungan terhadap delapan additional regression tests
dan sepuluh edge cases kemudian dilakukan.

Command:

```bash
python -m pytest tests/test_stock_service.py -k "f47_01_additional or f47_01_edge" -v
```

Result:

```text
18 passed, 90 deselected in 0.59s
```

Total automated tests baru pada implementasi Additional Stock
Matching adalah 18 test cases.

### 21.9. Final Combined Regression

Final combined regression dilakukan setelah seluruh additional
regression tests dan edge cases ditambahkan.

Command:

```bash
python -m pytest tests/test_stock_service.py tests/test_product_context.py tests/test_chat_service.py tests/test_classification_integration.py -q
```

| Test suite | Baseline | Added | Final |
|---|---:|---:|---:|
| Stock Service | 90 | 18 | 108 |
| Product Context | 33 | 0 | 33 |
| Chat Service | 31 | 0 | 31 |
| Classification Integration | 40 | 0 | 40 |
| **Total** | **194** | **18** | **212** |

Result:

```text
212 passed in 5.60s
```

Seluruh 212 automated tests pada combined regression berhasil
lulus.

Tidak ditemukan regression failure pada Stock Service,
Product Context, Chat Service, maupun Classification Integration
dalam cakupan pengujian tersebut.

### 21.10. Full AI Service Regression

Full regression testing dilakukan terhadap seluruh automated
tests pada AI Service.

Command:

```bash
python -m pytest -q
```

Result:

```text
556 passed, 1 warning in 15.86s
```

Perkembangan jumlah automated tests:

| Implementation stage | Automated tests |
|---|---:|
| Initial AI-06 baseline | 495 |
| F47-01 — Partial Product Matching | 513 |
| F47-04 — Stock Snapshot Isolation | 538 |
| Additional Stock Matching | 556 |

Final testing summary:

| Verification | Result |
|---|---|
| Total automated tests | 556 |
| Passed | 556 |
| Failed | 0 |
| Warnings | 1 |
| Test execution duration | 15.86 seconds |
| Full regression status | PASS |

Warning yang muncul merupakan deprecation warning pada
dependency FastAPI/OpenTelemetry terkait penggunaan modul
`opentelemetry._logs`.

Warning tersebut juga ditemukan pada regression testing
sebelumnya dan tidak menyebabkan automated test failure.

Durasi yang dilaporkan merupakan waktu eksekusi automated test
suite, bukan latency request chatbot pada production environment.

Tidak terdapat pengukuran latency production baru pada
implementasi ini.

### 21.11. Change Integrity

Perubahan source code dan automated tests sebelum penambahan
dokumentasi:

| File | Insertions | Deletions |
|---|---:|---:|
| `app/services/stock_service.py` | 331 | 50 |
| `tests/test_stock_service.py` | 397 | 0 |
| **Total** | **728** | **50** |

Pemeriksaan dilakukan menggunakan:

```bash
python -m py_compile app/services/stock_service.py tests/test_stock_service.py

git status -sb

git diff --stat

git diff --check

git diff --name-only

git diff --numstat
```

Hasil pemeriksaan:

| Verification | Result |
|---|---|
| Python compilation | PASS |
| Git whitespace check | PASS |
| Production changes restricted to Stock Service | PASS |
| Additional tests restricted to Stock Service tests | PASS |
| Shared Product Context Service | Unchanged |
| Classification Service | Unchanged |
| Chat Service orchestration | Unchanged |
| E13 classifier artifact | Unchanged in working diff |
| AI-09 guardrail configuration | Unchanged in working diff |
| Dataset files | Unchanged in working diff |
| Public API schema | Unchanged in working diff |
| Backend and frontend | Unchanged in working diff |

Git menghasilkan warning terkait konversi line ending dari
LF menjadi CRLF pada working copy Windows.

Warning tersebut bukan syntax error maupun kegagalan source
code validation.

Perubahan yang dilakukan tidak memerlukan penambahan dependency
baru.

### 21.12. Scope and Limitations

Implementasi ini merupakan perbaikan deterministik pada
mekanisme pencocokan dan penyusunan jawaban stok dalam
Stock Service.

Perbaikan tidak memperkenalkan:

- Classifier baru.
- Guardrail candidate baru.
- Fuzzy product matching.
- Generation provider baru.
- Perubahan kontrak API backend.
- Perubahan schema endpoint `/chat`.
- Perubahan threshold atau konfigurasi evaluasi AI-09.

Keterbatasan yang masih terdapat pada implementasi ini:

| Limitation | Description |
|---|---|
| Complex exact-name qualifiers | Qualifier kompleks setelah nama produk lengkap belum seluruhnya didukung |
| Complex negation | Interpretasi negasi kompleks belum didukung secara menyeluruh |
| Alternative-product semantics | Kata penghubung alternatif seperti `atau` belum memiliki pemrosesan semantik khusus |
| Implicit multi-product requests | Permintaan beberapa produk tanpa separator yang didukung belum ditangani secara menyeluruh |
| Independent location scope | Lokasi berbeda untuk masing-masing produk masih memerlukan klarifikasi |
| Mixed product/category requests | Kombinasi produk eksplisit dan kategori ditangani secara konservatif melalui klarifikasi |
| Actual guardrail acceptance | Masih memerlukan integration testing dengan guardrail aktual |
| Live backend acceptance | Belum dilakukan pengujian baru menggunakan backend aktual |
| Production latency | Belum dilakukan pengukuran latency production baru |

Dukungan coordinated product requests terbatas pada cakupan
yang telah diuji dan tidak diklaim sebagai unrestricted
natural-language understanding.

Pertanyaan dari independent review digunakan untuk deterministic
routing regression testing, bukan untuk:

- Classifier training.
- Guardrail threshold tuning.
- Guardrail candidate selection.
- Independent blind model evaluation.

Tidak dilakukan perubahan terhadap dataset training, validation,
held-out test, maupun blind evaluation AI-09.

Tidak dilakukan pengujian baru menggunakan Gemini atau Ollama
karena implementasi ini berfokus pada jalur deterministic
database routing.

Kebijakan penahanan ketersediaan paket yang diperkenalkan pada
F47-04 tetap bersifat konservatif dan masih memerlukan
konfirmasi reviewer serta Full Stack.

### 21.13. Resolution Summary

| Item | Implementation status |
|---|---|
| STOCK-01 — Exact and partial matching | Addressed |
| STOCK-02 — Known and unresolved product | Addressed |
| STOCK-03 — Informal quantity question | Addressed |
| STOCK-04 — Informal availability question | Addressed |
| Additional edge cases | 10/10 PASS |
| Additional automated regression | 18/18 PASS |
| Final combined regression | 212/212 PASS |
| Full AI Service regression | 556/556 PASS |
| Git whitespace check | PASS |
| Actual guardrail acceptance | Pending |
| Live backend acceptance | Pending |
| Independent re-review | Pending |

Conclusion:

Seluruh empat temuan tambahan terkait stock matching dari
independent review Meiza telah ditindaklanjuti pada cakupan
deterministic Stock Service.

Perbaikan mencakup independent product request resolution,
kombinasi exact dan partial matching, pelaporan nama produk
yang tidak ditemukan, serta penanganan pertanyaan stok umum
dengan variasi bahasa informal.

Perilaku existing dari F47-01 dan F47-04 tetap dipertahankan
dan telah diverifikasi melalui automated regression testing.

Sebanyak 18 automated regression tests baru berhasil
ditambahkan, dengan hasil akhir 212/212 PASS pada combined
regression dan 556/556 PASS pada full AI Service regression.

Implementasi siap diajukan untuk independent re-review setelah
dokumentasi dan commit diselesaikan.

Kesimpulan ini tidak merupakan final PR approval, actual
guardrail acceptance, maupun production acceptance.

PR #47 tetap berstatus Draft selama temuan review lainnya
dan dependency integrasi masih dalam proses penyelesaian.

## 22. Follow-up Independent Review — IR47-12/13 Sales Date Resolution

### 22.1. Background

| Field | Description |
|---|---|
| Task | AI-06 — Chat Routing |
| Pull request | #47 |
| Related findings | IR47-12 and IR47-13 |
| Independent reviewer | Meiza Zafira Angraini (AI) |
| Implementation and testing | Ulya Sara (AI) |
| Implementation date | 12 December 2026 |
| Implementation baseline | `00e4458` |
| Environment | Windows, Python 3.11.9 |
| Testing framework | pytest 9.2.0 |
| Fixed business date | 11 December 2026 |

Independent review yang dilakukan oleh Meiza pada PR #47
mengidentifikasi keterbatasan interpretasi tanggal pada
Sales Service.

Temuan IR47-12 berkaitan dengan ekspresi tanggal relatif
yang belum dikenali sehingga sistem menggunakan tanggal
hari ini sebagai default.

Temuan IR47-13 berkaitan dengan temporal modifiers yang
diabaikan ketika sistem berhasil mengenali ekspresi tanggal
seperti `kemarin` dan `hari ini`.

Kondisi tersebut dapat menyebabkan Sales Service meminta
data omzet untuk tanggal yang berbeda dari maksud pengguna.

Perbaikan dilakukan dengan mempertahankan cakupan daily
sales summary dan kontrak endpoint internal backend yang
telah tersedia.

### 22.2. Reproduction Testing

Reproduction testing dilakukan pada commit `00e4458`
menggunakan fixed business date:

```text
2026-12-11
```

Tanggal simulasi tersebut dipilih agar hasil reproduction
testing dapat dibandingkan langsung dengan independent
review sebelumnya.

Pengujian dilakukan secara lokal menggunakan
`resolve_sales_period()` tanpa mengakses backend aktual.

#### 22.2.1. Baseline Control Cases

| ID | Query | Expected date | Actual date | Result |
|---|---|---|---|---|
| CONTROL-01 | `berapa omzet` | 2026-12-11 | 2026-12-11 | PASS |
| CONTROL-02 | `omzet hari ini` | 2026-12-11 | 2026-12-11 | PASS |
| CONTROL-03 | `omzet kemarin` | 2026-12-10 | 2026-12-10 | PASS |
| CONTROL-04 | `omzet tanggal 5 Desember` | 2026-12-05 | 2026-12-05 | PASS |
| CONTROL-05 | `omzet 09/12/2026` | 2026-12-09 | 2026-12-09 | PASS |

Seluruh lima baseline control cases berhasil menghasilkan
tanggal yang sesuai.

#### 22.2.2. IR47-12 — Unrecognized Date Expressions

| ID | Query | Expected date | Actual date | Result |
|---|---|---|---|---|
| IR47-12-A | `omzet dua hari sebelumnya` | None | 2026-12-11 | FAIL |
| IR47-12-B | `omzet hari sebelumnya` | None | 2026-12-11 | FAIL |
| IR47-12-C | `omzet dua hari yang lalu` | None | None | PASS |
| IR47-12-D | `omzet 2 hari lalu` | None | None | PASS |

Ekspresi `hari sebelumnya` belum terdeteksi sebagai
unsupported temporal expression.

Akibatnya, sistem menggunakan business date hari ini
meskipun pengguna tidak secara eksplisit meminta omzet
hari ini.

#### 22.2.3. IR47-13 — Relative Date Modifiers

| ID | Query | Expected date | Actual date | Result |
|---|---|---|---|---|
| IR47-13-A | `omzet sebelum kemarin` | None | 2026-12-10 | FAIL |
| IR47-13-B | `omzet sebelum hari ini` | None | 2026-12-11 | FAIL |
| IR47-13-C | `omzet kemarin lusa` | None | None | PASS |
| IR47-13-D | `omzet kemarin dan hari ini` | None | None | PASS |

Pada dua temuan yang gagal, sistem mengenali tanggal
relatif tetapi mengabaikan temporal modifier `sebelum`.

#### 22.2.4. Additional Date Format Checks

| ID | Query | Expected behavior | Result |
|---|---|---|---|
| DATE-01 | `omzet tgl 3` | Date clarification | PASS |
| DATE-02 | `omzet 5 des` | Date clarification | PASS |
| DATE-03 | `omzet 20/11` | Date clarification | PASS |
| DATE-04 | `omzet 31 November` | Invalid date clarification | PASS |
| DATE-05 | `omzet 12 Desember 2026` | Future date rejection | PASS |

Tanggal 12 Desember 2026 dianggap sebagai future date
karena fixed business date yang digunakan pada pengujian
adalah 11 Desember 2026.

#### 22.2.5. Reproduction Summary

| Verification | Result |
|---|---|
| Total reproduction probes | 18 |
| Baseline control cases | 5/5 PASS |
| Existing unsupported-period controls | 4/4 PASS |
| Additional date format checks | 5/5 PASS |
| Existing expected behavior | 14/14 PASS |
| Review findings reproduced | 4/4 |
| Source code changes during reproduction | None |

Seluruh empat temuan utama IR47-12/13 berhasil direproduksi.

Working tree tetap bersih setelah reproduction testing.

### 22.3. Root Cause Analysis

Pemeriksaan dilakukan terhadap:

- `ai-service/app/services/sales_service.py`
- `ai-service/tests/test_sales_service.py`

Masalah ditemukan pada mekanisme date resolution dalam
fungsi `resolve_sales_period()`.

#### 22.3.1. Silent Default to Current Business Date

Sales Service memiliki default behavior untuk pertanyaan
omzet yang tidak menyebutkan tanggal secara eksplisit.

```python
else:
    if DATE_CUE.search(normalized):
        return SalesPeriod(None, DATE_UNCLEAR)
    selected = today
```

Perilaku default tersebut diperlukan untuk pertanyaan
umum seperti `berapa omzet`.

Namun, sebelum implementasi perbaikan, ekspresi
`hari sebelumnya` belum dikenali oleh `DATE_CUE`
maupun `UNSUPPORTED_PATTERN`.

Akibatnya, pertanyaan `omzet dua hari sebelumnya`
dan `omzet hari sebelumnya` diproses sebagai
permintaan omzet hari ini.

Masalah tersebut menyebabkan sistem memilih tanggal
tanpa memperhitungkan ekspresi waktu yang belum didukung.

#### 22.3.2. Ignored Relative Date Modifiers

Relative date matching menggunakan pola berikut:

```python
RELATIVE_PATTERN = re.compile(
    r"\b(hari ini|kemarin|kemaren)\b"
)
```

Pola tersebut mendukung tiga ekspresi relatif yang
telah ditentukan pada implementasi sebelumnya.

Pada pertanyaan `omzet sebelum kemarin`, sistem
berhasil mengenali kata `kemarin`, tetapi kata
`sebelum` tidak terdeteksi sebagai modifier yang
membuat periode tersebut tidak didukung.

Permasalahan serupa ditemukan pada pertanyaan
`omzet sebelum hari ini`.

Sistem dapat memilih tanggal berdasarkan sebagian
ekspresi waktu dan mengabaikan konteks lainnya.

#### 22.3.3. Backend Request Implication

Fungsi `answer_sales()` melakukan pengambilan data
omzet apabila `resolve_sales_period()` menghasilkan
business date yang valid.

```python
period = resolve_sales_period(text, today=today)

if period.business_date is None:
    assert period.answer is not None
    return period.answer

summary = await fetch_sales_summary(
    client,
    period.business_date,
)
```

Apabila date resolver menghasilkan tanggal yang salah,
fungsi tersebut dapat meneruskan tanggal tersebut
sebagai parameter request ke endpoint
`internal/sales-summary`.

Oleh karena itu, perbaikan perlu memastikan bahwa
unsupported date expressions dihentikan sebelum
proses pengambilan data omzet.

### 22.4. RED Testing

Delapan automated regression tests ditambahkan sebelum
mengubah source code produksi.

Pengujian dibagi menjadi dua kelompok:

- Date resolution regression.
- Backend request prevention regression.

| Test group | Scenario | Expected RED | Actual RED |
|---|---|---|---|
| Date resolution | Dua hari sebelumnya | FAIL | FAIL |
| Date resolution | Hari sebelumnya | FAIL | FAIL |
| Date resolution | Sebelum kemarin | FAIL | FAIL |
| Date resolution | Sebelum hari ini | FAIL | FAIL |
| Backend prevention | Dua hari sebelumnya | FAIL | FAIL |
| Backend prevention | Hari sebelumnya | FAIL | FAIL |
| Backend prevention | Sebelum kemarin | FAIL | FAIL |
| Backend prevention | Sebelum hari ini | FAIL | FAIL |

Command:

```bash
python -m pytest tests/test_sales_service.py -k "ir47_12_13" -v
```

Result:

```text
8 failed, 79 deselected in 0.55s
```

Seluruh delapan kegagalan merupakan assertion failures
yang sesuai dengan target RED testing.

Tidak ditemukan syntax error, dependency error,
maupun fixture error.

#### 22.4.1. Date Resolution Evidence

Empat date resolution tests gagal pada assertion:

```python
assert result.business_date is None
```

Hasil aktual masih berupa tanggal 10 atau 11 Desember 2026,
bergantung pada ekspresi tanggal yang diberikan.

#### 22.4.2. Backend Request Evidence

Backend request prevention tests menggunakan
`httpx.MockTransport` untuk merekam request HTTP
tanpa mengakses backend aktual.

Empat pengujian gagal pada assertion:

```python
assert calls == []
```

Request yang terdeteksi:

| Finding | Request date parameter |
|---|---|
| IR47-12-A | `date=2026-12-11` |
| IR47-12-B | `date=2026-12-11` |
| IR47-13-A | `date=2026-12-10` |
| IR47-13-B | `date=2026-12-11` |

Endpoint yang digunakan pada mocked requests:

```text
/api/v1/internal/sales-summary
```

Hasil tersebut membuktikan bahwa kesalahan date resolution
dapat diteruskan menjadi request pengambilan data omzet
dengan tanggal yang tidak sesuai.

Bukti tersebut diperoleh melalui synthetic data dan
mocked HTTP transport, bukan database production.

#### 22.4.3. RED Change Integrity

Sebelum implementation:

| File | Insertions | Deletions |
|---|---:|---:|
| `tests/test_sales_service.py` | 90 | 0 |

Source code produksi belum berubah pada tahap RED testing.

Python compilation dan Git whitespace check berhasil.

### 22.5. Implementation

Perubahan source code produksi dilakukan pada:

```text
ai-service/app/services/sales_service.py
```

Implementasi menggunakan mekanisme unsupported-period
detection yang telah tersedia tanpa menambahkan
dependency, helper function, atau response schema baru.

#### 22.5.1. Unsupported Temporal Expressions

Pola `UNSUPPORTED_PATTERN` diperluas untuk mengenali
temporal modifiers dan ekspresi hari relatif tambahan.

Penambahan pola:

```python
r"sebelum|sebelumnya|sesudah|sesudahnya|setelah|setelahnya|"
r"hari berikutnya|hari terdahulu|hari lampau|hari mendatang|"
```

| Pattern group | Additional expressions |
|---|---|
| Temporal modifiers | `sebelum`, `sebelumnya`, `sesudah`, `sesudahnya`, `setelah`, `setelahnya` |
| Relative-day expressions | `hari berikutnya`, `hari terdahulu`, `hari lampau`, `hari mendatang` |

Ekspresi tambahan di luar empat temuan utama merupakan
perluasan defensif yang dipilih oleh implementer dan
diverifikasi melalui additional edge-case testing.

#### 22.5.2. Validation Before Date Selection

Pemeriksaan unsupported-period tetap dilakukan sebelum
pemilihan tanggal.

```python
remainder = DATE_PATTERN.sub(" ", normalized)

if UNSUPPORTED_PATTERN.search(remainder) or re.search(
    r"\b\d+\s+hari\b",
    remainder,
):
    return SalesPeriod(None, PERIOD_UNSUPPORTED)
```

Ekspresi waktu yang tidak didukung menghasilkan
`business_date=None` dan respons informatif.

Tidak dilakukan perubahan terhadap alur existing
`resolve_sales_period()`.

#### 22.5.3. Existing Response Template

Implementasi menggunakan konstanta yang sudah tersedia:

```text
Omzet baru bisa dicek per tanggal. Silakan tanyakan hari ini, kemarin, atau satu tanggal tertentu.
```

Tidak diperlukan perubahan response template maupun
schema endpoint `/chat`.

Perilaku ini sengaja tidak menghitung tanggal baru
berdasarkan ekspresi `sebelum`, `sesudah`, atau
`setelah` yang belum didukung.

Pengguna diarahkan untuk meminta satu tanggal yang
jelas dan sesuai dengan kemampuan Sales Service.

#### 22.5.4. Backend Request Prevention

Ketika date resolver menghasilkan `business_date=None`,
fungsi `answer_sales()` mengembalikan respons informatif
tanpa memanggil `fetch_sales_summary()`.

Mekanisme tersebut telah tersedia pada implementasi
sebelumnya sehingga tidak memerlukan perubahan tambahan.

Perubahan produksi pada implementasi ini terbatas pada
dua baris tambahan dalam `UNSUPPORTED_PATTERN`.

### 22.6. Preservation of Existing Behavior

Implementasi mempertahankan cakupan daily sales summary
yang telah tersedia.

| Existing behavior | Status |
|---|---|
| Default sales request for today | Preserved |
| Relative date `hari ini` | Preserved |
| Relative date `kemarin` | Preserved |
| Relative date alias `kemaren` | Preserved |
| Named-month date format | Preserved |
| ISO date format | Preserved |
| Numeric date formats | Preserved |
| Invalid date rejection | Preserved |
| Future date rejection | Preserved |
| WIB timezone handling | Preserved |
| Exact currency formatting | Preserved |
| Backend response validation | Preserved |
| Two-second sales request deadline | Preserved |
| No automatic backend retry | Preserved |
| Cancellation propagation | Preserved |
| Backend authentication | Preserved |

Tidak terdapat perubahan terhadap kontrak backend,
model E13, shared Product Context Service, maupun
konfigurasi guardrail AI-09.

### 22.7. GREEN Testing

Setelah implementation, delapan regression tests
dijalankan kembali.

Command:

```bash
python -m pytest tests/test_sales_service.py -k "ir47_12_13" -v
```

Result:

```text
8 passed, 79 deselected in 0.18s
```

| Test group | RED | GREEN |
|---|---|---|
| Date resolution | 4 failed | 4 passed |
| Backend request prevention | 4 failed | 4 passed |
| **Total** | **8 failed** | **8 passed** |

Seluruh empat temuan utama berhasil ditangani
pada tingkat deterministic Sales Service.

Initial Sales Service regression kemudian dijalankan.

Command:

```bash
python -m pytest tests/test_sales_service.py -q
```

Result:

```text
87 passed in 2.30s
```

Hasil tersebut mencakup delapan regression tests baru
dan 79 existing Sales Service tests.

Tidak ditemukan regression failure pada cakupan
pengujian tersebut.

### 22.8. Backend Request Prevention Verification

Empat regression tests memverifikasi bahwa unsupported
date expressions tidak menyebabkan pengambilan
data omzet.

Assertion utama:

```python
assert calls == []
assert answer == PERIOD_UNSUPPORTED
assert "Rp1.250.000" not in answer
```

| Finding | Expected HTTP calls | Actual HTTP calls | Result |
|---|---:|---:|---|
| IR47-12-A | 0 | 0 | PASS |
| IR47-12-B | 0 | 0 | PASS |
| IR47-13-A | 0 | 0 | PASS |
| IR47-13-B | 0 | 0 | PASS |

Seluruh pertanyaan menghasilkan respons klarifikasi
periode tanpa request sales summary dan tanpa
menampilkan angka omzet sintetis.

Pengujian dilakukan menggunakan `httpx.MockTransport`.

Hasil ini membuktikan no-call behavior pada tingkat
Sales Service untuk skenario yang diuji.

Hasil ini tidak menyatakan bahwa seluruh pipeline
endpoint `/chat` bebas dari request backend lainnya.

### 22.9. Additional Edge-case Verification

Sebanyak 17 automated edge cases tambahan dibuat
setelah initial GREEN testing.

Pengujian terdiri atas 12 unsupported temporal
expressions dan lima positive control cases.

#### 22.9.1. Unsupported Temporal Expressions

| ID | Query | Expected behavior | Result |
|---|---|---|---|
| EDGE-01 | `omzet sesudah kemarin` | No sales request | PASS |
| EDGE-02 | `omzet hari sesudahnya` | No sales request | PASS |
| EDGE-03 | `omzet setelah hari ini` | No sales request | PASS |
| EDGE-04 | `omzet hari setelahnya` | No sales request | PASS |
| EDGE-05 | `omzet hari berikutnya` | No sales request | PASS |
| EDGE-06 | `omzet hari terdahulu` | No sales request | PASS |
| EDGE-07 | `omzet hari lampau` | No sales request | PASS |
| EDGE-08 | `omzet hari mendatang` | No sales request | PASS |
| EDGE-09 | `omzet sebelum tanggal 5 Desember` | No sales request | PASS |
| EDGE-10 | `omzet setelah 2026-12-05` | No sales request | PASS |
| EDGE-11 | `OMZET SEBELUM KEMAREN` | No sales request | PASS |
| EDGE-12 | `omzet sebelum 09/12/2026` | No sales request | PASS |

Seluruh 12 skenario menghasilkan `business_date=None`
dan respons `PERIOD_UNSUPPORTED`.

Tidak terdapat request sales summary pada seluruh
unsupported temporal expressions yang diuji.

#### 22.9.2. Supported Date Positive Controls

| ID | Query | Expected date | Result |
|---|---|---|---|
| EDGE-13 | `berapa omzet` | 2026-12-11 | PASS |
| EDGE-14 | `omzet hari ini` | 2026-12-11 | PASS |
| EDGE-15 | `omzet kemaren` | 2026-12-10 | PASS |
| EDGE-16 | `omzet tanggal 5 Desember` | 2026-12-05 | PASS |
| EDGE-17 | `omzet 09/12/2026` | 2026-12-09 | PASS |

Setiap positive control memverifikasi:

- Tepat satu mocked HTTP request.
- Endpoint sales summary yang sesuai.
- Parameter tanggal yang sesuai.
- Bearer authentication header.
- Respons omzet sesuai synthetic backend payload.

Nilai omzet Rp1.250.000 dan 43 transaksi pada
pengujian merupakan synthetic test data, bukan
data transaksi aktual Madani POS.

#### 22.9.3. Edge-case Testing Result

Command:

```bash
python -m pytest tests/test_sales_service.py -k "ir47_12_13_edge" -v
```

Result:

```text
17 passed, 87 deselected in 0.25s
```

Seluruh edge cases berhasil lulus.

Pengujian gabungan terhadap seluruh regression tests
IR47-12/13 kemudian dilakukan.

Command:

```bash
python -m pytest tests/test_sales_service.py -k "ir47_12_13" -v
```

Result:

```text
25 passed, 79 deselected in 0.24s
```

Total automated tests baru pada implementasi
IR47-12/13 adalah 25 test cases.

### 22.10. Final Combined Regression

Combined regression dilakukan terhadap Sales Service
dan komponen AI-06 terkait.

Command:

```bash
python -m pytest tests/test_sales_service.py tests/test_stock_service.py tests/test_product_context.py tests/test_chat_service.py tests/test_classification_integration.py -q
```

| Test suite | Baseline | Added | Final |
|---|---:|---:|---:|
| Sales Service | 79 | 25 | 104 |
| Stock Service | 108 | 0 | 108 |
| Product Context | 33 | 0 | 33 |
| Chat Service | 31 | 0 | 31 |
| Classification Integration | 40 | 0 | 40 |
| **Total** | **291** | **25** | **316** |

Result:

```text
316 passed in 6.68s
```

Seluruh 316 automated tests berhasil lulus.

Tidak ditemukan regression failure pada komponen
Sales Service, Stock Service, Product Context,
Chat Service, maupun Classification Integration
dalam cakupan pengujian tersebut.

### 22.11. Full AI Service Regression

Full regression testing dilakukan terhadap seluruh
automated test suite AI Service.

Command:

```bash
python -m pytest -q
```

Result:

```text
581 passed, 1 warning in 10.93s
```

Perkembangan jumlah automated tests:

| Implementation stage | Automated tests |
|---|---:|
| Initial AI-06 baseline | 495 |
| F47-01 — Partial Product Matching | 513 |
| F47-04 — Stock Snapshot Isolation | 538 |
| Additional Stock Matching | 556 |
| IR47-12/13 — Sales Date Resolution | 581 |

Final testing summary:

| Verification | Result |
|---|---|
| Total automated tests | 581 |
| Passed | 581 |
| Failed | 0 |
| Warnings | 1 |
| Test execution duration | 10.93 seconds |
| Full regression status | PASS |

Warning yang muncul merupakan existing deprecation
warning pada dependency FastAPI/OpenTelemetry terkait
penggunaan modul `opentelemetry._logs`.

Warning tersebut tidak menyebabkan automated
test failure.

Durasi 10.93 detik merupakan waktu eksekusi
seluruh automated test suite, bukan latency
request chatbot pada production environment.

Tidak dilakukan pengukuran production latency
baru pada implementasi IR47-12/13.

### 22.12. Change Integrity and Model Verification

#### 22.12.1. Source Code and Test Changes

Perubahan sebelum penambahan dokumentasi:

| File | Insertions | Deletions |
|---|---:|---:|
| `app/services/sales_service.py` | 2 | 0 |
| `tests/test_sales_service.py` | 266 | 0 |
| **Total** | **268** | **0** |

Pemeriksaan dilakukan menggunakan:

```bash
python -m py_compile app/services/sales_service.py tests/test_sales_service.py

git status -sb

git diff --stat

git diff --check

git diff --name-only

git diff --numstat
```

| Verification | Result |
|---|---|
| Python compilation | PASS |
| Git whitespace check | PASS |
| Production changes restricted to Sales Service | PASS |
| New tests restricted to Sales Service tests | PASS |
| Stock Service | Unchanged |
| Shared Product Context Service | Unchanged |
| Classification Service | Unchanged |
| Chat Service orchestration | Unchanged |
| Dataset files | Unchanged in working diff |
| Public API schema | Unchanged in working diff |
| AI-09 guardrail configuration | Unchanged in working diff |
| Backend and frontend | Unchanged in working diff |

Tidak terdapat penambahan dependency baru.

#### 22.12.2. E13 Artifact Integrity

Model artifact:

```text
ai-service/models/intent_e13.joblib
```

Verification command:

```powershell
Get-FileHash models/intent_e13.joblib -Algorithm SHA256
```

Expected SHA-256:

```text
7D172D7ACD1A9554B717CB5D9B381BD1E54B3C0D4E3ED554B095B8EB2E27B5DF
```

Actual SHA-256:

```text
7D172D7ACD1A9554B717CB5D9B381BD1E54B3C0D4E3ED554B095B8EB2E27B5DF
```

| Verification | Result |
|---|---|
| E13 SHA-256 integrity | MATCH |
| Model artifact modification | None |
| Classifier retraining | Not performed |

Model artifact E13 tetap identik dengan baseline
yang digunakan sebelum implementasi.

### 22.13. Scope and Limitations

Implementasi ini merupakan deterministic date resolution
improvement pada Sales Service.

Perbaikan tidak memperkenalkan:

- Classifier baru.
- Guardrail candidate baru.
- Relative date calculation engine baru.
- Natural-language date parser baru.
- Perubahan kontrak backend.
- Perubahan public API schema.
- Perubahan generation provider.

Keterbatasan yang masih berlaku:

| Limitation | Description |
|---|---|
| Unsupported relative date calculation | Ekspresi sebelum atau sesudah tanggal tidak dihitung menjadi tanggal baru |
| Conservative temporal detection | Temporal modifiers dapat memicu klarifikasi ketika digunakan dalam konteks lain |
| Complex date expressions | Seluruh variasi bahasa alami belum didukung |
| Complex negation | Interpretasi negasi tanggal belum ditangani secara menyeluruh |
| Sales scope interpretation | IR47-14 belum menjadi bagian dari implementasi ini |
| Actual guardrail acceptance | Masih memerlukan integration testing |
| Live backend acceptance | Belum dilakukan pengujian baru |
| Production latency | Belum dilakukan pengukuran baru |

Default business date hari ini tetap dipertahankan
untuk pertanyaan omzet yang tidak menyebutkan tanggal
dan tidak terdeteksi mengandung ekspresi waktu yang
belum didukung.

Implementasi ini tidak mengklaim bahwa seluruh
kemungkinan ekspresi waktu yang tidak didukung
telah berhasil dideteksi.

Pertanyaan independent review digunakan untuk
deterministic routing regression testing, bukan
untuk classifier training, guardrail threshold
tuning, candidate selection, maupun independent
blind model evaluation.

Tidak dilakukan pengujian baru dengan Gemini atau
Ollama karena perubahan berfokus pada deterministic
database routing.

Pengujian backend request prevention menggunakan
mocked HTTP transport dan synthetic data.

### 22.14. Resolution Summary

| Item | Implementation status |
|---|---|
| IR47-12-A — Two days before | Addressed |
| IR47-12-B — Previous day | Addressed |
| IR47-13-A — Before yesterday | Addressed |
| IR47-13-B — Before today | Addressed |
| Initial date resolution regression | 4/4 PASS |
| Initial backend request prevention | 4/4 PASS |
| Additional unsupported-date edge cases | 12/12 PASS |
| Supported-date positive controls | 5/5 PASS |
| All IR47-12/13 regression tests | 25/25 PASS |
| Combined regression | 316/316 PASS |
| Full AI Service regression | 581/581 PASS |
| E13 artifact integrity | MATCH |
| Git whitespace check | PASS |
| IR47-14 sales scope interpretation | Pending |
| Actual guardrail acceptance | Pending |
| Live backend acceptance | Pending |
| Independent re-review | Pending |

Conclusion:

Seluruh empat temuan utama IR47-12/13 dari independent
review Meiza telah ditindaklanjuti pada cakupan
deterministic Sales Service.

Perbaikan dilakukan dengan memperluas unsupported
temporal expression detection sebelum pemilihan
business date.

Untuk skenario yang diuji, Sales Service memberikan
respons klarifikasi tanpa melakukan request sales
summary ketika ekspresi tanggal belum didukung.

Existing supported date formats dan mekanisme
pengambilan data omzet tetap dipertahankan.

Sebanyak 25 automated regression tests baru berhasil
ditambahkan dengan hasil akhir 316/316 PASS pada
combined regression dan 581/581 PASS pada full
AI Service regression.

Model artifact E13 tetap identik dengan baseline
berdasarkan verifikasi SHA-256.

Implementasi siap diajukan untuk independent
re-review setelah dokumentasi dan commit diselesaikan.

Temuan IR47-14 mengenai sales scope interpretation
akan ditangani secara terpisah.

Kesimpulan ini tidak merupakan final PR approval,
actual guardrail acceptance, maupun production
acceptance.

PR #47 tetap berstatus Draft selama temuan review
lainnya dan dependency integrasi masih dalam proses
penyelesaian.

## 23. Follow-up Independent Review — IR47-14 Sales Scope Validation

### 23.1. Background

| Field | Description |
|---|---|
| Task | AI-06 — Chat Routing |
| Pull request | #47 |
| Related finding | IR47-14 |
| Independent reviewer | Meiza Zafira Angraini (AI) |
| Implementation and testing | Ulya Sara (AI) |
| Implementation date | 12 December 2026 |
| Implementation baseline | `9c9f4fe` |
| Environment | Windows, Python 3.11.9 |
| Testing framework | pytest 9.2.0 |
| Fixed business date | 11 December 2026 |
| Baseline automated tests | 581 |

Independent review yang dilakukan oleh Meiza pada PR #47
mengidentifikasi keterbatasan interpretasi cakupan omzet
pada deterministic Sales Service.

Sales Service dapat memberikan total omzet seluruh penjualan
ketika pengguna sebenarnya meminta omzet berdasarkan produk,
kategori, atau metode pembayaran tertentu.

Meskipun angka omzet berasal dari backend yang valid,
cakupan data tersebut tidak sesuai dengan permintaan pengguna.

Permasalahan ini merupakan sales scope misinterpretation,
bukan kesalahan perhitungan omzet oleh backend.

Perbaikan dilakukan sebagai tindak lanjut setelah penyelesaian
IR47-12/13 mengenai sales date resolution.

Cakupan implementasi tetap mempertahankan daily sales summary
dan tidak memperkenalkan fitur filtered sales summary baru.

### 23.2. Reproduction Testing

Reproduction testing dilakukan pada commit `9c9f4fe`
menggunakan fixed business date:

```text
2026-12-11
```

Pengujian menggunakan:

- `resolve_sales_period()`.
- `answer_sales()`.
- `httpx.MockTransport`.
- Synthetic backend payload.
- Pencatatan HTTP request dan parameter tanggal.

Synthetic backend payload menggunakan nilai omzet
Rp1.250.000 dan 43 transaksi.

Nilai tersebut bukan data penjualan aktual Madani POS.

#### 23.2.1. Supported Aggregate Sales Controls

| ID | Query | Selected date | HTTP calls | Result |
|---|---|---|---:|---|
| CONTROL-01 | `berapa omzet` | 2026-12-11 | 1 | PASS |
| CONTROL-02 | `omzet hari ini` | 2026-12-11 | 1 | PASS |
| CONTROL-03 | `omzet kemarin` | 2026-12-10 | 1 | PASS |
| CONTROL-04 | `omzet tanggal 5 Desember` | 2026-12-05 | 1 | PASS |
| CONTROL-05 | `omzet 09/12/2026` | 2026-12-09 | 1 | PASS |
| CONTROL-06 | `total transaksi penjualan hari ini berapa?` | 2026-12-11 | 1 | PASS |

Seluruh enam control cases menghasilkan business date
dan sales-summary request yang sesuai.

#### 23.2.2. Independent Review Findings

| ID | Query | Selected date | Expected calls | Actual calls | Result |
|---|---|---|---:|---:|---|
| IR47-14-A | `omzet paha atas hari ini` | 2026-12-11 | 0 | 1 | FAIL |
| IR47-14-B | `omzet pembayaran tunai hari ini` | 2026-12-11 | 0 | 1 | FAIL |
| IR47-14-C | `omzet pembayaran QRIS kemarin` | 2026-12-10 | 0 | 1 | FAIL |
| IR47-14-D | `omzet khusus minuman hari ini` | 2026-12-11 | 0 | 1 | FAIL |

Seluruh empat pertanyaan berhasil menentukan business date,
tetapi cakupan penjualan yang diminta tidak divalidasi.

Sales Service kemudian melakukan request untuk memperoleh
total omzet seluruh penjualan.

Contoh respons sebelum perbaikan:

```text
Omzet pada tanggal 2026-12-11 (WIB) adalah Rp1.250.000 dengan 43 transaksi.
```

Respons tersebut tidak sesuai apabila pengguna meminta
omzet khusus produk Paha Atas, pembayaran tunai,
atau kategori minuman.

#### 23.2.3. Previous Date Regression Controls

| ID | Query | Selected date | HTTP calls | Result |
|---|---|---|---:|---|
| DATE-CONTROL-01 | `omzet sebelum kemarin` | None | 0 | PASS |
| DATE-CONTROL-02 | `omzet dua hari sebelumnya` | None | 0 | PASS |

Perbaikan IR47-12/13 tetap berfungsi pada baseline
implementasi IR47-14.

#### 23.2.4. Reproduction Summary

| Verification | Result |
|---|---|
| Total reproduction probes | 12 |
| Supported aggregate sales controls | 6/6 PASS |
| Previous date regression controls | 2/2 PASS |
| Existing expected behavior | 8/8 PASS |
| Independent review findings reproduced | 4/4 |
| Actual backend access | Not performed |
| Source code modification during reproduction | None |
| Working tree after reproduction | Clean |

Seluruh empat temuan utama IR47-14 berhasil direproduksi
menggunakan deterministic Sales Service dan mocked HTTP.

### 23.3. Source Code and Backend Contract Inspection

Pemeriksaan dilakukan terhadap file berikut:

| File | Inspection purpose |
|---|---|
| `ai-service/app/services/sales_service.py` | Sales period resolution dan sales-summary fetching |
| `ai-service/app/services/chat_service.py` | Routing intent `cek_omzet` |
| `backend/src/routes/internal.ts` | Internal endpoint query validation |
| `backend/src/services/internal.service.ts` | Sales summary aggregation |
| `docs/openapi-ai-service.json` | Public AI Service intent contract |

#### 23.3.1. Backend Route Contract

Endpoint sales summary didefinisikan dalam:

```text
backend/src/routes/internal.ts
```

Implementasi route yang diperiksa:

```typescript
router.get(
  '/sales-summary',
  validate({
    query: Joi.object({
      date: Joi.string()
        .pattern(/^\d{4}-\d{2}-\d{2}$/)
        .default(wibToday())
    })
  }),
  async (req, res) => {
    const query = req.validated!.query as { date: string };
    ok(res, await internalService.salesSummary(query.date));
  },
);
```

Endpoint hanya mendefinisikan parameter `date`
dalam query validation.

Tidak terdapat parameter filter berdasarkan produk,
kategori, maupun metode pembayaran.

Endpoint tetap dilindungi oleh middleware
`verifyInternalToken`.

#### 23.3.2. Backend Sales Summary Implementation

Fungsi backend yang diperiksa:

```typescript
export async function salesSummary(date: string) {
  const includeDummy = getEnv().INCLUDE_DUMMY_DATA;
  let query = supabaseAdmin()
    .from('v_daily_sales')
    .select('*')
    .eq('tanggal', date);

  if (!includeDummy) query = query.eq('is_dummy', false);

  const { data, error } = await query;
  if (error) throw error;

  const total = aggregateSalesSummary(
    (data ?? []) as {
      total_omzet: string | number;
      jumlah_transaksi: number;
    }[]
  );

  return {
    business_date: date,
    timezone: 'Asia/Jakarta',
    total_omzet: total.total_omzet,
    jumlah_transaksi: total.jumlah_transaksi,
  };
}
```

Backend melakukan agregasi total omzet dan jumlah
transaksi berdasarkan tanggal yang diminta.

Dummy data inclusion mengikuti konfigurasi backend
`INCLUDE_DUMMY_DATA`.

Hasil pemeriksaan kemampuan endpoint:

| Capability | Current support |
|---|---|
| Daily aggregate sales | Supported |
| Daily transaction count | Supported |
| Business date selection | Supported |
| WIB timezone | Supported |
| Configurable dummy data inclusion | Supported |
| Product-level sales filter | Not supported |
| Category-level sales filter | Not supported |
| Payment-method sales filter | Not supported |

Tidak diperlukan perubahan kontrak backend untuk
menindaklanjuti IR47-14.

Perbaikan dilakukan dengan memastikan bahwa AI Service
tidak meminta total omzet apabila cakupan yang diminta
pengguna belum didukung.

#### 23.3.3. Chat Service Routing

Routing intent omzet menggunakan:

```python
elif intent == "cek_omzet":
    answer = await answer_sales(
        request.text,
        self._backend_client,
    )
```

Chat Service meneruskan teks pertanyaan pengguna
kepada Sales Service.

Oleh karena itu, sales scope validation dapat
diimplementasikan pada Sales Service tanpa mengubah
Chat Service orchestration.

Public API schema tetap menggunakan intent
`cek_omzet`.

### 23.4. Root Cause Analysis

#### 23.4.1. Missing Sales Scope Validation

Sebelum perbaikan, fungsi `answer_sales()` hanya
melakukan date resolution sebelum meminta sales summary.

```python
period = resolve_sales_period(text, today=today)

if period.business_date is None:
    assert period.answer is not None
    return period.answer

summary = await fetch_sales_summary(
    client,
    period.business_date,
)

return build_sales_answer(summary)
```

Apabila business date berhasil ditentukan, fungsi
langsung melakukan request sales summary.

Tidak terdapat pemeriksaan terhadap cakupan tambahan
seperti nama produk, kategori, atau metode pembayaran.

#### 23.4.2. Incorrect Aggregate Sales Interpretation

Contoh pertanyaan:

```text
omzet pembayaran QRIS kemarin
```

Date resolver mengenali kata `kemarin` dan menghasilkan
business date `2026-12-10`.

Informasi mengenai metode pembayaran QRIS tidak digunakan
dalam pemilihan cakupan sales summary.

Request yang dihasilkan:

```http
GET /api/v1/internal/sales-summary?date=2026-12-10
```

Endpoint tersebut mengembalikan total penjualan harian,
bukan total penjualan khusus pembayaran QRIS.

Permasalahan utama adalah ketidaksesuaian antara requested
sales scope dan available backend data scope.

#### 23.4.3. Dynamic Product Consideration

Katalog produk dapat berubah melalui pengelolaan produk
pada sistem POS.

Pendekatan blacklist nama produk yang bersifat hardcoded
tidak dipilih karena nama produk baru dapat berada di luar
daftar tersebut.

Sebagai alternatif, implementer memilih conservative
allowlist terhadap kosakata permintaan aggregate sales.

Kata tambahan yang tidak dikenali diperlakukan sebagai
cakupan yang belum dapat dipastikan atau belum didukung.

Pendekatan ini tidak membutuhkan tambahan katalog request
dari Sales Service.

Pendekatan tersebut juga memiliki keterbatasan terhadap
variasi bahasa alami yang belum termasuk dalam allowlist.

### 23.5. RED Testing

Sebanyak 12 regression tests ditambahkan sebelum
source code produksi diubah.

Pengujian terdiri atas:

- Empat unsupported sales scope tests.
- Enam supported aggregate sales controls.
- Dua previous date regression controls.

Command:

```bash
python -m pytest tests/test_sales_service.py -k "ir47_14" -v
```

Result:

```text
4 failed, 8 passed, 104 deselected in 0.55s
```

#### 23.5.1. RED Test Summary

| Test group | Expected RED | Actual RED |
|---|---|---|
| Product scope | FAIL | FAIL |
| Cash payment scope | FAIL | FAIL |
| QRIS payment scope | FAIL | FAIL |
| Category scope | FAIL | FAIL |
| Supported aggregate sales controls | 6 PASS | 6 PASS |
| Previous date validation controls | 2 PASS | 2 PASS |
| **Total** | **4 FAIL, 8 PASS** | **4 FAIL, 8 PASS** |

Keempat kegagalan terjadi pada assertion:

```python
assert calls == []
```

Kegagalan tersebut membuktikan bahwa unsupported
sales scope masih menghasilkan sales-summary request.

#### 23.5.2. Incorrect Request Evidence

| Finding | Actual request date |
|---|---|
| IR47-14-A | `date=2026-12-11` |
| IR47-14-B | `date=2026-12-11` |
| IR47-14-C | `date=2026-12-10` |
| IR47-14-D | `date=2026-12-11` |

Seluruh request direkam menggunakan `httpx.MockTransport`.

Tidak dilakukan akses ke backend atau database production.

#### 23.5.3. RED Change Integrity

| File | Insertions | Deletions |
|---|---:|---:|
| `tests/test_sales_service.py` | 212 | 0 |

Python compilation dan Git whitespace check berhasil.

Source code produksi belum berubah pada tahap RED testing.

### 23.6. Implementation

Perubahan produksi dilakukan pada:

```text
ai-service/app/services/sales_service.py
```

Implementasi menambahkan sales scope validation
setelah date resolution dan sebelum sales-summary fetching.

Tidak diperlukan dependency tambahan maupun perubahan
kontrak endpoint internal backend.

#### 23.6.1. Unsupported Scope Response Template

Konstanta response template yang ditambahkan:

```python
SCOPE_UNSUPPORTED = (
    "Saat ini omzet hanya dapat ditampilkan sebagai total "
    "seluruh penjualan per tanggal, belum dapat difilter "
    "berdasarkan produk, kategori, atau metode pembayaran."
)
```

Respons tersebut menjelaskan kemampuan Sales Service
tanpa memberikan angka omzet yang berbeda cakupan
dengan permintaan pengguna.

#### 23.6.2. Aggregate Sales Terms

Istilah utama permintaan aggregate sales didefinisikan
melalui konstanta berikut:

```python
AGGREGATE_SALES_TERMS = frozenset(
    {
        "omzet",
        "omset",
        "omzetnya",
        "omsetnya",
        "pendapatan",
        "pemasukan",
        "penjualan",
        "transaksi",
    }
)
```

Permintaan harus mengandung minimal satu istilah utama
yang dikenali.

Pemeriksaan tersebut membantu memastikan bahwa pertanyaan
tidak diterima hanya karena seluruh kata pendukungnya
termasuk dalam allowlist.

#### 23.6.3. Aggregate Sales Vocabulary

Kosakata pendukung didefinisikan melalui:

```python
AGGREGATE_SALES_WORDS = AGGREGATE_SALES_TERMS | frozenset(
    """
    berapa brp berapakah total jumlah
    cek lihat tampilkan tunjukkan
    tolong mohon coba minta kasih
    info informasi data ringkasan laporan hasil
    semua seluruh toko kita saya kami
    sekarang tanggal tgl periode wib
    ya dong nih sih kah dan
    """.split()
)
```

Kosakata tersebut memungkinkan beberapa variasi
permintaan total omzet yang umum.

Contoh:

- `berapa omzet`
- `tolong cek omset kemaren dong`
- `total pendapatan toko hari ini`
- `omzet dan jumlah transaksi hari ini`

Kata tambahan yang dapat menunjukkan filter produk,
kategori, metode pembayaran, pengecualian, atau
cakupan lainnya tidak dimasukkan secara bebas.

#### 23.6.4. Sales Scope Validation Helper

Helper baru:

```python
def _is_supported_sales_scope(text: str) -> bool:
    """Allow only recognized aggregate daily sales requests.

    Call this after successful date resolution.

    Date expressions are removed before checking the remaining
    words. Unrecognized scope qualifiers are rejected rather
    than silently interpreted as aggregate sales.
    """

    normalized = normalize_product_context(text)

    # Remove date expressions already validated by the resolver.
    remaining = DATE_PATTERN.sub(" ", normalized)
    remaining = RELATIVE_PATTERN.sub(" ", remaining)

    # Explicit requests for all products represent aggregate sales.
    remaining = re.sub(
        r"\b(?:semua|seluruh)\s+produk\b",
        " semua ",
        remaining,
    )

    remaining = remaining.strip()

    # Reject unsupported symbols instead of silently discarding them.
    if not re.fullmatch(r"[\w\s?!.,]+", remaining):
        return False

    words = set(re.findall(r"\w+", remaining))

    # Require at least one recognized sales-related term.
    if not words.intersection(AGGREGATE_SALES_TERMS):
        return False

    # Unknown remaining words may represent unsupported filters.
    return words.issubset(AGGREGATE_SALES_WORDS)
```

Helper melakukan pemeriksaan melalui tahapan berikut:

1. Normalisasi teks menggunakan existing shared normalizer.
2. Penghapusan ekspresi tanggal yang telah divalidasi.
3. Normalisasi frasa `semua produk` dan `seluruh produk`.
4. Pemeriksaan karakter yang tersisa setelah normalisasi.
5. Pemeriksaan keberadaan istilah penjualan utama.
6. Pemeriksaan seluruh remaining words terhadap allowlist.

Helper tidak melakukan semantic classification baru.

Helper juga tidak membandingkan nama produk terhadap
katalog aktual dan tidak melakukan fuzzy matching.

#### 23.6.5. Updated Sales Answer Flow

Fungsi `answer_sales()` diperbarui menjadi:

```python
async def answer_sales(
    text: str,
    client: httpx.AsyncClient,
    *,
    today: date | None = None,
) -> str:
    """Resolve a supported daily aggregate sales request."""

    period = resolve_sales_period(
        text,
        today=today,
    )

    # Preserve date validation priority from IR47-12/13.
    if period.business_date is None:
        assert period.answer is not None
        return period.answer

    # Reject unsupported sales scopes before backend access.
    if not _is_supported_sales_scope(text):
        return SCOPE_UNSUPPORTED

    summary = await fetch_sales_summary(
        client,
        period.business_date,
    )

    return build_sales_answer(summary)
```

Urutan pemeriksaan:

```text
User question
    |
    v
resolve_sales_period()
    |
    +-- Invalid or unsupported date
    |       |
    |       v
    |   Existing date clarification
    |
    v
Valid business date
    |
    v
_is_supported_sales_scope()
    |
    +-- Unsupported or unrecognized scope
    |       |
    |       v
    |   SCOPE_UNSUPPORTED
    |   No sales-summary request
    |
    v
Supported aggregate sales
    |
    v
fetch_sales_summary()
    |
    v
build_sales_answer()
```

Date validation tetap diprioritaskan agar perbaikan
IR47-12/13 tidak mengalami perubahan perilaku.

### 23.7. Preservation of Existing Behavior

| Existing behavior | Status |
|---|---|
| Default daily sales request | Preserved for supported vocabulary |
| Relative date `hari ini` | Preserved |
| Relative date `kemarin` | Preserved |
| Relative date alias `kemaren` | Preserved |
| Named-month date format | Preserved |
| ISO date format | Preserved |
| Numeric date formats | Preserved |
| Invalid date clarification | Preserved |
| Unsupported period clarification | Preserved |
| Future date rejection | Preserved |
| IR47-12/13 date validation priority | Preserved |
| WIB timezone handling | Preserved |
| Exact currency formatting | Preserved |
| Backend response validation | Preserved |
| Backend authentication | Preserved |
| Two-second sales request deadline | Preserved |
| No automatic backend retry | Preserved |
| Cancellation propagation | Preserved |

Fungsi berikut tidak diubah:

- `resolve_sales_period()`.
- `parse_sales_summary()`.
- `fetch_sales_summary()`.
- `format_rupiah()`.
- `build_sales_answer()`.

Tidak terdapat perubahan terhadap model E13,
guardrail configuration, maupun Chat Service orchestration.

Preservation of existing behavior diverifikasi dalam
cakupan automated tests yang tersedia, bukan seluruh
kemungkinan variasi pertanyaan pengguna.

### 23.8. Initial GREEN Testing

Setelah implementasi, 12 regression tests dijalankan kembali.

Command:

```bash
python -m pytest tests/test_sales_service.py -k "ir47_14" -v
```

Result:

```text
12 passed, 104 deselected in 0.24s
```

| Test group | RED | GREEN |
|---|---|---|
| Unsupported sales scope | 4 failed | 4 passed |
| Supported aggregate sales | 6 passed | 6 passed |
| Date validation preservation | 2 passed | 2 passed |
| **Total** | **4 failed, 8 passed** | **12 passed** |

Seluruh empat temuan utama berhasil ditangani pada
tingkat deterministic Sales Service.

#### 23.8.1. Initial Sales Service Regression

Command:

```bash
python -m pytest tests/test_sales_service.py -q
```

Result:

```text
116 passed in 2.42s
```

Pengujian mencakup 104 existing Sales Service tests
dan 12 regression tests baru.

#### 23.8.2. Initial Combined Regression

Command:

```bash
python -m pytest tests/test_sales_service.py tests/test_stock_service.py tests/test_product_context.py tests/test_chat_service.py tests/test_classification_integration.py -q
```

Result:

```text
328 passed in 7.18s
```

Tidak ditemukan regression failure pada combined
test suites sebelum additional edge-case testing.

### 23.9. Backend Request Prevention Verification

Regression tests memverifikasi unsupported scope
menggunakan assertion berikut:

```python
assert calls == []
assert answer == IR47_14_SCOPE_RESPONSE
assert "Rp1.250.000" not in answer
assert "43 transaksi" not in answer
```

| Finding | Calls before | Calls after | Result |
|---|---:|---:|---|
| IR47-14-A — Product scope | 1 | 0 | PASS |
| IR47-14-B — Cash payment scope | 1 | 0 | PASS |
| IR47-14-C — QRIS payment scope | 1 | 0 | PASS |
| IR47-14-D — Category scope | 1 | 0 | PASS |

Seluruh unsupported scope menghasilkan response template
yang sesuai tanpa menampilkan angka omzet sintetis.

Pengujian membuktikan no-call behavior pada tingkat
Sales Service untuk skenario yang diuji.

Hasil tersebut tidak menyatakan bahwa seluruh pipeline
Chat Service tidak melakukan backend request lainnya.

### 23.10. Additional Edge-case Verification

Sebanyak 18 additional automated tests ditambahkan
setelah initial GREEN testing.

Pengujian meliputi:

- Sepuluh unsupported sales scope cases.
- Lima supported aggregate sales cases.
- Tiga date validation priority cases.

#### 23.10.1. Unsupported Sales Scope Cases

| ID | Query | Expected sales calls | Result |
|---|---|---:|---|
| EDGE-01 | `omzet produk baru hari ini` | 0 | PASS |
| EDGE-02 | `omzet es teh kemarin` | 0 | PASS |
| EDGE-03 | `omzet cash hari ini` | 0 | PASS |
| EDGE-04 | `omzet transfer hari ini` | 0 | PASS |
| EDGE-05 | `omzet per produk hari ini` | 0 | PASS |
| EDGE-06 | `omzet tanpa minuman hari ini` | 0 | PASS |
| EDGE-07 | `omzet kecuali paha atas hari ini` | 0 | PASS |
| EDGE-08 | `omzet ayam crispy original` | 0 | PASS |
| EDGE-09 | `omzet per kategori hari ini` | 0 | PASS |
| EDGE-10 | `omzet toko lain hari ini` | 0 | PASS |

Seluruh sepuluh skenario menghasilkan respons
`SCOPE_UNSUPPORTED` tanpa sales-summary request.

Pengujian mencakup nama produk yang tidak harus
terdaftar dalam daftar produk hardcoded, payment aliases,
permintaan per kategori, pengecualian produk,
dan permintaan toko lain.

#### 23.10.2. Supported Aggregate Sales Cases

| ID | Query | Expected date | Result |
|---|---|---|---|
| EDGE-11 | `berapa total omzet seluruh produk hari ini` | 2026-12-11 | PASS |
| EDGE-12 | `tolong cek omset kemaren dong` | 2026-12-10 | PASS |
| EDGE-13 | `total pendapatan toko hari ini` | 2026-12-11 | PASS |
| EDGE-14 | `omzet dan jumlah transaksi hari ini` | 2026-12-11 | PASS |
| EDGE-15 | `berapa omzet sekarang?` | 2026-12-11 | PASS |

Setiap positive control memverifikasi:

- Tepat satu mocked HTTP request.
- HTTP method `GET`.
- Endpoint sales summary yang sesuai.
- Business date parameter yang sesuai.
- Bearer authentication header.
- Respons omzet berdasarkan synthetic backend payload.

Seluruh lima positive controls berhasil lulus.

#### 23.10.3. Date Validation Priority Cases

| ID | Query | Expected response | Result |
|---|---|---|---|
| EDGE-16 | `omzet khusus QRIS sebelum kemarin` | `PERIOD_UNSUPPORTED` | PASS |
| EDGE-17 | `omzet paha atas tanggal 31 November` | `DATE_UNCLEAR` | PASS |
| EDGE-18 | `omzet tunai 12 Desember 2026` | Future date rejection | PASS |

Seluruh skenario menghasilkan nol sales-summary requests.

Tanggal 12 Desember 2026 merupakan future date
relatif terhadap fixed business date 11 Desember 2026.

Pengujian membuktikan bahwa date validation tetap
dijalankan sebelum sales scope validation.

#### 23.10.4. Additional Edge-case Testing Result

Command:

```bash
python -m pytest tests/test_sales_service.py -k "ir47_14_edge" -v
```

Result:

```text
18 passed, 116 deselected in 1.00s
```

Pengujian terhadap seluruh regression tests IR47-14
pada Sales Service kemudian dilakukan.

Command:

```bash
python -m pytest tests/test_sales_service.py -k "ir47_14" -v
```

Result:

```text
30 passed, 104 deselected in 0.47s
```

Total regression tests IR47-14 pada Sales Service
adalah 30 test cases.

### 23.11. Chat Service Integration Testing

Selain pengujian langsung terhadap Sales Service,
empat integration tests ditambahkan pada:

```text
ai-service/tests/test_chat_service.py
```

Pengujian menggunakan existing `run_chat()` helper
dan `stock_payload` fixture.

Classifier dan guardrail menggunakan simulated decisions
untuk mengarahkan pertanyaan menuju intent `cek_omzet`.

#### 23.11.1. Integration Test Scenarios

| Scenario | Intent | Expected response |
|---|---|---|
| Product scope | `cek_omzet` | Unsupported scope clarification |
| Cash payment scope | `cek_omzet` | Unsupported scope clarification |
| QRIS payment scope | `cek_omzet` | Unsupported scope clarification |
| Category scope | `cek_omzet` | Unsupported scope clarification |

#### 23.11.2. Routing and Response Verification

Pengujian memverifikasi existing routing metadata:

```python
assert result.intent == "cek_omzet"
assert result.source == "database"
assert result.fallback is False
```

Respons yang dihasilkan harus sesuai dengan
unsupported sales scope response template.

Tidak boleh terdapat nilai omzet atau jumlah transaksi
sintetis pada respons tersebut.

Metadata `source="database"` tetap mengikuti existing
kontrak routing untuk intent omzet, meskipun sales-summary
request tidak dilakukan pada skenario unsupported scope.

#### 23.11.3. Backend and Provider Call Verification

Assertion utama:

```python
assert len(calls) == 1

assert calls[0].method == "GET"

assert (
    calls[0].url.path
    == "/api/v1/internal/stock-summary"
)

assert all(
    request.url.path != "/api/v1/internal/sales-summary"
    for request in calls
)

guardrail.evaluate.assert_called_once()
provider.answer.assert_not_awaited()
```

| Scenario | Stock calls | Sales calls | Provider calls | Result |
|---|---:|---:|---:|---|
| Product scope | 1 | 0 | 0 | PASS |
| Cash payment scope | 1 | 0 | 0 | PASS |
| QRIS payment scope | 1 | 0 | 0 | PASS |
| Category scope | 1 | 0 | 0 | PASS |

Stock-summary request tetap dilakukan untuk menyediakan
katalog yang digunakan sebagai guardrail context.

Sales-summary request tidak dilakukan karena cakupan
penjualan yang diminta tidak didukung.

Generation provider juga tidak dipanggil.

#### 23.11.4. Integration Testing Result

Command:

```bash
python -m pytest tests/test_chat_service.py -k "ir47_14" -v
```

Result:

```text
4 passed, 31 deselected in 0.91s
```

Seluruh empat integration test cases berhasil lulus.

Pengujian ini merupakan Chat Service integration
testing menggunakan simulated classifier dan
guardrail decisions.

Hasil tersebut tidak membuktikan actual E13 classification
accuracy atau actual AI-09 guardrail acceptance untuk
keempat pertanyaan tersebut.

### 23.12. Complete IR47-14 Regression

Pengujian gabungan terhadap seluruh regression tests
IR47-14 dilakukan pada Sales Service dan Chat Service.

Command:

```bash
python -m pytest tests/test_sales_service.py tests/test_chat_service.py -k "ir47_14" -v
```

Result:

```text
34 passed, 135 deselected in 1.64s
```

| Test group | Test count | Result |
|---|---:|---|
| Initial unsupported sales scope | 4 | PASS |
| Initial aggregate sales controls | 6 | PASS |
| Initial date validation controls | 2 | PASS |
| Additional unsupported scope | 10 | PASS |
| Additional aggregate sales controls | 5 | PASS |
| Additional date validation priority | 3 | PASS |
| Chat Service integration | 4 | PASS |
| **Total** | **34** | **PASS** |

Seluruh 34 automated regression tests IR47-14
berhasil lulus.

### 23.13. Final Combined Regression

Combined regression dilakukan terhadap Sales Service
dan komponen AI-06 terkait.

Command:

```bash
python -m pytest tests/test_sales_service.py tests/test_stock_service.py tests/test_product_context.py tests/test_chat_service.py tests/test_classification_integration.py -q
```

| Test suite | Baseline | Added | Final |
|---|---:|---:|---:|
| Sales Service | 104 | 30 | 134 |
| Stock Service | 108 | 0 | 108 |
| Product Context | 33 | 0 | 33 |
| Chat Service | 31 | 4 | 35 |
| Classification Integration | 40 | 0 | 40 |
| **Total** | **316** | **34** | **350** |

Result:

```text
350 passed in 8.37s
```

Tidak ditemukan regression failure pada combined
test suites yang dijalankan.

### 23.14. Full AI Service Regression

Full regression testing dilakukan terhadap seluruh
automated test suite AI Service.

Command:

```bash
python -m pytest -q
```

Result:

```text
615 passed, 1 warning in 12.99s
```

#### 23.14.1. Automated Test Suite Progression

| Implementation stage | Automated tests |
|---|---:|
| Initial AI-06 baseline | 495 |
| F47-01 — Partial Product Matching | 513 |
| F47-04 — Stock Snapshot Isolation | 538 |
| Additional Stock Matching | 556 |
| IR47-12/13 — Sales Date Resolution | 581 |
| IR47-14 — Sales Scope Validation | 615 |

| Verification | Result |
|---|---|
| Initial AI-06 automated tests | 495 |
| Automated tests before IR47-14 | 581 |
| Additional IR47-14 tests | 34 |
| Total additional tests since initial baseline | 120 |
| Final automated tests | 615 |
| Passed | 615 |
| Failed | 0 |
| Warnings | 1 |
| Test execution duration | 12.99 seconds |
| Full regression status | PASS |

#### 23.14.2. Existing Dependency Warning

Warning yang muncul merupakan existing deprecation
warning pada dependency FastAPI/OpenTelemetry.

Warning berkaitan dengan penggunaan modul:

```text
opentelemetry._logs
```

Warning tersebut tidak menyebabkan automated
test failure.

Tidak dilakukan perubahan dependency pada
implementasi IR47-14.

Durasi 12.99 detik merupakan waktu eksekusi seluruh
automated test suite, bukan latency chatbot atau
production request latency.

Tidak dilakukan pengukuran production latency baru.

### 23.15. Change Integrity and Model Verification

#### 23.15.1. Source Code and Test Changes

Perubahan sebelum penambahan dokumentasi:

| File | Insertions | Deletions |
|---|---:|---:|
| `app/services/sales_service.py` | 93 | 4 |
| `tests/test_chat_service.py` | 65 | 0 |
| `tests/test_sales_service.py` | 420 | 0 |
| **Total** | **578** | **4** |

Pemeriksaan dilakukan menggunakan:

```bash
python -m py_compile app/services/sales_service.py tests/test_sales_service.py

python -m py_compile tests/test_chat_service.py

git status -sb

git diff --stat

git diff --check

git diff --name-only

git diff --numstat
```

| Verification | Result |
|---|---|
| Python compilation | PASS |
| Git whitespace check | PASS |
| Production changes restricted to Sales Service | PASS |
| New Sales Service regression tests | 30 |
| New Chat Service integration tests | 4 |
| Stock Service | Unchanged in working diff |
| Shared Product Context Service | Unchanged in working diff |
| Classification Service | Unchanged in working diff |
| Chat Service orchestration | Unchanged in working diff |
| Dataset files | Unchanged in working diff |
| Model files | Unchanged in working diff |
| Public API schema | Unchanged in working diff |
| AI-09 guardrail configuration | Unchanged in working diff |
| Backend and frontend | Unchanged in working diff |
| Dependencies | Unchanged in working diff |

#### 23.15.2. E13 Model Artifact Integrity

Model artifact:

```text
ai-service/models/intent_e13.joblib
```

Verification command:

```powershell
Get-FileHash models/intent_e13.joblib -Algorithm SHA256
```

Expected SHA-256:

```text
7D172D7ACD1A9554B717CB5D9B381BD1E54B3C0D4E3ED554B095B8EB2E27B5DF
```

Actual SHA-256:

```text
7D172D7ACD1A9554B717CB5D9B381BD1E54B3C0D4E3ED554B095B8EB2E27B5DF
```

| Verification | Result |
|---|---|
| E13 SHA-256 integrity | MATCH |
| Model artifact modification | None |
| Classifier retraining | Not performed |
| Guardrail threshold tuning | Not performed |

Model artifact E13 tetap identik dengan baseline.

### 23.16. Scope and Limitations

Implementasi IR47-14 merupakan deterministic sales
scope validation improvement.

Implementasi tidak memperkenalkan kemampuan filtered
sales summary baru pada backend.

#### 23.16.1. Implementation Scope

Perbaikan mencakup:

- Conservative aggregate sales vocabulary validation.
- Unsupported scope response template.
- Sales-summary request prevention.
- Existing supported sales request preservation.
- Existing date validation priority preservation.
- Chat Service integration regression testing.

Perbaikan tidak mencakup:

- Product-level sales calculation.
- Category-level sales calculation.
- Payment-method sales calculation.
- Per-store sales calculation.
- New backend endpoints.
- New public API response schema.
- Classifier retraining.
- Guardrail candidate selection.
- Generation provider modifications.

#### 23.16.2. Known Limitations

| Limitation | Description |
|---|---|
| Conservative allowlist | Pertanyaan total omzet dengan kosakata yang belum dikenali dapat memperoleh respons klarifikasi |
| Vocabulary ambiguity | Nama produk yang seluruh katanya termasuk dalam allowlist masih berpotensi ambigu |
| Dynamic product handling | Tidak menggunakan hardcoded product blacklist, tetapi tidak melakukan validasi identitas produk terhadap katalog aktual |
| Word-order interpretation | Pemeriksaan menggunakan kumpulan kata dan bukan analisis struktur kalimat |
| Natural-language understanding | Belum mendukung seluruh variasi bahasa informal, typo, atau bahasa daerah |
| Complex negation | Pengecualian tertentu telah diuji, tetapi seluruh bentuk negasi belum ditangani |
| Date interpretation | Keterbatasan date resolution sebelumnya tetap berlaku |
| Actual guardrail acceptance | Belum diverifikasi melalui implementasi guardrail aktual |
| Live backend acceptance | Belum dilakukan pengujian baru |
| Production latency | Belum dilakukan pengukuran baru |

Implementasi tidak mengklaim bahwa seluruh kemungkinan
unsupported sales scopes dapat terdeteksi.

Penggunaan allowlist merupakan keputusan implementasi
yang memprioritaskan pencegahan pengambilan data omzet
dengan cakupan yang tidak sesuai, dengan konsekuensi
kemungkinan adanya false rejection pada permintaan valid.

#### 23.16.3. Evaluation Boundary

Pertanyaan independent review digunakan untuk
deterministic routing regression testing.

Pertanyaan tersebut tidak digunakan untuk:

- E13 classifier training.
- AI-09 guardrail threshold tuning.
- Guardrail candidate selection.
- Independent blind model evaluation.

Seluruh pengujian backend menggunakan mocked HTTP
dan synthetic test data.

Chat Service integration menggunakan simulated
classifier dan guardrail decisions.

Tidak dilakukan pengujian aktual dengan Gemini atau
Ollama karena perubahan berfokus pada deterministic
database routing.

Hasil automated tests tidak merupakan bukti production
acceptance atau actual model acceptance.

### 23.17. Resolution Summary

| Item | Implementation status |
|---|---|
| IR47-14-A — Product scope | Addressed |
| IR47-14-B — Cash payment scope | Addressed |
| IR47-14-C — QRIS payment scope | Addressed |
| IR47-14-D — Category scope | Addressed |
| Backend contract inspection | Completed |
| Initial RED testing | 4 failed, 8 passed (expected) |
| Initial GREEN testing | 12/12 PASS |
| Initial Sales Service regression | 116/116 PASS |
| Initial combined regression | 328/328 PASS |
| Additional unsupported scope | 10/10 PASS |
| Additional aggregate sales controls | 5/5 PASS |
| Additional date validation priority | 3/3 PASS |
| All IR47-14 Sales Service tests | 30/30 PASS |
| Chat Service integration | 4/4 PASS |
| Complete IR47-14 regression | 34/34 PASS |
| Final combined regression | 350/350 PASS |
| Full AI Service regression | 615/615 PASS |
| E13 artifact integrity | MATCH |
| Git whitespace check | PASS |
| Actual guardrail acceptance | Pending |
| Live backend acceptance | Pending |
| Independent re-review | Pending |

Conclusion:

Seluruh empat temuan utama IR47-14 dari independent
review Meiza telah ditindaklanjuti dalam cakupan
deterministic Sales Service dan Chat Service integration
dengan simulated classifier dan guardrail decisions.

Perbaikan menggunakan conservative sales scope validation
untuk mencegah pengambilan total omzet ketika pengguna
meminta cakupan penjualan yang belum didukung.

Untuk seluruh unsupported scope yang diuji,
Sales Service memberikan respons informatif tanpa
melakukan sales-summary request.

Permintaan aggregate sales yang didukung tetap
menghasilkan request dengan business date yang sesuai.

Date validation dari IR47-12/13 tetap diprioritaskan.

Sebanyak 34 automated regression tests baru ditambahkan,
terdiri atas 30 Sales Service tests dan empat Chat Service
integration tests.

Hasil akhir pengujian menunjukkan 350/350 PASS pada
combined regression dan 615/615 PASS pada full
AI Service regression.

Model artifact E13 tetap identik berdasarkan verifikasi
SHA-256.

Tidak terdapat perubahan kontrak backend, public API
schema, model E13, maupun AI-09 guardrail configuration.

Implementasi siap diajukan untuk independent re-review
setelah dokumentasi dan commit diselesaikan.

Kesimpulan ini tidak merupakan final PR approval,
actual guardrail acceptance, maupun production acceptance.

PR #47 tetap berstatus Draft selama temuan review lainnya,
persetujuan terkait kontrak, dan dependency integrasi
masih dalam proses penyelesaian.


---

## 24. Follow-up Review — F47-02 Generation Failure Handling

### 24.1. Background

| Field | Description |
|---|---|
| Task | AI-06 — Chat Routing |
| Pull request | #47 |
| Related finding | F47-02 |
| Reviewers | Abdur Rachman and Meiza Zafira Angraini |
| Initial SOP Connector implementation | Meiza Zafira Angraini |
| Follow-up implementation and testing | Ulya Sara |
| Implementation baseline | `c32fec4` |
| AI-08 reference checkpoint | `582a8ee` |
| Environment | Windows, Python 3.11.9 |
| Testing framework | pytest 9.2.0 |
| Baseline automated tests | 615 |

Review terhadap PR #47 mengidentifikasi keterbatasan
generation failure handling pada jalur `tanya_sop`.

Pada implementasi sebelumnya, exception dari RAG
provider dapat dipropagasikan oleh SOP Connector
hingga Chat Router.

Expected operational failures yang tidak ditangani
oleh provider berpotensi menyebabkan HTTP 500,
termasuk terminal generation timeout.

SOP Connector juga belum memiliki application-level
deadline terhadap keseluruhan pemanggilan RAG provider.

Berdasarkan pembagian tanggung jawab terbaru,
implementasi lanjutan AI-06, termasuk F47-02 dan
F47-03, dikerjakan oleh Ulya.

Kontribusi awal Meiza pada Classification Service
dan SOP Connector tetap dipertahankan.

### 24.2. Implementation Scope

Perbaikan F47-02 berfokus pada:

- Terminal provider timeout handling.
- RAG provider application-level deadline.
- Static fallback response.
- Explicit RAG provider contract.
- Unexpected error propagation.
- Cancellation propagation.
- Logging privacy.
- HTTP integration regression testing.

Perbaikan tidak mengimplementasikan ulang mekanisme
Gemini-to-Ollama failover.

Integrasi aktual AI-07 dan AI-08 dilakukan melalui
RAG provider sesuai pembagian tanggung jawab
masing-masing komponen.

Missing RAG provider handling tidak diubah pada
tahap ini karena menjadi cakupan F47-03.

### 24.3. Baseline Verification

Sebelum implementasi, repository berada pada
commit `c32fec4`.

| Verification | Result |
|---|---|
| Branch | `ai/AI-06-chat-routing` |
| Baseline commit | `c32fec4` |
| Working tree | Clean |
| Local vs origin | 0 ahead, 0 behind |
| Python version | 3.11.9 |
| Baseline full regression | 615 PASS |

#### 24.3.1. Existing SOP Integration Regression

Command:

```bash
python -m pytest tests/test_sop_integration.py -v
```

Result:

```text
22 passed in 0.13s
```

#### 24.3.2. Existing Combined Regression

Command:

```bash
python -m pytest tests/test_sop_integration.py tests/test_chat_service.py tests/test_chat_endpoint.py tests/test_chat_runtime.py tests/test_chat_integration.py -q
```

Result:

```text
110 passed, 1 warning in 3.73s
```

Seluruh existing tests berhasil lulus sebelum
perubahan produksi F47-02 dilakukan.

### 24.4. Source Code and Contract Inspection

#### 24.4.1. AI-06 Components

| File | Inspection purpose |
|---|---|
| `app/services/sop_service.py` | RAG provider contract and result validation |
| `app/services/chat_service.py` | SOP routing and response composition |
| `app/routers/chat.py` | HTTP response and error mapping |
| `app/services/chat_runtime.py` | Dependency injection and lifecycle |
| `tests/test_sop_integration.py` | Existing provider behavior |
| `tests/test_chat_service.py` | Routing integration behavior |
| `tests/test_chat_endpoint.py` | HTTP response and authentication |
| `tests/test_chat_runtime.py` | Runtime dependency integration |
| `tests/test_chat_integration.py` | E13 and chatbot integration |

Pada implementasi sebelumnya, SOP Connector
memanggil provider melalui:

```python
result = await self._rag_provider.answer(
    text
)
```

Tidak terdapat application-level deadline maupun
terminal timeout handling pada pemanggilan tersebut.

Valid provider results telah diperiksa melalui
`_validate_result()`.

SOP Connector juga telah mendukung valid
`SopResult` dengan `source="fallback"` dan
`fallback=True`.

Chat Service meneruskan hasil SOP Connector:

```python
elif intent == "tanya_sop":
    sop = await self._sop_service.answer(request.text)
    return ChatResponse(
        intent="tanya_sop",
        confidence=confidence,
        answer=sop.answer,
        source=sop.source,
        fallback=sop.fallback,
    )
```

Oleh karena itu, perubahan response handling dapat
dilakukan pada SOP Connector tanpa mengubah
Chat Service orchestration.

#### 24.4.2. AI-08 Reference Implementation

Source code AI-08 diperiksa melalui commit `582a8ee`
tanpa checkout atau merge branch.

Commands:

```bash
git -C .. --no-pager show 582a8ee:ai-service/app/services/failover_service.py

git -C .. --no-pager show 582a8ee:ai-service/app/services/gemini_service.py

git -C .. --no-pager show 582a8ee:ai-service/app/services/ollama_service.py

git -C .. --no-pager show 582a8ee:ai-service/tests/test_failover_service.py
```

| AI-08 capability | Inspection result |
|---|---|
| Asynchronous Gemini generation | Available |
| Asynchronous Ollama generation | Available |
| Gemini application-level timeout | Available |
| Ollama application-level timeout | Available |
| Sequential engine failover | Available |
| Static fallback result | Available |
| Cancellation propagation | Existing implementation |
| Overall RAG provider deadline | Not available in inspected pipeline |
| Typed operational exceptions | Not available |
| AI-06 integration | Pending |

AI-08 menyediakan struktur:

```python
@dataclass(frozen=True)
class GenerationResult:
    answer: str
    source: Literal["rag", "fallback"]
    fallback: bool
    engine: Literal["gemini", "ollama"] | None
```

AI-06 menyediakan struktur:

```python
@dataclass(frozen=True)
class SopResult:
    answer: str
    source: SopSource
    fallback: bool
```

Kedua struktur kompatibel secara semantik pada
field `answer`, `source`, dan `fallback`, tetapi
merupakan tipe objek yang berbeda.

RAG provider aktual perlu mengonversi
`GenerationResult` menjadi `SopResult`.

Contoh konsep integrasi:

```python
generation = await generate_with_failover(prompt)

return SopResult(
    answer=generation.answer,
    source=generation.source,
    fallback=generation.fallback,
)
```

Contoh tersebut merupakan proposed integration flow,
bukan implementasi yang ditambahkan pada F47-02.

#### 24.4.3. Existing C1 Contract

| Parameter | Agreed budget |
|---|---|
| Database routing latency | < 5 seconds |
| Internal backend request | 2 seconds |
| Gemini generation | 8 seconds |
| Ollama generation | 8 seconds |
| Retrieval and overhead | 4 seconds |
| Total generation budget | 20 seconds |
| Backend request timeout | 25 seconds |

Berdasarkan `docs/system-design.md`, kegagalan Gemini
harus diikuti percobaan Ollama selama budget masih
tersedia.

Keberhasilan secondary engine tetap menghasilkan
`fallback=False` apabila jawaban berasal dari
dokumen SOP.

Apabila kedua engine gagal atau generation budget
habis, sistem menghasilkan static fallback dengan
HTTP 200 dan `fallback=True`.

Arahan mentor mengenai target respons 10 detik
belum diterapkan sebagai perubahan kontrak C1
secara sepihak.

### 24.5. Reproduction Testing

Reproduction dilakukan menggunakan simulated
RAG provider pada baseline `c32fec4`.

Tidak dilakukan akses terhadap Gemini, Ollama,
ChromaDB, backend, atau database aktual.

#### 24.5.1. Reproduction Scenarios

| ID | Scenario | Actual outcome |
|---|---|---|
| CONTROL-01 | Successful RAG response | `rag`, `False` |
| CONTROL-02 | Information not found | `rag`, `False` |
| F47-02-A | Generic RuntimeError | Exception propagated |
| F47-02-B | Terminal TimeoutError | Exception propagated |
| F47-02-C | Valid provider fallback | `fallback`, `True` |
| CONTROL-03 | Unexpected TypeError | Exception propagated |
| CONTROL-04 | Cancellation | Cancellation propagated |
| CONTROL-05 | Invalid provider result | RuntimeError propagated |

Seluruh delapan skenario memanggil provider
tepat satu kali.

#### 24.5.2. Reproduction Evidence

Terminal timeout menghasilkan:

```text
Outcome: EXCEPTION PROPAGATED
Exception type: TimeoutError
Exception message: Simulated generation timeout
Provider calls: 1
```

Valid provider fallback menghasilkan:

```text
Outcome: RESPONSE
Answer: Jawaban cadangan simulasi.
Source: fallback
Fallback: True
Provider calls: 1
```

Generic RuntimeError tetap dipropagasikan.

Perilaku tersebut tidak otomatis dikategorikan
sebagai bug karena generic RuntimeError dapat
merepresentasikan unexpected programming error.

#### 24.5.3. Reproduction Summary

| Verification | Result |
|---|---|
| Total reproduction probes | 8 |
| Expected reproduction outcomes | 8/8 |
| Terminal timeout propagation | Reproduced |
| Existing valid fallback support | Confirmed |
| Unexpected error propagation | Confirmed |
| Cancellation propagation | Confirmed |
| Actual provider access | Not performed |
| Production source changes | None |
| Working tree after reproduction | Clean |

### 24.6. Root Cause Analysis

#### 24.6.1. Missing Terminal Timeout Handling

SOP Connector belum membedakan terminal provider
timeout dari unexpected programming errors.

Terminal `TimeoutError` diteruskan kepada caller
tanpa menghasilkan fallback response.

Chat Router tidak memiliki specific handling
terhadap exception tersebut, sehingga kondisi
tersebut dapat berakhir sebagai HTTP 500.

#### 24.6.2. Missing Overall Provider Deadline

AI-08 telah memiliki individual engine timeout.

Namun, keseluruhan pemanggilan RAG provider dapat
mencakup retrieval, context preparation, prompt
construction, generation, dan response processing.

Individual engine timeout tidak membatasi seluruh
proses tersebut.

Application-level deadline ditambahkan pada batas
pemanggilan RAG provider melalui SOP Connector.

#### 24.6.3. Broad Exception Handling in AI-08

AI-08 pada checkpoint `582a8ee` menggunakan:

```python
except Exception as exc:
    logger.warning(
        "Generation provider %s failed (%s)",
        engine,
        type(exc).__name__,
    )
```

Pendekatan tersebut mengisolasi berbagai kegagalan
provider, tetapi juga dapat menangkap unexpected
programming errors.

Keterbatasan ini dicatat sebagai follow-up AI-08.

F47-02 tidak mengubah source code AI-08 dan tidak
mengklaim bahwa broad exception handling pada
generation engine telah diselesaikan.

#### 24.6.4. Selected Responsibility Boundary

| Component | Responsibility |
|---|---|
| Gemini Service | Primary generation |
| Ollama Service | Secondary generation |
| AI-08 Failover Service | Engine switching and generation fallback |
| AI-07 RAG Provider | Retrieval and generation orchestration |
| AI-06 SOP Connector | Provider deadline, terminal timeout handling, and result validation |
| Chat Service | Routing and response composition |
| Chat Router | HTTP interface and error mapping |

Penempatan overall provider deadline pada SOP
Connector merupakan keputusan desain implementer
yang masih memerlukan independent review.

Pendekatan tersebut dipilih untuk menghindari
duplikasi engine failover dan memungkinkan deadline
mencakup keseluruhan pemanggilan RAG provider.

### 24.7. RED Testing

Enam regression tests ditambahkan sebelum perubahan
source code produksi.

| Test scenario | Expected RED | Actual RED |
|---|---|---|
| Terminal provider timeout | FAIL | FAIL |
| Overall provider deadline | FAIL | FAIL |
| RuntimeError propagation | PASS | PASS |
| TypeError propagation | PASS | PASS |
| ValueError propagation | PASS | PASS |
| Provider cancellation | PASS | PASS |
| **Total** | **2 FAIL, 4 PASS** | **2 FAIL, 4 PASS** |

Command:

```bash
python -m pytest tests/test_sop_integration.py -k "f47_02" -v
```

Result:

```text
2 failed, 4 passed, 22 deselected in 0.29s
```

#### 24.7.1. Terminal Timeout Failure

Test:

```text
test_f47_02_terminal_provider_timeout_returns_fallback
```

Actual failure:

```text
TimeoutError: Simulated terminal generation timeout
```

Test membuktikan bahwa terminal timeout masih
dipropagasikan oleh SOP Connector.

#### 24.7.2. Overall Deadline Failure

Test:

```text
test_f47_02_global_provider_deadline_returns_fallback
```

Expected answer:

```text
Maaf, layanan SOP sedang mengalami gangguan.
Silakan coba kembali beberapa saat lagi.
```

Actual answer:

```text
Late generation response.
```

Test membuktikan bahwa provider masih dapat
menghasilkan late response ketika deadline
belum diterapkan.

#### 24.7.3. RED Change Integrity

| File | Insertions | Deletions |
|---|---:|---:|
| `tests/test_sop_integration.py` | 141 | 0 |

Python compilation dan Git whitespace check
berhasil pada tahap RED.

Tidak terdapat perubahan source code produksi.

### 24.8. Implementation

Perubahan source code produksi dilakukan pada:

```text
ai-service/app/services/sop_service.py
```

#### 24.8.1. Generation Budget

Konstanta yang ditambahkan:

```python
SOP_GENERATION_BUDGET_SECONDS = 20
```

Nilai tersebut mengikuti existing C1 contract.

Budget membatasi asynchronous call terhadap
RAG provider setelah input validation.

Budget tidak mencakup keseluruhan request `/chat`,
termasuk stock-summary fetching, classification,
guardrail evaluation, dan overhead sebelum
pemanggilan SOP Connector.

#### 24.8.2. Static Fallback Response

Response template:

```python
SOP_GENERATION_FALLBACK_ANSWER = (
    "Maaf, layanan SOP sedang mengalami gangguan. "
    "Silakan coba kembali beberapa saat lagi."
)
```

Static fallback helper:

```python
@staticmethod
def _generation_fallback_response() -> SopResult:
    """Return a static response for terminal generation timeouts."""

    return SopResult(
        answer=SOP_GENERATION_FALLBACK_ANSWER,
        source="fallback",
        fallback=True,
    )
```

Fallback tidak memberikan informasi prosedur yang
tidak dapat diverifikasi melalui dokumen SOP.

Response template juga tidak menampilkan raw
provider exception atau detail konfigurasi internal.

#### 24.8.3. Explicit RAG Provider Contract

Protocol `RagProvider` diperbarui melalui
method documentation.

Kontrak membedakan:

| Provider outcome | Required behavior |
|---|---|
| Grounded generation success | Valid `SopResult("rag", False)` metadata |
| Secondary-engine success | Valid `SopResult("rag", False)` metadata |
| Retrieval information not found | Return `None` |
| All generation engines failed | Valid fallback `SopResult` |
| Terminal provider timeout | Raise `TimeoutError` |
| Unexpected programming error | Propagate exception |
| Cancellation | Propagate cancellation |

Metadata pada tabel merujuk pada `source` dan
`fallback`, bukan positional constructor arguments.

RAG provider bertanggung jawab menjalankan
mekanisme failover AI-08 sebelum meneruskan
terminal provider timeout.

Individual Gemini timeout yang masih memungkinkan
percobaan Ollama tidak boleh langsung dianggap
sebagai terminal provider timeout.

#### 24.8.4. Application-level Deadline

Pemanggilan provider diperbarui menggunakan
`asyncio.timeout()`.

```python
try:
    async with asyncio.timeout(
        SOP_GENERATION_BUDGET_SECONDS
    ):
        result = await self._rag_provider.answer(
            text
        )

except TimeoutError:
    logger.warning(
        "SOP provider timed out; using static fallback."
    )

    return self._generation_fallback_response()
```

SOP Connector hanya menangkap `TimeoutError`
pada batas pemanggilan provider.

Tidak terdapat general `except Exception`
pada implementasi F47-02.

#### 24.8.5. Updated SOP Answer Flow

```python
async def answer(
    self,
    text: str,
) -> SopResult:
    """Resolve a SOP request within the configured generation budget."""

    text = self._validate_text(text)

    if self._rag_provider is None:
        return self._unavailable_response()

    try:
        async with asyncio.timeout(
            SOP_GENERATION_BUDGET_SECONDS
        ):
            result = await self._rag_provider.answer(
                text
            )

    except TimeoutError:
        # Handle terminal provider timeouts and budget exhaustion.
        # Never expose prompts, credentials, or raw exception details.
        logger.warning(
            "SOP provider timed out; using static fallback."
        )

        return self._generation_fallback_response()

    if result is None:
        return self._unavailable_response()

    return self._validate_result(result)
```

Execution flow:

```text
User request
    |
    v
Chat Service
    |
    v
SOP Connector
    |
    v
Input validation
    |
    v
RAG provider configured?
    |
    +-- No --> Existing unavailable response
    |
    v
asyncio.timeout(20)
    |
    v
RAG provider execution
    |
    +-- Terminal TimeoutError
    |       |
    |       v
    |   Static fallback
    |
    +-- Budget exhausted
    |       |
    |       v
    |   Static fallback
    |
    +-- Unexpected error
    |       |
    |       v
    |   Exception propagation
    |
    +-- Cancellation
    |       |
    |       v
    |   Cancellation propagation
    |
    +-- None
    |       |
    |       v
    |   Information not found
    |
    v
Validate SopResult
    |
    v
Return validated response
```

Missing provider behavior pada diagram masih
mengikuti existing implementation.

Perubahan kondisi tersebut dilakukan secara
terpisah melalui F47-03.

### 24.9. Preservation of Existing Behavior

| Existing behavior | Result |
|---|---|
| Input string validation | Preserved |
| Input whitespace trimming | Preserved |
| Maximum input length | Preserved |
| Successful RAG response | Preserved |
| Provider fallback response | Preserved |
| Information not found response | Preserved |
| Missing provider behavior | Preserved temporarily |
| Response answer trimming | Preserved |
| Source and fallback validation | Preserved |
| Invalid provider result rejection | Preserved |
| Generic RuntimeError propagation | Preserved |
| TypeError propagation | Preserved |
| ValueError propagation | Preserved |
| Cancellation propagation | Preserved |
| Classifier confidence semantics | Preserved |
| Chat Service routing | Preserved |
| Public API response schema | Preserved |

Seluruh 22 existing SOP integration tests
tetap lulus setelah implementasi.

### 24.10. Initial GREEN Testing

Command:

```bash
python -m pytest tests/test_sop_integration.py -k "f47_02" -v
```

Result:

```text
6 passed, 22 deselected in 0.07s
```

| Test group | RED | GREEN |
|---|---|---|
| Terminal provider timeout | FAIL | PASS |
| Overall provider deadline | FAIL | PASS |
| Unexpected error propagation | 3 PASS | 3 PASS |
| Provider cancellation | PASS | PASS |
| **Total** | **2 FAIL, 4 PASS** | **6 PASS** |

#### 24.10.1. Initial SOP Integration Regression

Command:

```bash
python -m pytest tests/test_sop_integration.py -q
```

Result:

```text
28 passed in 0.16s
```

#### 24.10.2. Initial Combined Regression

Command:

```bash
python -m pytest tests/test_sop_integration.py tests/test_chat_service.py tests/test_chat_endpoint.py tests/test_chat_runtime.py tests/test_chat_integration.py -q
```

Result:

```text
116 passed, 1 warning in 3.37s
```

### 24.11. Deadline and Cancellation Verification

#### 24.11.1. Terminal Provider Timeout

Provider disimulasikan menghasilkan:

```python
TimeoutError(
    "Simulated terminal generation timeout"
)
```

Test memverifikasi:

- Valid `SopResult`.
- Exact static fallback answer.
- `source="fallback"`.
- `fallback=True`.
- Tidak terdapat raw exception detail pada answer.
- Provider dipanggil tepat satu kali.

Result: PASS.

#### 24.11.2. Overall Provider Deadline

Untuk menghindari waktu pengujian 20 detik,
generation budget diperkecil menggunakan
pytest monkeypatch:

```python
SOP_GENERATION_BUDGET_SECONDS = 0.01
```

Simulated provider membutuhkan:

```python
await asyncio.sleep(0.05)
```

| Parameter | Test value |
|---|---|
| Simulated deadline | 10 milliseconds |
| Simulated provider delay | 50 milliseconds |
| Expected cancellation | True |
| Expected response | Static fallback |
| Result | PASS |

Test memverifikasi bahwa cooperative provider
menerima cancellation dan late response tidak
dikembalikan.

Nilai tersebut merupakan synthetic test settings,
bukan production latency measurement.

#### 24.11.3. Provider Cancellation Propagation

Simulated provider menghasilkan:

```python
asyncio.CancelledError()
```

Test memastikan cancellation tetap dipropagasikan
dan tidak diubah menjadi static fallback.

Result: PASS.

#### 24.11.4. External Task Cancellation

Pengujian membuat asynchronous task yang menjalankan
SOP Connector.

Provider menunggu pada asynchronous event
hingga caller membatalkan task.

Assertion mencakup:

```python
assert task.cancelled() is True
assert provider_cancelled is True
```

Test juga memverifikasi bahwa provider dipanggil
tepat satu kali.

Task cleanup dilakukan melalui `finally` untuk
menghindari pending task apabila pengujian gagal.

Result: PASS.

### 24.12. Logging Privacy Verification

SOP Connector mencatat warning:

```text
SOP provider timed out; using static fallback.
```

Logging menggunakan pesan tetap tanpa menyertakan
raw exception detail atau pertanyaan pengguna.

Pengujian menggunakan synthetic private markers:

```text
synthetic-private-provider-detail
synthetic-private-sop-question
```

Assertion memverifikasi bahwa kedua marker tidak
terdapat pada captured logs.

Raw exception detail juga tidak terdapat pada
fallback answer.

| Verification | Result |
|---|---|
| Expected timeout warning recorded | PASS |
| Private provider detail absent from logs | PASS |
| Private question absent from logs | PASS |
| Private provider detail absent from response | PASS |
| Provider called exactly once | PASS |

Pengujian ini membuktikan privacy behavior dari
warning logging SOP Connector pada skenario timeout.

Pengujian tidak merupakan audit terhadap seluruh
application logging atau external provider logging.

### 24.13. HTTP Integration Testing

Delapan HTTP integration tests ditambahkan pada:

```text
ai-service/tests/test_chat_service.py
```

Pengujian menggunakan parameterized test:

```text
test_f47_02_http_generation_failure_handling
```

#### 24.13.1. Integration Environment

| Component | Testing method |
|---|---|
| FastAPI application | Isolated actual application |
| Chat Router | Actual implementation |
| Chat Service | Actual implementation |
| Classification Service | Actual implementation |
| SOP Connector | Actual implementation |
| Intent classifier | Mock |
| Guardrail | Mock |
| RAG provider | AsyncMock |
| Backend | `httpx.MockTransport` |
| HTTP client | `httpx.AsyncClient` |
| HTTP transport | `httpx.ASGITransport` |
| Incoming authentication | Dependency override |
| Internal backend authentication | Dummy Bearer token assertion |
| Gemini and Ollama | Not called |

Incoming authentication sengaja diisolasi untuk
memfokuskan pengujian pada routing dan failure handling.

Existing authentication regression tests tetap
dipertahankan tanpa perubahan.

#### 24.13.2. HTTP Error Verification

ASGI transport menggunakan:

```python
httpx.ASGITransport(
    app=app,
    raise_app_exceptions=False,
)
```

Konfigurasi tersebut memungkinkan pengujian
memeriksa actual HTTP 500 response dari aplikasi
ASGI ketika unexpected exception tidak ditangani.

Pengujian tidak hanya mengandalkan exception
propagation dari TestClient.

#### 24.13.3. HTTP Test Scenarios

| Scenario | Expected HTTP | Source | Fallback | Result |
|---|---:|---|---|---|
| Terminal timeout | 200 | `fallback` | True | PASS |
| Deadline exhausted | 200 | `fallback` | True | PASS |
| Valid provider fallback | 200 | `fallback` | True | PASS |
| Successful RAG | 200 | `rag` | False | PASS |
| Information not found | 200 | `rag` | False | PASS |
| Unexpected RuntimeError | 500 | — | — | PASS |
| Unexpected TypeError | 500 | — | — | PASS |
| Unexpected ValueError | 500 | — | — | PASS |

Seluruh delapan skenario berhasil lulus.

#### 24.13.4. Response Schema Verification

Untuk HTTP 200, pengujian memverifikasi exact response
fields:

```python
assert set(body) == {
    "intent",
    "confidence",
    "answer",
    "source",
    "fallback",
}
```

Expected metadata pada simulated classifier:

```python
assert body["intent"] == "tanya_sop"
assert body["confidence"] == 0.9801
```

Confidence tersebut berasal dari simulated raw
classifier confidence `0.980123`.

Pengujian tidak mengganti confidence dengan nilai
konstan khusus fallback pada source code produksi.

#### 24.13.5. Expected Timeout Response

Contoh response berdasarkan synthetic test data:

```json
{
  "intent": "tanya_sop",
  "confidence": 0.9801,
  "answer": "Maaf, layanan SOP sedang mengalami gangguan. Silakan coba kembali beberapa saat lagi.",
  "source": "fallback",
  "fallback": true
}
```

Expected HTTP status: 200.

#### 24.13.6. Unexpected Error Privacy

Seluruh skenario HTTP memverifikasi:

```python
assert private_error not in response.text
```

Unexpected RuntimeError, TypeError, dan ValueError
menghasilkan HTTP 500 tanpa mengembalikan raw
exception detail kepada client.

Tidak terdapat perubahan HTTP 500 menjadi
successful fallback response untuk skenario tersebut.

#### 24.13.7. Backend and Dependency Call Verification

Setiap HTTP integration scenario memverifikasi:

| Dependency | Expected calls |
|---|---:|
| Stock-summary endpoint | 1 |
| Sales-summary endpoint | 0 |
| Classifier | 1 |
| Guardrail | 1 |
| RAG provider | 1 |

Stock-summary request digunakan untuk menyediakan
dynamic product catalog pada guardrail context.

Tidak terdapat sales-summary request pada
jalur `tanya_sop`.

Pengujian juga memverifikasi internal backend
Bearer token menggunakan dummy test token.

#### 24.13.8. HTTP Integration Result

Command:

```bash
python -m pytest tests/test_chat_service.py -k "f47_02" -v
```

Result:

```text
8 passed, 35 deselected, 1 warning in 1.31s
```

### 24.14. Complete F47-02 Regression

Sebanyak 16 automated regression tests ditambahkan.

| Test group | Test count | Result |
|---|---:|---|
| Terminal provider timeout | 1 | PASS |
| Overall provider deadline | 1 | PASS |
| Unexpected error propagation | 3 | PASS |
| Provider cancellation | 1 | PASS |
| External task cancellation | 1 | PASS |
| Logging privacy | 1 | PASS |
| HTTP integration | 8 | PASS |
| **Total** | **16** | **PASS** |

Command:

```bash
python -m pytest tests/test_sop_integration.py tests/test_chat_service.py -k "f47_02" -v
```

Result:

```text
16 passed, 57 deselected, 1 warning in 1.58s
```

### 24.15. Final Combined Regression

Command:

```bash
python -m pytest tests/test_sop_integration.py tests/test_chat_service.py tests/test_chat_endpoint.py tests/test_chat_runtime.py tests/test_chat_integration.py -q
```

| Test suite | Baseline | Added | Final |
|---|---:|---:|---:|
| SOP Integration | 22 | 8 | 30 |
| Chat Service | 35 | 8 | 43 |
| Chat Endpoint | 27 | 0 | 27 |
| Chat Runtime | 17 | 0 | 17 |
| Chat Integration | 9 | 0 | 9 |
| **Total** | **110** | **16** | **126** |

Result:

```text
126 passed, 1 warning in 6.14s
```

Tidak ditemukan regression failure pada combined
test suites.

### 24.16. Full AI Service Regression

Command:

```bash
python -m pytest -q
```

Result:

```text
631 passed, 1 warning in 13.14s
```

#### 24.16.1. Automated Test Suite Progression

| Implementation stage | Automated tests |
|---|---:|
| Initial AI-06 baseline | 495 |
| F47-01 — Partial Product Matching | 513 |
| F47-04 — Stock Snapshot Isolation | 538 |
| Additional Stock Matching | 556 |
| IR47-12/13 — Sales Date Resolution | 581 |
| IR47-14 — Sales Scope Validation | 615 |
| F47-02 — Generation Failure Handling | 631 |

| Verification | Result |
|---|---|
| Initial review baseline | 495 |
| Tests before F47-02 | 615 |
| Additional F47-02 tests | 16 |
| Total review follow-up tests | 136 |
| Final automated tests | 631 |
| Passed | 631 |
| Failed | 0 |
| Warnings | 1 |
| Test execution duration | 13.14 seconds |
| Full regression status | PASS |

#### 24.16.2. Existing Dependency Warning

Warning yang muncul merupakan existing
OpenTelemetry deprecation warning dari
dependency FastAPI.

Warning berkaitan dengan modul:

```text
opentelemetry._logs
```

Warning tersebut tidak menyebabkan
automated test failure.

Tidak dilakukan perubahan dependency
pada implementasi F47-02.

Durasi 13.14 detik merupakan waktu eksekusi
seluruh automated test suite, bukan latency
request chatbot aktual.

### 24.17. OpenAPI Consistency Verification

Command:

```bash
python -c "import json; from pathlib import Path; from app.main import app; saved=json.loads(Path('../docs/openapi-ai-service.json').read_text(encoding='utf-8')); assert saved == app.openapi(); print('OpenAPI consistency: PASS')"
```

Result:

```text
OpenAPI consistency: PASS
```

Tidak terdapat perubahan public API schema.

Fallback response tetap mengikuti existing
ChatResponse contract.

HTTP 500 untuk unexpected programming errors
tetap mengikuti existing FastAPI behavior.

### 24.18. E13 Model Integrity

Model artifact:

```text
ai-service/models/intent_e13.joblib
```

Command:

```powershell
Get-FileHash models/intent_e13.joblib -Algorithm SHA256
```

Expected SHA-256:

```text
7D172D7ACD1A9554B717CB5D9B381BD1E54B3C0D4E3ED554B095B8EB2E27B5DF
```

Actual SHA-256:

```text
7D172D7ACD1A9554B717CB5D9B381BD1E54B3C0D4E3ED554B095B8EB2E27B5DF
```

| Verification | Result |
|---|---|
| E13 SHA-256 integrity | MATCH |
| Model artifact modification | None |
| Classifier retraining | Not performed |
| Guardrail threshold tuning | Not performed |
| Dataset modification | None in working diff |

Model artifact E13 tetap identik dengan baseline.

### 24.19. Formatting and Change Integrity

#### 24.19.1. Initial Formatting Findings

Setelah full regression, Git whitespace check
menemukan trailing whitespace dan blank lines
pada akhir file `sop_service.py`.

Ketiga file yang diubah juga memiliki kondisi
missing final newline.

Formatting correction dilakukan untuk:

- Menghapus trailing whitespace.
- Menghapus excess blank lines pada akhir file.
- Memastikan satu final newline.
- Mempertahankan jenis line ending yang terdeteksi.

Tidak dilakukan perubahan logika yang disengaja
pada tahap formatting correction.

#### 24.19.2. Post-formatting Verification

Commands:

```bash
git diff --check

python -m py_compile app/services/sop_service.py tests/test_sop_integration.py tests/test_chat_service.py

python -m pytest tests/test_sop_integration.py tests/test_chat_service.py -k "f47_02" -q
```

Result:

```text
16 passed, 57 deselected, 1 warning in 1.34s
```

| Verification | Result |
|---|---|
| Formatting correction | Completed |
| Git whitespace check | PASS |
| Python compilation | PASS |
| Post-formatting regression | 16/16 PASS |

Full regression 631 PASS diperoleh sebelum
formatting correction.

Focused regression dijalankan kembali setelah
formatting untuk memverifikasi skenario F47-02.

#### 24.19.3. Final Source Code and Test Changes

Perubahan sebelum penambahan dokumentasi:

| File | Insertions | Deletions |
|---|---:|---:|
| `app/services/sop_service.py` | 58 | 4 |
| `tests/test_chat_service.py` | 257 | 0 |
| `tests/test_sop_integration.py` | 239 | 0 |
| **Total** | **554** | **4** |

#### 24.19.4. Change Scope Verification

| Component | Status |
|---|---|
| SOP Connector | Modified |
| SOP Integration Tests | Modified |
| Chat Service Tests | Modified |
| Chat Service orchestration | Unchanged |
| Chat Router | Unchanged |
| Chat Runtime | Unchanged |
| Stock Service | Unchanged |
| Sales Service | Unchanged |
| Classification Service | Unchanged |
| Model E13 | Unchanged |
| Dataset files | Unchanged in working diff |
| Public API schema | Unchanged |
| AI-08 source code | Unchanged |
| AI-09 guardrail configuration | Unchanged |
| Backend and frontend | Unchanged |
| Dependencies | Unchanged |

Perubahan produksi terbatas pada SOP Connector.

### 24.20. Scope and Limitations

#### 24.20.1. Provider Deadline Boundary

Application-level deadline 20 detik mencakup
pemanggilan RAG provider.

Deadline belum mencakup keseluruhan request `/chat`
karena stock-summary fetching, classification, dan
guardrail evaluation terjadi sebelum SOP Connector
dipanggil.

End-to-end generation latency masih perlu
diukur setelah seluruh dependency aktual
terintegrasi.

#### 24.20.2. Cooperative Cancellation

Implementasi menggunakan `asyncio.timeout()`.

Deadline bergantung pada cooperative cancellation
dan asynchronous provider behavior.

Provider yang memblokir event loop, menahan
CancelledError, atau membutuhkan cleanup
berkepanjangan dapat menyebabkan waktu eksekusi
melewati deadline.

Pengujian membuktikan cancellation terhadap
simulated cooperative provider, bukan hard
execution limit terhadap seluruh provider aktual.

#### 24.20.3. Provider Exception Contract

`TimeoutError` yang keluar dari RAG provider
diperlakukan sebagai terminal provider timeout.

RAG provider wajib menangani individual engine
failures sesuai mekanisme AI-08 sebelum
meneruskan terminal timeout.

F47-02 tidak menangkap semua generic exceptions
sebagai fallback.

Non-timeout operational failures perlu dikonversi
menjadi valid fallback `SopResult` oleh provider
sesuai kontrak integrasi.

Typed operational exception hierarchy belum
diperkenalkan pada implementasi ini.

#### 24.20.4. Remaining Limitations

| Limitation | Status |
|---|---|
| Actual RAG provider integration | Pending |
| Actual Gemini-Ollama integration | Pending |
| AI-08 broad exception handling | Follow-up required |
| Missing RAG provider handling | F47-03 pending |
| End-to-end deadline verification | Pending |
| Production latency measurement | Pending |
| Actual guardrail acceptance | Pending |
| Live backend acceptance | Pending |
| Independent re-review | Pending |
| Final PR approval | Pending |

Pengujian menggunakan simulated providers dan
mocked HTTP.

Tidak dilakukan actual provider shutdown,
pengujian API quota exhaustion, atau
production network failure testing.

Hasil pengujian F47-02 tidak merupakan
bukti final AI-08 acceptance.

### 24.21. Resolution Summary

| Item | Implementation status |
|---|---|
| Source code inspection | Completed |
| C1 contract inspection | Completed |
| AI-08 compatibility inspection | Completed |
| Reproduction testing | 8/8 expected outcomes |
| Initial RED testing | 2 failed, 4 passed (expected) |
| Terminal timeout handling | Implemented |
| RAG provider deadline | Implemented |
| Static fallback response | Implemented |
| RAG provider contract documentation | Updated |
| Initial GREEN testing | 6/6 PASS |
| Initial SOP integration regression | 28/28 PASS |
| Initial combined regression | 116/116 PASS |
| External task cancellation | PASS |
| Logging privacy | PASS |
| HTTP integration | 8/8 PASS |
| Complete F47-02 regression | 16/16 PASS |
| Final combined regression | 126/126 PASS |
| Full AI Service regression | 631/631 PASS |
| OpenAPI consistency | PASS |
| E13 artifact integrity | MATCH |
| Post-formatting regression | 16/16 PASS |
| Git whitespace check | PASS |
| Actual provider integration | Pending |
| Independent re-review | Pending |

Conclusion:

Tindak lanjut F47-02 telah diimplementasikan pada
batas SOP Connector AI-06 untuk menangani terminal
provider timeout dan overall RAG provider deadline.

Kedua kondisi tersebut menghasilkan static fallback
dengan HTTP 200, `source="fallback"`, dan
`fallback=True` pada skenario yang diuji.

Valid RAG responses, valid provider fallback,
dan information-not-found responses tetap
dipertahankan.

Unexpected programming errors, invalid provider
results, dan cancellation tidak diubah menjadi
successful fallback response.

Implementasi tidak menduplikasi engine failover
AI-08 dan tidak mengubah source code generation
providers.

Sebanyak 16 automated regression tests baru
ditambahkan, terdiri atas delapan SOP Integration
tests dan delapan HTTP integration tests pada
Chat Service test suite.

Hasil pengujian menunjukkan 126/126 PASS pada
combined regression dan 631/631 PASS pada full
AI Service regression.

Post-formatting regression menghasilkan
16/16 PASS dengan Git whitespace check bersih.

OpenAPI consistency tetap terverifikasi dan
model artifact E13 tetap identik berdasarkan
SHA-256.

Implementasi siap diajukan untuk independent
re-review setelah dokumentasi dan commit selesai.

F47-02 dinyatakan addressed pada cakupan
SOP Connector dan simulated HTTP integration,
bukan final acceptance terhadap pipeline
generation aktual.

F47-03 mengenai missing RAG provider
ditindaklanjuti secara terpisah.

PR #47 tetap berstatus Draft selama remaining
review findings, contract decisions, dependency
integration, dan acceptance testing masih
dalam proses penyelesaian.


---

## 25. Follow-up Review — F47-03 Missing RAG Provider

### 25.1. Background

| Field | Description |
|---|---|
| Task | AI-06 — Chat Routing |
| Pull request | #47 |
| Related finding | F47-03 |
| Reviewers | Abdur Rachman and Meiza Zafira Angraini |
| Initial SOP Connector implementation | Meiza Zafira Angraini |
| Follow-up implementation and testing | Ulya Sara |
| Implementation baseline | `5d2083c` |
| Environment | Windows, Python 3.11.9 |
| Testing framework | pytest 9.2.0 |
| Baseline automated tests | 631 |

Review terhadap PR #47 mengidentifikasi bahwa SOP
Connector belum membedakan missing RAG provider
dengan retrieval information not found.

Pada implementasi sebelumnya, kedua kondisi
menghasilkan jawaban bahwa informasi SOP belum
tersedia dalam dokumen toko.

Kondisi tersebut tidak tepat ketika RAG provider
belum dikonfigurasi karena proses retrieval
belum dilakukan.

Berdasarkan pembagian tanggung jawab terbaru,
implementasi lanjutan AI-06 dikerjakan oleh Ulya.

Kontribusi awal Meiza pada Classification Service
dan SOP Connector tetap dipertahankan.

### 25.2. Implementation Scope

Perbaikan F47-03 mencakup:

- Explicit missing provider fallback response.
- Separation of missing provider and information not found.
- Preservation of F47-02 timeout handling.
- Updated Chat Runtime documentation.
- Updated existing regression tests.
- Additional response distinction testing.
- HTTP integration without RAG provider.
- Authentication and runtime lifecycle verification.

Tidak dilakukan perubahan terhadap model intent,
guardrail threshold, backend endpoint, generation
engine, maupun public API schema.

### 25.3. Baseline Verification

Sebelum implementasi, repository berada pada
commit `5d2083c`.

| Verification | Result |
|---|---|
| Branch | `ai/AI-06-chat-routing` |
| Baseline commit | `5d2083c` |
| Working tree | Clean |
| Local vs origin | 0 ahead, 0 behind |
| Python version | 3.11.9 |
| Baseline full regression | 631 PASS |

#### 25.3.1. SOP and Runtime Baseline

Command:

```bash
python -m pytest tests/test_sop_integration.py tests/test_chat_runtime.py -q
```

Result:

```text
47 passed, 1 warning in 2.12s
```

#### 25.3.2. Combined Baseline

Command:

```bash
python -m pytest tests/test_sop_integration.py tests/test_chat_service.py tests/test_chat_endpoint.py tests/test_chat_runtime.py tests/test_chat_integration.py -q
```

Result:

```text
126 passed, 1 warning in 5.29s
```

Seluruh existing regression tests pada combined
test suites berhasil lulus sebelum perubahan.

### 25.4. Source Code Inspection

#### 25.4.1. Existing SOP Connector

Pada baseline `5d2083c`, missing provider
menggunakan:

```python
if self._rag_provider is None:
    return self._unavailable_response()
```

Retrieval information not found menggunakan:

```python
if result is None:
    return self._unavailable_response()
```

Kedua kondisi menggunakan helper:

```python
@staticmethod
def _unavailable_response() -> SopResult:

    return SopResult(
        answer=SOP_UNAVAILABLE_ANSWER,
        source="rag",
        fallback=False,
    )
```

Akibatnya, kondisi missing provider tidak dapat
dibedakan dari kondisi retrieval yang tidak
menemukan informasi.

#### 25.4.2. Existing Regression Tests

| Existing test | Required follow-up |
|---|---|
| `test_sop_without_rag_provider` | Update expected missing provider response |
| `test_optional_rag_uses_existing_unavailable_response` | Update expected runtime response |
| `test_sop_information_not_found` | Preserve existing behavior |
| F47-02 regression tests | Preserve existing behavior |

Dua existing tests secara eksplisit mengharapkan
response semantics lama.

Kedua tests tersebut diperbarui, bukan dihapus
tanpa pengganti.

Existing information-not-found test dipertahankan
sebagai positive control.

### 25.5. Reproduction Testing

Reproduction dilakukan menggunakan simulated
RAG providers pada baseline `5d2083c`.

Tidak dilakukan koneksi terhadap Gemini, Ollama,
ChromaDB, backend, atau database aktual.

#### 25.5.1. Reproduction Scenarios

| Scenario | Actual source | Actual fallback | Provider calls |
|---|---|---|---:|
| Missing RAG provider | `rag` | False | 0 |
| Retrieval information not found | `rag` | False | 1 |
| Successful RAG | `rag` | False | 1 |
| Valid provider fallback | `fallback` | True | 1 |
| Terminal provider timeout | `fallback` | True | 1 |

Missing provider menghasilkan:

```text
Answer: Maaf, informasi SOP yang Anda tanyakan belum tersedia dalam dokumen SOP toko.
Source: rag
Fallback: False
Provider configured: False
Provider calls: 0
```

Retrieval information not found menghasilkan:

```text
Answer: Maaf, informasi SOP yang Anda tanyakan belum tersedia dalam dokumen SOP toko.
Source: rag
Fallback: False
Provider configured: True
Provider calls: 1
```

#### 25.5.2. Comparison Evidence

```text
Identical response: True
Identical answer: True
Identical source: True
Identical fallback flag: True
```

Seluruh comparison menghasilkan `True`.

Hasil tersebut membuktikan bahwa kondisi provider
yang belum tersedia menghasilkan respons identik
dengan kondisi retrieval information not found.

#### 25.5.3. Reproduction Summary

| Verification | Result |
|---|---|
| Total reproduction probes | 5 |
| Expected reproduction outcomes | 5/5 |
| Missing provider ambiguity | Reproduced |
| Existing successful RAG behavior | Confirmed |
| Existing provider fallback behavior | Confirmed |
| F47-02 terminal timeout handling | Preserved |
| Production source changes | None |
| Working tree after reproduction | Clean |

### 25.6. Root Cause Analysis

#### 25.6.1. Shared Response Helper

Root cause berasal dari penggunaan
`_unavailable_response()` untuk dua kondisi
yang berbeda secara semantik.

Missing RAG provider merupakan kondisi layanan
yang belum tersedia.

Information not found merupakan hasil dari
provider yang telah dipanggil tetapi tidak
menemukan informasi relevan.

Sistem tidak boleh menyimpulkan bahwa informasi
tidak tersedia dalam dokumen SOP ketika proses
retrieval belum dilakukan.

#### 25.6.2. Selected Response Contract

| Condition | HTTP status | Source | Fallback |
|---|---:|---|---|
| Missing RAG provider | 200 | `fallback` | True |
| Retrieval information not found | 200 | `rag` | False |
| Successful RAG | 200 | `rag` | False |
| Valid provider fallback | 200 | `fallback` | True |
| Terminal provider timeout | 200 | `fallback` | True |
| Unexpected provider error | 500 | — | — |
| Chat Runtime unavailable | 503 | — | — |

Pendekatan yang dipilih mempertahankan Chat Runtime
agar tetap dapat melayani routing selain SOP ketika
RAG provider belum tersedia.

Missing RAG provider hanya memengaruhi jalur
`tanya_sop` yang memerlukan retrieval dan generation.

Pemilihan HTTP 200 dengan fallback metadata
merupakan proposed implementation decision,
bukan persetujuan kontrak baru dari reviewer.

### 25.7. RED Testing

Dua existing tests diperbarui dan satu regression
test baru ditambahkan sebelum perubahan source
code produksi.

Existing information-not-found test digunakan
sebagai positive control.

| Test scenario | Expected RED | Actual RED |
|---|---|---|
| Missing RAG provider | FAIL | FAIL |
| Information not found | PASS | PASS |
| Three response distinctions | FAIL | FAIL |
| Missing provider runtime | FAIL | FAIL |
| **Total** | **3 FAIL, 1 PASS** | **3 FAIL, 1 PASS** |

Command:

```bash
python -m pytest tests/test_sop_integration.py tests/test_chat_runtime.py -k "f47_03 or test_sop_information_not_found" -v
```

Result:

```text
3 failed, 1 passed, 44 deselected, 1 warning in 2.24s
```

#### 25.7.1. Failure Evidence

Expected answer:

```text
Maaf, layanan SOP sementara belum tersedia.
Silakan coba kembali beberapa saat lagi.
```

Actual answer:

```text
Maaf, informasi SOP yang Anda tanyakan belum tersedia dalam dokumen SOP toko.
```

Ketiga expected failures terjadi karena source
code produksi masih menggunakan response
semantics lama.

Existing information-not-found test tetap lulus.

#### 25.7.2. RED Change Integrity

| Verification | Result |
|---|---|
| Python compilation | PASS |
| Git whitespace check | PASS |
| Modified files | 2 |
| Insertions | 133 |
| Deletions | 10 |
| Production code changes | None |
| RED status | Expected failures reproduced |

### 25.8. Implementation

#### 25.8.1. Missing Provider Response Constant

Konstanta berikut ditambahkan pada:

`ai-service/app/services/sop_service.py`

```python
SOP_PROVIDER_UNAVAILABLE_ANSWER = (
    "Maaf, layanan SOP sementara belum tersedia. "
    "Silakan coba kembali beberapa saat lagi."
)
```

Response template tersebut menjelaskan bahwa
layanan SOP belum tersedia tanpa mengklaim
ketidaktersediaan informasi dalam dokumen.

#### 25.8.2. Missing Provider Response Helper

```python
@staticmethod
def _provider_unavailable_response() -> SopResult:
    """Return a fallback when no RAG provider is configured."""

    return SopResult(
        answer=SOP_PROVIDER_UNAVAILABLE_ANSWER,
        source="fallback",
        fallback=True,
    )
```

#### 25.8.3. Updated Missing Provider Branch

```python
if self._rag_provider is None:
    return self._provider_unavailable_response()
```

Missing provider branch tetap berada setelah
input validation dan sebelum application-level
provider deadline.

Tidak dilakukan pemanggilan provider maupun
generation ketika provider belum dikonfigurasi.

#### 25.8.4. Preservation of Information Not Found

Existing behavior tetap menggunakan:

```python
if result is None:
    return self._unavailable_response()
```

Kondisi tersebut hanya dicapai setelah provider
dipanggil dan mengembalikan `None`.

#### 25.8.5. Response Helper Responsibilities

| Helper | Responsibility | Source | Fallback |
|---|---|---|---|
| `_unavailable_response()` | Information not found | `rag` | False |
| `_provider_unavailable_response()` | Missing RAG provider | `fallback` | True |
| `_generation_fallback_response()` | Terminal timeout or deadline exhausted | `fallback` | True |

#### 25.8.6. Updated SOP Answer Flow

```python
async def answer(
    self,
    text: str,
) -> SopResult:
    """Resolve a SOP request within the configured generation budget."""

    text = self._validate_text(text)

    if self._rag_provider is None:
        return self._provider_unavailable_response()

    try:
        async with asyncio.timeout(
            SOP_GENERATION_BUDGET_SECONDS
        ):
            result = await self._rag_provider.answer(
                text
            )

    except TimeoutError:
        # Handle terminal provider timeouts and budget exhaustion.
        # Never expose prompts, credentials, or raw exception details.
        logger.warning(
            "SOP provider timed out; using static fallback."
        )

        return self._generation_fallback_response()

    if result is None:
        return self._unavailable_response()

    return self._validate_result(result)
```

F47-02 deadline handling, exception handling,
logging, dan result validation tetap dipertahankan.

#### 25.8.7. Chat Runtime Documentation

Docstring pada `app/services/chat_runtime.py`
diperbarui untuk menjelaskan bahwa RAG provider
merupakan optional dependency.

```python
"""Yield a ready service or None; never bypass an absent guardrail.

The composition root must provide the reviewed guardrail.

The RAG provider is optional. When it is not configured, SOP requests
return a service-unavailable fallback with source="fallback" and
fallback=True.

Missing RAG configuration does not disable database routing, complaint
handling, or out-of-scope handling.
"""
```

Perubahan pada file tersebut hanya berupa
documentation update.

Tidak terdapat perubahan terhadap lifecycle,
dependency injection, backend configuration,
maupun guardrail requirement.

### 25.9. Initial GREEN Testing

Command:

```bash
python -m pytest tests/test_sop_integration.py tests/test_chat_runtime.py -k "f47_03 or test_sop_information_not_found" -v
```

Result:

```text
4 passed, 44 deselected, 1 warning in 1.37s
```

| Scenario | RED | GREEN |
|---|---|---|
| Missing RAG provider | FAIL | PASS |
| Information not found | PASS | PASS |
| Three response distinctions | FAIL | PASS |
| Missing provider runtime | FAIL | PASS |
| **Total** | **3 FAIL, 1 PASS** | **4 PASS** |

#### 25.9.1. SOP and Runtime Regression

```bash
python -m pytest tests/test_sop_integration.py tests/test_chat_runtime.py -q
```

Result:

```text
48 passed, 1 warning in 1.51s
```

#### 25.9.2. Initial Combined Regression

```bash
python -m pytest tests/test_sop_integration.py tests/test_chat_service.py tests/test_chat_endpoint.py tests/test_chat_runtime.py tests/test_chat_integration.py -q
```

Result:

```text
127 passed, 1 warning in 4.64s
```

### 25.10. Response Distinction Verification

Regression test:

```text
test_f47_03_distinguishes_missing_provider_from_other_outcomes
```

Test memverifikasi tiga kondisi berbeda dalam satu
asynchronous execution:

| Condition | Expected source | Expected fallback | Result |
|---|---|---|---|
| Missing provider | `fallback` | True | PASS |
| Information not found | `rag` | False | PASS |
| Terminal provider timeout | `fallback` | True | PASS |

Selain response metadata, test memverifikasi
bahwa ketiga kondisi menghasilkan response
templates yang berbeda.

Configured provider dipanggil tepat dua kali,
masing-masing untuk information not found dan
terminal provider timeout.

Missing provider tidak membutuhkan invocation
terhadap RAG provider.

### 25.11. F47-02 Preservation

Command:

```bash
python -m pytest tests/test_sop_integration.py tests/test_chat_service.py -k "f47_02" -v
```

Result:

```text
16 passed, 58 deselected, 1 warning in 1.32s
```

| Existing F47-02 behavior | Result |
|---|---|
| Terminal provider timeout | PASS |
| Overall provider deadline | PASS |
| Unexpected RuntimeError propagation | PASS |
| Unexpected TypeError propagation | PASS |
| Unexpected ValueError propagation | PASS |
| Provider cancellation | PASS |
| External task cancellation | PASS |
| Logging privacy | PASS |
| HTTP integration scenarios | 8/8 PASS |

Tidak terdapat regression failure terhadap
generation failure handling F47-02.

Generation budget tetap 20 detik sesuai
existing C1 contract.

### 25.12. HTTP and Runtime Integration Testing

Lima HTTP integration tests baru ditambahkan
pada `tests/test_chat_runtime.py`.

Parameterized test:

```text
test_f47_03_http_without_rag_provider
```

#### 25.12.1. Integration Environment

| Component | Testing method |
|---|---|
| FastAPI application | Actual application |
| Application lifespan | Actual implementation |
| Chat Router | Actual implementation |
| Chat Runtime | Actual implementation |
| Chat Service | Actual implementation |
| Classification Service | Actual implementation |
| SOP Connector | Actual implementation |
| Intent classifier | Mock |
| Guardrail | Mock |
| RAG provider | Not injected |
| Backend | `httpx.MockTransport` |
| HTTP client | FastAPI TestClient |
| Incoming authentication | Actual dependency with dummy service token |
| Internal authentication | Dummy Bearer token assertion |

Pengujian menggunakan existing `deps` fixture.

Berbeda dengan isolated HTTP integration
F47-02, incoming authentication tidak di-bypass
pada pengujian ini.

RAG provider dibuat tidak tersedia melalui:

```python
monkeypatch.setattr(
    main.app.state,
    "chat_rag_provider",
    None,
    raising=False,
)
```

#### 25.12.2. HTTP Test Scenarios

| Scenario | HTTP status | Source | Fallback | Result |
|---|---:|---|---|---|
| SOP provider unavailable | 200 | `fallback` | True | PASS |
| Stock routing preserved | 200 | `database` | False | PASS |
| Sales routing preserved | 200 | `database` | False | PASS |
| Complaint routing preserved | 200 | `keluhan` | False | PASS |
| Out-of-scope preserved | 200 | `out_of_scope` | False | PASS |

Seluruh jalur yang diuji tetap menghasilkan
respons sesuai kontrak ketika RAG provider
belum dikonfigurasi.

#### 25.12.3. Response Schema Verification

Seluruh authorized HTTP requests menghasilkan
lima response fields:

```python
assert set(body) == {
    "intent",
    "confidence",
    "answer",
    "source",
    "fallback",
}
```

Simulated raw confidence:

```text
0.980123
```

Expected response confidence:

```text
0.9801
```

Confidence semantics tetap dipertahankan.

Tidak terdapat perubahan OOS confidence
policy pada F47-03.

#### 25.12.4. Missing Provider Response Example

```json
{
  "intent": "tanya_sop",
  "confidence": 0.9801,
  "answer": "Maaf, layanan SOP sementara belum tersedia. Silakan coba kembali beberapa saat lagi.",
  "source": "fallback",
  "fallback": true
}
```

HTTP status: 200.

Confidence pada contoh tersebut merupakan
synthetic test data, bukan actual E13
prediction confidence.

#### 25.12.5. Backend Request Verification

| Scenario | Stock-summary calls | Sales-summary calls | RAG calls |
|---|---:|---:|---:|
| SOP provider unavailable | 1 | 0 | 0 |
| Stock routing | 1 | 0 | 0 |
| Sales routing | 1 | 1 | 0 |
| Complaint routing | 1 | 0 | 0 |
| Out-of-scope | 1 | 0 | 0 |

Stock-summary request tetap dilakukan untuk
menyediakan product catalog pada dynamic
guardrail context.

Tidak terdapat generation invocation pada
seluruh missing-provider scenarios.

Setiap authorized request memanggil classifier
dan guardrail tepat satu kali.

#### 25.12.6. Authentication Verification

Setiap skenario juga menjalankan HTTP request
tanpa authorization header.

Expected HTTP status:

```text
401 Unauthorized
```

Pengujian memastikan unauthorized request
tidak menyebabkan tambahan classifier,
guardrail, backend, maupun RAG provider calls.

| Authentication verification | Result |
|---|---|
| Authorized requests | 5/5 HTTP 200 |
| Unauthorized requests | 5/5 HTTP 401 |
| Additional classifier invocation | None |
| Additional guardrail invocation | None |
| Additional backend request | None |
| RAG provider invocation | None |

Missing RAG provider tidak menyebabkan bypass
terhadap authentication enforcement.

#### 25.12.7. Runtime Lifecycle Verification

Pengujian memverifikasi:

- Chat Service tersedia selama application lifespan.
- Backend client dibuat tepat satu kali.
- Backend client belum ditutup selama runtime.
- Backend client ditutup setelah runtime selesai.
- `chat_service` dihapus dari application state.
- `intent_service` dihapus dari application state.
- Intent Service initialization dipanggil satu kali.

| Lifecycle verification | Result |
|---|---|
| Chat Runtime initialization | PASS |
| Backend client lifecycle | PASS |
| Application state cleanup | PASS |
| Intent Service initialization | PASS |

#### 25.12.8. HTTP Integration Result

Command:

```bash
python -m pytest tests/test_chat_runtime.py -k "test_f47_03_http_without_rag_provider" -v
```

Result:

```text
5 passed, 17 deselected, 1 warning in 1.25s
```

### 25.13. Complete F47-03 Regression

| Test group | Count | Result |
|---|---:|---|
| Updated missing provider test | 1 | PASS |
| Updated runtime test | 1 | PASS |
| New response distinction test | 1 | PASS |
| Existing information-not-found control | 1 | PASS |
| New HTTP integration tests | 5 | PASS |
| **Total selected tests** | **9** | **PASS** |

Command:

```bash
python -m pytest tests/test_sop_integration.py tests/test_chat_runtime.py -k "f47_03 or test_sop_information_not_found" -v
```

Result:

```text
9 passed, 44 deselected, 1 warning in 1.33s
```

Total automated test suite bertambah enam
test cases.

Dua existing tests diperbarui dan satu
existing positive control dipertahankan.

### 25.14. Final Combined Regression

#### 25.14.1. Final SOP and Runtime Regression

Command:

```bash
python -m pytest tests/test_sop_integration.py tests/test_chat_runtime.py -q
```

Result:

```text
53 passed, 1 warning in 1.71s
```

#### 25.14.2. Combined Regression

Command:

```bash
python -m pytest tests/test_sop_integration.py tests/test_chat_service.py tests/test_chat_endpoint.py tests/test_chat_runtime.py tests/test_chat_integration.py -q
```

| Test suite | Baseline | Added | Final |
|---|---:|---:|---:|
| SOP Integration | 30 | 1 | 31 |
| Chat Service | 43 | 0 | 43 |
| Chat Endpoint | 27 | 0 | 27 |
| Chat Runtime | 17 | 5 | 22 |
| Chat Integration | 9 | 0 | 9 |
| **Total** | **126** | **6** | **132** |

Result:

```text
132 passed, 1 warning in 4.63s
```

Tidak terdapat regression failure pada combined
test suites.

### 25.15. Full AI Service Regression

Command:

```bash
python -m pytest -q
```

Result:

```text
637 passed, 1 warning in 14.55s
```

#### 25.15.1. Automated Test Suite Progression

| Implementation stage | Automated tests |
|---|---:|
| Initial AI-06 baseline | 495 |
| F47-01 — Partial Product Matching | 513 |
| F47-04 — Stock Snapshot Isolation | 538 |
| Additional Stock Matching | 556 |
| IR47-12/13 — Sales Date Resolution | 581 |
| IR47-14 — Sales Scope Validation | 615 |
| F47-02 — Generation Failure Handling | 631 |
| F47-03 — Missing RAG Provider | 637 |

| Verification | Result |
|---|---|
| Initial review baseline | 495 |
| Tests before F47-03 | 631 |
| Additional F47-03 tests | 6 |
| Total review follow-up tests | 142 |
| Final automated tests | 637 |
| Passed | 637 |
| Failed | 0 |
| Warnings | 1 |
| Execution duration | 14.55 seconds |
| Full regression status | PASS |

#### 25.15.2. Existing Dependency Warning

Warning berasal dari existing OpenTelemetry
deprecation warning pada dependency FastAPI.

Tidak dilakukan perubahan dependency pada
implementasi F47-03.

Durasi 14.55 detik merupakan waktu eksekusi
seluruh automated test suite, bukan latency
request chatbot aktual.

### 25.16. OpenAPI Consistency Verification

Command:

```bash
python -c "import json; from pathlib import Path; from app.main import app; saved=json.loads(Path('../docs/openapi-ai-service.json').read_text(encoding='utf-8')); assert saved == app.openapi(); print('OpenAPI consistency: PASS')"
```

Result:

```text
OpenAPI consistency: PASS
```

Tidak terdapat perubahan public API schema.

Response metadata F47-03 menggunakan nilai
yang telah didukung oleh existing ChatResponse
contract.

Perubahan response semantics tetap memerlukan
independent review.

### 25.17. E13 Model Integrity

Model artifact:

```text
ai-service/models/intent_e13.joblib
```

Command:

```powershell
Get-FileHash models/intent_e13.joblib -Algorithm SHA256
```

Expected SHA-256:

```text
7D172D7ACD1A9554B717CB5D9B381BD1E54B3C0D4E3ED554B095B8EB2E27B5DF
```

Actual SHA-256:

```text
7D172D7ACD1A9554B717CB5D9B381BD1E54B3C0D4E3ED554B095B8EB2E27B5DF
```

| Verification | Result |
|---|---|
| E13 artifact integrity | MATCH |
| Model artifact modification | None |
| Classifier retraining | Not performed |
| Guardrail threshold tuning | Not performed |
| Dataset modification | None in working diff |

### 25.18. Change Integrity

#### 25.18.1. Source Code and Test Changes

Perubahan sebelum penambahan dokumentasi
dan final newline correction:

| File | Insertions | Deletions |
|---|---:|---:|
| `app/services/chat_runtime.py` | 8 | 2 |
| `app/services/sop_service.py` | 16 | 1 |
| `tests/test_chat_runtime.py` | 244 | 6 |
| `tests/test_sop_integration.py` | 94 | 4 |
| **Total** | **362** | **13** |

#### 25.18.2. Change Scope Verification

| Component | Status |
|---|---|
| SOP Connector | Modified |
| Chat Runtime documentation | Updated |
| Chat Runtime logic | Unchanged |
| SOP Integration Tests | Updated |
| Chat Runtime Tests | Updated |
| Chat Service orchestration | Unchanged |
| Chat Router | Unchanged |
| Classification Service | Unchanged |
| Stock Service | Unchanged |
| Sales Service | Unchanged |
| E13 model artifact | Unchanged |
| Public API schema | Unchanged |
| AI-08 generation providers | Unchanged |
| AI-09 guardrail configuration | Unchanged |
| Backend and frontend | Unchanged |
| Dependencies | Unchanged |

Perubahan logika produksi terbatas pada
missing provider branch di SOP Connector.

#### 25.18.3. Documentation Consistency

Historical evidence pada QA Report Section 24
dipertahankan karena mendokumentasikan kondisi
sebelum implementasi F47-03.

Section 25 mendokumentasikan perubahan response
semantics setelah F47-03.

Hasil pengujian sebelumnya tidak ditulis ulang
seolah-olah telah menggunakan perilaku baru.

### 25.19. Scope and Limitations

#### 25.19.1. Simulated Dependencies

Pengujian menggunakan actual application dan
routing components dengan simulated classifier,
guardrail, serta backend.

Hasil HTTP integration bukan pengujian actual
E13 classification accuracy maupun AI-09
guardrail acceptance.

Out-of-scope scenario menggunakan controlled
guardrail rejection, bukan held-out OOS dataset.

#### 25.19.2. Missing Provider Boundary

Implementasi F47-03 menangani kondisi dependency
RAG provider yang tidak dikonfigurasi.

Implementasi tidak mendeteksi seluruh kemungkinan
kegagalan startup maupun operational failures
dari provider yang sudah dikonfigurasi.

Terminal timeout handling tetap mengikuti
implementasi F47-02.

#### 25.19.3. Remaining Limitations

| Limitation | Status |
|---|---|
| Actual RAG provider integration | Pending |
| Actual Gemini-Ollama integration | Pending |
| Actual guardrail acceptance | Pending |
| Live backend acceptance | Pending |
| Production latency measurement | Pending |
| End-to-end deadline verification | Pending |
| Proposed missing provider response approval | Pending |
| Independent re-review | Pending |
| Final PR approval | Pending |

HTTP 200 dengan fallback metadata dipilih untuk
mempertahankan availability jalur chatbot lainnya.

Keputusan tersebut masih perlu dikonfirmasi
melalui independent review dan koordinasi
kontrak integrasi.

### 25.20. Resolution Summary

| Item | Implementation status |
|---|---|
| Baseline verification | Completed |
| Source code inspection | Completed |
| Reproduction testing | 5/5 expected outcomes |
| Initial RED testing | 3 failed, 1 passed (expected) |
| Missing provider response template | Implemented |
| Missing provider response helper | Implemented |
| Runtime documentation | Updated |
| Initial GREEN testing | 4/4 PASS |
| F47-02 preservation | 16/16 PASS |
| Response distinction verification | PASS |
| HTTP integration | 5/5 PASS |
| Authentication enforcement | PASS |
| Runtime lifecycle verification | PASS |
| Complete F47-03 regression | 9/9 PASS |
| Final SOP and Runtime regression | 53/53 PASS |
| Final combined regression | 132/132 PASS |
| Full AI Service regression | 637/637 PASS |
| OpenAPI consistency | PASS |
| E13 artifact integrity | MATCH |
| Independent re-review | Pending |

Conclusion:

Tindak lanjut F47-03 telah diimplementasikan
untuk membedakan missing RAG provider dengan
retrieval information not found.

Missing provider menghasilkan static
service-unavailable fallback dengan HTTP 200,
`source="fallback"`, dan `fallback=True`
pada skenario yang diuji.

Information-not-found response tetap
menggunakan `source="rag"` dan `fallback=False`
setelah provider dikonfigurasi dan mengembalikan
`None`.

Generation failure handling, terminal timeout,
application-level deadline, dan cancellation
behavior dari F47-02 tetap dipertahankan.

Lima HTTP integration scenarios membuktikan
bahwa missing RAG provider tidak menonaktifkan
jalur stock, sales, complaint, maupun
out-of-scope pada simulated environment.

Authentication enforcement dan runtime resource
cleanup tetap berfungsi.

Sebanyak enam automated regression tests baru
ditambahkan dan dua existing tests diperbarui.

Hasil pengujian menunjukkan 132/132 PASS pada
combined regression dan 637/637 PASS pada
full AI Service regression.

OpenAPI consistency tetap terverifikasi dan
model E13 tetap identik berdasarkan SHA-256.

F47-03 dinyatakan addressed pada cakupan
missing provider handling dan simulated
HTTP integration.

Implementasi siap diajukan untuk independent
re-review setelah final documentation dan
commit selesai.

PR #47 tetap berstatus Draft selama remaining
contract decisions, dependency integration,
acceptance testing, dan final approval masih
dalam proses penyelesaian.

## 26. Follow-up Review — F47-07 Sales Scope Over-rejection

### 26.1. Evaluation Identity

| Parameter | Value |
|---|---|
| Task | AI-06 |
| Related PR | #47 |
| Finding | F47-07 |
| Implementation and testing | Ulya Sara |
| Testing date | 14 December 2026 |
| Branch | ai/AI-06-chat-routing |
| Baseline commit | c0e33913561bce0f31ba690d6ea74749d69c663b |
| Python | 3.11.9 |
| Pytest | 9.2.0 |
| Environment | Windows |
| Official AI-09 blind evaluation | HOLD |

### 26.2. Problem Statement

Conservative sales scope validation introduced
in IR47-14 rejected several valid daily aggregate
sales questions containing ordinary prepositions,
informal expressions, and temporal particles.

F47-07 improves aggregate sales acceptance
while preserving conservative validation of
unsupported business filters.

### 26.3. Implementation

- Expand aggregate sales vocabulary.
- Introduce SCOPE_UNCLEAR.
- Introduce SALES_FILTER_WORDS.
- Introduce SALES_FILTER_PATTERN.
- Replace the previous boolean scope helper
  with _sales_scope_rejection().
- Preserve date validation priority.
- Reuse match_dynamic_product_context().
- Pass stock snapshot product names from
  Chat Service to Sales Service.
- Prevent sales-summary requests for rejected scope.
- Avoid additional catalog requests.
- Preserve existing ChatResponse metadata.

Modified implementation and test files:

| File | Change |
|---|---|
| app/services/sales_service.py | Scope validation |
| app/services/chat_service.py | Dynamic catalog reuse |
| tests/test_sales_service.py | 38 regression cases |
| tests/test_chat_service.py | 12 integration cases |

### 26.4. Response Behavior

| Scenario | Result |
|---|---|
| Valid daily aggregate | Fetch daily sales summary |
| Known unsupported filter | SCOPE_UNSUPPORTED |
| Unknown scope | SCOPE_UNCLEAR |
| Unsupported period | PERIOD_UNSUPPORTED |
| Invalid or future date | Existing date response |
| Dynamic product filter | SCOPE_UNSUPPORTED |
| Unknown product without catalog | SCOPE_UNCLEAR |

Examples of supported questions:

- berapa omzet pada tanggal 5 desember
- sudah berapa omzet hari ini
- omzet kemarin gimana
- berapa omzet yang masuk hari ini
- total omzet seluruh produk hari ini

Neutral clarification:

> Cakupan omzet yang dimaksud belum jelas.
> Silakan tanyakan total omzet toko untuk hari ini,
> kemarin, atau satu tanggal tertentu.

Tested response metadata:

- intent: cek_omzet
- source: database
- fallback: False

Scope clarification is not an AI-09
out-of-scope classification decision.

### 26.5. Backend Request Safety

Date validation is performed before
sales scope validation.

Known filters and unclear scopes return
before sales-summary retrieval.

The existing stock snapshot is reused
without additional catalog requests.

Rejected sales requests may still perform
the existing stock-summary request for
classification context.

No sales-summary request or SOP generation
is performed for tested rejected scopes.

### 26.6. Targeted Regression Testing

| Test group | Cases | Result |
|---|---:|---|
| Supported daily sales | 6 | PASS |
| Unsupported or unclear scope | 13 | PASS |
| Catalog availability | 3 | PASS |
| Additional scope edge cases | 16 | PASS |
| Chat Service integration | 12 | PASS |
| Total | 50 | PASS |

Tests use fixed business dates,
synthetic backend responses,
httpx.MockTransport, and simulated
classifier and guardrail dependencies.

Positive cases verify the requested date
and exactly one sales-summary request.

Negative cases verify the expected
response and zero sales-summary requests.

### 26.7. Regression Results

| Test suite | Passed | Failed |
|---|---:|---:|
| Targeted Sales Service | 38 | 0 |
| Chat Service integration | 12 | 0 |
| Complete F47-07 regression | 50 | 0 |
| Full Sales Service | 172 | 0 |
| Full Chat Service | 113 | 0 |
| Combined Sales and Chat | 285 | 0 |
| Full permitted AI Service | 687 | 0 |

These test suites overlap.
Their counts must not be added.

### 26.8. Training-only Evaluation Protocol

| Parameter | Value |
|---|---|
| Dataset | data-science/datasets/intent_train.csv |
| Total training rows | 560 |
| Selected intent | cek_omzet |
| Selected samples | 144 |
| Fixed business date | 2026-12-14 |
| Backend | HTTP mock transport |
| Dynamic catalog | Unavailable |
| Total service evaluations | 288 |

Training dataset SHA-256:

7FF7AA574560E49A683C871374ACCBF172F81936E8D6D36BEB5761B672746374

No validation, test, or official blind dataset
was used by the coverage evaluation script.

No model retraining or guardrail tuning
was performed.

### 26.9. Training-only Coverage Results

| Category | Baseline | Candidate |
|---|---:|---:|
| Supported | 17 | 21 |
| Scope unsupported | 81 | 31 |
| Scope unclear | 0 | 46 |
| Date unclear | 30 | 30 |
| Period unsupported | 16 | 16 |
| Total | 144 | 144 |

| Metric | Result |
|---|---|
| Baseline coverage | 11.81% |
| Candidate coverage | 14.58% |
| Coverage improvement | +2.78 percentage points |
| Newly supported | 4 |
| Newly rejected | 0 |
| Changed dates | 0 |
| Evaluation errors | 0 |

Coverage represents service-level acceptance
among the selected sales-intent training samples.

A complete independently annotated scope
ground-truth set was not established.

Coverage is not classifier accuracy,
guardrail false rejection rate, or an
estimate of production generalization.

### 26.10. Newly Supported Sample Audit

| Sample ID | Expected date | Actual date | Requests |
|---|---|---|---:|
| TRN0161 | 2026-12-14 | 2026-12-14 | 1 |
| TRN0177 | 2026-11-20 | 2026-11-20 | 1 |
| TRN0200 | 2026-11-12 | 2026-11-12 | 1 |
| TRN0214 | 2026-11-23 | 2026-11-23 | 1 |

All four newly supported samples were manually
reviewed as valid daily aggregate requests.

### 26.11. Accepted Sample Audit

| Verification | Result |
|---|---|
| Accepted samples reviewed | 21 |
| Correct business dates | 21/21 |
| Exactly one sales-summary request | 21/21 |
| Rejected candidate samples | 123 |
| Rejected samples with sales requests | 0/123 |

The evaluator identifies supported behavior
using observed sales-summary requests.

Request counts are descriptive results,
not independent ground-truth safety labels.

Targeted negative regression tests provide
separate assertions for request prevention.

Revenue and transaction values were synthetic.

### 26.12. Full AI Service Regression

| Metric | Result |
|---|---:|
| Test modules | 16 |
| Collected tests | 687 |
| Executed tests | 687 |
| Passed | 687 |
| Failed | 0 |
| Errors | 0 |
| Skipped | 0 |
| Warnings | 1 |
| Duration | 12.91 seconds |

The regression used explicitly selected test
modules, a temporary pytest configuration,
and disabled automatic third-party plugin loading.

The duration is automated test execution time,
not production chatbot latency.

### 26.13. Protected File Integrity

| Protected file | Result |
|---|---|
| app/services/chat_service.py | SHA-256 MATCH |
| app/services/sales_service.py | SHA-256 MATCH |
| tests/test_chat_service.py | SHA-256 MATCH |
| tests/test_sales_service.py | SHA-256 MATCH |
| models/intent_e13.joblib | SHA-256 MATCH |
| data-science/datasets/intent_train.csv | SHA-256 MATCH |

Independent hash verification: 6/6 PASS.

Corrected JSON manifest verification: 6/6 PASS.

E13 artifact SHA-256:

7D172D7ACD1A9554B717CB5D9B381BD1E54B3C0D4E3ED554B095B8EB2E27B5DF

No protected file changed during regression.

### 26.14. Warning and Integrity Incident

The regression produced one OpenTelemetry
DeprecationWarning from FastAPI telemetry.

Git also reported LF-to-CRLF warnings.

The initial PowerShell integrity script
produced a false mismatch due to nested array
handling in Windows PowerShell 5.1.

Independent hash verification confirmed
that all six protected files were unchanged.

Removing the additional array wrapper
corrected the verification.

Incident status: RESOLVED.

No dependency upgrades, source changes,
model changes, or dataset changes were
required to resolve this incident.

### 26.15. Implementation Diff and API Verification

| Verification | Result |
|---|---|
| Expected modified implementation and test files | 4/4 PASS |
| Insertions before documentation | 849 |
| Deletions before documentation | 21 |
| Git whitespace check | PASS |
| HEAD unchanged during regression | PASS |
| OpenAPI consistency | PASS |

Earlier diff statistics differed by two
insertions. The exact cause was not established.

The final diff was reviewed and protected
file hashes matched the regression baseline.

No public API schema change was introduced.

### 26.16. Evaluation Evidence

Eleven evaluation artifacts were verified,
including comparison CSV, summary JSON,
evaluation scripts, regression logs,
JUnit XML, hash manifest, and reports.

A local backup was verified using SHA-256.

Raw evaluation outputs and machine-specific
paths are not included in this documentation.

### 26.17. Remaining Limitations

- Temporal abbreviations remain incomplete.
- Informal sales vocabulary remains limited.
- Sundanese and Serang Javanese normalization
  remains incomplete.
- Dynamic catalog vocabulary collisions may
  still cause over-rejection.
- Product, category, payment, channel, shift,
  weekly, and monthly aggregation are unsupported.
- Actual guardrail acceptance remains pending.
- Live-backend acceptance remains pending.
- Production latency remains unverified.

Temporal normalization must be considered
before expanding informal temporal vocabulary
to avoid incorrect default business dates.

The remaining 123 rejected samples must not
all be interpreted as false rejections.

### 26.18. Resolution Summary

| Verification | Result |
|---|---|
| Implementation | Completed |
| Targeted regression | 50/50 PASS |
| Combined regression | 285/285 PASS |
| Full permitted regression | 687/687 PASS |
| Training-only evaluation | Completed |
| Newly supported requests | 4 |
| Newly rejected requests | 0 |
| Accepted date audit | 21/21 PASS |
| Protected file integrity | 6/6 PASS |
| Evidence verification | 11/11 PASS |
| OpenAPI consistency | PASS |
| Independent re-review | Pending |
| Official AI-09 blind evaluation | HOLD |

F47-07 improves tested daily aggregate sales
handling while preserving conservative
scope validation and date priority.

The results support independent re-review,
not final AI-06 acceptance, AI-09 acceptance,
or production readiness.

No changes were made to the classifier model,
dataset, guardrail configuration, backend
contract, or generation providers.

PR #47 remains subject to CI, dependency
integration, acceptance testing, and review.

## 27. Follow-up Review - Remaining F47-01 and F47-09

- Date: 14 December 2026.
- PR: #47.
- Implementation and testing: Ulya Sara.
- Baseline commit: `beb3351`.
- Environment: Windows, Python 3.11.9, pytest 9.2.0.

### Implementation

- Recognize informal stock vocabulary (`tinggal`, `potong`).
- Separate recognized category markers during partial matching.
- Prioritize package catalog matching for explicit package requests.
- Reuse existing aliases in partial matching.
- Preserve unknown-name handling, location validation, and F47-04
  product isolation and package availability withholding.

Production changes are limited to `app/services/stock_service.py`.
Regression tests are added to `tests/test_stock_service.py`.

### Verification

| Test | Result |
|---|---|
| Initial RED | 12 failed, 5 passed (expected) |
| Initial GREEN | 17/17 PASS |
| Additional RED | 3 failed, 7 passed (expected) |
| Additional GREEN | 10/10 PASS |
| Complete new regression | 27/27 PASS |
| Combined regression | 223/223 PASS |
| Full permitted regression | 714/714 PASS |
| Full regression duration | 16.28 seconds |
| Regression exit code | 0 |
| E13 artifact SHA-256 | MATCH |
| Training dataset SHA-256 | MATCH |
| Git whitespace check | PASS |

Testing used synthetic stock snapshots and the same 16-module
permitted regression suite as F47-07, with plugin autoload and
conftest discovery disabled.

One existing OpenTelemetry deprecation warning was reported.
No official AI-09 blind evaluation was performed.

### Limitations and Follow-up

- Tests do not establish actual guardrail acceptance or live-backend
  accuracy.
- Ambiguous partial aliases and catalog-name collisions may require
  further review.
- F47-08 multi-product parsing remains separate.
- Standard CI, independent re-review, and final acceptance remain
  pending.

No classifier retraining, guardrail tuning, dataset modification,
or API schema changes were performed.

## 28. Follow-up Review - F47-08 Multi-product Matching

- Date: 14 December 2026.
- PR: #47.
- Baseline commit: `8b4c269`.
- Implementation and testing: Ulya.
- Environment: Windows, Python 3.11.9, pytest 9.2.0.

### Implementation

- Support commas alongside existing conjunction separators.
- Protect catalog names containing commas or conjunctions.
- Resolve implicit product lists using dynamic catalog phrases,
  existing aliases, and longest-first matching.
- Preserve F47-04 isolation and existing package priority in
  the tested scenarios.

Production changes: `app/services/stock_service.py`.
Regression tests: `tests/test_stock_service.py`.

### Verification

| Test | Result |
|---|---|
| Initial RED | 6 failed, 4 passed (expected) |
| Initial GREEN | 10/10 PASS |
| Initial combined regression | 233/233 PASS |
| Additional edge cases | 8/8 PASS |
| Complete F47-08 regression | 18/18 PASS |
| Full permitted regression | 732/732 PASS |
| Duration | 15.63 seconds |
| Regression exit code | 0 |
| E13 SHA-256 | MATCH |
| Training dataset SHA-256 | MATCH |
| Git whitespace check | PASS |

Testing used synthetic stock snapshots and the same 16-module
permitted regression suite as the previous review follow-up,
with plugin autoload and conftest discovery disabled.
One OpenTelemetry deprecation warning was reported.

### Limitations

- Longest-first parsing does not exhaustively resolve every
  possible catalog segmentation.
- Unsupported implicit scopes and unknown qualifiers can fall
  back to existing matching behavior, which may omit parts
  of an ambiguous request.
- Actual guardrail acceptance, live-backend acceptance,
  independent re-review, and standard CI remain pending.

No classifier retraining, guardrail tuning, dataset modification,
or API schema changes were performed.
Official AI-09 blind evaluation remains on HOLD.

## 29. Follow-up Review - C3 Confidence Contract

- Date: 14 December 2026.
- PR: #47.
- Baseline commit: `5c13fab`.
- Implementation and testing: Ulya.
- Environment: Windows, Python 3.11.9, pytest 9.2.0.

### Implementation

- Make ChatResponse confidence required and nullable.
- Require null confidence exclusively for out_of_scope.
- Preserve numeric validation and rounding for supported intents.
- Remove the confidence parameter from the OOS response builder.
- Preserve raw classifier confidence supplied to the guardrail.
- Synchronize stored OpenAPI with runtime OpenAPI.
- Preserve the classifier-only /predict-intent contract.

### Verification

| Test | Result |
|---|---|
| Initial RED | 21 failed, 187 passed (expected) |
| Focused GREEN | 208/208 PASS |
| Classifier regression | 86/86 PASS |
| Initial full regression | 735 passed, 2 failed |
| Runtime assertion follow-up | 22/22 PASS |
| Final full permitted regression | 737/737 PASS |
| Final duration | 13.80 seconds |
| Regression exit code | 0 |
| E13 SHA-256 | MATCH |
| Training dataset SHA-256 | MATCH |
| Stored OpenAPI consistency | PASS |
| Unrelated OpenAPI semantic changes | NONE |
| Git whitespace check | PASS |

The initial full regression identified two runtime test assertions
that still expected numeric confidence for OOS responses.
Both assertions were updated to enforce the C3 contract without
additional production code changes.

The final regression used the same 16-module permitted suite,
with plugin autoload and conftest discovery disabled.
One existing OpenTelemetry deprecation warning was reported.

### Limitations and Follow-up

- OpenAPI represents the nullable numeric type; conditional
  intent-confidence consistency is enforced by model validation.
- Standard CI, independent re-review, actual guardrail acceptance,
  and live-backend acceptance remain pending.
- System design and decision documentation are handled in the
  contract documentation follow-up.

No classifier retraining, guardrail tuning, or dataset
modification was performed.
Official AI-09 blind evaluation remains on HOLD.

## 30. Post-Rebase Integration Verification

### 30.1 Testing Context

| Parameter | Value |
| --- | --- |
| Date | 14 December 2026 |
| Tester | Ulya Sara |
| OS | Windows |
| Python | 3.11.9 |
| Original AI-06 checkpoint | `6f4e870` |
| Upstream checkpoint | `c2b1db2` |
| Testing checkpoint | `274364f` |
| Local commits replayed | 18 |
| Local commits behind upstream | 0 |

The rebase integrates merged AI-08 and AI-10 changes
while preserving the original AI-06 implementation.

### 30.2 Conflict Resolution

| File | Resolution |
| --- | --- |
| `ai-service/app/main.py` | Preserve chatbot lifecycle and all routers |
| `ai-service/README.md` | Preserve AI-06, AI-08, and AI-10 documentation |
| `docs/openapi-ai-service.json` | Combined runtime schema |
| `docs/system-design.md` | Preserve AI-06 C2-C4 and upstream C5-C6 |
| `docs/open-questions.md` | Preserve AI-06 C2-C4 and upstream C5-C6 |

C1 and C7 remain unchanged. Final C4 mapping alignment
with PR #61 is a separate documentation follow-up.

### 30.3 Source Integrity

- AI-06 source integrity: PASS.
- Upstream source integrity: PASS.
- Unexpected tracked file changes: NONE.
- Expected overlapping files: 5.
- All non-overlapping Git tree entries matched.
- Git whitespace verification: PASS.
- Working tree after regression: CLEAN.

### 30.4 Combined Endpoint Verification

| Method | Endpoint | Registration |
| --- | --- | --- |
| GET | `/` | PASS |
| POST | `/predict-intent` | PASS |
| POST | `/chat` | PASS |
| GET | `/health` | PASS |
| POST | `/analyze-sentiment` | PASS |

Additional contract checks:

- C3 confidence required: PASS.
- C3 numeric/null schema: PASS.
- Numeric confidence bounds 0-1: PASS.
- Stored OpenAPI equals runtime OpenAPI: PASS.

Endpoint registration verification does not represent
actual backend end-to-end acceptance.

### 30.5 Combined Permitted Regression

Test execution from `ai-service/`, with Python 3.11.9,
explicit module selection, plugin autoload disabled,
and conftest discovery disabled.

| Test module |
| --- |
| `tests/test_backend_client.py` |
| `tests/test_chat_endpoint.py` |
| `tests/test_chat_integration.py` |
| `tests/test_chat_runtime.py` |
| `tests/test_chat_schema.py` |
| `tests/test_chat_service.py` |
| `tests/test_classification_integration.py` |
| `tests/test_config.py` |
| `tests/test_intent_service.py` |
| `tests/test_predict_intent.py` |
| `tests/test_product_context.py` |
| `tests/test_sales_service.py` |
| `tests/test_setup.py` |
| `tests/test_sop_integration.py` |
| `tests/test_static_response_service.py` |
| `tests/test_stock_service.py` |
| `tests/test_failover_service.py` |
| `tests/test_health_endpoint.py` |
| `tests/test_health_service.py` |
| `tests/test_ollama_service.py` |
| `tests/test_security.py` |
| `tests/test_sentiment_endpoint.py` |
| `tests/test_sentiment_model_loader.py` |
| `tests/test_sentiment_schema.py` |
| `tests/test_sentiment_service.py` |

Result:

```text
922 passed, 1 warning in 14.70s
Regression exit code: 0
Combined regression: PASS
Official AI-09 evaluation remains HOLD
```

The warning is an OpenTelemetry deprecation warning
from the FastAPI dependency.

The suite contains 185 more passing test cases than the
previous 737-test permitted regression. This difference
includes upstream test coverage and changes to existing
modules, not exclusively new AI-06 tests.

### 30.6 Artifact Integrity

| Artifact | Verification |
| --- | --- |
| E13 intent model | MATCH |
| T09 sentiment model | MATCH |
| Sentiment configuration lock | MATCH |
| Sentiment model manifest | MATCH |
| Intent training dataset | MATCH |

SHA-256 checkpoints:

- E13: `7D172D7ACD1A9554B717CB5D9B381BD1E54B3C0D4E3ED554B095B8EB2E27B5DF`
- T09: `41BF560C13AEC6F4C2188207F60BB93F9F4FA83D2D1EA6ABE28C48FEBE15BE3D`
- Intent training dataset: `7FF7AA574560E49A683C871374ACCBF172F81936E8D6D36BEB5761B672746374`

E13, T09, and the training dataset were checked again
after regression execution and remained unchanged.

### 30.7 Remaining Acceptance

- Final C4 contract alignment with PR #61.
- Remote branch synchronization.
- Independent AI re-review.
- Standard CI verification.
- Actual backend integration testing.
- Stock result comparison against the inventory UI.
- Actual chat log persistence.
- Database and generation latency acceptance.
- Actual guardrail, RAG, and generation provider integration.

Official AI-09 blind evaluation remains HOLD.

No classifier retraining, sentiment model retraining,
guardrail tuning, or dataset modification was performed.

The 14.70-second regression duration is not a measurement
of production chatbot response latency.

## 31. AI-06 Enhancement - Informal and Regional Stock/Sales Parsing

### 31.1. Evaluation Identity

| Parameter | Value |
| --- | --- |
| Checkpoint | 19 December 2026 |
| Tester | Ulya Sara |
| Component | AI-06 Stock and Sales Parsing |
| Branch | `enhancement/AI-06-stock-sales-parsing` |
| Baseline | `38a71fa87d564a964dff3d02eabe18908820cc33` |
| Evaluation type | Local technical acceptance |
| Production acceptance | Not performed |
| Independent review | Pending |

This enhancement follows chatbot testing findings from the AI team.
The implementation is limited to service-level parsing and
associated regression coverage.

The historical checkpoints in Sections 1-30 remain unchanged.
Their results and acceptance boundaries refer to their respective
testing checkpoints.

### 31.2. Background and Findings

Five representative questions motivated the enhancement.

| ID | Question | Expected behavior |
| --- | --- | --- |
| ENH-01 | duit jualan hari ini dapet berapa? | Resolve today's sales revenue |
| ENH-02 | omset kmrn brp? | Resolve yesterday's sales revenue |
| ENH-03 | omzet dinten ieu sabaraha? | Resolve today's sales revenue |
| ENH-04 | omzet dina iki pira? | Resolve today's sales revenue |
| ENH-05 | stok dada atas masih berapa? soalnya stok fisik sama aplikasi beda. | Resolve Dada Atas without introducing false additional products |

The findings concern informal vocabulary, abbreviated temporal
expressions, selected regional expressions, and stock questions
containing explanatory context.

These cases do not establish general multilingual coverage.

### 31.3. Scope and Non-Scope

Implementation scope:

- Informal aggregate sales vocabulary.
- Recognition of the abbreviation kmrn.
- Selected Sundanese and Javanese sales expressions.
- Separation of explanatory stock context from product requests.
- Alignment of stock parsing with clarification behavior.
- Automated enhancement and regression tests.

Outside implementation scope:

- Intent classifier retraining.
- Intent dataset modification.
- E13 threshold modification.
- Guardrail tuning or replacement.
- Routing recovery modification.
- HTTP contract modification.
- General multi-intent resolution.
- Changes to complaint intent priority.
- New backend sales filters or unsupported reporting periods.

The enhancement does not redefine existing intent or API contracts.

### 31.4. Problem Analysis

The observed behavior is addressed at the service parsing layer.

Informal aggregate sales expressions require recognition of
supported vocabulary beyond standard omzet terminology.

Abbreviated temporal expressions require explicit resolution
to the intended supported business date.

Regional expressions require bounded vocabulary support without
claiming unrestricted regional-language understanding.

Stock questions may contain explanatory clauses that describe
inventory discrepancies rather than additional requested products.

Such context must not introduce false product requests.

Clarification behavior must remain consistent with the
corresponding stock parsing behavior.

### 31.5. Implementation

Three production service files were modified.

| File | Responsibility |
| --- | --- |
| `ai-service/app/services/sales_service.py` | Informal and regional sales parsing and temporal expression resolution |
| `ai-service/app/services/stock_service.py` | Stock request parsing and explanatory context handling |
| `ai-service/app/services/clarification_service.py` | Alignment with updated stock parsing behavior |

Four enhancement test modules were added.

| Test module | Coverage |
| --- | --- |
| `test_sales_informal_enhancement.py` | Informal sales expressions |
| `test_sales_regional_enhancement.py` | Selected regional sales expressions |
| `test_stock_context_enhancement.py` | Stock explanatory context |
| `test_stock_sales_enhancement_http.py` | HTTP integration behavior |

The implementation does not introduce a new intent classifier,
guardrail model, backend endpoint, or HTTP response contract.

### 31.6. Test Methodology

The acceptance process uses separate verification layers.

#### 31.6.1. Service-level Enhancement Tests

Targeted automated tests verify informal sales expressions,
regional sales expressions, and stock context handling.

#### 31.6.2. HTTP Integration Tests

HTTP integration tests use:

- Actual E13 intent classifier.
- Simulated guardrail.
- Mock backend transport.

This verifies chatbot integration behavior within a controlled
test environment.

It does not establish actual production guardrail acceptance
or live backend correctness.

#### 31.6.3. Actual Guardrail Diagnostic

A separate diagnostic uses:

- Actual E13 intent classifier.
- Default production guardrail implementation.
- Actual routing recovery implementation.
- Mock backend transport.
- RAG provider disabled specifically for the diagnostic.

The diagnostic includes five enhancement cases and four
control cases.

The diagnostic does not use a live production backend.

#### 31.6.4. Full Regression and Identifier Audit

The full regression result is recorded in the final acceptance
evidence.

Test identifier uniqueness is verified separately to avoid
reporting duplicate identifiers as distinct coverage.

### 31.7. Enhancement Test Results

| Test category | Passed | Total | Result |
| --- | --- | --- | --- |
| Informal sales | 32 | 32 | PASS |
| Regional sales | 43 | 43 | PASS |
| Stock context | 33 | 33 | PASS |
| HTTP integration | 9 | 9 | PASS |
| Total enhancement tests | 117 | 117 | PASS |

All 117 enhancement tests passed.

The HTTP integration result uses the simulated guardrail
environment described in Section 31.6.2.

### 31.8. Actual Guardrail Diagnostic Results

| Diagnostic category | Passed | Total | Result |
| --- | --- | --- | --- |
| Enhancement cases | 5 | 5 | PASS |
| Control cases | 4 | 4 | PASS |
| Total diagnostic cases | 9 | 9 | PASS |

All five representative enhancement cases and all four
control cases passed under the diagnostic configuration.

This provides additional local integration evidence using
the actual classifier, guardrail, and routing recovery.

It is not an official AI-09 blind evaluation and must not
be interpreted as a replacement for that evaluation.

The diagnostic count is reported separately from the
full regression count.

### 31.9. Full AI Service Regression

| Metric | Result |
| --- | --- |
| Passed tests | 1860 |
| Total tests | 1860 |
| Failures | 0 |
| Errors | 0 |
| Skipped | 0 |
| Unique test identifiers | 1860 |
| Duplicate identifiers | 0 |
| Regression result | PASS |

Full regression: 1860/1860 PASS.

The enhancement test count must not be added to the full
regression count to claim additional unique coverage.

The actual guardrail diagnostic is also reported separately.

No production response latency conclusion is derived from
the automated regression result.

### 31.10. Acceptance Evidence and Integrity

Final acceptance evidence:

`AI06-enhancement-final-acceptance-20261219-125134.json`

SHA-256:

`35BD572BED0190B6678495165E9C14EF78E989A5C019A5B70CFD0D04FFB94644`

The evidence is retained in the local AI integration evidence
directory.

The filename and fingerprint identify the evidence checkpoint.
They do not imply that the local evidence file is included
in the repository or accessible to remote reviewers.

The acceptance evidence records regression results,
identifier audit, enhancement tests, actual guardrail
diagnostic, and protected file fingerprints.

All seven implementation and enhancement test fingerprints
matched the final acceptance evidence during documentation
preflight.

The original changed-file allowlist consists of three
production service files and four enhancement test modules.

The documentation follow-up adds:

- `ai-service/README.md`
- `docs/testing/AI-06/README.md`

Expected final changed-file count after documentation: nine.

No additional production source change is introduced by
this documentation follow-up.

### 31.11. Known Limitations

- Regional-language support is limited to tested expressions.
- General Sundanese and Javanese understanding is not claimed.
- Unsupported sales filters and periods remain outside scope.
- Multi-intent resolution and complaint priority are outside scope.
- Stock and sales values used during testing are fixtures.
- HTTP integration uses a simulated guardrail.
- The actual guardrail diagnostic uses mock backend transport.
- RAG is disabled specifically for the actual guardrail diagnostic.
- Live backend and production acceptance remain pending.
- Independent review and standard CI verification remain pending.

The diagnostic does not establish production-wide guardrail
accuracy, classifier accuracy, or chatbot response latency.

### 31.12. Acceptance Decision

| Acceptance item | Status |
| --- | --- |
| Enhancement tests | 117/117 PASS |
| Actual guardrail diagnostic | 9/9 PASS |
| Full regression | 1860/1860 PASS |
| Test identifier audit | PASS |
| Protected implementation and test fingerprints | 7/7 MATCH |
| Local technical acceptance | PASS |
| Independent review | Pending |
| Standard CI | Pending |
| Production acceptance | Not performed |

The enhancement satisfies the recorded local technical
acceptance checkpoint.

The implementation is ready for final local review and
subsequent independent review, subject to documentation
integrity verification.

No production-ready or deployment acceptance claim is made.
