
# QA Report — AI-11 Chatbot Integration

> **Pembaruan 15 Desember 2026:** Bagian 1-23 merupakan laporan historis pengujian awal. Hasil reconciliation terhadap snapshot main terbaru yang diperiksa tersedia pada Bagian 24. Status AI-11 masih In Progress sampai acceptance website selesai.

## 1. Informasi Pengujian

| Parameter | Keterangan |
| --- | --- |
| Project | Madani POS & Stok |
| Team | A26-CS177 |
| Task | AI-11 |
| Related Task | FS-10 |
| Priority | Wajib |
| AI Engineer | Meiza Zafira Angraini |
| Full-Stack Engineer | Raditya |
| Testing Date | 10 Desember 2026 |
| Branch | `ai/AI-11-integration-tests` |
| Base Commit | `4d01c52` |
| Testing Environment | Local isolated Git worktree |
| Testing Method | Mock-based integration testing |
| Overall Status | In Progress |

## 2. Tujuan

AI-11 bertujuan mengintegrasikan chatbot dengan
website owner Madani Fried Chicken.

Berdasarkan PRD, owner harus dapat mengirim pertanyaan
dan menerima jawaban chatbot atau pesan error yang jelas.

Pengujian tahap awal berfokus pada kesiapan backend
untuk menerima respons AI Service dan menyimpan
riwayat percakapan.

Pengujian dilakukan sebelum integrasi routing AI-06
dan frontend chatbot tersedia secara lengkap.

## 3. Referensi

- [PRD AI-11 dan FS-10](../../PRD.md).
- [System Design](../../system-design.md).
- [API Contract](../../api-contract.md).
- [Open Questions](../../open-questions.md).
- [Backend README](../../../backend/README.md).
- [QA Report AI-05](../AI-05/README.md).

## 4. Scope

### 4.1. In Scope

- Backend-to-AI Service communication contract.
- Bearer service authentication header.
- AI request payload.
- AI response handling.
- HTTP error mapping.
- Chat history insertion.
- Chat history retrieval.
- WIB date filtering.
- Source and intent filtering.
- Database failure handling.
- Backend regression testing.

### 4.2. Out of Scope for Current Testing

- Real AI-06 routing inference.
- Real stock and revenue retrieval.
- Real RAG retrieval.
- Actual Gemini and Ollama failover.
- Final AI-09 guardrail evaluation.
- Real Supabase persistence.
- Frontend chatbot integration.
- Production deployment.
- End-to-end acceptance testing.

## 5. Architecture

Alur integrasi chatbot:

1. Owner mengirim pertanyaan melalui website.
2. Frontend memanggil backend POST `/api/v1/chat`.
3. Backend memverifikasi token dan role owner.
4. Backend melakukan validasi input.
5. Backend memanggil AI Service POST `/chat`.
6. AI Service menjalankan klasifikasi, guardrail,
   routing, dan penyusunan jawaban.
7. Backend menerima respons AI Service.
8. Backend menyimpan riwayat pada `chat_logs`.
9. Backend mengembalikan jawaban kepada frontend.
10. Website menampilkan jawaban atau pesan error.

AI Service tidak diakses langsung oleh frontend.

AI Service tidak mengakses database secara langsung.

## 6. Repository Audit

| Component | Status at Base Commit |
| --- | --- |
| Backend chat route | Available |
| Backend chat service | Available |
| Backend AI Client | Available |
| Backend chat history retrieval | Available |
| Existing chatbot tests | Available |
| AI-05 intent endpoint | Merged |
| AI-06 chat endpoint | Not available in upstream/main |
| AI-07 SOP RAG | Pending |
| AI-08 failover | Not available in upstream/main |
| AI-09 guardrail | Pending integration |
| Frontend chatbot | Not available in upstream/main |

Status tersebut berdasarkan pemeriksaan repository
pada checkpoint `4d01c52`, bukan status seluruh
branch pengembangan anggota tim.

## 7. Testing Environment

| Component | Version |
| --- | --- |
| Operating System | Windows |
| Node.js | v24.14.0 |
| npm | 11.9.0 |
| Vitest | 5.1.2 |
| Installation | npm ci |
| Installed packages | 180 |
| Reported npm vulnerabilities | 0 |
| Supabase | Mock |
| AI Service HTTP communication | Mock |
| Real environment credentials | Not required |

Pengujian menggunakan Git worktree terpisah.

Tidak dilakukan migration, seed, atau pengujian
penyimpanan pada database produksi.

## 8. Implementation Audit

| Component | File |
| --- | --- |
| AI HTTP client | `backend/src/lib/aiClient.ts` |
| Chatbot service | `backend/src/services/chat.service.ts` |
| Chatbot routes | `backend/src/routes/chat.ts` |
| Existing chatbot tests | `backend/tests/chat.service.test.ts` |
| Integration contract tests | `backend/tests/ai11-chat-integration.test.ts` |
| History retrieval tests | `backend/tests/ai11-chat-history.test.ts` |

Tidak dilakukan perubahan terhadap production source
code backend selama tahap pengujian ini.

## 9. API Contract

### 9.1. Frontend to Backend

| Parameter | Specification |
| --- | --- |
| Method | POST |
| Endpoint | `/api/v1/chat` |
| Role | owner |
| Authentication | Owner access token |
| Input | text |
| Input length | 1-2000 characters after trim |

### 9.2. Backend to AI Service

Method: POST `/chat`

Request example:

```json
{
  "text": "Paha atas di freezer sisa berapa?",
  "user_role": "owner"
}
```

Authentication:

`Authorization: Bearer AI_SERVICE_TOKEN`

Response fixture:

```json
{
  "intent": "cek_stok_potongan",
  "confidence": 0.92,
  "answer": "Paha Atas di freezer tersisa 12 potong.",
  "source": "database",
  "fallback": false
}
```

Angka stok pada contoh tersebut merupakan fixture
simulasi dan bukan data aktual toko.

Backend menambahkan `latency_ms` dan `chat_log_id`
pada hasil fungsi chatbot.

### 9.3. Supported Sources

- `database`
- `rag`
- `fallback`
- `out_of_scope`
- `keluhan`

## 10. Baseline Backend Regression

Pengujian sebelum penambahan AI-11 tests:

| Verification | Result |
| --- | --- |
| TypeScript typecheck | PASS |
| Existing chatbot tests | 3 passed |
| Existing backend test files | 12 passed |
| Existing backend tests | 57 passed |
| Failed tests | 0 |
| Full regression duration | 1.58 seconds |

Existing chatbot tests menguji fungsi
`mapAiFailure()`.

Pengujian tambahan diperlukan untuk memverifikasi
jalur aktual `ask()` dan `aiFetch()`.

## 11. Integration Testing Method

Integration contract testing menggunakan implementasi
asli `chat.service.ts` dan `aiClient.ts`.

Komunikasi HTTP eksternal disimulasikan melalui
mock fetch.

Operasi Supabase disimulasikan melalui mock query
dan mock insert.

Dengan demikian, pengujian memverifikasi perilaku
kode backend terhadap kontrak AI Service tanpa
menunggu implementasi routing AI-06 tersedia.

Seluruh jawaban dan angka operasional yang digunakan
dalam pengujian merupakan fixture simulasi.

## 12. Integration Contract Testing

Test file:

`backend/tests/ai11-chat-integration.test.ts`

### 12.1. Functional Scenarios

| ID | Scenario | Result |
| --- | --- | --- |
| CT-01 | Stock database response | PASS |
| CT-02 | Revenue database response | PASS |
| CT-03 | SOP RAG response | PASS |
| CT-04 | Complaint response | PASS |
| CT-05 | Out-of-scope response | PASS |
| CT-06 | Fallback response | PASS |

Enam skenario tersebut memverifikasi:

- Request dikirim ke endpoint `/chat`.
- Bearer service token diteruskan.
- Request body berisi text dan user_role.
- Intent dan confidence diterima.
- Answer dan source diterima.
- Fallback flag diterima.
- Chat history insertion dipanggil.
- Latency dicatat.
- Chat log ID diteruskan pada response.

### 12.2. Error Handling Scenarios

| ID | Scenario | Expected | Result |
| --- | --- | --- | --- |
| CT-07 | AI HTTP 422 | Backend 400 | PASS |
| CT-08 | AI HTTP 500 | Backend 502 | PASS |
| CT-09 | AI HTTP 503 | Backend 502 | PASS |
| CT-10 | AI HTTP 401 | Backend 502 | PASS |
| CT-11 | Missing AI configuration | Backend 503 | PASS |
| CT-12 | AI connection failure | Backend 503 | PASS |
| CT-13 | Invalid AI JSON | Backend 502 | PASS |
| CT-14 | Unsupported source | Backend 502 | PASS |
| CT-15 | Long answer storage | 4000 characters | PASS |
| CT-16 | Chat history insert failure | Error propagated | PASS |

Pada pengujian tingkat service, pemetaan error
diverifikasi melalui properti AppError.

Skenario tersebut belum menggantikan pengujian
HTTP route aktual untuk seluruh kondisi error.

### 12.3. Test Result

| Metric | Result |
| --- | --- |
| Test files | 1 passed |
| Total tests | 16 |
| Passed | 16 |
| Failed | 0 |
| Duration | 369 ms |

## 13. Chat History Retrieval Testing

Test file:

`backend/tests/ai11-chat-history.test.ts`

### 13.1. Test Scenarios

| ID | Scenario | Result |
| --- | --- | --- |
| HT-01 | WIB date boundaries | PASS |
| HT-02 | Source filter | PASS |
| HT-03 | Intent filter | PASS |
| HT-04 | Combined source and intent filters | PASS |
| HT-05 | Empty history response | PASS |
| HT-06 | Database retrieval failure | PASS |

### 13.2. WIB Date Verification

Tanggal pengujian: 10 Desember 2026.

| Boundary | Expected UTC |
| --- | --- |
| Start of day WIB | 2026-12-09T17:00:00.000Z |
| End of day WIB | 2026-12-10T16:59:59.999Z |

Query menggunakan:

- Filter `created_at`.
- Descending date order.
- Maximum 200 records.
- Optional source filter.
- Optional intent filter.

Pengujian memverifikasi parameter query yang
dikirim melalui service.

Database filtering aktual belum diuji terhadap
Supabase asli.

### 13.3. Test Result

| Metric | Result |
| --- | --- |
| Test files | 1 passed |
| Total tests | 6 |
| Passed | 6 |
| Failed | 0 |
| Duration | 322 ms |

## 14. Full Regression Testing

| Development Stage | Test Files | Passed | Failed |
| --- | ---: | ---: | ---: |
| Baseline backend | 12 | 57 | 0 |
| After integration contract tests | 13 | 73 | 0 |
| After chat history tests | 14 | 79 | 0 |

Final full regression output:

```text
Test Files  14 passed (14)
     Tests  79 passed (79)
   Duration  865ms
```

Total tambahan automated tests: 22.

Jumlah pengujian meningkat 38.60% dari baseline.

Tidak terdapat failed test pada full regression.

Durasi test suite bukan latency chatbot aktual.

## 15. HTTP Error Mapping

| AI Service Condition | Backend Code | Expected HTTP |
| --- | --- | ---: |
| Invalid AI input | VALIDATION_ERROR | 400 |
| AI inference failure | AI_ERROR | 502 |
| AI HTTP 503 without recognized structured code | AI_ERROR | 502 |
| AI HTTP 503 - CHAT_UNAVAILABLE | AI_UNAVAILABLE | 503 |
| AI HTTP 503 - BACKEND_UNAVAILABLE | AI_UNAVAILABLE | 503 |
| Invalid service token | AI_ERROR | 502 |
| Invalid JSON response | AI_ERROR | 502 |
| Unsupported response source | AI_ERROR | 502 |
| AI configuration unavailable | AI_UNAVAILABLE | 503 |
| AI connection failure | AI_UNAVAILABLE | 503 |

Error mapping telah diverifikasi pada level
backend service menggunakan mock.

C4 mengikuti implementasi PR #61 dan kontrak pada
docs/system-design.md. Respons HTTP 503 dari AI service
dengan detail.code CHAT_UNAVAILABLE atau
BACKEND_UNAVAILABLE dipetakan menjadi HTTP 503
AI_UNAVAILABLE. Respons 503 lainnya tetap menjadi
HTTP 502 AI_ERROR.

Dua integration test tambahan memverifikasi mapping
tersebut melalui ask() dan aiFetch(), termasuk bahwa
chat history tidak disimpan ketika permintaan gagal.

Frontend error presentation masih memerlukan
pengujian bersama Full-Stack.

## 16. Static Code Review Findings

### 16.1. Response Validation

Backend memvalidasi bahwa intent dan answer
merupakan string serta source termasuk nilai
yang didukung.

Validasi tambahan terhadap enum intent,
confidence range, dan tipe fallback dapat
dipertimbangkan bersama Full-Stack.

Temuan ini merupakan hasil static code review,
bukan confirmed runtime failure.

### 16.2. Chat History Answer Length

Backend membatasi jawaban yang disimpan pada
chat history hingga 4000 karakter.

Pengujian menunjukkan bahwa response awal tetap
dapat memuat jawaban lengkap, sedangkan history
menyimpan versi yang telah dibatasi.

Perbedaan tersebut perlu diperhatikan ketika
frontend menampilkan kembali riwayat chatbot.

### 16.3. Latency Measurement

Latency backend dihitung sejak fungsi ask()
dimulai hingga AI response selesai diterima
dan diperiksa.

Pengukuran dilakukan sebelum chat_logs insert.

Latency tersebut tidak mencakup seluruh durasi
penyimpanan database dan rendering frontend.

Pengukuran end-to-end latency masih diperlukan.

### 16.4. Chat History Persistence

Pada implementasi yang diperiksa, chat log baru
disimpan setelah AI response berhasil diterima
dan melewati validasi.

Kegagalan komunikasi AI tidak menghasilkan
chat history insert pada skenario yang diuji.

Kebutuhan pencatatan failed requests perlu
diselaraskan dengan Full-Stack apabila diperlukan
untuk audit latency dan error.

## 17. Open Questions

| Decision | Status |
| --- | --- |
| C1 - Timeout and generation budget | Agreed |
| C2 - Guardrail placement | Agreed, 13 December 2026; guardrail only on /chat, /predict-intent remains classifier-only |
| C3 - Confidence for non-model responses | Agreed, 13 December 2026; confidence is required, null only for out_of_scope, numeric 0-1 for valid intents |
| C4 - Backend data failure response | Mapping verified in AI-11 through mocked backend integration tests, aligned with merged PR #61; production E2E and cross-service acceptance remain pending |

Keputusan C5 terkait sentimen dibahas melalui
PR #44 dan tidak ditetapkan ulang pada AI-11.

Implementasi akhir mengikuti keputusan kontrak
API yang disepakati tim.

## 18. Planned End-to-End Testing

Seluruh skenario berikut belum dijalankan
terhadap aplikasi terintegrasi.

| ID | Scenario | Expected Result | Status |
| --- | --- | --- | --- |
| E2E-01 | Owner opens chatbot | Chatbot available | PENDING |
| E2E-02 | Ask freezer stock | Same quantity as stock page | PENDING |
| E2E-03 | Ask daily revenue | Same amount as backend data | PENDING |
| E2E-04 | Unknown product | Clear information message | PENDING |
| E2E-05 | Invalid product location | Correct location information | PENDING |
| E2E-06 | Submit operational complaint | Complaint recorded | PENDING |
| E2E-07 | Ask SOP | Grounded SOP response | PENDING |
| E2E-08 | Out-of-scope question | Polite rejection | PENDING |
| E2E-09 | AI service unavailable | Clear website error | PENDING |
| E2E-10 | Backend data unavailable | No fabricated numbers | PENDING |
| E2E-11 | Gemini failure | Expected failover behavior | PENDING |
| E2E-12 | View chat history | Stored conversation displayed | PENDING |
| E2E-13 | Non-owner access | Access denied | PENDING |
| E2E-14 | Empty chat input | Validation error | PENDING |
| E2E-15 | Chat latency | Meets agreed budget | PENDING |

## 19. How to Run Tests

Jalankan dari direktori `backend/`.

Install dependencies:

```powershell
npm ci
```

TypeScript verification:

```powershell
npm run typecheck
```

Integration contract tests:

```powershell
npm test -- tests/ai11-chat-integration.test.ts
```

Chat history retrieval tests:

```powershell
npm test -- tests/ai11-chat-history.test.ts
```

Full regression:

```powershell
npm test
```

Pengujian tambahan menggunakan mock AI Service
dan Supabase.

Tidak diperlukan kredensial production untuk
menjalankan kedua test file tambahan tersebut.

## 20. Limitations

- Pengujian menggunakan mock AI Service.
- Pengujian menggunakan mock Supabase.
- Jawaban dan angka operasional merupakan fixture.
- Real AI-06 routing belum diuji.
- Kualitas jawaban model belum diverifikasi.
- Guardrail aktual belum diuji pada jalur backend.
- RAG dan failover aktual belum diuji.
- Penyimpanan dan retrieval database asli belum diuji.
- Authorization route chatbot secara end-to-end
  belum diverifikasi melalui test tambahan ini.
- Frontend chatbot belum diuji.
- Production deployment belum diuji.
- End-to-end latency belum diukur.
- Keberhasilan 79 automated tests bukan bukti
  seluruh acceptance criteria AI-11 terpenuhi.

## 21. Integration Readiness

| Component | Status |
| --- | --- |
| PRD requirement audit | Completed |
| Backend implementation audit | Completed |
| API contract audit | Completed |
| Baseline backend regression | 57 passed |
| Integration contract testing | 16 passed |
| Chat history retrieval testing | 6 passed |
| Full backend regression | 79 passed |
| Coordination with Full-Stack | PENDING |
| AI-06 integration | PENDING |
| AI-07 integration | PENDING |
| AI-08 integration | PENDING |
| AI-09 integration | PENDING |
| Frontend integration | PENDING |
| End-to-end testing | PENDING |
| Final independent review | PENDING |
| PRD acceptance testing | PENDING |

## 22. PRD Acceptance Criteria

| Acceptance Criteria | Status |
| --- | --- |
| Website owner can submit a question | PENDING |
| Chatbot displays a valid answer | PENDING |
| Website displays a clear error message | PENDING |
| Backend communicates with AI Service | PASS with mock |
| Chat history insertion | PASS with mock |
| Chat history retrieval | PASS with mock |

Acceptance criteria utama AI-11 belum dinyatakan
selesai karena website dan AI Service belum diuji
secara terintegrasi.

## 23. Conclusion

Backend readiness testing untuk AI-11 berhasil
dilakukan pada checkpoint `4d01c52`.

Baseline backend regression menghasilkan 57 passed.

Sebanyak 22 automated tests ditambahkan untuk
memverifikasi integration contract dan chat history.

Integration contract testing menghasilkan
16 passed.

Chat history retrieval testing menghasilkan
6 passed.

Full regression menghasilkan 79 passed,
14 test files passed, dan 0 failed.

Pengujian tidak mengubah production source code
backend dan tidak menggunakan database produksi.

Hasil pengujian menunjukkan kesiapan awal backend
untuk menerima respons AI Service berdasarkan
kontrak yang diuji.

Pengujian tersebut belum menggantikan integrasi
AI Service asli, Supabase, dan frontend chatbot.

Tahap berikutnya adalah koordinasi bersama Raditya
dan pengujian end-to-end setelah routing AI-06
serta komponen terkait tersedia.

Status AI-11: In Progress.

## 24. Backend Reconciliation - 15 Desember 2026

### 24.1. Review Checkpoint

| Parameter | Value |
| --- | --- |
| AI-11 source checkpoint | `7083cc5` |
| Backend main snapshot | `1ce2cb4` |
| Operating system | Windows |
| Node.js | v24.14.0 |
| Vitest | 5.1.2 |
| Testing environment | Isolated backend sandbox |
| Source export | Exact Git blobs |
| Backend source files verified | 102 |
| Original AI-11 test files | 2 |
| Additional existing backend test files | 5 |

Snapshot backend yang diperiksa:

`1ce2cb44dc282325e2eef645d1b704db28215334`

Source AI-11 yang digunakan:

`7083cc57c25c98c0b775cf100fdaa911287c50c3`

Tidak dilakukan perubahan pada kedua integration test AI-11
selama reconciliation.

### 24.2. Backend Change Review

Sebanyak 11 critical paths dibandingkan.
Delapan file tidak berubah dan tiga file berubah.

| File | Change | Assessment |
| --- | --- | --- |
| `backend/src/config/env.ts` | Default kosong untuk token service opsional | Regression PASS |
| `backend/src/routes/chat.ts` | Default tanggal dihitung saat validasi melalui `wibToday()` | Regression PASS |
| `docs/system-design.md` | Pembaruan hosting dan keputusan kontrak | Reviewed |

Implementasi `aiClient.ts`, `chat.service.ts`,
dan dependency definitions tidak berubah pada
checkpoint yang dibandingkan.

Perbedaan fingerprint pada percobaan export awal
disebabkan oleh perbedaan line ending LF/CRLF.
Recovery menggunakan exact Git blobs berhasil
mempertahankan fingerprint source tanpa mengubah
production implementation.

### 24.3. Targeted Regression Results

| Test file | Passed | Failed |
| --- | ---: | ---: |
| `ai11-chat-integration.test.ts` | 16 | 0 |
| `ai11-chat-history.test.ts` | 6 | 0 |
| `aiClient.test.ts` | 1 | 0 |
| `env.test.ts` | 3 | 0 |
| `internalToken.test.ts` | 4 | 0 |
| `queryDefaults.test.ts` | 3 | 0 |
| `wib.test.ts` | 4 | 0 |
| **Total** | **37** | **0** |

- AI-11 targeted regression: 22/22 PASS.
- Additional existing backend regression: 15/15 PASS.
- Combined targeted regression: 37/37 PASS.
- Test files: 7.
- Failed tests: 0.
- Pending tests: 0.
- Vitest exit code: 0 pada kedua eksekusi.

Lima file tambahan merupakan test yang sudah tersedia
pada backend main, bukan kontribusi test baru AI-11.

Hasil historis full backend regression 79 passed
tetap dipertahankan pada Bagian 14.

Hasil 37 passed tidak dijumlahkan dengan 79 passed.
Pada checkpoint sebelumnya, full backend regression terbaru belum dijalankan.

### 24.4. Route and Environment Coverage

- AI Service belum dikonfigurasi: HTTP 503.
- Environment configuration menggunakan default yang aman.
- Optional service tokens memiliki default string kosong.
- Kredensial Supabase yang tidak tersedia ditolak.
- Internal server token belum tersedia: HTTP 503.
- Request tanpa internal token atau dengan token salah: HTTP 401.
- Request dengan internal token benar diteruskan.
- Default tanggal mengikuti pergantian hari WIB.
- Rentang tanggal WIB dikonversi ke UTC dengan benar.
- Tanggal tidak valid ditolak.
- Pembatasan tanggal kasir dan owner diuji pada utility.

Pengujian tersebut bukan verifikasi autentikasi
atau database pada deployment produksi.

### 24.5. Integration Contract Update

> **Historical checkpoint - 14 December 2026.**
> This section records the integration contract and
> verification status at that checkpoint, before the
> subsequent merges and additional C4 regression tests.
> For the current status, refer to Section 17 and the
> Final Integration Regression Update dated
> 16 December 2026.

- C1: Budget generation 20 detik dan timeout backend
  25 detik masih menjadi kontrak terdokumentasi.
  Rekomendasi mentor sekitar 10 detik perlu
  diverifikasi melalui pengujian end-to-end.
- C2 dan C3: Implementasi PR #47 menggunakan guardrail
  pada `/chat` dan confidence `null` untuk OOS.
  Integrasi final mengikuti hasil review dan merge tim.
- C4: Generic AI HTTP 503 pada snapshot backend
  yang diuji masih dipetakan menjadi `502 AI_ERROR`.
  Mapping structured `CHAT_UNAVAILABLE` dan
  `BACKEND_UNAVAILABLE` mengikuti penyelesaian PR #61.
  Pada checkpoint historis ini, regression C4 pada
  hasil integrasi final masih diperlukan. Verifikasi
  terbaru tercatat pada Section 17 dan Final
  Integration Regression Update tanggal 16 Desember 2026.
- C5: Analisis sentimen menggunakan alur sinkron.
  Pengujian review dan sentimen berada di luar
  scope targeted chatbot regression ini.
- C6: `GET /health` AI Service menggunakan Bearer
  service token. Endpoint `GET /` tetap public.
  Health check tidak membuktikan readiness
  seluruh pipeline chatbot.

### 24.6. Component Integration Checkpoints

> **Historical checkpoint - 14 December 2026.**
> The component statuses below represent the reviewed
> snapshots at that time, not the current merge status.
> PR #61 and PR #51 have since been merged into main.
> See Section 17 and the Final Integration Regression
> Update dated 16 December 2026 for current verification.
> Production E2E and cross-service acceptance remain pending.

| Component | Reviewed status |
| --- | --- |
| AI-05 | Intent classification endpoint merged |
| AI-06 PR #47 | Independent review terhadap `3182c6b` telah dilakukan |
| AI-07 PR #48 | RAG implementation dan RAM profile tersedia pada `17941e4` |
| AI-08 PR #43 | Failover dan health check tersedia di main snapshot |
| AI-09 PR #42 | Configuration lock `d37b57b`; official validation dan historical OOS selesai, blind acceptance pending |
| AI-10 PR #44 | Sentiment endpoint tersedia di main snapshot |
| FS-10 PR #51 | Frontend chatbot telah direview pada snapshot terpisah; acceptance website pending |
| FS-12 PR #61 | Final C4 integration verification pending |

Status tersebut merupakan checkpoint review,
bukan konfirmasi bahwa semua PR telah merged
atau semua komponen sudah terpasang di deployment.

System design mendokumentasikan Vercel untuk frontend
dan Vercel Functions untuk backend.
Konfigurasi deployment aktual masih perlu
dikonfirmasi bersama Full Stack.

### 24.7. Remaining Acceptance Checklist

- [ ] Final wiring guardrail AI-09.
- [ ] Final wiring RAG provider AI-07 dan failover AI-08.
- [ ] Verifikasi deployment AI Service dan backend.
- [ ] Verifikasi konfigurasi service authentication
      tanpa mengekspos token.
- [ ] Owner dapat membuka chatbot dan mengirim pertanyaan.
- [ ] Jawaban stok sesuai halaman stok.
- [ ] Jawaban omzet sesuai data backend.
- [ ] Keluhan tercatat pada `chat_logs`.
- [ ] Jawaban SOP memiliki grounding yang sesuai.
- [ ] Pertanyaan OOS ditolak secara sopan.
- [ ] Backend unavailable tidak menghasilkan angka fiktif.
- [ ] Website menampilkan pesan error yang jelas.
- [ ] Gemini gagal dan Ollama mengambil alih.
- [ ] Kedua generation engine gagal dan static fallback tampil.
- [ ] Riwayat chatbot tetap tersedia setelah reload.
- [ ] Authorization owner dan validasi input terverifikasi.
- [ ] Latency end-to-end dicatat dan dibandingkan
      dengan budget yang disepakati.

Checklist ini melengkapi planned scenarios pada Bagian 18.
Seluruh skenario live tetap berstatus PENDING.

### 24.8. Reconciliation Conclusion

Backend readiness AI-11 pada checkpoint yang diperiksa
didukung oleh 37/37 targeted regression tests.

Kedua integration test AI-11 tetap dapat dipertahankan
tanpa perubahan source.

Pengujian tidak menggunakan AI Service aktual,
database produksi, atau browser production deployment.
Tidak dilakukan retraining, official evaluation AI-09,
atau perubahan configuration lock.

Backend readiness evidence siap diajukan untuk
review melalui Draft PR.

**Overall AI-11 status: In Progress.**

**Website acceptance: PENDING.**

---

## Final Integration Regression Update - 16 December 2026

| Verification | Result |
|---|---|
| Upstream main | d9e9df329310970c68e17a49408a97d3ad7006f7 |
| Existing AI-11 targeted tests | 22 |
| Additional C4 integration tests | 2 |
| AI-11 targeted regression | 24/24 PASS |
| Backend typecheck | PASS |
| Full backend regression | 113/113 passed |
| Failed backend tests | 0 |
| Production E2E | Pending |
| AI-11 PRD status | Berjalan |

The latest regression supersedes earlier historical
backend verification checkpoints in this report.

The C4 tests use mocked AI service and Supabase
dependencies. They verify backend integration behavior
without sending requests to production services.

C2 and C3 follow the agreements of 13 December 2026.
C4 follows PR #61 and the current system-design contract.

C4 backend error mapping has been verified in AI-11
and is aligned with merged PR #61. Production guardrail
and RAG integration, deployed AI service verification,
and owner chatbot acceptance through the website remain
part of cross-service integration testing.

Passing mocked backend tests does not establish
production end-to-end acceptance.
