# AI service (AI)

AI service Madani Fried Chicken menggunakan FastAPI untuk
mendukung klasifikasi intent, routing chatbot, RAG dokumen SOP,
dan sentiment analysis.


## Status pengembangan

Tahap AI-03 mencakup setup environment, FastAPI, Gemini API, eksplorasi Ollama SLM cadangan, dan ChromaDB.

Komponen dasar telah diuji secara lokal.

Revisi AI-03 mencakup penerapan pembatas waktu aplikasi Gemini sesuai keputusan C1, pembaruan dokumentasi endpoint diagnostik, serta penambahan pengujian timeout Gemini.

Tahap AI-04 mencakup pengembangan dan evaluasi model klasifikasi empat intent, preprocessing, perbandingan model, class weight optimization, probability calibration, serta pengembangan guardrail out-of-scope.

Pengembangan AI-04 telah mencakup:

- Exploratory Data Analysis dan text preprocessing.
- Eksperimen classifier E01–E14.
- Stratified Group K-Fold Cross-Validation.
- Sinkronisasi dataset terbaru melalui PR #36.
- Pengembangan Domain Checking V4 dan Hybrid Guardrail V4.
- Integrated validation evaluation.
- Shared Backend Client dan Dynamic Product Context.
- Automated testing dan pemeriksaan reproduksibilitas.

Berdasarkan hasil review PR #21, classifier E13 dipilih untuk tahap finalisasi AI-04 menggunakan Character-level TF-IDF dan Logistic Regression dengan custom class weight keluhan sebesar 4.0.

Pemilihan E13 didasarkan pada hasil validation. Hasil tersebut masih berpotensi optimistis karena validation digunakan dalam pemilihan model dan penentuan topik tambahan data keluhan.

Hybrid Guardrail V4 digunakan sementara untuk mendukung integrasi chatbot. Penyempurnaan kemampuan penolakan out-of-scope dilanjutkan pada AI-09 karena kemampuan generalisasi guardrail masih terbatas.

Quality control yang telah dilakukan:

| Pemeriksaan | Hasil |
| --- | --- |
| Reproduksibilitas Bagian 14 | 55/55 code cell berhasil |
| Combined Automated Testing | 59 passed, 1 warning |
| Independent Testing oleh Ketua | 53 passed |
| Pemeriksaan local path notebook | Tidak ditemukan pada source |
| Sinkronisasi workflow CI PR #37 | Selesai secara lokal |

Status finalisasi AI-04:

| Tahapan | Status |
| --- | --- |
| Model Development | Selesai |
| Classifier Selection | E13 |
| Configuration Lock | Selesai |
| Final Intent Testing | Selesai, 136 sampel |
| Macro-F1 Target | Tercapai, 90,64% |
| Recall Keluhan Target | Belum tercapai, 88,57% |
| False Rejection Target | Tercapai, 1,47% |
| Offline Intent Scenario Testing | 4/4 label benar, 3/4 confidence > 80% |
| Classifier Acceptance | Diterima oleh ketua dengan keterbatasan |
| Evaluated Model Checkpoint | Tersedia |
| Official Model Export | Selesai |
| Artifact Integrity Verification | Lulus |
| Model Readiness for AI-05 | Siap untuk integrasi |
| Final OOS Testing | Ditunda hingga AI-09 |
| CI Verification | Pending |
| Final Reviewer Approval | Pending |
| PR Merge | Pending |

Konfigurasi classifier E13 telah dikunci sebelum final intent testing menggunakan configuration manifest dan fingerprint SHA-256.

Final intent testing dilakukan satu kali pada 9 Desember 2026 tanpa perubahan konfigurasi atau fitting ulang setelah evaluasi.

Target Macro-F1 dan false rejection rate telah tercapai. Namun, recall keluhan dan confidence seluruh skenario belum memenuhi target.

Berdasarkan review PR #21 terhadap commit `a46f934`, ketua menerima classifier E13 dengan keterbatasan recall keluhan dan confidence skenario yang belum memenuhi target.

Keputusan tersebut tidak mengubah status kedua target menjadi PASS.

Model diterima untuk integrasi AI-05 tanpa perubahan konfigurasi atau tuning ulang setelah final intent testing.

Dataset `oos_test.csv` tidak digunakan dalam final intent testing dan tetap disimpan untuk evaluasi akhir AI-09.

Routing chatbot, integrasi backend aktual, RAG lengkap,
guardrail produksi, dan deployment dilanjutkan sesuai
tahapan pengembangan dan kesepakatan tim.

Tahap AI-08 mencakup implementasi asynchronous Ollama,
penanganan error generation, failover otomatis dari
Gemini ke Ollama, static fallback response, serta
endpoint diagnostik GET /health.

Komponen independen AI-08 telah diimplementasikan dan
diuji secara lokal.

| Pemeriksaan AI-08 | Hasil |
| --- | --- |
| Ollama Error Handling | 18/18 passed |
| Failover Service | 28/28 passed |
| Generation Validator | 9/9 passed |
| AI-07 Cross-branch Compatibility | 6/6 passed |
| AI-07 Adapter Regression | 25/25 passed |
| Health Service | 18/18 passed |
| Health Endpoint | 17/17 passed |
| Combined Full Regression Testing | 296/296 passed |
| Combined Endpoint Smoke Testing | 10/10 PASS |
| Swagger Authentication and Regression Testing | 5/5 PASS |
| Actual Gemini Generation | Passed |
| Actual Ollama Failover | Passed pada uji ulang |
| Dual Engine Failure | Passed |
| Warm Model Testing | 5/5 passed |
| OpenAPI Specification | Updated |
| Finalisasi Kontrak C6 | Agreed via WhatsApp; confirmed by Fawwaz in PR #43 |
| Integrasi /chat | Pending |
| End-to-End Acceptance Testing | Pending |

Integrasi Failover Service ke routing chatbot dan
pipeline RAG dilanjutkan bersama AI-06 dan AI-07.
Validasi acceptance criteria AI-08 secara menyeluruh
dilakukan bersama Full Stack pada integrasi FS-12.

## Tech Stack

| Komponen | Teknologi |
| --- | --- |
| Bahasa pemrograman | Python 3.11.9 |
| API framework | FastAPI |
| ASGI server | Uvicorn |
| Validasi data | Pydantic |
| HTTP client | HTTPX |
| Environment configuration | python-dotenv |
| Generation utama | Gemini API |
| Gemini SDK | google-genai |
| Asynchronous execution | asyncio |
| SLM cadangan | Ollama |
| Vector database | ChromaDB |
| Intent classification | scikit-learn |
| Text feature extraction | Character-level TF-IDF |
| Data processing | pandas, NumPy |
| Model serialization | joblib |
| Model experimentation | Jupyter Notebook, Matplotlib, Seaborn |
| Automated testing | Pytest |

Versi dependencies tersedia di `requirements.txt`.

`asyncio` merupakan bagian dari standard library Python
sehingga tidak memerlukan instalasi dependency tambahan.

## Struktur folder

```text
ai-service/
├── app/
│   ├── __init__.py
│   ├── config.py
│   ├── main.py
│   ├── routers/
│   │   └── __init__.py
│   └── services/
│       ├── __init__.py
│       ├── backend_client.py
│       ├── gemini_service.py
│       ├── ollama_service.py
│       └── product_context_service.py
├── models/
├── notebooks/
│   ├── 01_intent_eda.ipynb
│   ├── 02_intent_preprocessing.ipynb
│   └── 03_intent_model_training.ipynb
├── sop_docs/
│   └── sop-operasional-madani.md
├── tests/
│   ├── check_chroma.py
│   ├── test_backend_client.py
│   ├── test_config.py
│   ├── test_product_context.py
│   └── test_setup.py
├── .env.example
├── requirements.txt
├── AGENTS.md
└── README.md
```

- `app/services/`: modul pendukung AI service.
- `models/`: artefak model kecil; model besar melalui GitHub Releases.
- `notebooks/`: eksperimen pengembangan classifier dan guardrail AI-04.
- `sop_docs/`: dokumen SOP sumber RAG. Isinya saat ini `sop-operasional-madani.md` (v0, draf tim):
  17 bagian (peran dan 16 prosedur) disusun dari `docs/user-guide.md`, aturan bisnis wawancara mitra 18 Okt,
  dan keputusan FS 19 Nov. Draf ini belum dikonfirmasi Mas Fawad; bagian bertanda
  *(perlu konfirmasi mitra)* bisa berubah. Satu bagian `##` = satu prosedur, sehingga bisa dipakai
  sebagai satuan chunk. Topik yang sengaja tidak dimuat (resep, suhu freezer, standar pelayanan,
  kebijakan kerugian) harus dijawab "informasi belum tersedia".
- `chroma_db/`: database lokal yang dapat dibangun ulang dari dokumen SOP setelah pipeline ingestion tersedia.
- `tests/`: pengujian dasar dan automated testing.
- `.env`, `.venv/`, dan `chroma_db/` tidak di-commit.


## Prasyarat

- Python 3.11 (versi yang diuji: 3.11.9).
- Git.
- Gemini API key untuk pengujian Gemini secara langsung.
- Ollama untuk pengujian SLM secara lokal.

## Instalasi

Jalankan perintah berikut dari root repository
menggunakan Windows PowerShell.

```powershell
cd ai-service

python -m venv .venv

.\.venv\Scripts\Activate.ps1

python -m pip install -r requirements.txt

python -m pip check
```



### Dependency Pengembangan Model AI-04

Dependency pengembangan classifier dan notebook dicantumkan dalam `requirements.txt` bersama dependency utama AI Service.

Jalankan dari folder `ai-service/` dengan virtual environment aktif:

```powershell
python -m pip install -r requirements.txt
python -m pip check
```

Environment pengembangan AI-04:

| Library | Versi |
| --- | --- |
| Python | 3.11.9 |
| pandas | 3.1.2 |
| NumPy | 2.4.6 |
| scikit-learn | 1.9.1 |
| SciPy | 1.17.1 |
| Matplotlib | 3.11.2 |
| Seaborn | 0.13.2 |
| joblib | 1.6.0 |
| ipykernel | 7.4.0 |
| threadpoolctl | 3.8.0 |

Versi tersebut mengacu pada virtual environment pengembangan AI-04.

Instalasi pada environment baru dan reproduksibilitas penuh notebook masih perlu diverifikasi.

Dependency runtime model final akan diselaraskan bersama tim AI pada tahap export model dan integrasi AI-05.

## Konfigurasi Environment

Salin template environment jika `.env` belum tersedia.

```powershell
Copy-Item .env.example .env
```

Isi konfigurasi sesuai environment pengembangan:

```dotenv
BACKEND_URL=
AI_SERVICE_TOKEN=
INTERNAL_SERVICE_TOKEN=
INTERNAL_REQUEST_TIMEOUT_MS=2000

GEMINI_API_KEY=
GEMINI_MODEL=gemini-3.5-flash-lite
GEMINI_TIMEOUT_SECONDS=8

OLLAMA_URL=http://localhost:11434
OLLAMA_MODEL=qwen3:4b-instruct
OLLAMA_AUTH_USERNAME=
OLLAMA_AUTH_PASSWORD=
SLM_TIMEOUT_SECONDS=8

CHROMA_PATH=./chroma_db
```

Isi `GEMINI_API_KEY` dengan API key pribadi yang valid.

**Penanganan konfigurasi kosong (revisi 8 Desember 2026):**

File `.env.example` menyediakan nilai default nonrahasia sesuai
konfigurasi AI-03 dan keputusan C1.

Pada `app/config.py`, environment variable berikut menggunakan
nilai default apabila tidak tersedia, kosong, atau hanya berisi spasi:

| Environment variable | Nilai default |
| --- | --- |
| `GEMINI_TIMEOUT_SECONDS` | `8` detik |
| `SLM_TIMEOUT_SECONDS` | `8` detik |
| `CHROMA_PATH` | `./chroma_db` |

Nilai konfigurasi khusus yang valid tetap digunakan.
Nilai timeout nonnumerik tetap menghasilkan `ValueError`
agar kesalahan konfigurasi tidak disembunyikan.

Perbaikan ini mencegah crash akibat `int("")` dan mencegah
penggunaan direktori utama AI Service sebagai lokasi ChromaDB
ketika `CHROMA_PATH` kosong.

Konfigurasi backend dan service token dilengkapi saat
integrasi dengan backend dilakukan.

API key dan token harus dikonfigurasi melalui `.env` lokal.
Jangan menyimpan API key atau token ke source code
maupun repository Git.

### Konfigurasi Timeout

Konfigurasi timeout mengacu pada keputusan C1 yang
disepakati FS dan AI pada 28 November 2026 dalam
`docs/system-design.md`.

| Komponen | Target timeout |
| --- | --- |
| Gemini API pada sisi aplikasi | 8 detik |
| Ollama SLM cadangan | 8 detik |
| Retrieval dan overhead | 4 detik |
| Total budget generation | 20 detik |
| Backend ke AI Service | 25 detik |
| AI Service ke endpoint internal backend | 2 detik |

Pada pengujian Gemini API, konfigurasi deadline server
sebesar 8 detik ditolak dengan respons berikut:

```text
400 INVALID_ARGUMENT

Manually set deadline 8s is too short.
Minimum allowed deadline is 10s.
```

Untuk mengatasi kondisi tersebut tanpa mengubah
keputusan C1, timeout Gemini dipisahkan menjadi:

| Jenis timeout | Konfigurasi |
| --- | --- |
| Timeout aplikasi | 8 detik menggunakan `asyncio.timeout()` |
| Timeout HTTP client | 8 detik |
| Deadline server Gemini | Minimum 10 detik |
| Retry otomatis | Dinonaktifkan (`attempts=1`) |

Pembatas waktu aplikasi menggunakan asynchronous client
untuk membatalkan penantian respons ketika budget
Gemini tercapai.

Deadline server Gemini diatur secara terpisah menggunakan
header `X-Server-Timeout` agar memenuhi batas minimum
yang ditemukan pada pengujian Gemini API.

Konfigurasi ini mempertahankan
`GEMINI_TIMEOUT_SECONDS=8` pada environment.

Pembatalan pada sisi aplikasi tidak menjamin proses
generation pada server Gemini ikut berhenti. Proses
pembersihan koneksi juga dapat menambah sedikit
waktu eksekusi.

Pada AI-08, Ollama menggunakan asynchronous HTTP client
dan pembatas waktu aplikasi melalui asyncio.timeout().

| Konfigurasi generation | Nilai |
| --- | --- |
| Gemini application timeout | 8 detik |
| Ollama application timeout | 8 detik |
| Ollama HTTP client timeout | 8 detik |
| Automatic retry | Tidak diterapkan |
| Retrieval dan overhead budget | 4 detik |
| Total target generation budget | 20 detik |

Failover Service mencoba Gemini terlebih dahulu.
Jika Gemini gagal, service mencoba Ollama dengan
budget timeout tersendiri.

Jika kedua engine gagal, service mengembalikan
static fallback response tanpa meneruskan exception
provider kepada pengguna.

Pembatalan pada sisi aplikasi tidak menjamin proses
generation pada server provider langsung berhenti.

Target total 20 detik belum divalidasi secara
end-to-end karena integrasi retrieval SOP dan
routing chatbot masih dalam pengembangan.

## Setup Ollama

Download dan instal Ollama dari:

https://ollama.com/download/windows

Verifikasi instalasi dan download model:

```powershell
ollama --version

ollama pull qwen3:4b-instruct

ollama list
```

Pastikan API Ollama dapat diakses:

```powershell
Invoke-RestMethod http://localhost:11434/api/tags
```

Model Ollama disimpan secara lokal dan tidak perlu
diunggah ke repository GitHub.

### Autentikasi Ollama Lokal dan Remote

Revisi 19 Desember 2026 menggunakan konfigurasi
autentikasi terpisah dari URL Ollama.

Konfigurasi lokal:

```dotenv
OLLAMA_URL=http://127.0.0.1:11434
OLLAMA_MODEL=qwen3:4b-instruct
OLLAMA_AUTH_USERNAME=
OLLAMA_AUTH_PASSWORD=
SLM_TIMEOUT_SECONDS=8
```

Konfigurasi remote (contoh placeholder):

```dotenv
OLLAMA_URL=https://ollama.example.invalid
OLLAMA_MODEL=qwen3:4b-instruct
OLLAMA_AUTH_USERNAME=
OLLAMA_AUTH_PASSWORD=
SLM_TIMEOUT_SECONDS=8
```

Isi username dan password remote melalui environment
privat. Kedua nilai wajib tersedia untuk koneksi remote.

URL remote wajib menggunakan HTTPS. Credential dalam URL,
query string, fragment, dan path non-root ditolak.

Generation dan health check menggunakan helper koneksi
yang sama. HTTP redirect dan environment proxy dinonaktifkan.

Jangan memasukkan credential, private tunnel policy,
atau URL deployment privat ke repository.

Credential yang pernah terekspos harus dirotasi sebelum
deployment. Konfigurasi remote di atas bukan bukti bahwa
remote generation telah siap digunakan di production.

## Cara Menjalankan

Dari folder `ai-service` dengan virtual environment aktif:

```powershell
python -m uvicorn app.main:app --reload --port 8000
```

Alamat service:

- Root: http://127.0.0.1:8000/
- Swagger UI: http://127.0.0.1:8000/docs
- OpenAPI: http://127.0.0.1:8000/openapi.json


### Endpoint Diagnostik

| Method | Path | Fungsi |
| --- | --- | --- |
| GET | `/` | Pemeriksaan dasar ketersediaan FastAPI |
| GET | `/health` | Pemeriksaan AI Service, Gemini, dan Ollama |

#### GET /

Endpoint root tidak membutuhkan parameter.

Expected response HTTP 200:

```json
{
  "message": "MFC AI Service is running"
}
```

Endpoint ini hanya menunjukkan bahwa aplikasi FastAPI
dapat diakses dan tidak memeriksa generation engine.

#### GET /health

Endpoint health check diimplementasikan pada AI-08
menggunakan FastAPI, Pydantic, dan asynchronous
provider health checks.

Contoh response HTTP 200:

```json
{
  "status": "ok",
  "gemini": "up",
  "slm": "up",
  "model": "gemini-3.5-flash-lite",
  "version": "0.1.0"
}
```

| Field | Keterangan |
| --- | --- |
| status | Status AI Service |
| gemini | Status pemeriksaan Gemini API |
| slm | Status pemeriksaan Ollama SLM |
| model | Nama model Gemini yang dikonfigurasi atau unknown jika belum tersedia |
| version | Versi aplikasi FastAPI |

Status masing-masing engine:

- `up`: pemeriksaan akses dan ketersediaan model berhasil.
- `down`: pemeriksaan gagal atau model tidak tersedia.
- `unknown`: konfigurasi engine belum lengkap.

Gemini diperiksa melalui model metadata, sedangkan
Ollama diperiksa melalui endpoint `/api/tags`.

Kedua pemeriksaan dijalankan secara paralel dengan
timeout aplikasi 3 detik per engine.

Health check tidak menjalankan model generation.
Status `up` tidak menjamin generation akan berhasil
dalam budget timeout yang ditentukan.

HTTP 200 dikembalikan selama endpoint berhasil
menyelesaikan health check, termasuk ketika kedua
engine berstatus down.

##### Authentication and Access Policy

Endpoint `GET /health` menggunakan autentikasi
antar-service melalui Bearer `AI_SERVICE_TOKEN`.

Implementasi menggunakan kembali dependency
`require_service_token` dari AI-05 tanpa membuat
mekanisme autentikasi baru.

Endpoint root `GET /` tetap dapat diakses tanpa token
untuk kebutuhan pemeriksaan dasar aplikasi dan
deployment health probe.

| Endpoint | Authentication |
| --- | --- |
| `GET /` | Public |
| `GET /health` | Bearer AI_SERVICE_TOKEN |
| `POST /predict-intent` | Bearer AI_SERVICE_TOKEN |

| HTTP Status | Kondisi |
| --- | --- |
| 200 | Health check berhasil diselesaikan dengan token valid |
| 401 | Token request tidak tersedia atau tidak valid |
| 503 | Konfigurasi service token pada server tidak tersedia |

Request yang gagal autentikasi tidak menjalankan
pemeriksaan Gemini maupun Ollama.

##### Cara Menguji Health Endpoint

Jalankan AI Service dari direktori `ai-service/`
menggunakan virtual environment aktif.

```powershell
$env:AI_SERVICE_TOKEN = "local-test-token"

python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Token tersebut hanya digunakan untuk pengujian lokal
dan bukan kredensial production.

Buka Swagger UI melalui:

http://127.0.0.1:8000/docs

Klik Authorize, masukkan token pengujian tanpa
awalan Bearer, kemudian jalankan `GET /health`.

Alternatif pengujian menggunakan PowerShell:

Buka terminal PowerShell kedua tanpa menghentikan
server Uvicorn.

```powershell
$headers = @{
    Authorization = "Bearer local-test-token"
}

Invoke-RestMethod `
    -Uri "http://127.0.0.1:8000/health" `
    -Headers $headers
```

Root endpoint dapat diuji tanpa autentikasi:

```powershell
Invoke-RestMethod `
    -Uri "http://127.0.0.1:8000/"
```

Setelah pengujian selesai, hentikan Uvicorn dengan
Ctrl+C dan hapus token sementara:

```powershell
Remove-Item Env:AI_SERVICE_TOKEN -ErrorAction SilentlyContinue
```

##### Status Keputusan C6

Implementasi awal AI-08 menggunakan endpoint health
check tanpa autentikasi.

Berdasarkan review PR #43 pada 10 Desember 2026,
autentikasi Bearer service token telah diimplementasikan
dan diverifikasi secara lokal menggunakan mekanisme
autentikasi bersama dari AI-05.

Kebijakan akses C6 telah disepakati oleh Ulya (AI)
dan Fawwaz (FS) melalui koordinasi WhatsApp.

Kesepakatan didokumentasikan pada 14 Desember 2026.
Konfirmasi tertulis C6 telah diberikan oleh Fawwaz
pada thread PR #43.

Spesifikasi OpenAPI aktual tersedia pada:

[OpenAPI AI Service](../docs/openapi-ai-service.json)

## Model AI

### Gemini API

- Model: `gemini-3.5-flash-lite`.
- Peran: engine generation utama.
- Lokasi inferensi: cloud.
- Membutuhkan API key dan koneksi internet.
- SDK: `google-genai` versi 3.7.0.
- Budget waktu aplikasi: 8 detik.
- Deadline server: minimum 10 detik.
- Retry otomatis: dinonaktifkan.

Implementasi Gemini menggunakan asynchronous client
dan pembatas waktu `asyncio.timeout()`.

Fungsi yang tersedia pada `app/services/gemini_service.py`:

| Fungsi | Kegunaan |
| --- | --- |
| `generate_response_async(prompt)` | Pemanggilan Gemini secara asynchronous |
| `generate_response(prompt)` | Wrapper synchronous untuk pengujian manual |

Fungsi `generate_response_async()` digunakan dengan
`await` ketika dipanggil dari fungsi asynchronous.

Wrapper `generate_response()` menggunakan `asyncio.run()`
dan digunakan dari konteks synchronous yang tidak
memiliki event loop aktif.

Pengujian Gemini secara langsung:

```powershell
@'
import time
from app.services.gemini_service import generate_response

start = time.perf_counter()

try:
    result = generate_response("Jawab singkat: Apa itu FastAPI?")
    print("Status: BERHASIL")
    print("Respons:", result)

except Exception as e:
    print("Status: GAGAL")
    print("Jenis error:", type(e).__name__)

finally:
    print(f"Total waktu: {time.perf_counter() - start:.2f} detik")
'@ | python -
```

### Ollama SLM

- Model: `qwen3:4b-instruct`.
- Peran: kandidat engine generation cadangan.
- Lokasi inferensi: lokal.
- Ukuran unduhan model: 2.5 GB.
- Ukuran model saat dimuat: 3.2 GB.
- Context window: 4096 token.
- Timeout HTTP client: 8 detik.
- Keep alive: 5 menit.
- Dapat berjalan tanpa koneksi internet setelah model
  selesai diunduh.

Qwen3 4B Instruct dipilih sebagai kandidat cadangan
berdasarkan pengujian awal kecepatan respons,
penggunaan memori, dan kemampuan menghasilkan
jawaban dalam bahasa Indonesia.

Pengujian ini belum merupakan perbandingan terkontrol
dengan kandidat SLM lainnya.

Perbandingan model klasifikasi intent dengan split
dan metrik yang sama dilakukan pada AI-04.

Pengujian Ollama secara langsung:

```powershell
@'
import time
from app.services.ollama_service import generate_response

start = time.perf_counter()

try:
    result = generate_response("Jawab singkat: Apa itu FastAPI?")
    print("Status: BERHASIL")
    print("Respons:", result)

except Exception as e:
    print("Status: GAGAL")
    print("Jenis error:", type(e).__name__)

finally:
    print(f"Total waktu: {time.perf_counter() - start:.2f} detik")
'@ | python -
```

Periksa model yang sedang berjalan:

```powershell
ollama ps
```

Periksa penggunaan GPU dan VRAM pada perangkat
dengan GPU NVIDIA:

```powershell
nvidia-smi
```


### Intent Classification (AI-04)

Model klasifikasi intent digunakan untuk mengarahkan pesan pengguna ke empat intent operasional:

- `cek_stok_potongan`
- `cek_omzet`
- `tanya_sop`
- `keluhan`

Classifier menentukan label berdasarkan teks pesan tanpa membaca dokumen SOP atau mengakses data backend.

#### Dataset

Dataset disediakan oleh tim Data Science melalui DS-05 berdasarkan `docs/intent-definition.md` versi 1.2.

Pembaruan dataset melalui PR #36 menambahkan 30 data keluhan dan 50 data OOS development.

| Dataset | Jumlah | Penggunaan |
| --- | ---: | --- |
| Intent Training | 560 | Training classifier |
| Intent Validation | 135 | Pemilihan dan evaluasi pengembangan |
| Intent Testing | 136 | Evaluasi akhir classifier |
| OOS Development | 50 | Pengembangan guardrail |
| OOS Validation | 25 | Evaluasi guardrail |
| OOS Testing | 35 | Evaluasi akhir AI-09 |
| Total | 941 | |

Distribusi kelas training:

| Intent | Jumlah |
| --- | ---: |
| cek_stok_potongan | 160 |
| cek_omzet | 144 |
| keluhan | 144 |
| tanya_sop | 112 |
| Total | 560 |

Training set mencakup 115 group_id dengan rasio ketidakseimbangan kelas sebesar 1,43.

Pembagian dataset menggunakan group_id untuk mengurangi risiko kebocoran pola kalimat antarsplit.

Pesan out-of-scope tidak digunakan sebagai kelas kelima pada classifier.

#### Preprocessing

Preprocessing menggunakan:

- Case folding.
- Whitespace normalization.
- Pemeriksaan teks kosong dan duplikasi.
- Pemeriksaan overlap group_id antarsplit.

Stemming dan stopword removal tidak diterapkan agar informasi pada singkatan, typo, bahasa informal, dan bahasa daerah tetap dipertahankan.

#### Riwayat Eksperimen

Eksperimen E01–E10 menggunakan dataset training historis sebanyak 530 data.

| Experiment | Model / Configuration | Accuracy | Macro-F1 | Recall Keluhan |
| --- | --- | ---: | ---: | ---: |
| E01 | Word TF-IDF + Logistic Regression | 87,41% | 86,51% | 57,14% |
| E02 | Word TF-IDF + Multinomial Naive Bayes | 76,30% | 73,87% | 31,43% |
| E03 | Logistic Regression + Balanced Class Weight | 88,89% | 88,25% | 62,86% |
| E04 | Logistic Regression + Hyperparameter Tuning | 89,63% | 89,09% | 65,71% |
| E05 | Character TF-IDF + Logistic Regression | 91,11% | 90,81% | 71,43% |
| E06 | Hybrid TF-IDF + Logistic Regression | 91,11% | 90,65% | 68,57% |
| E08 | Character TF-IDF + Custom Class Weight | 94,07% | 93,95% | 85,71% |
| E10 | Logistic Regression + Sigmoid Calibration | 91,11% | 90,81% | 71,43% |

E07 mengevaluasi pengali bobot kelas keluhan melalui Stratified Group K-Fold Cross-Validation.

E09 mengevaluasi sample weighting berdasarkan sumber data, tetapi tidak diadopsi.

E10 mengevaluasi probability calibration menggunakan metode sigmoid. Kalibrasi tidak diadopsi karena menurunkan Macro-F1 dan recall keluhan serta meningkatkan Multiclass Brier Score.

Confidence classifier belum dapat dianggap sebagai probabilitas ketepatan prediksi yang telah terkalibrasi.

#### Retraining E11–E14

Eksperimen terbaru menggunakan 560 data training dan 135 data validation.

| Experiment | Model / Configuration | Accuracy | Macro-F1 | Recall Keluhan |
| --- | --- | ---: | ---: | ---: |
| E11 | Word TF-IDF + Logistic Regression | 93,33% | 93,16% | 80,00% |
| E12 | Word TF-IDF + Multinomial Naive Bayes | 82,96% | 82,45% | 57,14% |
| E13 | Character TF-IDF + Logistic Regression + Custom Class Weight | 97,04% | 97,02% | 100,00% |
| E14 | Character TF-IDF + Logistic Regression + Balanced Class Weight | 96,30% | 96,21% | 88,57% |

Seluruh hasil tersebut merupakan hasil validation untuk pengembangan dan pemilihan kandidat, bukan hasil final testing.

#### Class Weight Optimization

Eksperimen E14 menggunakan lima fold Stratified Group K-Fold Cross-Validation dengan tujuh pengali bobot kelas keluhan:

1.0, 1.5, 2.0, 2.5, 3.0, 3.5, dan 4.0.

TF-IDF vectorizer dan class weight dihitung menggunakan data fitting pada masing-masing fold.

Tidak terdapat overlap group_id antara bagian fitting dan evaluasi setiap fold.

| Metrik OOF | Multiplier 4.0 (E13) | Multiplier 1.0 (E14) |
| --- | ---: | ---: |
| Accuracy | 93,93% | 95,18% |
| Macro-F1 | 93,80% | 95,25% |
| Precision Keluhan | 83,33% | 89,93% |
| Recall Keluhan | 97,22% | 93,06% |

Multiplier 1.0 dipilih pada E14 berdasarkan kriteria Macro-F1 OOF tertinggi.

#### Alasan Pemilihan E13

E13 dipilih untuk finalisasi AI-04 karena memenuhi target Macro-F1 minimal 85% dan recall keluhan minimal 90% pada validation.

Meskipun E14 memiliki Macro-F1 OOF lebih tinggi, recall keluhan pada validation hanya mencapai 88,57%.

E13 mencapai recall keluhan 100% pada validation, yaitu 35 dari 35 sampel keluhan, dengan precision keluhan sebesar 92,11%.

Pemilihan E13 dibandingkan E14 menggunakan hasil validation. Oleh karena itu, hasil validation E13 tidak dapat dianggap sebagai evaluasi akhir yang independen.

Selain itu, topik tambahan 30 data keluhan dibuat berdasarkan kategori kesalahan validation sebelumnya. Tambahan data dibuat dengan bantuan LLM dan diperiksa oleh ketua.

Kedua faktor tersebut menyebabkan hasil recall keluhan pada validation berpotensi optimistis.

Konfigurasi classifier E13 dikunci pada 9 Desember 2026 sebelum final intent testing dilakukan.

Hasil evaluasi akhir menunjukkan penurunan Macro-F1 dari 97,02% pada validation menjadi 90,64% pada final testing.

Recall keluhan turun dari 100% menjadi 88,57%.

Penurunan tersebut menunjukkan bahwa hasil validation sebelumnya belum merepresentasikan performa model pada testing set secara penuh.

Hasil final testing digunakan sebagai laporan performa akhir classifier dan tidak digunakan untuk tuning ulang konfigurasi E13.


#### Classifier Configuration

| Parameter | Value |
| --- | --- |
| Experiment | E13 |
| Preprocessing | Case Folding and Whitespace Normalization |
| Feature Extraction | TF-IDF |
| Analyzer | char_wb |
| N-gram Range | (3, 5) |
| Lowercase | True |
| Algorithm | Logistic Regression |
| C | 5 |
| Maximum Iterations | 1000 |
| Random State | 42 |
| Class Weight | Balanced with Custom Multiplier |
| Keluhan Multiplier | 4.0 |
| Training Samples | 560 |
| Training Groups | 115 |
| TF-IDF Features | 7556 |
| Probability Calibration | Tidak diterapkan |
| Sample Weight | Tidak diterapkan |
| Python | 3.11.9 |
| scikit-learn | 1.9.1 |

Bobot kelas:

| Intent | Weight |
| --- | ---: |
| cek_omzet | 0.972222 |
| cek_stok_potongan | 0.875000 |
| keluhan | 3.888889 |
| tanya_sop | 1.250000 |


Classifier E13 telah dikunci pada 9 Desember 2026 berdasarkan arahan review PR #21 terhadap commit `2fb0c50`.

Configuration manifest tersedia pada:

[models/intent_e13_lock.json](models/intent_e13_lock.json)

Manifest menyimpan konfigurasi classifier, parameter vectorizer, class weights, versi dependency, konfigurasi sementara Hybrid Guardrail V4, dan fingerprint SHA-256.

#### Configuration Fingerprints

| Component | SHA-256 |
| --- | --- |
| Training Dataset | `7ff7aa574560e49a683c871374accbf172f81936e8d6d36beb5761b672746374` |
| Development Source | `da99e625866903d2cddb60aab7b063b9868fd4b24915106c614009ebf682ab7a` |
| Configuration Manifest | `18993c2bb9cef4dab30e579a390c0c54b7c5d4dfb5fed6af213cf9eb5f413682` |

Fingerprint diverifikasi sebelum final intent testing untuk mendeteksi perubahan dataset training dan konfigurasi pengembangan.

Penguncian konfigurasi classifier tidak berarti Hybrid Guardrail V4 telah menjadi guardrail final AI-09.



#### Final Intent Testing

Tanggal evaluasi: 9 Desember 2026.

Final testing dilakukan satu kali menggunakan 136 sampel pada `intent_test.csv` setelah konfigurasi classifier E13 dikunci.

Evaluasi menggunakan model yang dilatih dengan 560 sampel training tanpa penggabungan validation set.

Tidak dilakukan tuning ulang berdasarkan hasil testing.

##### Overall Performance

| Metric | Target | Final Result | Status |
| --- | --- | ---: | --- |
| Classifier Accuracy | Reported | 90,44% | Reported |
| Classifier Macro-F1 | >= 85% | 90,64% | PASS |
| Precision Keluhan | Reported | 77,50% | Reported |
| Recall Keluhan | >= 90% | 88,57% | NOT MET |
| Effective Macro-F1 | Reported | 91,20% | Reported |
| Effective Recall Keluhan | Reported | 88,57% | Reported |
| False Rejection Rate | <= 5% | 1,47% | PASS |
| Coverage | Reported | 98,53% | Reported |
| Accepted Accuracy | Reported | 91,79% | Reported |
| System Accuracy | Reported | 90,44% | Reported |

##### Evaluation Counts

| Aspect | Result |
| --- | ---: |
| Test Samples | 136 |
| Correct Predictions | 123 |
| Incorrect Predictions | 13 |
| Valid Accepted | 134 |
| Valid Rejected | 2 |
| Correct Accepted | 123 |
| Complaint Samples | 35 |
| Correct Complaint Predictions | 31 |
| Correct Accepted Complaints | 31 |

##### Classification Report

| Intent | Precision | Recall | F1-Score | Support |
| --- | ---: | ---: | ---: | ---: |
| cek_omzet | 100,00% | 100,00% | 100,00% | 34 |
| cek_stok_potongan | 88,24% | 90,91% | 89,55% | 33 |
| keluhan | 77,50% | 88,57% | 82,67% | 35 |
| tanya_sop | 100,00% | 82,35% | 90,32% | 34 |
| Macro Average | 91,43% | 90,46% | 90,64% | 136 |
| Weighted Average | 91,35% | 90,44% | 90,58% | 136 |

##### Classifier Confusion Matrix

Baris menunjukkan label aktual dan kolom menunjukkan label prediksi.

| Actual / Predicted | cek_omzet | cek_stok_potongan | keluhan | tanya_sop |
| --- | ---: | ---: | ---: | ---: |
| cek_omzet | 34 | 0 | 0 | 0 |
| cek_stok_potongan | 0 | 30 | 3 | 0 |
| keluhan | 0 | 4 | 31 | 0 |
| tanya_sop | 0 | 0 | 6 | 28 |

##### Temporary Hybrid V4 Confusion Matrix

| Actual / Predicted | cek_omzet | cek_stok_potongan | keluhan | tanya_sop | out_of_scope |
| --- | ---: | ---: | ---: | ---: | ---: |
| cek_omzet | 34 | 0 | 0 | 0 | 0 |
| cek_stok_potongan | 0 | 30 | 2 | 0 | 1 |
| keluhan | 0 | 4 | 31 | 0 | 0 |
| tanya_sop | 0 | 0 | 5 | 28 | 1 |

Hybrid Guardrail V4 sementara menolak dua pesan valid yang sebelumnya salah diklasifikasikan sebagai keluhan.

Tidak terdapat prediksi classifier yang benar tetapi ditolak oleh guardrail.

Effective Macro-F1 meningkat dari 90,64% menjadi 91,20% ketika penolakan guardrail diperhitungkan. Namun, system accuracy tetap 90,44% karena kedua pesan yang ditolak tetap dihitung sebagai prediksi sistem yang tidak tepat untuk pesan valid.

Guardrail tidak memperbaiki recall keluhan yang tetap sebesar 88,57%.

##### Validation and Final Testing Comparison

| Metric | Validation | Final Testing |
| --- | ---: | ---: |
| Accuracy | 97,04% | 90,44% |
| Macro-F1 | 97,02% | 90,64% |
| Precision Keluhan | 92,11% | 77,50% |
| Recall Keluhan | 100,00% | 88,57% |
| Effective Macro-F1 | 97,02% | 91,20% |
| Effective Recall Keluhan | 100,00% | 88,57% |
| False Rejection Rate | 0,00% | 1,47% |

Hasil final testing lebih rendah dibandingkan validation.

Empat pesan keluhan salah diklasifikasikan sebagai pengecekan stok. Tiga pesan pengecekan stok dan enam pesan SOP salah diklasifikasikan sebagai keluhan.

Kemiripan karakteristik teks antara intent stok, keluhan, dan SOP diduga menjadi salah satu faktor kesalahan klasifikasi. Penyebab spesifik belum diverifikasi melalui analisis kontribusi fitur.

Recall keluhan belum mencapai target minimal 90% dan masih kurang sebesar 1,43 poin persentase.

Hasil ini dilaporkan tanpa melakukan tuning ulang atau mengganti konfigurasi classifier.

Final OOS testing tidak dilakukan karena `oos_test.csv` disimpan untuk AI-09.


#### Confidence Reporting

Confidence di atas 80% merupakan kriteria pelaporan AI-04 dan bukan threshold wajib penolakan guardrail.

##### Final Test Confidence per Intent

| Intent | Support | Mean Confidence | Confidence > 80% | Correct and Confidence > 80% | Correct High Confidence Rate |
| --- | ---: | ---: | ---: | ---: | ---: |
| cek_omzet | 34 | 89,07% | 30 | 30 | 88,24% |
| cek_stok_potongan | 33 | 83,85% | 25 | 25 | 75,76% |
| keluhan | 35 | 76,80% | 18 | 17 | 48,57% |
| tanya_sop | 34 | 78,25% | 20 | 20 | 58,82% |
| Total | 136 | — | 93 | 92 | 67,65% |

Sebanyak 93 dari 136 prediksi memiliki confidence di atas 80%.

Dari 93 prediksi tersebut, 92 memiliki label yang benar.

Confidence classifier belum terkalibrasi dan tidak menjamin ketepatan prediksi.

##### Offline Intent Scenario Evaluation

Pengujian skenario dilakukan menggunakan checkpoint fitted model E13 yang sama dengan model final testing.

| Text | Expected Intent | Predicted Intent | Confidence | Status |
| --- | --- | --- | ---: | --- |
| Paha atas di freezer sisa berapa? | cek_stok_potongan | cek_stok_potongan | 98,01% | PASS |
| Total penjualan hari ini | cek_omzet | cek_omzet | 93,90% | PASS |
| Stok etalase beda sama catatan | keluhan | keluhan | 57,21% | NOT MET |
| Bagaimana prosedur mencatat transaksi penjualan di toko? | tanya_sop | tanya_sop | 86,67% | PASS |

Hasil evaluasi:

| Evaluation | Result |
| --- | --- |
| Correct Predictions | 4/4 |
| Confidence > 80% | 3/4 |
| Passed Scenarios | 3/4 |
| All Scenario Targets Met | False |
| Model Refitting | Not Performed |
| Final Intent Test Rerun | Not Performed |
| Final OOS Testing | Not Performed |
| FastAPI Endpoint Testing | Pending AI-05 |

Pertanyaan stok berasal dari contoh eksplisit kriteria klasifikasi pada PRD.

Pertanyaan omzet dan keluhan berasal dari README utama, sedangkan pertanyaan SOP mengacu pada skenario prosedur pada PRD.

Keempat skenario ditetapkan sebelum pengujian.

Skenario keluhan menghasilkan label yang benar dengan confidence 57,21%, sehingga belum memenuhi kriteria confidence di atas 80%.

Hasil skenario tidak digunakan untuk mengubah konfigurasi model atau memilih ulang kalimat pengujian.

Pengujian ini merupakan offline classifier scenario evaluation dan belum menggantikan pengujian endpoint `/predict-intent` pada AI-05.

### Out-of-Scope Guardrail

#### Riwayat Pengembangan

Guardrail dikembangkan untuk menangani pesan di luar cakupan empat intent.

| Strategi Historis | False Rejection Validation | OOS Rejection Validation |
| --- | ---: | ---: |
| Confidence Threshold 0.80 | 40,00% | 88,00% |
| Confidence Threshold 0.39 | 1,48% | 20,00% |
| Domain Checking V2 | 0,74% | 100,00% |
| Domain V2 + Threshold 0.39 | 2,22% | 100,00% |

Domain Checking V2 mengalami overfitting karena disusun menggunakan error analysis validation dan dievaluasi kembali menggunakan data yang sama.

Evaluasi ulang Domain V2 terhadap 530 data training menghasilkan false rejection sebesar 11,51% (61 pesan).

Domain Checking V3 menghasilkan false rejection sebesar 20,00% (106 pesan) pada training historis sehingga tidak diadopsi.

Seluruh hasil historis tersebut bersifat eksploratif.

#### Domain Checking V4

Domain Checking V4 dikembangkan menggunakan:

- 560 pesan intent training.
- 50 pesan OOS development.
- Intent Definition v1.2.

Aturan tidak diperluas berdasarkan kesalahan individual pada validation set.

Domain V4 membedakan pertanyaan prosedur operasional, laporan masalah operasional, permintaan data atau tindakan yang tidak didukung, serta pertanyaan di luar scope.

Domain V4 tidak menggunakan hardcoded active product catalog maupun ketersediaan dokumen SOP untuk menentukan cakupan pesan.

| Metrik Development | Hasil |
| --- | ---: |
| Intent Training Accepted | 560/560 |
| False Rejection Rate | 0,00% |
| OOS Development Rejected | 41/50 |
| OOS Rejection Rate | 82,00% |

Hasil tersebut merupakan pemeriksaan internal pengembangan dan bukan estimasi generalisasi independen.

#### Hybrid Guardrail V4

Hybrid Guardrail V4 menggabungkan:

- Domain Checking V4.
- Maximum predicted class probability.
- Confidence margin.
- Maximum cosine similarity terhadap representasi TF-IDF training set.

Evaluasi threshold dilakukan menggunakan out-of-fold prediction pada data valid dan OOS development set.

Sebanyak 660 konfigurasi score-based dan 660 konfigurasi hybrid dievaluasi pada kandidat E13 dan E14.

Konfigurasi dipilih dengan mempertimbangkan false rejection rate maksimal 5%, effective recall keluhan minimal 90% sebagai sasaran tambahan, dan OOS rejection rate.

| Kandidat | Strategi | FRR | Effective Recall Keluhan | OOS Rejection |
| --- | --- | ---: | ---: | ---: |
| E13 | Score-Based | 3,93% | 94,44% | 26,00% |
| E13 | Domain V4 | 0,00% | 97,22% | 82,00% |
| E13 | Hybrid V4 | 1,25% | 95,14% | 84,00% |
| E14 | Score-Based | 4,64% | 90,28% | 26,00% |
| E14 | Domain V4 | 0,00% | 93,06% | 82,00% |
| E14 | Hybrid V4 | 2,14% | 90,97% | 84,00% |

#### Integrated Validation

| Configuration | Effective Macro-F1 | Effective Recall Keluhan | FRR | OOS Rejection |
| --- | ---: | ---: | ---: | ---: |
| E13 Domain V4 | 97,02% | 100,00% | 0,00% | 36,00% |
| E13 Hybrid V4 | 97,02% | 100,00% | 0,00% | 52,00% |
| E14 Domain V4 | 96,21% | 88,57% | 0,00% | 36,00% |
| E14 Hybrid V4 | 96,21% | 88,57% | 0,00% | 60,00% |

E13 Hybrid V4 menerima seluruh 135 pesan intent validation, dengan 131 prediksi benar.

OOS rejection menurun dari 84% pada development menjadi 52% pada validation.

Sebanyak 12 dari 25 pesan OOS validation masih diterima oleh guardrail.

Hal ini menunjukkan keterbatasan generalisasi pemeriksaan out-of-scope.

#### Temporary Guardrail Configuration

| Parameter | Value |
| --- | --- |
| Classifier | E13 |
| Domain Checking | V4 |
| Confidence Threshold | 0.35 |
| Confidence Margin Threshold | 0.00 |
| Domain Similarity Threshold | 0.20 |
| Similarity Metric | Maximum Cosine Similarity |
| Similarity Reference | Intent Training |
| Acceptance Logic | Domain AND Score Thresholds |

Confidence margin 0.00 berarti margin tidak digunakan sebagai pembatas tambahan.

Hybrid V4 digunakan sementara berdasarkan pembagian pekerjaan AI-04 dan AI-09 pada review PR #21.

AI-04 berfokus pada finalisasi classifier E13 dan export model untuk AI-05.

Pengembangan guardrail dilanjutkan pada AI-09, termasuk penambahan variasi OOS development, pemeriksaan sapaan, dan eksplorasi semantic similarity.

Dataset oos_test.csv tidak digunakan untuk evaluasi prediksi pada finalisasi AI-04.

Final OOS testing dilakukan setelah konfigurasi guardrail AI-09 dikunci.

#### Notebook Development

| Notebook | Keterangan |
| --- | --- |
| [01_intent_eda.ipynb](notebooks/01_intent_eda.ipynb) | EDA, distribusi kelas, dan pemeriksaan dataset |
| [02_intent_preprocessing.ipynb](notebooks/02_intent_preprocessing.ipynb) | Preprocessing dan pemeriksaan data leakage |
| [03_intent_model_training.ipynb](notebooks/03_intent_model_training.ipynb) | Eksperimen E01–E14, optimasi model, pengembangan guardrail, dan evaluasi |

Detail grid threshold, error analysis, confusion matrix pengembangan, dan eksperimen historis tersedia pada notebook model training.

Bagian 14 menggunakan dataset training terbaru sebanyak 560 data.


Reproduksibilitas seluruh notebook pengembangan telah diperiksa ulang pada 9 Desember 2026.

| Notebook | Executed Code Cells | Outputs | Errors |
| --- | ---: | ---: | ---: |
| 01_intent_eda.ipynb | 21/21 | 28 | 0 |
| 02_intent_preprocessing.ipynb | 8/8 | 17 | 0 |
| 03_intent_model_training.ipynb (Bagian 1–14) | 224/224 | 378 | 0 |
| Total | 253/253 | 423 | 0 |

Notebook model training direproduksi melalui kernel baru menggunakan nbclient.

Seluruh source code pengembangan pada 389 cell dipertahankan selama proses reproduksi.

Akses kedua dataset final testing diblokir selama reproduksi notebook model training.

Hasil validation E13 konsisten dengan evaluasi sebelum reproduksi.

Output notebook dipertahankan sesuai arahan reviewer.

Pemeriksaan awal output notebook model training tidak menemukan local path.

Tools tambahan yang digunakan untuk reproduksi notebook:

| Library | Version |
| --- | --- |
| nbformat | 5.11.1 |
| nbclient | 0.11.0 |
| ipykernel | 7.4.0 |

Configuration lock dan final intent testing didokumentasikan secara terpisah pada Bagian 15 dan Bagian 16.

Final intent testing tidak boleh dijalankan ulang melalui Run All notebook.


#### Model Export dan Integrasi AI-05

Classifier E13 diterima oleh ketua berdasarkan hasil review PR #21 terhadap commit `a46f934`.

Recall keluhan sebesar 88,57% dan confidence skenario keluhan sebesar 57,21% tetap dilaporkan sebagai keterbatasan yang belum memenuhi target.

Export model dilakukan pada 9 Desember 2026 tanpa fitting ulang atau perubahan konfigurasi.

##### Official Model Artifacts

| Artifact | Description |
| --- | --- |
| [intent_e13.joblib](models/intent_e13.joblib) | Fitted TF-IDF dan Logistic Regression pipeline |
| [intent_e13_lock.json](models/intent_e13_lock.json) | Configuration manifest |
| Model Size | 169.548 bytes |
| Serialization | joblib |
| Python | 3.11.9 |
| scikit-learn | 1.9.1 |

##### Artifact Fingerprints

| Component | SHA-256 |
| --- | --- |
| Intent Testing Dataset | `917084ffddcd05fdf0360ed4b982295c9cd6195eec5321b437de719075ee008b` |
| Evaluated Checkpoint | `7d172d7acd1a9554b717cb5d9b381bd1e54b3c0d4e3ed554b095b8eb2e27b5df` |
| Official Model Artifact | `7d172d7acd1a9554b717cb5d9b381bd1e54b3c0d4e3ed554b095b8eb2e27b5df` |
| Configuration Manifest | `18993c2bb9cef4dab30e579a390c0c54b7c5d4dfb5fed6af213cf9eb5f413682` |

Artefak resmi dibuat dengan menyalin checkpoint fitted model secara identik.

Fingerprint checkpoint dan artefak resmi sama, sehingga model yang digunakan untuk integrasi merupakan model yang sama dengan model yang telah dievaluasi.

##### Model Pipeline Structure

Pipeline berisi dua fitted component:

| Pipeline Step | Component |
| --- | --- |
| tfidf | TfidfVectorizer |
| classifier | LogisticRegression |

Model mendukung empat intent:

- `cek_omzet`
- `cek_stok_potongan`
- `keluhan`
- `tanya_sop`

Preprocessing eksternal menggunakan lowercase dan whitespace normalization.

Preprocessing tersebut belum menjadi bagian dari serialized pipeline sehingga wajib diterapkan sebelum inference.

##### Model Loading and Inference Example

Contoh berikut dijalankan dari direktori `ai-service/` dengan virtual environment aktif.

```python
import re
from pathlib import Path

import joblib

model_path = Path("models/intent_e13.joblib")

model = joblib.load(model_path)

def preprocess_text(text):
    return re.sub(r"\s+", " ", text.lower()).strip()

text = "Paha atas di freezer sisa berapa?"

processed_text = preprocess_text(text)

intent = str(model.predict([processed_text])[0])

probabilities = model.predict_proba([processed_text])[0]

confidence = float(
    probabilities[model.classes_.tolist().index(intent)]
)

print({
    "intent": intent,
    "confidence": confidence
})
```

Contoh tersebut menunjukkan penggunaan classifier secara langsung, bukan implementasi endpoint FastAPI.

Model hanya boleh dimuat dari artefak repository yang terpercaya dan telah diverifikasi fingerprint-nya.

##### Integration Requirements for AI-05

- Gunakan artefak `models/intent_e13.joblib`.
- Verifikasi SHA-256 artefak sebelum penggunaan.
- Gunakan versi dependency yang kompatibel dengan configuration manifest.
- Pertahankan preprocessing lowercase dan whitespace normalization.
- Gunakan `predict()` untuk menentukan label intent.
- Gunakan `predict_proba()` untuk mendapatkan confidence label prediksi.
- Pertahankan label sesuai kontrak API.
- Jangan melakukan fitting ulang saat startup atau inference.
- Implementasikan validasi request sesuai kontrak `/predict-intent`.
- Lakukan pengujian endpoint dan latency pada AI-05.

Classifier tidak menggunakan dokumen SOP atau data backend sebagai fitur penentuan label.

Dynamic Product Context digunakan secara terpisah dalam integrasi routing.

Hybrid Guardrail V4 belum menjadi bagian dari artefak serialized classifier.

Implementasi guardrail produksi dan final OOS testing dilanjutkan pada AI-09.

##### Export Verification

| Verification | Result |
| --- | --- |
| Configuration Integrity | VERIFIED |
| Checkpoint Integrity | VERIFIED |
| Evaluation Records | VERIFIED |
| Artifact Identical to Evaluated Checkpoint | YES |
| Model Loading | PASSED |
| Pipeline Configuration | VERIFIED |
| Model Refitting | NOT PERFORMED |
| Final Intent Test Rerun | NOT PERFORMED |
| Final OOS Testing | NOT PERFORMED |
| Model Export | PASSED |

Classifier E13 siap digunakan untuk integrasi AI-05.

Final approval dan merge PR #21 tetap menunggu hasil CI dan review tim.

### Sentiment Analysis (AI-10)

Model sentiment analysis dikembangkan untuk mengklasifikasikan
ulasan produk dan pelayanan Madani Fried Chicken ke dalam
dua kelas sentimen:

- `positif`
- `negatif`

Hasil klasifikasi digunakan untuk mendukung analisis ulasan
pada dashboard owner.

Pengembangan model mencakup pemeriksaan dataset, exploratory
data analysis (EDA), preprocessing, feature extraction,
eksperimen model, hyperparameter tuning, final evaluation,
model export, dan artifact verification.

Status pengembangan per 14 Desember 2026:

- Model development T09: selesai.
- Final model evaluation: selesai.
- Model export dan artifact verification: selesai.
- Model Pull Request: #41, sudah merge pada 13 Desember 2026.
- Independent model verification: selesai.
- Model T09: diterima sebagai baseline oleh ketua/DS.
- Integrasi endpoint `/analyze-sentiment`: dikembangkan
  melalui PR #44.
- Konfirmasi tertulis keputusan C5: selesai (Fawwaz, review PR #41,
  13 Desember 2026).
- Integrasi dashboard owner: belum diverifikasi end-to-end.
- Penggunaan label sentimen untuk pengambilan keputusan
  operasional: belum diperbolehkan.
- Pengembangan kandidat T10: tindak lanjut terpisah.

#### Dataset

Dataset sentimen menggunakan hasil handoff H-07 dari
tim Data Science yang tersedia pada direktori
`data-science/datasets/`.

| Dataset | Positif | Negatif | Total | Persentase |
| --- | ---: | ---: | ---: | ---: |
| `sentiment_train.csv` | 112 | 112 | 224 | 70% |
| `sentiment_val.csv` | 24 | 24 | 48 | 15% |
| `sentiment_test.csv` | 24 | 24 | 48 | 15% |
| **Total** | **160** | **160** | **320** | **100%** |

Dataset memiliki empat kolom:

- `id`: identitas unik data.
- `text`: isi ulasan.
- `label`: label sentimen.
- `source`: sumber data.

Pembagian dataset asli dipertahankan selama pengembangan.
Tidak dilakukan perubahan terhadap file dataset sumber.

##### Dataset Quality Assessment

Sebanyak 15 pemeriksaan kualitas dataset dilakukan,
mencakup validasi struktur, missing values, label,
keunikan ID, duplikasi, keseimbangan kelas,
pembagian dataset, metadata sumber testing,
dan automated PII screening.

Hasil pemeriksaan:

- Total checks: 15.
- Passed: 15.
- Need review: 0.
- Cross-split exact/normalized duplicate audit: PASS.
- Dataset integrity verification: PASS.

Pemeriksaan duplikasi tidak menjamin tidak adanya
kemiripan semantik antarulasan. Automated PII screening
juga bukan jaminan bahwa seluruh informasi pribadi
telah terdeteksi.

##### Dataset Fingerprints

SHA-256 digunakan untuk memastikan konsistensi dataset
selama pengembangan model.

| Dataset | SHA-256 (Normalized LF) |
| --- | --- |
| Training | `8943dd1ca2c56e5fe1fc2921f0c003b39be0b844a2b7d88701f0adee79b1b006` |
| Validation | `19169d6d29f96f33f5ae1f25105f4a44ac1f8a6a90b7d36198dbd38b26d3dbbb` |
| Testing | `bdecc940e0e1fb6296dd9e023906e6afb2831e34242cfdbac75acb677fa0fb90` |

Fingerprint dataset dihitung menggunakan SHA-256 setelah
normalisasi line ending CRLF menjadi LF.

Normalisasi dilakukan terhadap byte yang digunakan untuk
perhitungan hash, tanpa mengubah file dataset sumber.

Pendekatan ini memastikan fingerprint tetap konsisten
antara file dengan format newline Windows (CRLF) dan
Linux/macOS (LF).

Berdasarkan verifikasi pada 10 Desember 2026:

- Dataset integrity verification: 15/15 PASS.
- Normalized LF and CRLF fingerprint verification: PASS.
- Dataset lokal identik dengan dataset pada repository
  setelah normalisasi newline.
- Dataset sumber dan pembagian train, validation, serta
  test tidak mengalami perubahan.

Pembaruan fingerprint dilakukan berdasarkan hasil review
PR #41 untuk meningkatkan reproduksibilitas lintas platform.

#### Exploratory Data Analysis

Eksplorasi karakteristik teks dilakukan menggunakan
training set untuk menghindari penggunaan testing set
sebagai dasar pengembangan model.

Analisis mencakup:

- Distribusi kelas sentimen.
- Distribusi panjang karakter.
- Distribusi jumlah kata.
- Vocabulary dan word frequency.
- Bigram analysis.
- Negation analysis.
- Informal language analysis.
- Class-discriminative vocabulary.

##### Negation Analysis

| Sentimen | Total ulasan | Mengandung negasi | Persentase |
| --- | ---: | ---: | ---: |
| Positif | 112 | 20 | 17.86% |
| Negatif | 112 | 40 | 35.71% |

Kata negasi ditemukan pada kedua kelas. Oleh karena itu,
keberadaan kata negasi tidak dapat digunakan sebagai
satu-satunya indikator sentimen negatif.

##### Informal Language Analysis

| Sentimen | Total ulasan | Mengandung indikator informal | Persentase |
| --- | ---: | ---: | ---: |
| Positif | 112 | 36 | 32.14% |
| Negatif | 112 | 20 | 17.86% |

Dataset mengandung variasi bahasa informal seperti
`bgt`, `pisan`, `ga`, `bikin`, `pake`, dan `sampe`.

Temuan tersebut menjadi dasar eksplorasi representasi
word-level dan character-level TF-IDF.

#### Preprocessing and Feature Extraction

Preprocessing menggunakan pendekatan minimal untuk
mempertahankan informasi sentimen pada teks.

Strategi preprocessing:

- Lowercase normalization.
- Mempertahankan kata negasi.
- Mempertahankan variasi bahasa informal.
- Tidak menerapkan stemming.
- Tidak menerapkan stopword removal.
- Menggunakan tokenisasi bawaan TF-IDF sesuai analyzer.

Empat kandidat feature extraction dibandingkan:

| Feature ID | Feature extraction | Total features |
| --- | --- | ---: |
| F01 | Word TF-IDF Unigram | 778 |
| F02 | Word TF-IDF Unigram + Bigram | 2,381 |
| F03 | Character TF-IDF 3–5 gram | 6,787 |
| F04 | Word + Character TF-IDF | 9,168 |

Seluruh vectorizer di-fit menggunakan training set.
Validation set hanya ditransformasikan menggunakan
vectorizer yang telah dilatih.

Hasil pemeriksaan preprocessing:

- Preprocessing behavior checks: 10/10 PASS.
- Final preprocessing verification: 11/11 PASS.
- Training zero-vector documents: 0.
- Validation zero-vector documents: 0.
- Training and validation document coverage: 100%.

Document coverage tidak menunjukkan akurasi klasifikasi
dan tidak menjamin seluruh input baru memiliki fitur
yang dikenal model.

#### Baseline Model

DummyClassifier digunakan sebagai baseline pembanding.

| Metric | B00 |
| --- | ---: |
| Validation Accuracy | 50.00% |
| Validation Macro-F1 | 33.33% |
| Validation Negative Recall | 100.00% |
| Validation Positive Recall | 0.00% |

Baseline memprediksi seluruh data validation sebagai
negatif sehingga recall negatif tinggi, tetapi tidak
mampu membedakan kedua kelas sentimen.

Macro-F1 digunakan sebagai metrik utama pemilihan model.

#### Initial Model Experiments

Eksperimen awal membandingkan Multinomial Naive Bayes
dan Logistic Regression menggunakan empat kandidat
feature extraction.

| ID | Classifier | Feature | Train Macro-F1 | Val Macro-F1 | Val Negative Recall |
| --- | --- | --- | ---: | ---: | ---: |
| E01 | MultinomialNB | F01 | 98.21% | 85.36% | 79.17% |
| E02 | MultinomialNB | F02 | 100.00% | 87.48% | 83.33% |
| E03 | MultinomialNB | F03 | 97.32% | 85.36% | 79.17% |
| E04 | MultinomialNB | F04 | 99.11% | 85.36% | 79.17% |
| E05 | LogisticRegression | F01 | 98.21% | 85.36% | 79.17% |
| E06 | LogisticRegression | F02 | 100.00% | 87.48% | 83.33% |
| E07 | LogisticRegression | F03 | 97.77% | 87.41% | 79.17% |
| E08 | LogisticRegression | F04 | 100.00% | 85.36% | 79.17% |

E02 dan E06 memperoleh Validation Macro-F1 tertinggi
pada eksperimen awal dengan hasil 87.48%.

E07 turut dipertimbangkan karena memiliki performa
validation yang kompetitif dan menggunakan representasi
character-level.

#### Hyperparameter Tuning

Hyperparameter tuning dilakukan terhadap E02, E06,
dan E07 menggunakan training dan validation set.

| ID | Base model | Parameter | Value | Val Macro-F1 | Val Negative Recall |
| --- | --- | --- | ---: | ---: | ---: |
| T01 | E02 | alpha | 0.25 | 87.48% | 83.33% |
| T02 | E02 | alpha | 0.50 | 87.48% | 83.33% |
| T03 | E02 | alpha | 2.00 | 87.48% | 83.33% |
| T04 | E06 | C | 0.10 | 85.36% | 79.17% |
| T05 | E06 | C | 0.50 | 87.48% | 83.33% |
| T06 | E06 | C | 5.00 | 87.48% | 83.33% |
| T07 | E07 | C | 0.10 | 87.41% | 79.17% |
| T08 | E07 | C | 0.50 | 87.41% | 79.17% |
| **T09** | **E07** | **C** | **5.00** | **91.65%** | **87.50%** |

Sebanyak 17 kandidat model berhasil dilatih dan dievaluasi,
di luar DummyClassifier baseline.

T09 meningkatkan Validation Macro-F1 sekitar 4.17
percentage points dibandingkan model terbaik pada
eksperimen awal.

#### Final Model Selection

Model T09 dipilih sebagai model final berdasarkan
Validation Macro-F1 tertinggi dari seluruh kandidat.

Alasan pemilihan:

- Validation Macro-F1 tertinggi: 91.65%.
- Validation Accuracy: 91.67%.
- Validation Negative Recall: 87.50%.
- Validation Positive Recall: 95.83%.
- Training–validation Macro-F1 gap: 8.35 percentage points.
- Mendukung probabilitas melalui `predict_proba()`.
- Pipeline relatif ringan untuk inference berbasis CPU.

Meskipun menggunakan pendekatan Character TF-IDF dan
Logistic Regression seperti model intent E13, T09
merupakan artefak terpisah yang dilatih secara khusus
untuk klasifikasi sentimen.

#### Final Model Configuration

| Component | Configuration |
| --- | --- |
| Experiment ID | T09 |
| Base experiment | E07 |
| Vectorizer | TfidfVectorizer |
| Analyzer | char_wb |
| N-gram range | (3, 5) |
| Lowercase | True |
| Min document frequency | 1 |
| Sublinear TF | True |
| Norm | l2 |
| Classifier | LogisticRegression |
| C | 5.0 |
| Solver | lbfgs |
| Max iteration | 2000 |
| Random state | 42 |
| Total features | 6,787 |
| Classes | negatif, positif |
| Training samples | 224 |
| Confidence | predict_proba() |
| Probability calibration | Tidak diterapkan |

Konfigurasi model dikunci sebelum final testing melalui
file `models/sentiment_config_lock.json`.

Model final tetap menggunakan 224 data training.
Tidak dilakukan retraining menggunakan validation set.

Testing set sebelumnya hanya digunakan untuk audit
kualitas dan integritas dataset, bukan untuk pemilihan
model, feature extraction, atau hyperparameter tuning.

#### Final Sentiment Testing

Evaluasi akhir dilakukan terhadap model T09 menggunakan
48 data testing dengan distribusi kelas seimbang.

##### Overall Performance

| Metric | Final test result |
| --- | ---: |
| Accuracy | 87.50% |
| Macro-precision | 87.76% |
| Macro-recall | 87.50% |
| **Macro-F1** | **87.48%** |
| Negative Recall | 83.33% |
| Positive Recall | 91.67% |
| Mean Confidence | 70.38% |
| Correct predictions | 42/48 |
| Incorrect predictions | 6/48 |

##### Classification Report

| Label | Precision | Recall | F1-score | Support |
| --- | ---: | ---: | ---: | ---: |
| negatif | 90.91% | 83.33% | 86.96% | 24 |
| positif | 84.62% | 91.67% | 88.00% | 24 |
| Macro average | 87.76% | 87.50% | 87.48% | 48 |

##### Confusion Matrix

| Actual / Predicted | negatif | positif |
| --- | ---: | ---: |
| negatif | 20 | 4 |
| positif | 2 | 22 |

Sebanyak empat ulasan negatif salah diprediksi sebagai
positif dan dua ulasan positif salah diprediksi sebagai
negatif.

Kesalahan klasifikasi ulasan negatif perlu diperhatikan
karena dapat menyebabkan keluhan tidak teridentifikasi
sebagai sentimen negatif pada dashboard owner.

##### Training, Validation, and Testing Comparison

| Split | Samples | Accuracy | Macro-F1 |
| --- | ---: | ---: | ---: |
| Training | 224 | 100.00% | 100.00% |
| Validation | 48 | 91.67% | 91.65% |
| Testing | 48 | 87.50% | 87.48% |

Validation–testing Macro-F1 gap adalah sekitar
4.17 percentage points.

Training Macro-F1 sebesar 100% dan penurunan performa
pada validation serta testing menunjukkan adanya
indikasi potensi overfitting.

Tidak dilakukan tuning ulang berdasarkan hasil testing.

##### Error Analysis

Enam kesalahan klasifikasi ditemukan pada testing set.

Kemungkinan faktor kesalahan meliputi:

- Variasi bahasa informal dan singkatan.
- Kata negasi pada konteks sentimen positif.
- Makna kata yang bergantung pada konteks produk.
- Konteks perbandingan harga dan ukuran.
- Keterbatasan variasi kosakata training.

Sebagai contoh, kata `dingin` dapat memiliki makna
positif pada minuman, tetapi negatif pada ayam goreng.

Faktor tersebut merupakan interpretasi terhadap contoh
kesalahan, bukan hasil pembuktian kontribusi fitur.

##### Confidence Analysis

| Prediction status | Count | Mean confidence |
| --- | ---: | ---: |
| Correct | 42 | 72.02% |
| Incorrect | 6 | 58.92% |

Confidence diperoleh dari probabilitas kelas yang
diprediksi menggunakan `predict_proba()`.

Probabilitas model belum dikalibrasi sehingga tidak
dapat dianggap sebagai estimasi akurasi yang terjamin.

Tidak diterapkan confidence threshold tambahan
berdasarkan hasil final testing.

#### Offline Sentiment Scenario Evaluation

Simulasi inference dilakukan untuk memeriksa kontrak
output artefak model dan mengidentifikasi keterbatasan
pada variasi ulasan.

| Text | Expected | Prediction | Confidence | Result |
| --- | --- | --- | ---: | --- |
| Ayamnya enak, gurih, dan masih hangat. | positif | positif | 0.9299 | Correct |
| Pelayanannya cepat dan kasirnya ramah. | positif | positif | 0.8839 | Correct |
| Makanannya dingin dan kurang matang. | negatif | negatif | 0.6114 | Correct |
| Pesanan lama sekali dan ayamnya gosong. | negatif | positif | 0.5694 | Incorrect |
| Ayamnya ga berminyak, enak bgt. | positif | positif | 0.6936 | Correct |
| Pelayanannya tidak ramah. | negatif | positif | 0.7912 | Incorrect |

Seluruh contoh menghasilkan label dan confidence
sesuai format kontrak inference.

Namun, dua dari enam contoh memiliki kesalahan
klasifikasi secara semantik.

Simulasi ini bukan pengganti final testing dan tidak
digunakan untuk mengubah konfigurasi model T09.

#### Notebook Development

Pengembangan model didokumentasikan dalam notebook:

| Notebook | Description |
| --- | --- |
| `notebooks/04_sentiment_eda.ipynb` | Dataset assessment dan exploratory data analysis |
| `notebooks/05_sentiment_preprocessing.ipynb` | Preprocessing dan feature extraction |
| `notebooks/06_sentiment_model_training.ipynb` | Model experiments, tuning, final evaluation, export, dan verification |

#### Limited Final Test Set

Final testing dilakukan menggunakan 48 sampel dengan
distribusi seimbang, yaitu 24 ulasan positif dan
24 ulasan negatif.

Dengan ukuran testing set tersebut, satu perubahan
prediksi benar atau salah dapat mengubah accuracy
sebesar sekitar 2.08 percentage points.

Nilai final test Macro-F1 sebesar 87.48% merupakan
estimasi performa berdasarkan dataset evaluasi yang
relatif terbatas dan belum dapat dianggap sebagai
representasi menyeluruh terhadap seluruh variasi
ulasan pelanggan pada kondisi operasional aktual.

Evaluasi menggunakan dataset independen yang lebih
besar dan representatif direkomendasikan untuk
pengembangan model selanjutnya.

#### Model Export and Integration

Model final diekspor dalam bentuk scikit-learn Pipeline
yang menggabungkan Character TF-IDF Vectorizer dan
Logistic Regression Classifier.

##### Official Model Artifacts

Artefak model development AI-10:

| Artifact | Description |
| --- | --- |
| `models/sentiment_model.joblib` | Pipeline model T09 |
| `models/sentiment_config_lock.json` | Final configuration lock |
| `models/sentiment_model_manifest.json` | Metadata, evaluation metrics, dan artifact fingerprints |

Ukuran model adalah 67,610 bytes atau sekitar 66.03 KiB.

##### Artifact Fingerprints

| Artifact | SHA-256 |
| --- | --- |
| `sentiment_model.joblib` | `41bf560c13aec6f4c2188207f60bb93f9f4fa83d2d1ea6abe28c48febe15be3d` |
| `sentiment_config_lock.json` (Normalized LF) | `7a0dda481bc3450d39f4c266679ba760ea46717d1e14404c680f8bd8e12bf5d8` |

SHA-256 artefak Joblib dihitung dari byte asli karena
merupakan file biner.

SHA-256 configuration lock dihitung setelah normalisasi
line ending CRLF menjadi LF untuk memastikan konsistensi
fingerprint lintas platform.

Pembaruan configuration lock pada 10 Desember 2026 hanya
mengubah fingerprint dataset terkait normalisasi newline.

Hyperparameter, konfigurasi eksperimen T09, hasil evaluasi,
dan artefak model tetap dipertahankan.

Tidak dilakukan training ulang, tuning ulang, maupun
evaluasi ulang final test set dalam revisi fingerprint ini.

Cached output notebook yang terdampak perubahan
fingerprint dihapus untuk menghindari ketidaksesuaian
antara source code terbaru dan output sebelumnya.
Output evaluasi lain yang tidak terdampak dipertahankan.

##### Model Development Environment

| Component | Version |
| --- | --- |
| Python | 3.11.9 |
| scikit-learn | 1.9.1 |
| pandas | 3.1.2 |
| NumPy | 2.4.6 |
| joblib | 1.6.0 |

Gunakan versi dependency yang sesuai dengan environment
pengembangan dan `requirements.txt`.

##### Model Loading and Inference Example

Contoh penggunaan artefak dari direktori `ai-service/`:

```python
import joblib

model = joblib.load("models/sentiment_model.joblib")

text = "Ayamnya enak dan pelayanannya ramah"

label = str(model.predict([text])[0])
probabilities = model.predict_proba([text])[0]

class_index = list(model.classes_).index(label)

confidence = float(probabilities[class_index])

result = {
    "label": label,
    "confidence": round(confidence, 4)
}

print(result)
```

Contoh hasil inference berdasarkan independent loading test:

```json
{
  "label": "positif",
  "confidence": 0.8949
}
```

Urutan kelas probabilitas mengikuti `model.classes_`,
bukan asumsi posisi label yang ditulis secara manual.

Artefak Joblib hanya boleh dimuat dari sumber proyek
yang terpercaya karena proses deserialisasi dapat
mengeksekusi kode.

##### Integration Requirements for AI-10

Endpoint AI Service yang dituju:

`POST /analyze-sentiment`

Contoh request:

```json
{
  "text": "Ayamnya enak dan pelayanannya ramah"
}
```

Contoh response:

```json
{
  "label": "positif",
  "confidence": 0.8949
}
```

Ketentuan integrasi model:

- Pipeline menerima raw review text.
- Tidak memerlukan preprocessing eksternal.
- Tidak memerlukan fitting atau retraining ulang.
- Label mengikuti enum database: `positif` dan `negatif`.
- Confidence menggunakan probabilitas kelas prediksi.
- Confidence berada pada rentang 0 sampai 1.
- Model tidak mengakses database Supabase secara langsung.

Validasi request, autentikasi, error handling,
model lifecycle, automated API testing, dan OpenAPI
ditangani pada tahap Sentiment API Integration.

##### Keputusan Kontrak C5

Berdasarkan koordinasi antara Ulya (AI Engineer)
dan Fawwaz (Full Stack) pada 10 Desember 2026,
analisis sentimen disepakati menggunakan alur sinkron.

Keputusan ini juga telah dikoordinasikan dengan Meiza
sebagai penanggung jawab integrasi endpoint sentimen.

| Komponen | Keputusan |
| --- | --- |
| Mekanisme analisis | Sinkron |
| Penyimpanan review | Sebelum analisis sentimen |
| Endpoint AI Service | POST /analyze-sentiment |
| Analisis berhasil | Update sentiment dan confidence pada review yang sama |
| Analisis gagal | Review tetap tersimpan |
| Sentiment saat gagal | null |
| Confidence saat gagal | null |
| Informasi kegagalan | analisis_gagal |
| Tampilan frontend saat gagal | Gagal memuat |

Alur integrasi sentiment analysis:

```text
Pengguna mengirim review
          |
          v
Backend menyimpan review
          |
          v
POST /analyze-sentiment
          |
     Menunggu hasil
       /        \
  Berhasil      Gagal
      |            |
      v            v
Update label    Review tetap
dan confidence  tersimpan
      |            |
      v            v
Tampilkan       Tampilkan
hasil sentimen  pesan gagal memuat
```

Model sentiment analysis bertanggung jawab menghasilkan
label positif atau negatif beserta confidence.

Penyimpanan dan pembaruan data review merupakan
tanggung jawab backend. AI Service tidak mengakses
database reviews secara langsung.

Implementasi backend saat ini belum menyediakan
retry otomatis atau analisis ulang terhadap review
yang sama.

Pengiriman ulang melalui POST /reviews dapat membuat
review baru, sehingga tidak dianggap sebagai retry
analisis terhadap review sebelumnya.

Mekanisme retry khusus berada di luar lingkup
implementasi saat ini.

Keputusan C5 telah disepakati dan endpoint sentiment analysis
diimplementasikan melalui PR #44. Pengujian end-to-end dari
penyimpanan review sampai dashboard owner masih perlu diselesaikan.

Referensi kontrak:

- [System Design](../docs/system-design.md)
- [Open Questions](../docs/open-questions.md)

##### Export Verification

| Verification | Result |
| --- | --- |
| Pipeline serialization | PASS |
| Model loading | PASS |
| Vectorizer configuration | PASS |
| Classifier configuration | PASS |
| Vocabulary and IDF | PASS |
| Model coefficients and intercept | PASS |
| Class labels | PASS |
| Prediction reproducibility | PASS |
| Probability reproducibility | PASS |
| Final test metrics consistency | PASS |
| Dataset integrity | PASS |
| Independent loading test | PASS |

Prediction dan probability reproducibility diverifikasi
menggunakan seluruh 320 data pada training, validation,
dan testing set.

Final artifact verification menghasilkan 13/13 PASS.

Pemeriksaan tersebut membuktikan konsistensi artefak
sebelum dan sesudah serialisasi, bukan jaminan bahwa
seluruh prediksi model benar.

#### Model Limitations

- Dataset pengembangan relatif kecil, yaitu 320 ulasan.
- Testing set hanya terdiri dari 48 ulasan.
- Model hanya mendukung sentimen positif dan negatif.
- Sentimen netral, campuran, dan sarkasme belum ditangani
  secara khusus.
- Terdapat indikasi potensi overfitting.
- Pemahaman negasi dan bahasa informal masih terbatas.
- Probabilitas model belum dikalibrasi.
- Empat dari 24 ulasan negatif pada testing set salah
  diprediksi sebagai positif.
- Dua kesalahan semantik ditemukan pada enam contoh
  offline inference.
- Generalisasi terhadap ulasan pelanggan nyata masih
  memerlukan evaluasi tambahan.
- Jumlah ulasan ambigu yang dibuang pada tahap penyusunan
  dataset belum diverifikasi dari dokumentasi Data Science.

Pengembangan berikutnya dapat mempertimbangkan penambahan
variasi data negasi, bahasa informal, ulasan pendek,
dan konteks produk yang lebih beragam.

Apabila dilakukan perubahan model pada iterasi berikutnya,
diperlukan data evaluasi independen baru untuk menjaga
validitas pengukuran performa.

##### Additional Diagnostic Findings and Operational Limitations

Independent diagnostic testing dilakukan oleh Meiza dan Abdur Rachman pada 10 Desember 2026 melalui PR #41 dan PR #44 untuk mengidentifikasi keterbatasan tambahan model T09.

###### 1. Additional Diagnostic Results

| Review | Expected | Predicted | Confidence |
| --- | --- | --- | ---: |
| Pelayanannya buruk dan sangat lama | Negatif | Positif | 78.59% |
| Pesanan saya dingin dan tidak lengkap | Negatif | Positif | 62.99% |
| ga enak, pelayanannya lama bgt | Negatif | Positif | 70.96% |
| Ayamnya tidak enak sama sekali | Negatif | Positif | 80.15% |
| Harganya murah tapi ayamnya kurang matang | Negatif | Positif | 56.93% |

Ringkasan hasil diagnostic testing oleh Meiza:

| Metric | Result |
| --- | ---: |
| Total samples | 8 |
| Correct predictions | 3/8 |
| Incorrect predictions | 5/8 |
| Manual accuracy | 37.50% |
| Positive recall | 100% (3/3) |
| Negative recall | 0% (0/5) |
| Direct model/API agreement | 100% (8/8) |
| Model fingerprint | Unchanged |

Seluruh prediksi langsung model dan hasil inference melalui endpoint konsisten pada delapan sampel yang diuji. Dengan demikian, tidak ditemukan perbedaan prediksi akibat integrasi endpoint pada skenario tersebut.

###### 2. Identified Model Limitations

Berdasarkan independent review oleh Meiza dan ketua/DS, keterbatasan tambahan model T09 meliputi:

- **Negation Understanding:** model belum konsisten memahami negasi terhadap kata positif maupun negatif.
- **Short Reviews:** model masih mengalami kesulitan dalam mengklasifikasikan ulasan pendek dengan konteks terbatas.
- **Informal Language:** penggunaan singkatan, bahasa sehari-hari, dan variasi penulisan dapat memengaruhi hasil prediksi.
- **Explicit Complaints:** beberapa keluhan langsung mengenai kualitas produk dan pelayanan masih diprediksi positif.
- **Mixed Sentiment:** ulasan yang mengandung sentimen positif dan negatif secara bersamaan belum ditangani secara konsisten.
- **Spurious Correlations:** model terindikasi mempelajari korelasi karakter yang kurang representatif terhadap makna sentimen, seperti pola "-nya" dan "angat".
- **Limited Vocabulary Representation:** beberapa kata keluhan eksplisit, seperti "buruk" dan "basi", memiliki representasi yang terbatas pada training set.
- **Uncalibrated Confidence:** confidence yang tinggi tidak selalu menjamin kebenaran prediksi model.

###### 3. Official Evaluation and Diagnostic Testing

| Metric | Official Final Test | Additional Diagnostic Testing |
| --- | ---: | ---: |
| Total samples | 48 | 8 |
| Accuracy | 87.50% | 37.50% |
| Macro-F1 | 87.48% | Not reported |
| Negative recall | 83.33% | 0.00% |
| Positive recall | 91.67% | 100.00% |
| Correct predictions | 42/48 | 3/8 |

Interpretasi hasil:

- Final test resmi tetap menjadi hasil evaluasi model T09 berdasarkan konfigurasi yang telah dikunci.
- Diagnostic testing menggunakan sampel manual tambahan untuk mengidentifikasi kelemahan model.
- Kedua pengujian memiliki karakteristik dan metode pemilihan sampel yang berbeda.
- Hasil diagnostic testing tidak menggantikan final test resmi.
- Hasil diagnostic testing tidak merepresentasikan performa model secara keseluruhan.
- Temuan tambahan digunakan sebagai diagnostic evidence untuk mengidentifikasi risiko penggunaan operasional.

###### 4. Operational Usage Restrictions

Berdasarkan keputusan ketua/DS pada 10 Desember 2026 (PR #41), model T09 dipertahankan sebagai baseline dengan ketentuan berikut:

- T09 digunakan untuk integrasi endpoint `POST /analyze-sentiment`.
- T09 digunakan untuk mendukung pengujian alur ulasan end-to-end bersama Full Stack.
- Hasil sentimen dapat ditampilkan untuk kebutuhan integrasi dan demonstrasi sistem.
- Label sentimen pada dashboard owner **belum boleh digunakan sebagai dasar pengambilan keputusan operasional** sampai tersedia kandidat model baru yang telah dievaluasi secara memadai.
- Confidence model tidak boleh dianggap sebagai jaminan kebenaran hasil klasifikasi.
- Kontrak endpoint sentiment analysis tetap dipertahankan.

###### 5. Future Model Improvement — T10

Pengembangan kandidat T10 akan dilakukan sebagai tugas terpisah melalui koordinasi tim AI dan Data Science.

Rencana pengembangan meliputi:

**Dataset Improvement**

- Penambahan ulasan pendek dan informal.
- Penambahan variasi negasi terhadap kata positif dan negatif.
- Penambahan contoh keluhan eksplisit.
- Penambahan variasi keluhan kualitas produk dan pelayanan.
- Penambahan contoh ulasan dengan sentimen campuran.

**Feature Engineering**

- Eksplorasi Word TF-IDF dengan n-gram 1–2.
- Eksplorasi kombinasi Word TF-IDF dan Character TF-IDF.
- Evaluasi representasi negasi dalam preprocessing pipeline.
- Analisis fitur yang memiliki korelasi kurang representatif
  terhadap makna sentimen.

**Evaluation Protocol**

- Pengembangan dan pemilihan kandidat menggunakan train dan development data.
- Penyediaan test set independen baru.
- Test set baru ditulis oleh pihak yang tidak terlibat dalam penyusunan training data.
- Configuration lock dilakukan sebelum final evaluation.
- Final test set T09 tidak digunakan kembali untuk pemilihan kandidat T10.

###### 6. Baseline Model Integrity

Revisi dokumentasi ini tidak mengubah konfigurasi maupun artefak resmi model T09.

| Component | Status |
| --- | --- |
| Model artifact | Unchanged |
| Configuration lock | Unchanged |
| Model manifest | Unchanged |
| Source dataset | Unchanged |
| Preprocessing pipeline | Unchanged |
| Hyperparameters | Unchanged |
| Official evaluation metrics | Unchanged |
| Model retraining | Not performed |
| Hyperparameter retuning | Not performed |
| Final test re-evaluation | Not performed |

Model T09 tetap dipertahankan sebagai baseline resmi untuk integrasi AI-10, sedangkan perbaikan kualitas model dilanjutkan melalui kandidat T10.

#### Model Development Summary

Model T09 berhasil dikembangkan dan diekspor sebagai pipeline sentiment classification dengan Final Test Macro-F1 sebesar **87.48%**, Accuracy sebesar **87.50%**, dan Negative Recall sebesar **83.33%**.

Artefak telah berhasil dimuat melalui kernel notebook dan proses Python independen.

Model siap diserahkan untuk review dan integrasi endpoint `/analyze-sentiment`.

Penyelesaian AI-10 secara keseluruhan tetap memerlukan integrasi API, pengujian bersama Full Stack, dan verifikasi hasil pada dashboard owner.

---

## Benchmark AI-03

Tanggal pengujian: 7 Desember 2026.

### Environment Pengujian

| Komponen | Spesifikasi |
| --- | --- |
| Sistem operasi | Windows |
| Processor | Intel Core i5-12450H |
| RAM sistem | 23.71 GB |
| GPU | NVIDIA GeForce RTX 4050 Laptop |
| VRAM | 6141 MiB |
| Ollama | 0.40.21 |
| Python | 3.11.9 |
| Gemini SDK | google-genai 3.7.0 |

### Hasil Latency

| Pengujian | Latency |
| --- | --- |
| Gemini API awal | 1.04 detik |
| Gemini Python Service sebelum revisi | 3.65 detik |
| Gemini setelah pemisahan timeout client dan server | 1.37 detik |
| Gemini asynchronous dengan pembatas waktu aplikasi | 1.95 detik |
| Ollama Cold Start | 7.57 detik |
| Ollama Warm Start pertama | 4.00 detik |
| Ollama Warm Start kedua | 1.93 detik |
| Ollama Python Service | 4.50 detik |

Pengujian ulang Gemini setelah revisi AI-03 berhasil
menghasilkan respons dalam 1.95 detik menggunakan
asynchronous client dan pembatas waktu aplikasi
`asyncio.timeout()`.

Pada salah satu pengujian dengan pemisahan timeout
client dan server, terjadi `ReadTimeout`. Pengujian
berikutnya berhasil menghasilkan respons dalam
1.37 detik.

Hasil latency merupakan pengukuran individual pada
environment lokal, bukan jaminan waktu respons
pada seluruh kondisi penggunaan.

### Penggunaan Memori Ollama

| Metrik | Hasil |
| --- | --- |
| Ukuran unduhan model | 2.5 GB |
| Ukuran model saat dimuat | 3.2 GB |
| RAM sebelum model dimuat | 15.86 GB |
| RAM setelah model dimuat | 16.47 GB |
| Selisih RAM sistem | 0.61 GB |
| Penggunaan VRAM saat dimuat | 3125 MiB |
| Akselerasi model | 100% GPU |
| Context window aktif | 4096 token |

Seluruh pengukuran latency awal Ollama berada di bawah
target rancangan 8 detik.

Selisih RAM merupakan perkiraan berdasarkan penggunaan
RAM keseluruhan sistem, bukan pengukuran eksklusif
proses Ollama.

Berdasarkan review ketua pada PR #22, hasil pengujian
Qwen3 4B dengan ukuran model saat dimuat sekitar
3.2 GB diterima sebagai pemenuhan kriteria AI-03
terkait batas RAM sekitar 12 GB dalam PRD.

Namun, pengujian pada perangkat dengan RAM sekitar
12 GB tanpa akselerasi GPU belum dilakukan.

Hasil benchmark belum membuktikan performa pada perangkat
dengan RAM 12 GB atau environment deployment.

Benchmark Gemini dan Ollama menggunakan kondisi dan metode
pengujian yang berbeda, sehingga bukan perbandingan
performa terkontrol.

### Evaluasi Cold Start Ollama

Cold start Ollama sebesar 7.57 detik mendekati batas
timeout `SLM_TIMEOUT_SECONDS=8`.

Konfigurasi `keep_alive: "5m"` memungkinkan model
dilepas dari memori setelah 5 menit tidak digunakan.
Kondisi ini berpotensi menyebabkan cold start ketika
Gemini gagal dan Ollama mengambil alih.

Tindak lanjut pada AI-08:

- Evaluasi warm-up model Ollama saat startup.
- Evaluasi konfigurasi keep_alive yang lebih panjang.
- Uji latency Ollama dalam kondisi cold start dan warm start.
- Evaluasi penggunaan memori akibat model yang disimpan
  lebih lama dalam memori.
- Evaluasi pembatas waktu keseluruhan pemanggilan Ollama.
- Pastikan mekanisme failover mengikuti total budget
  generation 20 detik sesuai keputusan C1.
- Kembalikan fallback response apabila kedua engine gagal
  atau total budget generation habis.

Perubahan konfigurasi warm-up dan keep_alive belum
diterapkan pada tahap AI-03.

## ChromaDB

ChromaDB menggunakan PersistentClient sebagai fondasi
vector database untuk pipeline RAG dokumen SOP.

Lokasi penyimpanan database utama ditentukan melalui
environment variable `CHROMA_PATH`.

Model embedding awal:

`all-MiniLM-L6-v2`

### Pengujian Dasar

Pengujian dasar mencakup:

- Inisialisasi database.
- Penyimpanan dokumen.
- Pembuatan embedding.
- Similarity search.
- Pembacaan metadata.
- Penyimpanan persisten lintas proses.
- Isolasi database pengujian dari database utama.
- Pembersihan direktori sementara setelah pengujian.

### Isolasi Database Pengujian

Berdasarkan hasil review AI-03 pada PR #22, script
`tests/check_chroma.py` tidak lagi menggunakan lokasi
penyimpanan berdasarkan `CHROMA_PATH`.

Pengujian menggunakan `TemporaryDirectory` dari
standard library Python untuk membuat direktori
database sementara yang terpisah dari database utama.

Pengujian dijalankan melalui dua proses Python:

1. Proses pertama membuat collection `demo_sop`,
   menyimpan tiga dokumen SOP dummy, dan membentuk embedding.
2. Proses kedua membuka kembali database yang sama,
   memverifikasi persistence, dan menjalankan tiga
   skenario retrieval.

Penggunaan dua proses terpisah juga mengurangi risiko
file database masih terkunci ketika direktori sementara
dibersihkan pada sistem operasi Windows.

Direktori sementara dibersihkan secara otomatis setelah
pengujian selesai.

Pengujian manual tidak menulis dokumen dummy ke database
utama yang akan digunakan pada pipeline RAG AI-07.

### Cara Pengujian

Jalankan dari folder `ai-service` dengan virtual
environment aktif:

```powershell
python -m tests.check_chroma
```

Pada penggunaan pertama, model embedding dapat memerlukan
koneksi internet untuk proses pengunduhan.

### Hasil Pengujian

Tanggal pengujian: 7 Desember 2026 setelah revisi AI-03.

| Pengujian | Hasil | Status |
| --- | --- | --- |
| Pembuatan direktori sementara | Berhasil | PASS |
| Inisialisasi database | Berhasil | PASS |
| Penyimpanan dokumen | 3 dokumen | PASS |
| Pembuatan embedding | Berhasil | PASS |
| Persistence lintas proses | Berhasil | PASS |
| Retrieval penyimpanan ayam | Dokumen sesuai | PASS |
| Retrieval pencatatan stok | Dokumen sesuai | PASS |
| Retrieval kebersihan dapur | Dokumen sesuai | PASS |
| Pembacaan metadata | Berhasil | PASS |
| Pembersihan direktori sementara | Berhasil | PASS |

Ringkasan hasil pengujian:

```text
Jumlah dokumen: 3
Penyimpanan dokumen: PASS
Persistence: PASS
Retrieval: 3/3 PASS

Database sementara telah dibersihkan.
Seluruh pengujian ChromaDB: PASS
```

### Evaluasi Hasil Pengujian

Sebanyak 3 dari 3 skenario dummy berhasil menemukan
dokumen yang sesuai.

Hasil pengujian menunjukkan bahwa penyimpanan dokumen,
pembuatan embedding, retrieval, pembacaan metadata,
dan persistence ChromaDB berhasil dijalankan pada
environment lokal.

Database pengujian berhasil diisolasi dari database
utama tanpa memerlukan dependency tambahan.

Script pengujian tidak menghapus collection lama
apabila masih terdapat data dummy pada database utama.

Hasil pengujian ini bukan ukuran akurasi keseluruhan
sistem RAG.

Evaluasi retrieval menggunakan dokumen SOP asli dan
implementasi pipeline RAG lengkap dilanjutkan pada AI-07.

## Automated Testing

Jalankan:

```powershell
python -m pytest tests/test_setup.py -v
```

Hasil pengujian pada 7 Desember 2026 setelah revisi AI-03:

| Test | Status |
| --- | --- |
| test_root | PASSED |
| test_swagger | PASSED |
| test_gemini_service | PASSED |
| test_gemini_timeout | PASSED |
| test_ollama_service | PASSED |
| test_chromadb | PASSED |

Ringkasan:

```text
6 passed, 1 warning in 2.90s
```

### Pengujian regresi konfigurasi

Berdasarkan hasil audit AI Service pada PR #27,
pengujian tambahan dibuat dalam `tests/test_config.py`
untuk memastikan konfigurasi kosong tidak menyebabkan crash.

Jalankan dari direktori `ai-service/`:

```powershell
python -m pytest tests/test_config.py -v
```

Hasil pengujian pada 8 Desember 2026:

| Skenario pengujian | Status |
| --- | --- |
| Environment variable tidak tersedia | PASSED |
| Environment variable kosong | PASSED |
| Environment variable hanya berisi spasi | PASSED |
| Nilai konfigurasi khusus dipertahankan | PASSED |
| Timeout Gemini nonnumerik menghasilkan ValueError | PASSED |
| Timeout Ollama nonnumerik menghasilkan ValueError | PASSED |

Ringkasan:

```text
6 passed in 0.06s
```

Pengujian menggunakan `monkeypatch` dan `runpy` untuk
mengisolasi konfigurasi tanpa membaca atau mengubah `.env` asli.

### Pengujian Gemini dan Ollama

Pengujian Gemini dan Ollama menggunakan mock sehingga
tidak melakukan panggilan generation API secara langsung
dan tidak memerlukan API key asli.

Pengujian Gemini menggunakan `AsyncMock` untuk
mensimulasikan pemanggilan asynchronous client.

### Pengujian Timeout Gemini

Pengujian timeout Gemini menggunakan mock asynchronous
dengan simulasi respons lambat selama 5 detik dan batas
waktu pengujian 1 detik.

Hasil pengujian menunjukkan bahwa pembatas waktu aplikasi
menggunakan `asyncio.timeout()` berhasil membatalkan
penantian respons dan menghasilkan `TimeoutError` ketika
batas waktu tercapai.

Batas waktu 1 detik hanya digunakan pada automated
testing agar pengujian dapat diselesaikan lebih cepat.

Konfigurasi aplikasi tetap menggunakan
`GEMINI_TIMEOUT_SECONDS=8` sesuai keputusan C1.

Pengujian ini membuktikan mekanisme pembatalan pada
simulasi asynchronous, bukan jaminan bahwa seluruh
pemanggilan API asli selesai tepat dalam 8 detik.

### Pengujian ChromaDB

Automated testing ChromaDB menggunakan direktori sementara
dan embedding buatan sehingga tidak mengubah database
ChromaDB utama yang akan digunakan pada pipeline RAG.

Pengujian ini berbeda dengan pengujian manual melalui
`tests/check_chroma.py` yang menggunakan embedding
model `all-MiniLM-L6-v2`.

### Evaluasi Hasil Pengujian

Setelah perbaikan konfigurasi pada 8 Desember 2026,
seluruh automated testing dijalankan kembali dari
direktori `ai-service/` menggunakan perintah:

```powershell
python -m pytest tests -v
```

Hasil pengujian:

```text
12 passed, 1 warning in 7.87s
```

| Kelompok pengujian | Jumlah | Lulus | Gagal |
| --- | --- | --- | --- |
| Pengujian setup AI-03 | 6 | 6 | 0 |
| Regression test konfigurasi | 6 | 6 | 0 |
| **Total** | **12** | **12** | **0** |

Warning yang muncul merupakan DeprecationWarning
OpenTelemetry dari dependency FastAPI dan tidak
menyebabkan kegagalan pengujian.

Seluruh 12 automated test berhasil dijalankan tanpa
kegagalan. Hasil ini menunjukkan bahwa penanganan
konfigurasi kosong tidak mengganggu pengujian AI Service
yang sebelumnya telah tersedia.

Pengujian ini tidak melakukan validasi ulang koneksi
langsung ke Gemini API maupun layanan Ollama.

## Revisi AI-04: Shared Backend Client dan Dynamic Product Context

Dynamic Product Context dikembangkan sebagai tindak lanjut review AI-04 untuk menghilangkan ketergantungan terhadap daftar nama produk permanen pada pemeriksaan domain.

Classifier intent tetap menentukan label berdasarkan teks pertanyaan pengguna.

Katalog produk backend digunakan sebagai konteks pendukung pemeriksaan stok dan routing, bukan sebagai fitur training classifier.

### Shared Backend Client

Lokasi implementasi:

`app/services/backend_client.py`

Modul menyediakan asynchronous HTTP client yang dapat digunakan kembali untuk integrasi endpoint internal backend pada AI-06.

| Fungsi | Kegunaan |
| --- | --- |
| `normalize_backend_url(backend_url)` | Normalisasi base URL backend |
| `create_backend_client(backend_url, internal_service_token, timeout_ms=2000, transport=None)` | Membuat asynchronous HTTP client |

Konfigurasi HTTP client:

| Parameter | Konfigurasi |
| --- | --- |
| HTTP Library | HTTPX |
| Client | `httpx.AsyncClient` |
| API Prefix | `/api/v1/` |
| Authentication | Bearer Internal Service Token |
| Default HTTP Timeout | 2000 ms |
| Retry Otomatis | Tidak diterapkan |
| Follow Redirects | False |
| Mock Transport | Didukung |

HTTP client menggunakan header `Authorization: Bearer <INTERNAL_SERVICE_TOKEN>` dan `Accept: application/json`.

URL backend, token internal, dan timeout diterima melalui parameter fungsi.

Tidak terdapat API key, token asli, atau URL backend aktual yang ditulis secara permanen pada source code.

HTTP timeout 2 detik berlaku pada operasi jaringan HTTPX dan belum merupakan pembatas total waktu keseluruhan request.

Validasi environment, lifecycle client, batas total waktu request, dan kebijakan retry sesuai kontrak akan diselesaikan pada AI-06.

### Dynamic Product Context

Lokasi implementasi:

`app/services/product_context_service.py`

Modul mengambil katalog produk melalui endpoint:

`GET /api/v1/internal/stock-summary`

Request dilakukan tanpa filter produk dan lokasi.

Nama produk dan paket diperoleh dari:

- `data.items[].product_name`
- `data.paket_availability[].paket_nama`

Ekstraksi tidak menyaring produk berdasarkan nilai `qty` atau `track_stock`, sehingga produk tanpa pencatatan stok tetap dapat dikenali.

Fungsi yang tersedia:

| Fungsi | Kegunaan |
| --- | --- |
| `normalize_product_context(text)` | Normalisasi kapitalisasi dan whitespace |
| `extract_dynamic_product_context(stock_response)` | Validasi respons dan ekstraksi katalog |
| `build_product_variants(name)` | Membentuk variasi nama berdasarkan alias |
| `match_dynamic_product_context(text, product_names)` | Pencocokan nama produk dan paket |
| `fetch_dynamic_product_context(client)` | Mengambil katalog secara asynchronous |

Fungsi `fetch_dynamic_product_context()` menerima shared backend client dan dijalankan menggunakan `await`.

### Mapping Sinonim Produk

Mapping sinonim mengacu pada contoh variasi nama produk dalam `docs/intent-definition.md`.

| Sinonim | Nama Standar |
| --- | --- |
| pahas | paha atas |
| paha ats | paha atas |
| paha luhur | paha atas |

Kamus sinonim hanya digunakan untuk membantu pencocokan bahasa.

Sinonim tidak menambahkan produk baru ke katalog dan hanya menghasilkan kandidat berdasarkan produk yang tersedia pada respons backend.

### Penanganan Overlap Nama Produk

Pencocokan menggunakan:

- Trim.
- Casefold.
- Normalisasi whitespace.
- Word boundary.
- Longest match.
- Prioritas nama aktual terhadap alias pada span yang sama.

Apabila nama produk merupakan bagian dari nama paket yang lebih panjang pada posisi teks yang sama, nama terpanjang diprioritaskan.

Apabila produk dan paket disebut secara terpisah, keduanya tetap dapat dikenali.

Mapping alias yang ambigu dan menghasilkan beberapa kandidat memerlukan penanganan klarifikasi pada tahap routing AI-06.

### Penanganan Error

| Kondisi | Perilaku Modul |
| --- | --- |
| Respons backend valid | Mengembalikan katalog produk |
| Katalog kosong yang valid | Mengembalikan daftar kosong |
| Produk tidak ditemukan | Tidak menghasilkan kandidat produk |
| HTTP error | Meneruskan HTTPStatusError |
| Backend timeout | Meneruskan timeout exception tanpa retry |
| Respons backend tidak valid | Menghasilkan ValueError |

Kegagalan backend tidak disamakan dengan katalog kosong atau produk yang tidak terdaftar.

Kegagalan backend maupun produk yang tidak ditemukan tidak secara otomatis menyebabkan pesan pengguna diklasifikasikan sebagai out-of-scope.

Pemetaan error menjadi respons chatbot dilakukan pada tahap integrasi AI-06.

### Automated Testing AI-04

File pengujian:

- `tests/test_backend_client.py`
- `tests/test_product_context.py`

Jalankan dari folder `ai-service/` menggunakan virtual environment aktif:

```powershell
python -m pytest tests/test_backend_client.py tests/test_product_context.py -v
```

Hasil pengujian pada 8 Desember 2026:

| Kelompok Pengujian | Jumlah | Lulus | Gagal |
| --- | ---: | ---: | ---: |
| Shared Backend Client | 14 | 14 | 0 |
| Dynamic Product Context dan Mock HTTP | 21 | 21 | 0 |
| Sinonim dan Overlap | 12 | 12 | 0 |
| **Total** | **47** | **47** | **0** |

Ringkasan:

```text
47 passed in 0.21s
```

Pengujian mencakup:

- Normalisasi base URL.
- Validasi URL backend.
- Validasi token internal.
- Validasi konfigurasi timeout.
- Autentikasi HTTP.
- Request stock-summary tanpa filter.
- Timeout tanpa retry.
- Ekstraksi nama produk dan paket.
- Pencocokan case-insensitive.
- Pengenalan produk baru.
- Produk tanpa pencatatan stok.
- Katalog kosong.
- Respons backend tidak valid.
- HTTP error.
- Mapping sinonim.
- Word boundary.
- Overlap nama produk dan paket.
- Prioritas nama aktual terhadap alias.

Pengujian menggunakan `httpx.MockTransport`, pytest, dan asyncio.

Seluruh pengujian tidak memerlukan koneksi backend aktual atau token internal asli.

Ulya juga telah menjalankan ulang pengujian terhadap keempat file implementasi dan memperoleh hasil 47/47 lulus.

Hasil ini merupakan pengujian modul AI-04 dan terpisah dari hasil historis 12 automated test AI-03.


Suite gabungan seluruh AI Service telah diverifikasi pada 9 Desember 2026 menggunakan Python 3.11.9.

Perintah pengujian:

```powershell
python -m pytest tests -v
```

Hasil:

```text
59 passed, 1 warning in 6.37s
```

| Test Suite | Passed |
| --- | ---: |
| AI-03 Setup | 6 |
| Configuration Regression | 6 |
| Shared Backend Client | 14 |
| Dynamic Product Context | 33 |
| Total | 59 |

Warning berasal dari DeprecationWarning dependency OpenTelemetry dan tidak menyebabkan kegagalan pengujian.

Pada review commit `2fb0c50`, ketua juga menjalankan ulang `test_backend_client.py`, `test_product_context.py`, dan `test_config.py` pada environment terpisah dengan hasil 53 passed.

Hasil automated testing tersebut bukan hasil final testing classifier maupun pengujian integrasi backend aktual.

Pengujian ulang setelah finalisasi model dan sinkronisasi workflow CI akan dilakukan sebelum merge.

Waktu pengujian 0,21 detik merupakan waktu eksekusi unit dan mock HTTP test, bukan latency backend atau chatbot.

### Status Integrasi AI-06

Shared Backend Client dan Dynamic Product Context disiapkan untuk digunakan kembali pada integrasi routing AI-06.

Pekerjaan lanjutan meliputi:

- Pengikatan konfigurasi environment backend.
- Validasi internal service token.
- Lifecycle asynchronous HTTP client.
- Pembatas total waktu request sesuai system-design.
- Pemetaan error backend pada routing.
- Klarifikasi kandidat produk yang ambigu.
- Integrasi stock-summary dan sales-summary.
- Pengujian menggunakan backend aktual.
- Pengujian routing chatbot secara end-to-end.

Pekerjaan tersebut dikoordinasikan bersama tim AI pada AI-06.

Dataset tambahan dari DS-05 telah tersedia melalui PR #36.

Classifier E13 dipilih untuk tahap finalisasi AI-04 berdasarkan arahan review PR #21.

Configuration lock, final intent testing, dan export classifier E13 telah selesai.

Artefak model tersedia untuk integrasi AI-05. Integrasi Shared Backend Client dan Dynamic Product Context dilanjutkan pada AI-06.

Hybrid Guardrail V4 digunakan sementara, sedangkan penyempurnaan kemampuan penolakan out-of-scope dilanjutkan pada AI-09.

Ketika dynamic product context digunakan pada AI-05 atau AI-06, kegagalan akses backend tidak boleh dianggap sebagai pesan out-of-scope atau produk yang belum terdaftar.

Integrasi backend aktual dan pemetaan error routing masih perlu diverifikasi.

## AI-05: Intent Classification API

Tanggal implementasi dan pengujian: 9 Desember 2026.

AI-05 mengintegrasikan classifier E13 hasil finalisasi AI-04
ke dalam endpoint FastAPI `POST /predict-intent`.

Endpoint digunakan untuk pengujian klasifikasi intent
dan demo AI-05 sesuai PRD.

### Struktur Implementasi

| File | Fungsi |
| --- | --- |
| `app/services/intent_service.py` | Loading model, verifikasi SHA-256, preprocessing, dan inference |
| `app/schemas/intent.py` | Validasi request dan response menggunakan Pydantic |
| `app/routers/intent.py` | Implementasi endpoint POST /predict-intent |
| `app/security.py` | Autentikasi Bearer AI_SERVICE_TOKEN |
| `app/config.py` | Konfigurasi environment service token |
| `app/main.py` | Registrasi router dan lifecycle model |
| `tests/test_intent_service.py` | Pengujian classifier service |
| `tests/test_predict_intent.py` | Pengujian endpoint FastAPI |
| `tests/test_config.py` | Pengujian konfigurasi service token |

### Model Integration

Implementasi menggunakan artefak resmi
`models/intent_e13.joblib` tanpa fitting ulang
atau perubahan konfigurasi classifier.

SHA-256 artefak:

`7d172d7acd1a9554b717cb5d9b381bd1e54b3c0d4e3ed554b095b8eb2e27b5df`

Integritas artefak diverifikasi sebelum model dimuat.

Model dimuat sekali per proses aplikasi melalui FastAPI
lifespan dan digunakan kembali untuk setiap request.

Preprocessing eksternal mempertahankan lowercase
dan normalisasi whitespace sesuai AI-04.

Label intent diperoleh menggunakan `predict()`,
sedangkan confidence diperoleh dari probabilitas
kelas prediksi menggunakan `predict_proba()`.

Confidence divalidasi pada rentang 0–1 dan dibulatkan
maksimal empat angka desimal pada respons API.

### Endpoint Specification

| Parameter | Nilai |
| --- | --- |
| Method | POST |
| Path | `/predict-intent` |
| Content-Type | application/json |
| Authentication | HTTP Bearer |
| Token | AI_SERVICE_TOKEN |
| Minimum Text Length | 1 karakter setelah trim |
| Maximum Text Length | 2000 karakter setelah trim |

Request:

```json
{
  "text": "Berapa omzet toko hari ini?"
}
```

Contoh respons aktual:

```json
{
  "intent": "cek_omzet",
  "confidence": 0.9669
}
```

Label yang didukung:

- `cek_stok_potongan`
- `cek_omzet`
- `tanya_sop`
- `keluhan`

Endpoint mengembalikan hasil classifier tanpa
mengakses backend, ChromaDB, dokumen SOP,
Gemini API, atau Ollama.

Endpoint tidak menerapkan threshold penolakan
berdasarkan confidence.

### Authentication and Error Handling

Endpoint menggunakan header:

`Authorization: Bearer <AI_SERVICE_TOKEN>`

Token dibaca dari environment dan tidak boleh
ditulis secara permanen pada source code
atau dikirimkan ke frontend.

| HTTP Status | Kondisi |
| --- | --- |
| 200 | Prediksi berhasil |
| 401 | Token tidak tersedia atau tidak valid |
| 422 | Request gagal validasi Pydantic |
| 503 | Konfigurasi token pada server tidak tersedia |

Perilaku autentikasi 401 dan 503 merupakan implementasi
saat ini dan masih memerlukan konfirmasi review FS.

### Cara Menjalankan AI Service

Jalankan dari direktori `ai-service/` menggunakan
virtual environment aktif.

```powershell
$env:AI_SERVICE_TOKEN = "local-test-token"

python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Token tersebut hanya contoh untuk pengujian lokal,
bukan token production.

Buka Swagger UI melalui:

http://127.0.0.1:8000/docs

Klik Authorize dan masukkan token pengujian tanpa
awalan Bearer.

Pilih POST /predict-intent, klik Try it out,
masukkan request JSON, lalu klik Execute.

Alternatif pengujian menggunakan PowerShell:

```powershell
$headers = @{
    Authorization = "Bearer local-test-token"
}

$body = @{
    text = "Berapa omzet toko hari ini?"
} | ConvertTo-Json

Invoke-RestMethod `
    -Uri "http://127.0.0.1:8000/predict-intent" `
    -Method POST `
    -Headers $headers `
    -ContentType "application/json" `
    -Body $body
```

Setelah pengujian selesai, hentikan Uvicorn dengan
Ctrl+C dan hapus token sementara dari sesi terminal
pengujian:

```powershell
Remove-Item Env:AI_SERVICE_TOKEN -ErrorAction SilentlyContinue
```

### Combined Real Model Verification

Pengujian dilakukan pada 10 Desember 2026
menggunakan model E13 dan T09 asli dalam
satu FastAPI application.

| Verification | Result |
| --- | --- |
| E13 HTTP inference | 4/4 |
| E13 manual correctness | 4/4 |
| T09 HTTP inference | 8/8 |
| T09 model/API agreement | 8/8 |
| Sequential cache misses | 1 |
| Sequential cache hits | 7 |
| Missing T09 handling | HTTP 503 |
| E13 inference after T09 failure | PASS |
| Shared authentication | PASS |
| Input validation | PASS |
| Model fingerprints | Unchanged |
| Application lifecycle cleanup | PASS |
| Combined runtime verification | PASS |

Model E13 menggunakan default model path.

Model T09 menggunakan temporary model path menuju
worktree review PR #41 pada commit `c84f1ba`.

Kedua model berhasil digunakan dalam satu aplikasi
tanpa mock inference dan tanpa retraining.

#### Additional Model Findings

| Metric | Result |
| --- | ---: |
| Manual samples | 8 |
| Expected positive samples | 3 |
| Expected negative samples | 5 |
| Predicted positive samples | 8 |
| Predicted negative samples | 0 |
| Manual correctness | 3/8 |
| Manual correctness rate | 37.50% |
| Positive recall on manual samples | 100% |
| Negative recall on manual samples | 0% |
| Model/API agreement | 100% |

Seluruh delapan contoh sentimen menghasilkan label
positif, termasuk lima contoh yang dinilai negatif
secara manual.

Prediction agreement 8/8 membuktikan konsistensi
output endpoint dengan classifier, bukan akurasi
klasifikasi sebesar 100%.

Temuan tersebut menunjukkan keterbatasan model
terhadap contoh ulasan negatif yang diuji.

Kesalahan klasifikasi ulasan negatif menjadi positif
berpotensi memengaruhi interpretasi kepuasan
pelanggan pada dashboard owner.

Manual samples bersifat terbatas dan bukan
pengganti final test resmi model T09.

Temuan telah didokumentasikan pada PR #41. Sesuai keputusan
ketua/DS, T09 dipertahankan sebagai baseline dan perbaikannya
dilanjutkan melalui T10.

Tidak dilakukan retraining, perubahan artefak,
atau pengulangan final test.

Pengujian di atas memakai temporary model path. Setelah PR #41
merge, integrasi melalui default model path diverifikasi pada
14 Desember 2026 (QA Report AI-10 bagian 22).

### Continuous Integration

Endpoint AI-10 tersedia pada Draft PR #44.

GitHub Actions pada commit `b5d94f1`:

| Job | Status |
| --- | --- |
| Deteksi folder yang berubah | Passed |
| Backend | Skipped |
| Frontend | Skipped |
| AI Service | Passed |
| Data Science | Skipped |
| CI lulus | Passed |

Tidak terdapat failed CI job pada commit tersebut.

Hasil CI berlaku untuk checkpoint yang diuji.
Perubahan berikutnya memerlukan CI verification ulang.

### OpenAPI Specification

Spesifikasi OpenAPI 3.1.0 dihasilkan langsung
dari `app.openapi()` dan disimpan pada:

[docs/openapi-ai-service.json](../docs/openapi-ai-service.json)

Kontrak API lengkap mengikuti:

[docs/system-design.md](../docs/system-design.md)

OpenAPI harus diperbarui apabila schema atau endpoint
AI Service mengalami perubahan.

### Automated Testing AI-05

Jalankan:

```powershell
python -m pytest tests/test_intent_service.py tests/test_predict_intent.py tests/test_config.py -v
```

Hasil pengujian pada 9 Desember 2026:

| Test Suite | Passed |
| --- | ---: |
| Intent Service | 19 |
| Predict Intent Endpoint | 27 |
| Configuration Regression | 12 |
| Total | 58 |

Sebanyak 52 pengujian merupakan pengujian baru AI-05.
Enam pengujian konfigurasi lainnya berasal dari
implementasi sebelumnya.

Full regression testing:

```powershell
python -m pytest tests -v
```

Hasil:

```text
111 passed, 1 warning in 13.33s
```

Warning merupakan DeprecationWarning OpenTelemetry
dari dependency FastAPI yang juga muncul pada baseline.

Tidak terdapat pengujian yang gagal.

### Swagger dan HTTP Latency Testing

Pengujian Swagger menghasilkan 5/5 skenario lulus,
mencakup empat intent dan penolakan input kosong.

HTTP latency diuji pada localhost menggunakan
Uvicorn dan HTTPX.

Pengujian mencakup empat warm-up request dan
40 request terukur secara berurutan.

| Metrik | Hasil |
| --- | ---: |
| Request memenuhi target | 40/40 |
| Minimum latency | 6,15 ms |
| Mean latency | 10,50 ms |
| Median latency | 8,98 ms |
| P95 latency | 17,56 ms |
| Maximum latency | 29,47 ms |
| Target PRD | < 2000 ms |
| Status | PASS |

Seluruh request terukur menghasilkan HTTP 200,
label intent yang sesuai, dan confidence yang
konsisten dengan expected output.

Pengujian menggunakan empat contoh yang diulang
sebanyak sepuluh kali untuk setiap intent.

Hasil tersebut bukan estimasi akurasi classifier
pada data baru dan bukan jaminan performa production,
cold start, atau concurrent requests.

### Scope dan Status Integrasi

Dokumentasi pengujian lengkap AI-05 tersedia pada
[QA Report AI-05](../docs/testing/AI-05/README.md).

Implementasi AI-05 saat ini hanya menjalankan
classifier dan mengembalikan intent serta confidence.

Alur integrasi FS-10 menggunakan endpoint `/chat`,
bukan memanggil `/predict-intent` terlebih dahulu.

Usulan C2 adalah mempertahankan guardrail
`out_of_scope` pada `/chat` dan melanjutkan
pengembangannya pada AI-09.

Usulan C2 telah disetujui Raditya (FS) pada
9 Desember 2026 melalui review [PR #40](https://github.com/rachmankirin/Capstone-Asah/pull/40),
poin 3: `/predict-intent` tetap classifier-only
dan guardrail `out_of_scope` diterapkan pada `/chat`.

Fawwaz mengonfirmasi keputusan C2 pada 13 Desember 2026
melalui review PR #47. `/predict-intent` tetap classifier-only
dan guardrail hanya diterapkan pada `/chat`.

Integrasi routing, pengambilan data backend,
retrieval SOP, generation, dan final OOS testing
dilanjutkan pada tugas terkait.

Keterbatasan classifier E13 dari evaluasi resmi
AI-04 tetap berlaku. Recall keluhan 88,57%
dan confidence skenario keluhan 57,21%
tidak digantikan oleh hasil smoke test AI-05.

Tidak dilakukan fitting ulang, tuning terhadap
final testing set, atau final OOS testing pada AI-05.

## Error Handling dan Failover (AI-08)

AI-08 mengimplementasikan penanganan kegagalan
generation dengan Gemini sebagai engine utama,
Ollama sebagai engine cadangan, dan static fallback
response ketika kedua engine gagal.

### Arsitektur Failover

```text
Prompt dengan konteks SOP
          |
          v
      Gemini API
       /      \
  Berhasil    Gagal
      |         |
      |         v
      |     Ollama SLM
      |      /      \
      |  Berhasil   Gagal
      |      |        |
      v      v        v
    Jawaban RAG    Static fallback
```

Failover Service dirancang untuk digunakan pada
routing intent `tanya_sop` setelah retrieval dokumen.

Routing intent cek stok, cek omzet, dan keluhan
tidak menggunakan generation failover ini.

### Generation Result

Failover Service mengembalikan GenerationResult
dengan atribut berikut:

| Field | Keterangan |
| --- | --- |
| answer | Jawaban generation atau fallback |
| source | rag atau fallback |
| fallback | Menandakan penggunaan static fallback |
| engine | gemini, ollama, atau None |

Field engine digunakan secara internal dan bukan
tambahan field pada kontrak response POST /chat.

| Kondisi | Engine | Source | Fallback |
| --- | --- | --- | --- |
| Gemini berhasil | gemini | rag | False |
| Gemini gagal, Ollama berhasil | ollama | rag | False |
| Kedua engine gagal | None | fallback | True |

### Validator-aware Generation

Revisi 14 Desember 2026 menambahkan parameter `validator`
opsional pada `generate_with_failover()` untuk mendukung
grounding pada pipeline RAG AI-07.

```python
result = await generate_with_failover(
    prompt,
    validator=validator,
)
```

Validator dijalankan terhadap setiap kandidat jawaban provider
yang valid dan tidak kosong sebelum hasil generation diterima.

| Validation Result | Behavior |
| --- | --- |
| No validator | Preserve existing behavior |
| Grounded answer | Accept candidate |
| Valid unavailable (`None`) | Accept candidate |
| `ValueError` | Reject candidate and try next provider |
| Both candidates rejected | Return static fallback |
| Unexpected validator exception | Propagate to caller |
| Cancellation | Propagate to caller |

Nilai return validator tidak digunakan sebagai boolean.
Respons `None` merupakan hasil valid ketika informasi SOP
tidak tersedia.

Static fallback tidak diperiksa menggunakan grounding validator.

Implementasi mempertahankan urutan Gemini → Ollama → static
fallback, konfigurasi timeout, struktur `GenerationResult`,
dan kompatibilitas pemanggilan sebelumnya.

Tidak terdapat perubahan kontrak HTTP maupun dependency baru.

#### Revisi SOP RAG - 18 Desember 2026

Pipeline SOP RAG pada runtime menggunakan
`generate_sop_with_failover()` dengan grounding validator
yang tetap dipertahankan.

JSON schema diterapkan hanya pada Gemini untuk memastikan
struktur `status`, `answer`, dan `evidence`, termasuk
`chunk_id` dan `quote`. Instruksi prompt mewajibkan kutipan
bukti disalin persis dari dokumen SOP. Kontrak Ollama dan
urutan failover tidak berubah.

Pengujian Gemini aktual menggunakan R3 BM25 pada lingkungan
lokal menghasilkan 15/15 jawaban dengan grounding valid
dari lima pertanyaan dalam tiga putaran lengkap.
Rata-rata waktu respons 2,11 detik. Regresi penuh menghasilkan
1.671/1.671 PASS tanpa pengecualian pengujian.

Hasil tersebut terbatas pada pertanyaan yang diuji dan belum
memverifikasi keandalan pada deployment Render maupun
kelengkapan semantik jawaban. Satu percobaan sebelumnya
terinterupsi oleh Gemini ServerError dan tidak dimasukkan
ke agregat putaran lengkap. Keberhasilan Ollama aktual
untuk SOP RAG belum terverifikasi.

#### Revisi Ollama Structured Output - 19 Desember 2026

Revisi 18 Desember merupakan checkpoint historis ketika
JSON schema baru diterapkan pada Gemini.

Revisi lanjutan menggunakan schema SOP yang sama pada
Gemini dan Ollama. Parameter `response_json_schema`
diteruskan melalui failover service dan digunakan sebagai
nilai `format` pada request Ollama.

General generation mempertahankan `num_predict=128`.
Structured SOP generation menggunakan `num_predict=256`.

Grounding validator tetap memeriksa struktur respons,
chunk ID, dan kutipan sumber setelah normalisasi whitespace.
Markdown pada kutipan tidak dihapus untuk melonggarkan
validasi.

Schema tidak menggantikan grounding validator dan tidak
menjamin kelengkapan semantik jawaban.

Urutan Gemini, Ollama, dan static fallback dipertahankan.
Tidak ada perubahan kontrak HTTP chatbot, SOP corpus,
retriever default, atau guardrail pada patch Ollama ini.

#### Validator Verification

| Verification | Result |
| --- | --- |
| Validator regression | 9/9 PASS |
| Failover regression | 28/28 PASS |
| Full regression | 192/192 PASS |
| AI-07 cross-branch integration | 6/6 PASS |
| AI-07 adapter regression | 25/25 PASS |
| OpenAPI consistency | MATCH |

Compatibility testing menggunakan implementasi grounding,
generation adapter, RAG service, dan RAG provider AI-07
pada commit `89ffc4b`.

Retrieval dan external generation menggunakan mock.
Pengujian provider aktual dan integrasi `/chat` end-to-end
tetap menjadi tindak lanjut.

Detail pengujian tersedia pada
[QA Report AI-08](../docs/testing/AI-08/README.md).

### Penanganan Error

Failover Service menangani kegagalan provider,
antara lain:

- Timeout generation.
- Kesalahan koneksi.
- HTTP error dari provider.
- Konfigurasi provider yang tidak lengkap.
- Respons generation kosong atau tidak valid.

Input prompt kosong atau tidak valid ditolak oleh
Failover Service.

Cancellation dari proses pemanggil tidak diubah
menjadi static fallback.

Log kegagalan mencatat nama provider dan jenis
exception tanpa mencetak API key atau isi prompt.

Jika kedua generation engine gagal, static fallback
yang dikembalikan adalah:

> Mohon maaf, layanan AI sedang mengalami gangguan.
> Silakan coba kembali beberapa saat lagi.

Validasi request HTTP 422 pada endpoint chatbot
masih perlu diverifikasi setelah integrasi /chat.

### Asynchronous Ollama Service

Ollama Service menggunakan httpx.AsyncClient dan
asyncio.timeout() untuk membatasi penantian
generation pada sisi aplikasi.

Konfigurasi generation:

| Parameter | Nilai |
| --- | --- |
| Model | qwen3:4b-instruct |
| Timeout | 8 detik |
| num_ctx | 4096 |
| num_predict (general generation) | 128 |
| num_predict (structured SOP generation) | 256 |
| temperature | 0.3 |
| stream | False |
| keep_alive | 5m |

Respons Ollama divalidasi untuk memastikan jawaban
berupa string yang tidak kosong.

### Automated Testing AI-08

Pengujian otomatis dijalankan pada 10 Desember 2026
menggunakan Python 3.11.9 dan pytest 9.2.0
di environment Windows lokal.

Perintah pengujian:

```powershell
python -m pytest tests -v
```

Hasil:

```text
124 passed, 1 warning in 3.59s
```

| Kelompok pengujian | Jumlah | Lulus | Gagal |
| --- | --- | --- | --- |
| Setup Testing | 6 | 6 | 0 |
| Configuration Testing | 6 | 6 | 0 |
| Backend Client | 14 | 14 | 0 |
| Dynamic Product Context | 33 | 33 | 0 |
| Ollama Error Handling | 18 | 18 | 0 |
| Failover Service | 19 | 19 | 0 |
| Health Service | 18 | 18 | 0 |
| Health Endpoint | 10 | 10 | 0 |
| **Total** | **124** | **124** | **0** |

Sebanyak 65 test merupakan pengujian baru AI-08,
sedangkan 59 test berasal dari komponen sebelumnya.

Pengujian menggunakan mock dan konfigurasi dummy
sehingga tidak bergantung pada API key asli atau
ketersediaan generation provider.

Satu warning berasal dari deprecation OpenTelemetry
pada dependency FastAPI dan tidak menyebabkan
kegagalan pengujian.

### Post-Rebase Regression Testing

Pada 10 Desember 2026, branch AI-08 disinkronkan
dengan upstream/main setelah merge AI-05 PR #40.

| Komponen | Commit |
| --- | --- |
| AI-08 sebelum rebase | `1963990` |
| Upstream AI-05 | `4d01c52` |
| AI-08 setelah rebase | `9de7693` |

Resolusi konflik mempertahankan lifecycle model E13,
intent router, health router, serta dokumentasi
AI-05 dan AI-08.

Hasil regression testing setelah rebase:

```text
176 passed, 1 warning in 5.59s
```

Setelah implementasi autentikasi `/health`,
ditambahkan tujuh automated test baru.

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

Hasil targeted health endpoint testing:

```text
17 passed, 1 warning in 1.56s
```

Hasil full regression testing:

```text
183 passed, 1 warning in 5.88s
```

Warning berasal dari DeprecationWarning OpenTelemetry
pada dependency FastAPI dan tidak menyebabkan
kegagalan pengujian.

Pengujian autentikasi mencakup token valid, token
kosong, token salah, authentication scheme salah,
konfigurasi token server yang tidak tersedia,
root endpoint tanpa autentikasi, dan kontrak OpenAPI.

Request yang gagal autentikasi telah diverifikasi
tidak menjalankan provider health check.

### Actual Health Check

Endpoint GET /health diuji melalui Swagger UI
dan PowerShell menggunakan provider aktual.

Hasil:

| Pemeriksaan | Hasil |
| --- | --- |
| HTTP status | 200 |
| AI Service | ok |
| Gemini | up |
| Ollama SLM | up |
| Model Gemini | gemini-3.5-flash-lite |
| Service version | 0.1.0 |
| Health check latency | 785.9113 ms |

Latency tersebut merupakan satu pengukuran health
check, bukan latency generation chatbot.

Bukti pengujian:

[Swagger Health Check AI-08](../docs/testing/AI-08/AI-08-health-swagger-success.jpeg)

> **Historical evidence:** Screenshot ini merupakan hasil
> pengujian sebelum implementasi autentikasi C6.
> Bukti pengujian authenticated health check terbaru tersedia
> pada [QA Report AI-08](../docs/testing/AI-08/README.md).

### Actual Authentication and Regression Testing

Pengujian aktual dilakukan pada 10 Desember 2026
menggunakan Uvicorn, Swagger UI, dummy service token,
Gemini API, dan Ollama lokal.

| ID | Skenario | Expected HTTP | Actual HTTP | Status |
| --- | --- | ---: | ---: | --- |
| HC-01 | Root tanpa token | 200 | 200 | PASS |
| HC-02 | Health tanpa token | 401 | 401 | PASS |
| HC-03 | Health dengan token salah | 401 | 401 | PASS |
| HC-04 | Health dengan token valid | 200 | 200 | PASS |
| HC-05 | Predict intent dengan token valid | 200 | 200 | PASS |
| **Total** | **5 skenario** | | | **5/5 PASS** |

Hasil actual health check dengan token valid:

```json
{
  "status": "ok",
  "gemini": "up",
  "slm": "up",
  "model": "gemini-3.5-flash-lite",
  "version": "0.1.0"
}
```

Regression smoke test AI-05 menggunakan input:

```json
{
  "text": "paha atas di freezer sisa berapa?"
}
```

Hasil aktual:

```json
{
  "intent": "cek_stok_potongan",
  "confidence": 0.9801
}
```

Hasil tersebut konsisten dengan smoke test AI-05
sebelumnya dan tidak menunjukkan regresi pada
skenario klasifikasi intent yang diuji.

Bukti pengujian:

| ID | Dokumentasi |
| --- | --- |
| HC-01 | [Root Public](../docs/testing/AI-08/HC-01-root-public.png) |
| HC-02 | [Missing Token](../docs/testing/AI-08/HC-02-health-missing-token.png) |
| HC-03 | [Invalid Token](../docs/testing/AI-08/HC-03-health-invalid-token.png) |
| HC-04 | [Valid Token](../docs/testing/AI-08/HC-04-health-valid-token.png) |
| HC-05 | [Predict Intent Regression](../docs/testing/AI-08/HC-05-predict-intent-regression.png) |

Pengujian dilakukan pada environment lokal.
Skenario HTTP 503 dan seluruh kombinasi status
generation engine diverifikasi melalui automated
testing.

Pengujian ini belum mencakup deployment production,
concurrent requests, maupun integrasi chatbot
end-to-end.

### Actual Failover Testing

Pengujian dilakukan dengan konteks SOP simulasi:

- Konteks: Cuci tangan sebelum bekerja.
- Pertanyaan: Apa yang harus dilakukan sebelum bekerja?

Kegagalan provider disimulasikan melalui perubahan
konfigurasi sementara dalam proses Python tanpa
mengubah file .env asli.

| ID | Kondisi | Engine aktual | Fallback | Latency | Hasil |
| --- | --- | --- | --- | --- | --- |
| FO-01 | Gemini normal | gemini | False | 1.115 s | PASS |
| FO-02 | API key Gemini tidak valid | None | True | 8.466 s | FAIL |
| FO-02 Retest | API key Gemini tidak valid | ollama | False | 7.472 s | PASS |
| FO-03 | API key Gemini dan model Ollama tidak valid | None | True | 0.945 s | PASS |

Percobaan awal FO-02 mengalami timeout Ollama.
Failover Service tetap mengembalikan static fallback
tanpa crash.

Pada pengujian ulang, Ollama berhasil menghasilkan
jawaban yang sesuai dengan konteks.

Kegagalan awal tetap dicatat dan tidak dihapus
dari hasil evaluasi.

### Warm Model Performance Testing

Pengujian lanjutan dilakukan ketika model Ollama
telah dimuat ke memori.

Environment model berdasarkan output ollama ps:

| Komponen | Konfigurasi |
| --- | --- |
| Model | qwen3:4b-instruct |
| Parameter | 4B |
| Quantization | Q4_K_M |
| Runtime memory | 3.2 GB |
| Processor | 100% GPU |
| Runtime context | 4096 |
| Runner | llamacpp |

Hasil lima pengujian berurutan:

| Percobaan | Engine | Fallback | Latency | Hasil |
| --- | --- | --- | --- | --- |
| 1 | ollama | False | 1.491 s | PASS |
| 2 | ollama | False | 1.296 s | PASS |
| 3 | ollama | False | 1.949 s | PASS |
| 4 | ollama | False | 1.647 s | PASS |
| 5 | ollama | False | 1.842 s | PASS |

Ringkasan:

| Metrik | Hasil |
| --- | --- |
| Successful tests | 5/5 |
| Observed success rate | 100% |
| Mean latency | 1.645 s |
| Minimum latency | 1.296 s |
| Maximum latency | 1.949 s |
| Timeout | 0 |

Latency mencakup kegagalan Gemini dan generation
Ollama, tetapi belum mencakup retrieval SOP,
intent classification, dan routing chatbot.

### Evaluasi Cold Start Ollama

Pada pengujian ulang FO-02, model belum dimuat
sebelum generation dan menghasilkan jawaban
dalam 7.472 detik.

Ketika model sudah aktif, rata-rata latency
lima pengujian adalah 1.645 detik.

Hasil tersebut menunjukkan indikasi bahwa pemuatan
model memengaruhi latency, tetapi belum membuktikan
bahwa cold start merupakan satu-satunya penyebab
timeout awal.

Model dan timeout 8 detik dipertahankan sesuai
konfigurasi yang telah digunakan.

Preloading model direkomendasikan sebelum demo
untuk mengurangi risiko cold start.

Rekomendasi tersebut belum merupakan implementasi
automatic warm-up pada startup AI Service.

### Post-Rebase Combined Verification

Sinkronisasi dengan `main` dilakukan setelah PR #44 merge.
Revisi validator dan dokumentasi C6 diterapkan kembali di
atas commit sinkronisasi `5623270`.

Pengujian dilakukan pada 14 Desember 2026 terhadap
technical checkpoint `9cccfb4`.

| Verification | Result |
| --- | --- |
| Combined full regression | 296/296 PASS |
| Failover regression | 28/28 PASS |
| Combined endpoint smoke testing | 10/10 PASS |
| Combined OpenAPI consistency | MATCH |
| E13 and T09 artifact integrity | MATCH |
| Sequential T09 caching | 1 miss, 1 hit |
| Application lifespan cleanup | PASS |

Pengujian mencakup endpoint `/`, `/health`,
`/predict-intent`, dan `/analyze-sentiment` dalam
satu aplikasi menggunakan artefak E13 dan T09 asli.

Pemeriksaan eksternal Gemini dan Ollama menggunakan mock.
Hasil ini belum menggantikan acceptance testing pipeline
`/chat` dengan provider aktual.

Detail pengujian tersedia pada
[QA Report AI-08](../docs/testing/AI-08/README.md).

### Status Integrasi AI-08

Tabel berikut merupakan checkpoint historis sebelum
revisi runtime Ollama 19 Desember 2026.

| Acceptance criteria | Status |
| --- | --- |
| Input string kosong menghasilkan HTTP 422 | Pending integrasi endpoint /chat |
| Gemini gagal, Ollama memberikan jawaban | PASS pada pengujian service dan uji ulang |
| Kedua engine gagal, fallback tanpa crash | PASS pada pengujian service |
| Health check HTTP 200 dengan token valid | PASS |
| Health check menolak request tanpa token valid | PASS |
| Root endpoint tanpa token | PASS |
| Health endpoint automated testing | 17/17 PASS |
| Combined full regression testing | 296/296 PASS |
| Combined endpoint smoke testing | 10/10 PASS |
| Combined OpenAPI consistency | MATCH |
| E13 and T09 artifact integrity | MATCH |
| Validator regression | 9/9 PASS |
| Failover regression | 28/28 PASS |
| AI-07 cross-branch compatibility | 6/6 PASS |
| AI-07 adapter regression | 25/25 PASS |
| Actual Swagger testing | 5/5 PASS |
| OpenAPI specification | Updated |
| Finalisasi kontrak C6 | Agreed via WhatsApp; confirmed by Fawwaz in PR #43 |
| Integrasi Failover Service ke /chat | Pending AI-06 dan AI-07 |
| Budget generation 20 detik end-to-end | Pending |
| Pengujian end-to-end bersama Full Stack | Pending |
| CI dan reviewer approval | Pending |

Implementasi komponen independen AI-08 telah diuji
secara lokal, tetapi belum menjadi penyelesaian
seluruh acceptance criteria AI-08.

Pengujian deployment, validasi input endpoint chatbot,
total latency end-to-end, dan penanganan error pada
aplikasi web masih perlu dilakukan.

### Latest Ollama Runtime Verification - 19 Desember 2026

Integration base:
`38a71fa87d564a964dff3d02eabe18908820cc33`.

Upstream mencakup PR #85 dan PR #91.

| Verification | Result |
| --- | --- |
| Structured output new tests | 14/14 PASS |
| Authentication new tests | 36/36 PASS |
| Authentication security new tests | 46/46 PASS |
| Security hardened full regression | 1767/1767 PASS |
| Latest upstream integrated regression | 1839/1839 PASS |
| Authenticated tunnel acceptance | 9/9 PASS |
| Local and remote health acceptance | 5/5 PASS |
| Health-only rate limit acceptance | 8/8 PASS |
| Controlled runtime HTTP acceptance | 4/4 PASS |
| Actual local structured SOP failover | Functional PASS |
| Actual local failover latency | 85.77 detik |
| Production provider timeout | 8 detik |
| Production readiness | HOLD |

Actual local failover menggunakan simulasi kegagalan
Gemini dan satu request aktual Ollama dengan timeout
diagnostik 180 detik. CPU-only diminta, tetapi placement
tidak diverifikasi secara independen pada run tersebut.

Respons lolos grounding validator pada satu kasus SOP.
Latency aktual belum memenuhi budget production 8 detik.

Tunnel diagnostik hanya mengizinkan health-related GET
requests. Remote generation, full GPU inference,
Render-to-Ollama generation, dan chatbot production
end-to-end belum terverifikasi.

Security gateway untuk pembatasan payload dan concurrency
masih ditunda. Credential rotation perlu dikonfirmasi.

Detail pengujian tersedia pada
[QA Report AI-08](../docs/testing/AI-08/README.md).

## AI-10: Sentiment API Integration

AI-10 menyediakan klasifikasi sentimen ulasan pelanggan
Madani Fried Chicken dalam dua kelas, yaitu positif dan
negatif, melalui endpoint FastAPI `/analyze-sentiment`.

Hasil analisis digunakan untuk integrasi dan demonstrasi fitur sentimen pada dashboard owner.

T09 merupakan baseline integrasi. Label sentimen belum boleh digunakan sebagai dasar pengambilan keputusan operasional sampai tersedia kandidat model baru yang telah dievaluasi secara memadai.

### Pembagian Pekerjaan

| Anggota | Tanggung Jawab |
| --- | --- |
| Ulya Sara | Pengembangan dan evaluasi model sentimen T09 |
| Meiza Zafira Angraini | Schema, inference service, model loader, endpoint, autentikasi, testing, dan dokumentasi |

### Sentiment Model

| Parameter | Configuration |
| --- | --- |
| Model | T09 |
| Feature extraction | Character TF-IDF |
| Analyzer | `char_wb` |
| N-gram range | (3, 5) |
| Classifier | Logistic Regression |
| Hyperparameter C | 5.0 |
| Total features | 6787 |
| Classes | `negatif`, `positif` |
| Artifact | `models/sentiment_model.joblib` |
| Confidence | `predict_proba()` |
| Probability calibration | Not calibrated |

Model dikembangkan oleh Ulya melalui PR #41.

Berdasarkan keputusan ketua/DS pada 10 Desember 2026, T09 dipertahankan sebagai baseline integrasi tanpa retraining atau pengulangan final test.

### Model Evaluation

| Dataset Split | Samples |
| --- | ---: |
| Training | 224 |
| Validation | 48 |
| Testing | 48 |
| Total | 320 |

| Metric | Training | Validation | Testing |
| --- | ---: | ---: | ---: |
| Accuracy | 100.00% | 91.67% | 87.50% |
| Macro-F1 | 100.00% | 91.65% | 87.48% |

Final test negative recall mencapai 83.33%,
sedangkan positive recall mencapai 91.67%.

Hasil evaluasi berasal dari pengembangan model T09,
bukan pengulangan final test selama integrasi endpoint.

### Model Loading and Integrity

Official model SHA-256:

`41bf560c13aec6f4c2188207f60bb93f9f4fa83d2d1ea6abe28c48febe15be3d`

Model loader menggunakan lazy loading dan `lru_cache(maxsize=1)`.

Model dimuat saat endpoint sentimen pertama kali memerlukan inference. Default model path adalah `ai-service/models/sentiment_model.joblib`.

Pengujian artefak T09 asli sebelumnya menggunakan temporary model path menuju worktree review PR #41. Setelah PR #41 merge, default model path diverifikasi pada 14 Desember 2026 (commit `1f9af6c`).

Artefak diverifikasi menggunakan SHA-256 sebelum
dideserialisasi melalui `BytesIO`.

Model yang hilang, rusak, tidak kompatibel, atau
memiliki checksum berbeda akan ditolak.

Tidak dilakukan retraining atau fitting ulang.

### API Contract

| Parameter | Specification |
| --- | --- |
| Method | POST |
| Endpoint | `/analyze-sentiment` |
| Authentication | Bearer AI_SERVICE_TOKEN |
| Security scheme | AIServiceBearer |
| Request field | `text` |
| Input length | 1–2000 karakter setelah trim |
| Output label | `positif` atau `negatif` |
| Confidence | Float 0–1 |

Example request:

```json
{
  "text": "Ayamnya enak dan pelayanan ramah"
}
```

Example response:

```json
{
  "label": "positif",
  "confidence": 0.97
}
```

Confidence pada contoh response hanya ilustrasi
kontrak API, bukan hasil inference aktual.

### Error Handling

| HTTP Status | Condition |
| --- | --- |
| 200 | Successful classification |
| 401 | Invalid or missing request token |
| 422 | Invalid request |
| 500 | Inference failure or invalid output |
| 503 | Model unavailable or server authentication not configured |

Endpoint tidak memberikan prediksi buatan
apabila model gagal melakukan inference.

HTTP 401 dan 503 terkait autentikasi mengikuti keputusan kontrak AI-05 bersama Raditya (Full Stack) pada PR #40.

Pada komunikasi antar-service, error tersebut dipetakan oleh backend menjadi `502 AI_ERROR`. `503 AI_UNAVAILABLE` pada backend digunakan ketika AI Service tidak dapat dihubungi atau mengalami timeout.

### Integration with AI-05

AI-10 telah disinkronisasi dengan AI-05
melalui merge commit `a193c58`.

Kedua endpoint berada dalam satu FastAPI application.

| Endpoint | Model | Loading Strategy |
| --- | --- | --- |
| `/predict-intent` | E13 | Startup lifespan |
| `/analyze-sentiment` | T09 | Lazy loading |

Kedua endpoint menggunakan shared authentication
`AIServiceBearer` dan environment variable
`AI_SERVICE_TOKEN`.

AI Service tidak mengakses database secara langsung.

### Automated Testing

Pengujian setelah sinkronisasi AI-05
pada 10 Desember 2026:

| Test Suite | Passed | Failed |
| --- | ---: | ---: |
| Authentication and Configuration | 19 | 0 |
| AI-05 Intent Classification | 46 | 0 |
| AI-10 Sentiment Analysis | 97 | 0 |
| Full AI Service Regression | 215 | 0 |

Full regression menghasilkan:

```text
215 passed, 1 warning in 9.67s
```

Warning merupakan DeprecationWarning OpenTelemetry
dan tidak menyebabkan kegagalan pengujian.

Jalankan dari direktori `ai-service/`:

```powershell
python -m pytest tests/ -q
```

Hasil automated testing tidak merepresentasikan
accuracy atau F1-score model.

Regression setelah revisi scope source code:

| Test group | Passed | Failed | Duration |
| --- | ---: | ---: | ---: |
| Focused regression | 79 | 0 | 6.08 s |
| Full regression | 215 | 0 | 7.23 s |

Komentar dan docstring AI-05 telah dipulihkan tanpa mengubah struktur fungsional kode. Sentiment router dan shared authentication tetap dipertahankan.

Focused tests merupakan bagian dari full regression. Masing-masing pengujian menghasilkan satu dependency deprecation warning.

### Independent Model Compatibility

| Verification | Result |
| --- | --- |
| T09 model fingerprint | MATCH |
| Direct model vs SentimentService | 10/10 agreement |
| Direct model vs HTTP response | 10/10 agreement |
| Manual sentiment classification | 7/10 correct |
| Model cache reuse | PASS |
| Artifact fingerprint after inference | Unchanged |

Pengujian dilakukan pada worktree review terpisah.

Prediction agreement tidak sama dengan akurasi model.

Setelah artefak T09 masuk melalui PR #41, pengujian diulang
pada branch ini dengan default model path pada 14 Desember 2026.
Hasilnya ada di QA Report AI-10 bagian 22.

### OpenAPI Specification

Spesifikasi kedua endpoint tersedia pada:

[docs/openapi-ai-service.json](../docs/openapi-ai-service.json)

Committed OpenAPI verification: PASS.

### Cara Menjalankan

Jalankan dari direktori `ai-service/`:

```powershell
$env:AI_SERVICE_TOKEN = "local-test-token"

python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Swagger UI:

`http://127.0.0.1:8000/docs`

Token tersebut hanya contoh untuk pengujian lokal.

Endpoint sentimen membutuhkan artefak T09 resmi
agar dapat menghasilkan response HTTP 200.

Jika artefak belum tersedia, endpoint sentimen
mengembalikan HTTP 503.

Setelah pengujian selesai, hentikan server
dan hapus token sementara:

```powershell
Remove-Item Env:AI_SERVICE_TOKEN -ErrorAction SilentlyContinue
```

### Integration Status

| Component | Status |
| --- | --- |
| Sentiment model T09 | Merged (PR #41) |
| Sentiment endpoint | Implemented |
| Model loader and SHA-256 verification | PASS |
| AI-05 synchronization | Completed |
| Shared authentication | PASS |
| Automated regression | 215 passed |
| Committed OpenAPI | PASS |
| Combined real model verification | PASS |
| E13 manual correctness | 4/4 |
| T09 HTTP inference | 8/8 |
| T09 model/API agreement | 8/8 |
| Additional manual sentiment correctness | 3/8 |
| Additional model findings | Documented; T09 retained as integration baseline |
| T09 operational decision support | Restricted |
| T10 model improvement | Separate AI and DS task |
| Sequential cache verification | PASS |
| Model failure isolation | PASS |
| GitHub Actions CI | PASS on 1f9af6c |
| Endpoint Pull Request | Draft PR #44 |
| Official T09 model integration | PASS on 1f9af6c |
| Default model path verification | PASS on 1f9af6c |
| Final endpoint testing (HTTP) | PASS; manual Swagger UI run not repeated |
| Latency testing | Local only; deployment pending |
| Decision C5 | Synchronous; confirmed by FS (13 Dec 2026) |
| Retry and duplicate prevention | Separate FS follow-up |
| Backend integration | `aiClient.ts` call verified locally; review storage E2E pending |
| Owner dashboard integration | PENDING |
| Final independent review | Technical review PASS (Ulya, 1f9af6c); formal approval pending |
| Pull Request merge | PENDING |



### Backend Integration and C5

Alur integrasi menggunakan analisis sentimen sinkron:

1. Backend menerima ulasan dari frontend.
2. Backend menyimpan review ke database.
3. Backend memanggil `POST /analyze-sentiment`.
4. Jika berhasil, sentiment dan confidence diperbarui
   pada review yang sama.
5. Jika gagal, review tetap tersimpan dengan sentiment
   dan confidence bernilai null, disertai `analisis_gagal`.
6. Frontend menampilkan pesan "Gagal memuat" apabila
   analisis sentimen gagal.

AI Service tidak menyimpan review atau mengelola ID review.

Keputusan C5 mengikuti koordinasi Ulya dan Fawwaz
pada 10 Desember 2026. Fawwaz mengonfirmasi C5 secara tertulis pada
review PR #41 tanggal 13 Desember 2026.

Retry menggunakan ID review yang sudah tersimpan
merupakan usulan tindak lanjut Full Stack.

Pengiriman ulang `POST /reviews` dapat membuat
record review baru pada implementasi backend saat ini.

Retry dan pencegahan duplikasi bukan bagian dari
perubahan kontrak endpoint sentimen.

### T09 Usage Policy and T10 Follow-up

| Metric | Official final test | Manual diagnostic |
| --- | ---: | ---: |
| Samples | 48 | 8 |
| Accuracy | 87.50% | 37.50% |
| Macro-F1 | 87.48% | Not reported |
| Negative recall | 83.33% | 0/5 |
| Positive recall | 91.67% | 3/3 |

Manual diagnostic merupakan pengujian terbatas,
bukan pengganti final test resmi.

T09 tetap digunakan untuk integrasi endpoint
dan pengujian end-to-end.

Label sentimen pada dashboard owner belum boleh
digunakan sebagai dasar keputusan operasional.

Confidence belum dikalibrasi dan tidak boleh
dianggap sebagai jaminan kebenaran prediksi.

Perbaikan kualitas model dilanjutkan melalui T10
sebagai tugas terpisah bersama AI dan Data Science.

Rencana pengembangan T10 meliputi:

- Penambahan data ulasan pendek dan informal.
- Penambahan contoh negasi dan keluhan eksplisit.
- Eksplorasi Word TF-IDF dan Character TF-IDF.
- Pemilihan kandidat menggunakan train dan development data.
- Configuration lock sebelum final evaluation.
- Fresh independent test set.

Tidak dilakukan retraining atau perubahan artefak T09.

### Limitations

- Model T09 masih memiliki keterbatasan pada negasi,
  bahasa informal, dan ulasan dengan sentimen campuran.
- Confidence model belum dikalibrasi.
- Combined runtime testing menghasilkan 8/8 model/API
  agreement, tetapi seluruh contoh sentimen diprediksi
  positif oleh T09.
- Lima contoh ulasan yang dinilai negatif secara manual
  tidak berhasil diklasifikasikan sebagai negatif.
- Manual correctness pada delapan contoh adalah 37.50%.
- Manual samples bukan pengganti final test resmi
  dan tidak representatif terhadap populasi ulasan.
- Prediction agreement bukan pengukuran akurasi model.
- Combined runtime testing 10 Desember 2026 menggunakan temporary
  model path. Default model path diuji terpisah pada 14 Desember 2026.
- Sequential caching belum membuktikan perilaku
  model loading pada concurrent cold-start requests.
- Latency baru diukur secara lokal. Deployment dan pengujian
  concurrent requests belum diverifikasi.
- Backend dan dashboard owner belum diuji end-to-end.
- C5 menggunakan mekanisme sinkron sesuai hasil koordinasi Ulya dan Fawwaz pada 10 Desember 2026. Fawwaz mengonfirmasi C5 secara tertulis pada review PR #41 tanggal 13 Desember 2026.
- Mekanisme retry dan pencegahan duplikasi review belum menjadi keputusan final.

Detail temuan dan hasil pengujian tersedia pada
QA Report AI-10.

Tidak dilakukan retraining atau perubahan artefak
model selama integrasi endpoint.


### Documentation

- [QA Report AI-10](../docs/testing/AI-10/README.md)
- [OpenAPI AI Service](../docs/openapi-ai-service.json)
- [System Design](../docs/system-design.md)
- [QA Report AI-05](../docs/testing/AI-05/README.md)

Detail pengujian, evaluasi model, independent review,
error analysis, dan keterbatasan tersedia pada
QA Report AI-10.

## AI-06: Chatbot Routing dan Endpoint Chat

Tanggal checkpoint implementasi dan pengujian: 11 Desember 2026.

Status: **In Progress - ready for draft review**.

AI-06 mengintegrasikan classifier E13, Classification Service,
SOP Connector, dynamic product context, dan routing chatbot
Madani Fried Chicken melalui endpoint `POST /chat`.

Implementasi dikerjakan bersama oleh Ulya Sara dan
Meiza Zafira Angraini.

### Pembagian Pekerjaan

| Komponen | PIC |
| --- | --- |
| Classification Service dan integrasi E13 | Meiza |
| Guardrail dependency interface dan keputusan OOS | Meiza |
| SOP Connector | Meiza |
| Chat request dan response schema | Ulya |
| Stock dan revenue routing | Ulya |
| Complaint dan OOS response template | Ulya |
| Chat Service orchestration | Ulya |
| Endpoint POST /chat dan authentication | Ulya |
| Chat Runtime dan backend client lifecycle | Ulya |
| Final routing integration | Ulya dan Meiza |

### Struktur Implementasi

| File | Fungsi |
| --- | --- |
| `app/schemas/chat.py` | Validasi request dan response |
| `app/services/classification_service.py` | Integrasi E13 dan guardrail |
| `app/services/sop_service.py` | Penghubung ke RAG provider |
| `app/services/stock_service.py` | Routing stok deterministik |
| `app/services/sales_service.py` | Routing omzet deterministik |
| `app/services/static_response_service.py` | Respons keluhan dan OOS |
| `app/services/chat_service.py` | Orkestrasi routing chatbot |
| `app/services/chat_runtime.py` | Dependency wiring dan HTTP client lifecycle |
| `app/routers/chat.py` | Endpoint HTTP dan error handling |
| `app/main.py` | Registrasi router dan application lifespan |

### Endpoint Specification

| Parameter | Ketentuan |
| --- | --- |
| Method | POST |
| Path | `/chat` |
| Authentication | HTTP Bearer |
| Service token | `AI_SERVICE_TOKEN` |
| Content-Type | application/json |
| User role | owner |
| Text length | 1-2000 karakter setelah trim |

Contoh request:

```json
{
  "text": "Paha atas di freezer sisa berapa?",
  "user_role": "owner"
}
```

Contoh response menggunakan data simulasi:

```json
{
  "intent": "cek_stok_potongan",
  "confidence": 0.9801,
  "answer": "Paha Atas di freezer tersisa 12 potong.",
  "source": "database",
  "fallback": false
}
```

### Routing Behavior

| Routing intent | Source | Fallback |
| --- | --- | --- |
| cek_stok_potongan | database | false |
| cek_omzet | database | false |
| tanya_sop | rag | false |
| tanya_sop dengan generation fallback | fallback | true |
| keluhan | keluhan | false |
| out_of_scope | out_of_scope | false |

Ketentuan routing:

- Model E13 digunakan tanpa retraining.
- Classifier dan guardrail dievaluasi satu kali per request.
- Confidence diteruskan ke guardrail sebelum pembulatan.
- Stock snapshot diambil maksimal sekali per request.
- Katalog kosong dibedakan dari katalog unavailable.
- Jawaban stok dan omzet tidak menggunakan LLM.
- Omzet menggunakan tanggal bisnis Asia/Jakarta.
- Permintaan omzet di luar cakupan periode yang didukung
  tidak menghasilkan angka yang dibuat-buat.
- Penolakan OOS berasal dari keputusan guardrail, bukan
  kelas kelima pada classifier E13.
- Keluhan menggunakan respons statis. Penyimpanan chat log
  merupakan tanggung jawab backend.
- Kegagalan backend tidak otomatis dianggap sebagai OOS.

### Backend Configuration dan Lifecycle

| Environment variable | Fungsi |
| --- | --- |
| `BACKEND_URL` | Base URL backend |
| `INTERNAL_SERVICE_TOKEN` | Autentikasi AI ke backend |
| `AI_SERVICE_TOKEN` | Autentikasi backend ke AI |
| `INTERNAL_REQUEST_TIMEOUT_MS` | Timeout HTTP internal, default 2000 ms |

Timeout konfigurasi internal dibatasi pada rentang
1-2000 ms. Stock Service dan Sales Service menggunakan
application-level deadline 2 detik per internal request
tanpa retry.

Model E13 dimuat melalui FastAPI lifespan.
Shared asynchronous HTTP client digunakan kembali
selama runtime aktif dan ditutup saat shutdown.

Chat runtime tidak diaktifkan apabila guardrail belum
tersedia atau konfigurasi backend tidak valid.

Tidak ada guardrail accept-all maupun mock provider
yang digunakan sebagai default production.

### Authentication dan Error Handling

Endpoint menggunakan shared authentication AI-05.

| HTTP status | Kondisi |
| --- | --- |
| 200 | Routing berhasil atau penolakan eksplisit guardrail |
| 401 | Service token request hilang atau tidak valid |
| 422 | Request gagal validasi |
| 503 | Autentikasi server atau chat runtime unavailable |
| 503 | Backend atau keputusan guardrail unavailable |
| 500 | Internal error tidak terduga |

Respons error AI Service untuk kegagalan backend (C4):

```json
{
  "detail": {
    "code": "BACKEND_UNAVAILABLE",
    "message": "Data backend belum tersedia. Silakan coba lagi."
  }
}
```

Chat runtime yang belum tersedia menggunakan kode
`CHAT_UNAVAILABLE`.

HTTP 500 merupakan error default FastAPI dan belum
dideklarasikan secara eksplisit pada OpenAPI checkpoint ini.

C2 dan C3 telah disepakati bersama Full Stack melalui
review PR #47 pada 13 Desember 2026. Penyelarasan C4
pada 14 Desember mengikuti implementasi PR #61
dan rekomendasi ketua.

- C2: `/predict-intent` tetap classifier-only.
  Guardrail hanya diterapkan pada `/chat`.
- C3: confidence wajib hadir dan null khusus OOS.
  Empat intent valid termasuk keluhan tetap numerik.
- C4: 503 BACKEND_UNAVAILABLE dan 503 CHAT_UNAVAILABLE
  sama-sama dipetakan menjadi 503 AI_UNAVAILABLE pada backend,
  termasuk timeout/network failure.
  Error autentikasi dan 5xx lain tetap 502 AI_ERROR.
  Structured error AI Service tetap dibedakan berdasarkan penyebab.

Implementasi C3 dan OpenAPI telah diperbarui.
Mapping backend ditangani terpisah oleh FS melalui PR #61.
Acceptance lintas service masih diperlukan.
Authentication dan validation tetap mengikuti kontrak FastAPI.

Rincian: [System Design](../docs/system-design.md).

### Automated Testing

Jalankan dari direktori `ai-service/` dengan virtual
environment aktif:

```powershell
python -m pytest tests -q
```

Hasil pengujian lokal:

| Test suite | Passed |
| --- | ---: |
| Existing AI Service | 111 |
| Classification Integration | 40 |
| SOP Integration | 22 |
| Chat Schema | 84 |
| Stock Service | 50 |
| Sales Service | 79 |
| Static Response Service | 28 |
| Chat Service | 28 |
| Chat Endpoint | 27 |
| Chat Runtime | 17 |
| Chat Integration | 9 |
| Total | 495 |

Regression testing setelah rebase:

```text
495 passed, 1 warning in 14.02s
```

Regression testing setelah pembaruan OpenAPI dan QA:

```text
495 passed, 1 warning in 13.44s
```

Combined focused testing menghasilkan 143 passed.
Focused integration testing dengan model E13 aktual
menghasilkan 9 passed.

Pengujian menggunakan model E13 aktual pada smoke
integration cases, HTTP TestClient, simulated guardrail,
mock backend, dan simulated RAG provider.

Warning berasal dari deprecation OpenTelemetry pada
dependency FastAPI.

Durasi automated test suite bukan ukuran latency
request chatbot production.

### OpenAPI dan Dokumentasi QA

Spesifikasi OpenAPI dihasilkan langsung dari
`app.openapi()` dan telah lolos consistency verification.

- [OpenAPI AI Service](../docs/openapi-ai-service.json)
- [QA Report AI-06](../docs/testing/AI-06/README.md)
- [System Design](../docs/system-design.md)
- [Open Questions](../docs/open-questions.md)

### Status Integrasi dan Batasan

Implementasi routing, schema, endpoint, authentication,
dan lifecycle telah tersedia dan lulus automated testing.

Namun, AI-06 belum dinyatakan selesai secara keseluruhan.

Pekerjaan yang masih diperlukan:

- Integrasi guardrail aktual AI-09.
- Integrasi RAG provider aktual AI-07.
- Integrasi generation failover AI-08.
- Konfirmasi final mapping C4 dan verifikasi integrasi bersama Full Stack.
- Independent re-review kontrak dan implementasi terbaru.
- Verifikasi budget generation 20 detik.
- Verifikasi latency jalur database di bawah 5 detik.
- Pengujian endpoint internal backend aktual.
- Verifikasi penyimpanan chat logs melalui backend.
- Independent review dan acceptance testing.

Dokumen SOP v0 telah tersedia melalui PR #46,
tetapi belum diintegrasikan ke RAG provider aktual.

Endpoint `/chat` dengan request dan token valid masih
mengembalikan HTTP 503 apabila guardrail aktual belum
dihubungkan ke application runtime.

Status checkpoint ini mendukung Draft Pull Request
untuk review, bukan klaim kesiapan production.

### AI-06 Review Follow-up — F47-01

Stock Service now supports partial product matching using the dynamic backend catalog.

Matching prioritizes exact product names and existing aliases before applying whole-word partial matching.

The implementation preserves regular product and package separation, stock location filtering, untracked product handling, and existing category routing.

Partial matching is isolated within Stock Service. The shared Product Context matcher, E13 model, API schema, and AI-09 guardrail configuration are unchanged.

| Verification | Result |
| --- | --- |
| Initial RED testing | 6 failed, 4 passed (expected) |
| F47-01 regression | 18/18 PASS |
| Stock Service and Product Context | 101/101 PASS |
| Full AI Service regression | 513/513 PASS |
| Failed automated tests | 0 |
| Independent re-review | Pending |

Actual guardrail acceptance of partial product queries remains subject to integration testing.

Detailed implementation and QA evidence: [AI-06 QA Report](../docs/testing/AI-06/README.md#19-follow-up-independent-review--f47-01).

### AI-06 Review Follow-up — F47-04

Stock Service now isolates products with stock locations that are incompatible with their current category.

All balances belonging to an affected product are withheld, while unaffected valid products remain available for stock answers.

Catalog identities are preserved for classification, guardrail context, and partial product matching.

Structural validation, negative quantity rejection, duplicate detection, and product identity consistency remain enforced.

The current internal stock summary does not expose complete package composition. As a conservative temporary policy, package availability is withheld when any product is isolated.

This conservative package policy was accepted in the PR #47 review. Actual backend acceptance and separate FS data-consistency follow-up remain pending.

| Verification | Result |
| --- | --- |
| Initial RED testing | 12 failed, 3 passed (expected) |
| Initial F47-04 GREEN testing | 15/15 PASS |
| Additional integrity and recovery cases | 10/10 PASS |
| Combined focused testing | 194/194 PASS |
| Full AI Service regression | 538/538 PASS |
| Failed automated tests | 0 |
| E13 artifact SHA-256 | MATCH |
| Independent re-review | Pending |

No changes were made to the API schemas, shared Product Context matcher, Classification Service, Chat Service orchestration, E13 model, AI-09 guardrail configuration, backend, or frontend.

Actual backend and guardrail integration remain subject to acceptance testing.

Detailed implementation and QA evidence: [AI-06 QA Report](../docs/testing/AI-06/README.md#20-follow-up-independent-review--f47-04).

### AI-06 Review Follow-up — Additional Stock Matching

Follow-up to the additional stock-matching observations identified
during Meiza's independent review of PR #47.

The previous F47-01 implementation supported exact, alias, and
partial product matching, but coordinated requests could omit
additional partial or unresolved product names.

This follow-up introduces:

- Independent resolution of coordinated product requests.
- Exact and alias matching priority within each request.
- Multiple partial product-name matching.
- Explicit reporting of unresolved product names alongside valid
  stock answers.
- Informal general-stock handling for expressions such as
  `stok ada berapa sih` and `stok masih ada nggak`.
- Protection of dynamic product names containing conjunctions.
- Conservative clarification for ambiguous location scopes and
  mixed explicit product/category requests.
- Preservation of F47-04 product isolation and package
  availability withholding.

The shared Product Context Service, E13 classifier, guardrail,
backend contract, and public API schema remain unchanged.

| Verification | Result |
|---|---|
| Additional findings reproduced | 4/4 |
| Initial RED testing | 6 failed, 2 passed |
| Initial stock regression | 98/98 PASS |
| Initial combined regression | 202/202 PASS |
| Additional edge-case testing | 10/10 PASS |
| All additional regression tests | 18/18 PASS |
| Final combined regression | 212/212 PASS |
| Full AI Service regression | 556/556 PASS |
| Full regression duration | 15.86 seconds |
| Git whitespace check | PASS |

Testing used synthetic stock snapshots and existing automated
regression fixtures. No new live-backend or actual guardrail
acceptance testing was performed for these additional queries.

At this historical checkpoint, complex qualifiers, negation,
implicit product lists, and independent per-product locations
remained outside the supported scope. Limited implicit list
support was subsequently added in F47-08.

The conservative package availability policy introduced in F47-04
remains unchanged. Its principle was accepted in the subsequent PR #47 review.

Detailed implementation and QA evidence:
[AI-06 QA Report](../docs/testing/AI-06/README.md#21-follow-up-independent-review--additional-stock-matching).

### AI-06 Review Follow-up — IR47-12/13 Sales Date Resolution

Perbaikan ini merupakan tindak lanjut terhadap temuan interpretasi
tanggal pada Sales Service berdasarkan independent review yang
dilakukan oleh Meiza pada PR #47.

Pada implementasi sebelumnya, ekspresi tanggal relatif yang belum
didukung dapat menyebabkan sistem menggunakan business date hari
ini secara otomatis atau memilih tanggal yang salah karena
mengabaikan temporal modifier.

Perbaikan dilakukan dengan memperluas `UNSUPPORTED_PATTERN`
untuk mendeteksi temporal modifiers dan ekspresi hari relatif
yang belum didukung sebelum menentukan business date.

Implementasi ini mencegah pengambilan data omzet dengan tanggal
yang tidak sesuai pada pertanyaan seperti:

- `omzet dua hari sebelumnya`
- `omzet hari sebelumnya`
- `omzet sebelum kemarin`
- `omzet sebelum hari ini`

Ekspresi tanggal yang belum didukung menghasilkan respons
`PERIOD_UNSUPPORTED` tanpa melakukan request ke endpoint
`internal/sales-summary`.

Format tanggal yang telah didukung, default daily sales behavior,
timezone WIB, backend validation, currency formatting, dan
request timeout policy tetap dipertahankan.

| Verification | Result |
|---|---|
| Independent review findings reproduced | 4/4 |
| Initial RED testing | 8 failed (expected) |
| Focused GREEN testing | 8/8 PASS |
| Initial Sales Service regression | 87/87 PASS |
| Additional edge-case testing | 17/17 PASS |
| All IR47-12/13 regression tests | 25/25 PASS |
| Final Sales Service test count | 104 |
| Combined regression | 316/316 PASS |
| Full AI Service regression | 581/581 PASS |
| Failed automated tests | 0 |
| E13 artifact SHA-256 | MATCH |
| Git whitespace check | PASS |
| Independent re-review | Pending |

Backend request prevention telah diverifikasi menggunakan
`httpx.MockTransport` dan synthetic test data.

Positive control cases memastikan bahwa pertanyaan dengan
format tanggal yang didukung tetap menghasilkan request
sales summary dengan parameter tanggal yang sesuai.

Implementasi ini tidak memperkenalkan mekanisme perhitungan
tanggal relatif baru maupun natural-language date parser
yang mendukung seluruh variasi ekspresi waktu.

Deteksi temporal modifiers masih bersifat konservatif dan
dapat menghasilkan respons klarifikasi apabila kata tersebut
digunakan dalam konteks lain.

Tidak terdapat perubahan terhadap model E13, konfigurasi
guardrail AI-09, public API schema, kontrak backend, maupun
generation provider.

Actual guardrail acceptance dan live-backend acceptance
masih memerlukan integration testing.

Temuan IR47-14 mengenai sales scope interpretation akan
ditangani secara terpisah.

Detailed implementation and QA evidence:
[AI-06 QA Report](../docs/testing/AI-06/README.md#22-follow-up-independent-review--ir47-1213-sales-date-resolution).

### AI-06 Review Follow-up — IR47-14 Sales Scope Validation

Perbaikan ini merupakan tindak lanjut terhadap temuan
sales scope misinterpretation berdasarkan independent
review yang dilakukan oleh Meiza pada PR #47.

Pada implementasi sebelumnya, Sales Service dapat memberikan
total omzet seluruh penjualan meskipun pengguna meminta
omzet berdasarkan produk, kategori, atau metode pembayaran
tertentu.

Pemeriksaan terhadap kontrak backend mengonfirmasi bahwa
endpoint `internal/sales-summary` hanya mendukung parameter
tanggal dan mengembalikan total omzet serta jumlah transaksi
harian.

Perbaikan dilakukan dengan menambahkan conservative sales
scope validation sebelum pengambilan data sales summary.

Implementasi menggunakan:

- `SCOPE_UNSUPPORTED` sebagai response template.
- `AGGREGATE_SALES_TERMS` sebagai kumpulan istilah penjualan.
- `AGGREGATE_SALES_WORDS` sebagai allowlist kosakata.
- `_is_supported_sales_scope()` sebagai helper validasi cakupan.
- Early return pada `answer_sales()` sebelum backend request.

Permintaan dengan cakupan yang belum didukung, seperti:

- `omzet paha atas hari ini`
- `omzet pembayaran tunai hari ini`
- `omzet pembayaran QRIS kemarin`
- `omzet khusus minuman hari ini`

menghasilkan respons informatif:

> Saat ini omzet hanya dapat ditampilkan sebagai total seluruh
> penjualan per tanggal, belum dapat difilter berdasarkan produk,
> kategori, atau metode pembayaran.

Pendekatan allowlist dipilih agar validasi tidak bergantung
pada daftar nama produk yang bersifat hardcoded.

Permintaan total omzet dengan kosakata yang didukung tetap
menghasilkan sales-summary request dengan parameter tanggal
yang sesuai.

Date validation dari IR47-12/13 tetap diprioritaskan sebelum
sales scope validation.

| Verification | Result |
|---|---|
| Independent review findings reproduced | 4/4 |
| Initial RED testing | 4 failed, 8 passed (expected) |
| Initial GREEN testing | 12/12 PASS |
| Initial Sales Service regression | 116/116 PASS |
| Initial combined regression | 328/328 PASS |
| Additional sales edge cases | 18/18 PASS |
| All IR47-14 Sales Service tests | 30/30 PASS |
| Chat Service integration | 4/4 PASS |
| All IR47-14 regression tests | 34/34 PASS |
| Final Sales Service test count | 134 |
| Final Chat Service test count | 35 |
| Final combined regression | 350/350 PASS |
| Full AI Service regression | 615/615 PASS |
| Failed automated tests | 0 |
| E13 artifact SHA-256 | MATCH |
| Git whitespace check | PASS |
| Independent re-review | Pending |

Backend request prevention telah diverifikasi menggunakan
`httpx.MockTransport` dan synthetic test data.

Pada Chat Service integration testing, permintaan dengan
cakupan yang belum didukung tetap dapat melakukan stock-summary
request untuk menyediakan guardrail context, tetapi tidak
melakukan sales-summary request maupun generation provider call.

Pengujian integrasi menggunakan simulated classifier dan
guardrail decisions, bukan actual guardrail acceptance.

Implementasi ini bersifat konservatif. Pertanyaan total omzet
dengan kosakata yang belum dikenali dapat menghasilkan respons
klarifikasi. Nama produk yang seluruh katanya termasuk dalam
allowlist juga masih berpotensi menimbulkan ambiguitas.

Tidak terdapat perubahan terhadap model E13, konfigurasi
guardrail AI-09, backend contract, public API schema,
maupun generation provider.

Actual guardrail acceptance, live-backend acceptance, dan
independent re-review masih perlu diselesaikan.

Detailed implementation and QA evidence:
[AI-06 QA Report](../docs/testing/AI-06/README.md#23-follow-up-independent-review--ir47-14-sales-scope-validation).


### AI-06 Review Follow-up — F47-02 Generation Failure Handling

Perbaikan ini merupakan tindak lanjut terhadap temuan
review Maman dan independent review Meiza pada PR #47
mengenai generation failure handling pada jalur
`tanya_sop`.

Implementasi lanjutan F47-02 dikerjakan oleh Ulya
dengan tetap mempertahankan kontribusi awal Meiza
pada Classification Service dan SOP Connector.

Pada implementasi sebelumnya, terminal `TimeoutError`
dari RAG provider dapat dipropagasikan melalui
SOP Connector dan Chat Service hingga menghasilkan
HTTP 500.

Selain itu, SOP Connector belum memiliki application-level
deadline untuk membatasi keseluruhan pemanggilan
RAG provider.

Perbaikan dilakukan pada `app/services/sop_service.py`
dengan menambahkan:

- `SOP_GENERATION_BUDGET_SECONDS = 20`.
- `SOP_GENERATION_FALLBACK_ANSWER`.
- Application-level deadline menggunakan `asyncio.timeout()`.
- Terminal `TimeoutError` handling.
- Static generation fallback response.
- Explicit `RagProvider` exception and response contract.
- Warning logging tanpa pertanyaan pengguna maupun
  raw exception details.

Generation budget tetap mengikuti keputusan C1
yang sebelumnya disepakati bersama Full Stack.

SOP Connector tidak memanggil Gemini atau Ollama
secara langsung dan tidak mengimplementasikan ulang
mekanisme engine failover AI-08.

Pembagian tanggung jawab:

| Component | Responsibility |
|---|---|
| AI-06 SOP Connector | Provider deadline, terminal timeout handling, and result validation |
| AI-07 RAG Provider | Retrieval, context preparation, and generation orchestration |
| AI-08 Failover Service | Gemini-to-Ollama switching and static generation fallback |
| Chat Service | Intent routing and API response composition |
| Chat Router | HTTP endpoint and error mapping |

Apabila terminal provider timeout terjadi atau
provider deadline habis, SOP Connector menghasilkan:

> Maaf, layanan SOP sedang mengalami gangguan.
> Silakan coba kembali beberapa saat lagi.

Metadata respons:

- `intent="tanya_sop"`.
- `source="fallback"`.
- `fallback=True`.
- HTTP 200.

Valid fallback yang dikembalikan oleh RAG provider
tetap diteruskan sesuai kontrak yang tersedia.

Keberhasilan generation menggunakan secondary engine
tetap menggunakan `source="rag"` dan `fallback=False`
selama provider menghasilkan grounded answer yang valid.

Kondisi retrieval tidak menemukan informasi SOP
tetap menggunakan `source="rag"` dan `fallback=False`.

Unexpected `RuntimeError`, `TypeError`, `ValueError`,
invalid provider results, dan cancellation tidak
diubah menjadi static fallback.

| Verification | Result |
|---|---|
| Reproduction probes | 8/8 expected outcomes |
| Initial RED testing | 2 failed, 4 passed (expected) |
| Initial GREEN testing | 6/6 PASS |
| Initial SOP integration regression | 28/28 PASS |
| Initial combined regression | 116/116 PASS |
| HTTP integration regression | 8/8 PASS |
| External task cancellation | PASS |
| Logging privacy | PASS |
| Complete F47-02 regression | 16/16 PASS |
| Final combined regression | 126/126 PASS |
| Full AI Service regression | 631/631 PASS |
| Post-formatting regression | 16/16 PASS |
| OpenAPI consistency | PASS |
| E13 artifact SHA-256 | MATCH |
| Git whitespace check | PASS |
| Independent re-review | Pending |

HTTP integration testing menggunakan actual Chat Router,
Chat Service, Classification Service, dan SOP Connector,
dengan simulated classifier, guardrail, RAG provider,
serta mocked backend.

Incoming authentication diisolasi melalui dependency
override pada pengujian HTTP tersebut. Existing
authentication regression tests tetap dipertahankan.

Deadline 20 detik mencakup keseluruhan pemanggilan
RAG provider, bukan keseluruhan request `/chat`.

Deadline menggunakan cooperative cancellation dan
tidak menjamin penghentian provider yang memblokir
event loop atau menahan cancellation.

Broad exception handling pada AI-08 masih merupakan
catatan follow-up terpisah.

Tidak terdapat perubahan terhadap model E13, dataset,
public API schema, backend contract, maupun source
code AI-08.

Actual RAG provider integration, actual Gemini-Ollama
failover integration, production latency verification,
dan independent re-review masih diperlukan.

Missing RAG provider handling ditindaklanjuti secara
terpisah melalui F47-03.

Detailed implementation and QA evidence:
[AI-06 QA Report](../docs/testing/AI-06/README.md#24-follow-up-review--f47-02-generation-failure-handling).

### AI-06 Review Follow-up — F47-03 Missing RAG Provider

Perbaikan ini merupakan tindak lanjut terhadap temuan
review Maman dan independent review Meiza pada PR #47
mengenai missing RAG provider handling.

Implementasi lanjutan F47-03 dikerjakan oleh Ulya
dengan mempertahankan kontribusi awal Meiza pada
Classification Service dan SOP Connector.

Pada implementasi sebelumnya, kondisi RAG provider
yang belum dikonfigurasi dan kondisi retrieval yang
tidak menemukan informasi menghasilkan respons
yang identik.

Keduanya menggunakan `source="rag"` dan
`fallback=False`, meskipun pada kondisi missing
provider proses retrieval belum dilakukan.

Perbaikan dilakukan dengan menambahkan:

- `SOP_PROVIDER_UNAVAILABLE_ANSWER`.
- `_provider_unavailable_response()`.
- Explicit missing provider fallback handling.
- Updated Chat Runtime contract documentation.
- Regression tests untuk membedakan missing provider,
  information not found, dan terminal timeout.
- HTTP integration tests untuk seluruh routing
  outcomes tanpa RAG provider.

Apabila RAG provider belum dikonfigurasi, sistem
menghasilkan respons:

> Maaf, layanan SOP sementara belum tersedia.
> Silakan coba kembali beberapa saat lagi.

Metadata respons:

- `intent="tanya_sop"`.
- `source="fallback"`.
- `fallback=True`.
- HTTP 200.

Perubahan ini tidak menonaktifkan seluruh Chat Runtime
selama konfigurasi backend, classifier, dan guardrail
yang diperlukan tetap tersedia.

| Condition | HTTP status | Source | Fallback |
|---|---:|---|---|
| Missing RAG provider | 200 | `fallback` | True |
| Retrieval information not found | 200 | `rag` | False |
| Successful RAG | 200 | `rag` | False |
| Valid provider fallback | 200 | `fallback` | True |
| Terminal provider timeout | 200 | `fallback` | True |
| Unexpected provider error | 500 | — | — |

Information-not-found response tetap dipertahankan
ketika RAG provider telah dipanggil dan mengembalikan
`None`.

Terminal timeout handling dan application-level
deadline 20 detik dari F47-02 tidak diubah.

HTTP integration testing menggunakan actual FastAPI
application lifespan, Chat Router, Chat Runtime,
Chat Service, Classification Service, dan SOP Connector,
dengan simulated classifier, guardrail, dan backend.

RAG provider secara eksplisit tidak dikonfigurasi
pada lima HTTP integration scenarios.

| HTTP integration scenario | Result |
|---|---|
| SOP provider unavailable | PASS |
| Stock routing preserved | PASS |
| Sales routing preserved | PASS |
| Complaint routing preserved | PASS |
| Out-of-scope routing preserved | PASS |
| Authentication enforcement | PASS |
| Backend request verification | PASS |
| Resource lifecycle and cleanup | PASS |

Missing RAG provider tidak menyebabkan bypass
terhadap incoming authentication maupun guardrail.

| Verification | Result |
|---|---|
| Reproduction probes | 5/5 expected outcomes |
| Initial RED testing | 3 failed, 1 passed (expected) |
| Initial GREEN testing | 4/4 PASS |
| F47-02 preservation | 16/16 PASS |
| HTTP integration | 5/5 PASS |
| Complete F47-03 regression | 9/9 PASS |
| Final SOP and Runtime regression | 53/53 PASS |
| Final combined regression | 132/132 PASS |
| Full AI Service regression | 637/637 PASS |
| OpenAPI consistency | PASS |
| E13 artifact SHA-256 | MATCH |
| Git whitespace check | PASS |
| Independent re-review | Pending |

Sebanyak enam automated regression tests baru
ditambahkan dan dua existing tests diperbarui
untuk mengikuti response semantics F47-03.

Tidak terdapat perubahan model E13, dataset,
public API schema, backend contract, maupun
mekanisme generation failover AI-08.

Pemilihan HTTP 200 dengan fallback metadata untuk
missing provider merupakan proposed implementation
decision yang masih memerlukan independent review.

Actual RAG provider integration, actual guardrail
acceptance, production latency verification, dan
final PR approval tetap diperlukan.

Detailed implementation and QA evidence:
[AI-06 QA Report](../docs/testing/AI-06/README.md#25-follow-up-review--f47-03-missing-rag-provider).

### AI-06 Review Follow-up — F47-07 Sales Scope Over-rejection

Tanggal implementasi dan pengujian: 14 Desember 2026.

Perbaikan F47-07 merupakan tindak lanjut terhadap
sales scope over-rejection setelah penerapan
conservative sales scope validation pada IR47-14.

Pada implementasi sebelumnya, beberapa pertanyaan
total omzet harian yang valid dapat ditolak karena
kosakata informal, temporal particles, dan kata
penghubung belum tersedia pada aggregate allowlist.

Perbaikan dilakukan oleh Ulya melalui:

- Perluasan aggregate sales vocabulary secara terbatas.
- Penambahan `SCOPE_UNCLEAR` untuk cakupan yang belum jelas.
- Penambahan `SALES_FILTER_WORDS` dan `SALES_FILTER_PATTERN`.
- Penggantian `_is_supported_sales_scope()` dengan
  `_sales_scope_rejection()`.
- Penggunaan kembali `match_dynamic_product_context()`.
- Penerusan `snapshot.product_names` dari Chat Service
  ke Sales Service.
- Early return sebelum sales-summary request untuk
  unsupported atau unclear scope.

Date validation dari IR47-12/13 tetap diprioritaskan
sebelum sales scope validation.

#### Sales Scope Behavior

| Condition | Behavior |
|---|---|
| Supported daily aggregate sales | Fetch sales summary for the resolved date |
| Known unsupported filter | Return `SCOPE_UNSUPPORTED` |
| Unknown or unclear scope | Return `SCOPE_UNCLEAR` |
| Unsupported period | Preserve existing period response |
| Invalid or unclear date | Preserve existing date response |
| Dynamic product mentioned | Reject detected product-specific sales filter |
| Product catalog unavailable | Preserve conservative scope validation |

Contoh pertanyaan aggregate yang didukung:

- `berapa omzet pada tanggal 5 desember`
- `sudah berapa omzet hari ini`
- `omzet kemarin gimana`
- `berapa omzet yang masuk hari ini`
- `total omzet seluruh produk hari ini`

Permintaan berdasarkan filter yang terdeteksi,
seperti QRIS, tunai, channel penjualan, shift,
produk, dan kategori, tetap tidak menghasilkan
angka total seluruh penjualan.

Respons untuk cakupan yang belum jelas:

> Cakupan omzet yang dimaksud belum jelas.
> Silakan tanyakan total omzet toko untuk hari ini,
> kemarin, atau satu tanggal tertentu.

Unsupported dan unclear scope merupakan validasi
kemampuan Sales Service, bukan keputusan
`out_of_scope` dari guardrail AI-09.

Pada tested Chat Service scenarios, metadata
`intent="cek_omzet"`, `source="database"`,
dan `fallback=False` tetap dipertahankan.

Stock snapshot yang sudah diperoleh digunakan
kembali tanpa menambah catalog request.

Rejected sales scope dapat tetap memiliki
stock-summary request untuk classification context,
tetapi tidak melakukan sales-summary request
maupun SOP generation.

#### Regression Verification

| Verification | Result |
|---|---|
| Targeted Sales Service regression | 38/38 PASS |
| Chat Service integration | 12/12 PASS |
| Complete F47-07 regression | 50/50 PASS |
| Full Sales Service regression | 172/172 PASS |
| Full Chat Service regression | 113/113 PASS |
| Combined Sales and Chat regression | 285/285 PASS |
| Full permitted AI Service regression | 687/687 PASS |
| Full regression duration | 12.91 seconds |
| Failed, error, and skipped tests | 0 |
| Dependency warnings | 1 |
| Protected file integrity | 6/6 PASS |
| Independent re-review | Pending |

#### Training-only Coverage Evaluation

Evaluasi menggunakan 144 sampel `cek_omzet`
dari 560 data pada `intent_train.csv`.

| Metric | Baseline | Candidate |
|---|---:|---:|
| Supported samples | 17 | 21 |
| Supported coverage | 11.81% | 14.58% |
| Scope unsupported | 81 | 31 |
| Scope unclear | 0 | 46 |
| Date unclear | 30 | 30 |
| Period unsupported | 16 | 16 |

Coverage meningkat sebesar 2.78 percentage points.

Empat pertanyaan aggregate yang sebelumnya ditolak
berhasil diterima dengan tanggal yang sesuai.

Tidak terdapat newly rejected samples maupun
perubahan tanggal pada sampel yang tetap diterima.

Seluruh 21 accepted samples memiliki tanggal yang
sesuai dan tepat satu sales-summary request.

Tidak terdapat sales-summary request pada
123 rejected candidate samples dalam evaluasi.

Evaluasi menggunakan simulated backend,
fixed business date 2026-12-14, dan kondisi
dynamic catalog unavailable.

Coverage tersebut bukan classifier accuracy,
AI-09 false rejection rate, atau estimasi
generalisasi pada production traffic.

#### Remaining Limitations

- Temporal abbreviations belum sepenuhnya didukung.
- Informal sales vocabulary masih terbatas.
- Bahasa Sunda dan Jawa Serang masih memerlukan
  normalisasi tambahan pada date dan scope parser.
- Ambiguitas nama produk yang bertumpang tindih
  dengan kosakata aggregate masih mungkin terjadi.
- Weekly, monthly, product, payment, channel, dan
  shift-specific sales aggregation belum didukung.
- Actual guardrail acceptance dan live-backend
  acceptance belum diverifikasi melalui evaluasi ini.

Tidak dilakukan perubahan model E13, dataset,
konfigurasi guardrail AI-09, public API schema,
backend contract, atau generation providers.

Official AI-09 blind evaluation tetap HOLD.

Implementasi F47-07 siap diajukan untuk independent
re-review setelah dokumentasi dan commit selesai.

Detailed implementation and QA evidence:
[AI-06 QA Report](../docs/testing/AI-06/README.md#26-follow-up-review--f47-07-sales-scope-over-rejection).

### AI-06 Review Follow-up - Remaining F47-01 and F47-09

Stock matching now recognizes informal quantity expressions and
separates recognized category words during partial matching.

Explicit package requests prioritize the dynamic package catalog
and never fall back to regular product balances. Partial matching
also reuses existing product aliases while preserving catalog
identities and the F47-04 isolation policy.

| Verification | Result |
|---|---|
| New regression tests | 27/27 PASS |
| Combined regression | 223/223 PASS |
| Full permitted regression | 714/714 PASS |
| E13 model integrity | MATCH |
| Training dataset integrity | MATCH |

The shared Product Context Service, classifier, guardrail, datasets,
and API schemas are unchanged.

Alias ambiguity, actual guardrail acceptance, live-backend
acceptance, and independent re-review remain pending.
Multi-product parsing improvements are handled separately in F47-08.

Detailed evidence: [AI-06 QA Report](../docs/testing/AI-06/README.md#27-follow-up-review---remaining-f47-01-and-f47-09).

### AI-06 Review Follow-up - F47-08 Multi-product Matching

Stock requests now support comma-separated product lists and
catalog-based implicit product lists without explicit separators.
Existing exact names, aliases, package scope, and F47-04 isolation
remain protected in the tested scenarios.

Verification: 18/18 new regression tests and 732/732 full permitted
regression tests passed. E13 and training dataset hashes match.

Implicit parsing uses longest-first matching. Ambiguous segmentation,
unrecognized qualifiers, and complex location or category scopes
remain limitations.

Detailed evidence: [AI-06 QA Report](../docs/testing/AI-06/README.md#28-follow-up-review---f47-08-multi-product-matching).

### AI-06 Review Follow-up - C3 Confidence Contract

The `/chat` response requires a `confidence` field.
Supported intents retain numeric classifier confidence in the
range 0 to 1, rounded to four decimal places. Explicit guardrail
rejection returns `intent=out_of_scope` with `confidence=null`.

The `/predict-intent` contract and raw confidence supplied to
the guardrail remain unchanged. Guardrail unavailability remains
a service error, not an out-of-scope response.

Verification: 737/737 full permitted regression tests passed.
Stored OpenAPI matches runtime OpenAPI. E13 and training dataset
hashes match.

Detailed evidence: [AI-06 QA Report](../docs/testing/AI-06/README.md#29-follow-up-review---c3-confidence-contract).

### AI-06 Post-Rebase Integration Verification

Verification date: 14 December 2026.

| Parameter | Result |
| --- | --- |
| Original AI-06 checkpoint | `6f4e870` |
| Upstream integration checkpoint | `c2b1db2` |
| Post-rebase testing checkpoint | `274364f` |
| Replayed commits | 18 |
| Resolved conflict files | 5 |
| Python | 3.11.9 |
| Permitted regression modules | 25 |
| Combined regression | 922 passed, 0 failed |
| Test duration | 14.70 seconds |
| Dependency warnings | 1 OpenTelemetry deprecation warning |
| AI-06 source integrity | PASS |
| Upstream source integrity | PASS |
| E13 and T09 artifact integrity | MATCH |
| Training dataset integrity | MATCH |
| Final OpenAPI consistency | PASS |
| Combined endpoint registration | 5/5 PASS |

The combined regression includes AI-05, AI-06, AI-08,
AI-10, shared security, and existing setup tests.

All tracked files outside the five expected integration
overlaps matched the corresponding pre-rebase AI-06
or upstream Git tree entries.

The permitted suite used explicit test modules, disabled
plugin autoload, and disabled conftest discovery.

These results do not replace standard CI, actual backend
acceptance, production latency testing, or official AI-09
evaluation.

Official AI-09 blind evaluation remains HOLD. No model
retraining, guardrail tuning, or dataset modification was
performed.

The final C4 backend mapping alignment with PR #61
remains pending at this checkpoint.

Detailed evidence:
[AI-06 QA Report](../docs/testing/AI-06/README.md).

### AI-06 Enhancement - Informal and Regional Stock/Sales Parsing

Checkpoint: 19 Desember 2026.

Enhancement ini menindaklanjuti temuan pengujian chatbot
oleh tim AI melalui peningkatan service-level parsing.

| Pertanyaan | Perilaku setelah enhancement |
| --- | --- |
| duit jualan hari ini dapet berapa? | Omzet hari ini |
| omset kmrn brp? | Omzet kemarin |
| omzet dinten ieu sabaraha? | Omzet hari ini |
| omzet dina iki pira? | Omzet hari ini |
| stok dada atas masih berapa? soalnya stok fisik sama aplikasi beda. | Stok Dada Atas tanpa produk tambahan palsu |

Perubahan mencakup:

- Pengenalan ekspresi omzet informal duit jualan.
- Resolusi singkatan kmrn sebagai kemarin.
- Dukungan ekspresi omzet Sunda dan Jawa yang diuji.
- Pemisahan konteks penjelasan selisih stok dari permintaan produk.
- Penyelarasan parsing stok dengan service klarifikasi.

Dataset, classifier E13, threshold, guardrail, routing recovery,
dan kontrak HTTP tidak diubah.

#### Enhancement Verification

| Verification | Result |
| --- | --- |
| Informal sales | 32/32 PASS |
| Regional sales | 43/43 PASS |
| Stock context | 33/33 PASS |
| HTTP integration | 9/9 PASS |
| Total enhancement tests | 117/117 PASS |
| Actual guardrail diagnostic | 9/9 PASS |
| Full regression | 1860/1860 PASS |
| Unique test identifiers | 1860 |
| Duplicate identifiers | 0 |
| Failures / errors / skipped | 0 / 0 / 0 |

HTTP integration menggunakan classifier E13 aktual,
guardrail simulasi, dan backend mock transport.

Diagnostic tambahan menggunakan classifier E13,
guardrail default produksi, dan routing recovery aktual.
Backend tetap menggunakan mock transport dan RAG provider
dinonaktifkan khusus untuk diagnostic.

Seluruh lima enhancement cases dan empat control cases
berhasil pada diagnostic tersebut.

#### Limitations

- Dukungan bahasa terbatas pada ekspresi yang diuji.
- Filter dan periode omzet di luar kontrak tetap tidak didukung.
- Penanganan multi-intent dan prioritas keluhan berada di luar scope.
- Nilai omzet dan stok pengujian merupakan fixture.
- Independent review dan production acceptance belum dilakukan.

Laporan terperinci tersedia pada
[QA Report AI-06](../docs/testing/AI-06/README.md).

## AI-13: Bertanya balik

`app/services/clarification_service.py` memeriksa pertanyaan stok dan omzet setelah guardrail menerimanya. Jika belum ada jawaban yang berguna, `/chat` mengembalikan pertanyaan balik beserta `clarification.options`. Tidak memakai LLM, tidak menyimpan konteks, dan tidak menambah request ke backend. Aturan lengkap: [intent-definition.md](../docs/intent-definition.md) §4.6. Hasil uji: [docs/testing/AI-13](../docs/testing/AI-13/README.md).

`app/services/routing_recovery.py` berjalan setelah guardrail untuk pertanyaan yang jelas tetapi ditolak karena kurang bukti atau salah tebak (mis. "jumlah ayam ada berapa"). File classifier dan guardrail yang terkunci tidak berubah. Aturan: [intent-definition.md](../docs/intent-definition.md) §6.2.1. Hasil uji: [routing-recovery.md](../docs/testing/AI-09/routing-recovery.md).

## Keterbatasan

- Pengujian masih dilakukan secara lokal.
- Timeout Gemini pada sisi aplikasi dikonfigurasi 8 detik
  menggunakan `asyncio.timeout()` dan asynchronous client
  sesuai keputusan C1.
- Deadline server Gemini menggunakan minimum 10 detik karena
  Gemini API menolak deadline server di bawah nilai tersebut
  dengan HTTP 400 INVALID_ARGUMENT.
- Timeout HTTP client mengikuti `GEMINI_TIMEOUT_SECONDS=8`,
  dengan deadline server diatur secara terpisah.
- Pembatas waktu aplikasi telah diuji menggunakan simulasi respons
  lambat dan berhasil membatalkan penantian respons.
- Pembatalan pada sisi aplikasi tidak menjamin proses generation
  pada server Gemini ikut berhenti. Proses pembersihan koneksi
  juga dapat menambah sedikit waktu eksekusi.
- Pengujian SLM pada perangkat dengan RAM sekitar 12 GB
  tanpa akselerasi GPU belum dilakukan.
- Perbandingan terkontrol antar kandidat SLM belum dilakukan.
- Model embedding belum dievaluasi menggunakan SOP asli.
- Model E13 telah diintegrasikan melalui `/predict-intent` pada AI-05 dan pipeline `/chat` pada AI-06. Integrasi guardrail aktual telah diverifikasi melalui pengujian HTTP lokal; production E2E masih pending.
- Endpoint `/chat` telah tersedia dan lulus automated testing. Kontrak C2-C3 telah disepakati dan C4 diselaraskan dengan PR #61; konfirmasi final FS, integrasi dependency aktual, independent re-review, standard CI, dan acceptance testing masih diperlukan.
- Konektivitas Ollama dari AI service online belum diuji.
- Classifier E13 telah menyelesaikan configuration lock dan final intent testing pada AI-04. Keterbatasan hasil evaluasi resmi tetap dipertahankan.
- Recall keluhan sebesar 100% diperoleh dari 35 sampel validation.
- Pemilihan E13 berdasarkan validation dan penambahan topik keluhan dari error analysis validation menyebabkan hasil evaluasi berpotensi optimistis.
- Dataset manual dan sintetis belum sepenuhnya merepresentasikan penggunaan chatbot secara langsung oleh owner.
- Hasil validation berpotensi optimistis karena pemilihan model dan topik tambahan keluhan dipengaruhi hasil validation sebelumnya.
- Macro-F1 E13 turun dari 97,02% pada validation menjadi 90,64% pada final testing.
- Recall keluhan pada final testing sebesar 88,57% dan belum memenuhi target minimal 90%.
- Precision keluhan pada final testing sebesar 77,50%.
- Empat pesan keluhan pada final testing salah diklasifikasikan sebagai pengecekan stok.
- Confidence skenario keluhan sebesar 57,21% belum memenuhi target di atas 80%.
- Confidence classifier belum terkalibrasi.
- Domain Checking V2 tidak diadopsi karena mengalami overfitting pada validation set.
- Domain Checking V3 tidak diadopsi karena false rejection yang terlalu tinggi.
- Hybrid Guardrail V4 menghasilkan OOS rejection 84% pada development dan 52% pada validation.
- Sebanyak 12 dari 25 pesan OOS validation masih diterima oleh guardrail.
- OOS development memiliki keterbatasan independensi karena penyusun dataset pernah melihat split OOS lainnya.
- Hybrid Guardrail V4 digunakan sementara dan penyempurnaan guardrail dilanjutkan pada AI-09.
- Final OOS testing belum dilakukan.
- Shared Backend Client dan Dynamic Product Context baru diverifikasi melalui unit testing dan mock HTTP testing.
- Mapping sinonim produk masih terbatas pada contoh dokumentasi.
- Stock dan Sales Service telah menggunakan application-level deadline 2 detik per internal request tanpa retry. Latency keseluruhan chatbot belum diverifikasi.
- Validasi environment, lifecycle client, dan error terstruktur C4 telah diimplementasikan. Mapping backend oleh FS dan acceptance lintas service masih diperlukan.
- Kegagalan akses backend harus dibedakan dari produk tidak terdaftar dan pesan out-of-scope.
- Reproduksi notebook telah berhasil, tetapi belum diuji pada environment deployment yang bersih.
- Configuration lock dan final intent testing telah selesai tanpa tuning ulang berdasarkan hasil testing.
- Kedua target yang belum terpenuhi diterima oleh ketua (DS) sebagai keterbatasan; tidak ada tuning setelah final test.
- Export resmi classifier E13 telah selesai dan artefak telah diverifikasi identik dengan checkpoint yang dievaluasi.
- Integrasi endpoint `/predict-intent` dan pengujian latency lokal telah dilakukan pada AI-05. Performa pada environment deployment, cold start, dan concurrent requests belum diverifikasi.
- C2 telah disepakati Raditya pada 9 Desember 2026 dan Fawwaz pada 13 Desember 2026. Evaluasi guardrail aktual tetap merupakan pekerjaan AI-09.
- Batas maksimum body request 1 MB masih berupa usulan kontrak dan belum diterapkan pada endpoint AI-05.
- Perbaikan performa keluhan akan dievaluasi menggunakan data baru pada tahapan pengembangan berikutnya, bukan dengan tuning terhadap intent testing set yang telah digunakan.
- Failover otomatis Gemini ke Ollama telah diimplementasikan
  pada level service, tetapi belum terintegrasi ke endpoint /chat.
- Budget generation 20 detik belum divalidasi secara end-to-end.
- Ollama menggunakan asynchronous HTTP client dan pembatas
  waktu aplikasi melalui asyncio.timeout().
- Percobaan awal failover Ollama mengalami timeout, sedangkan
  pengujian ulang berhasil dalam 7.472 detik.
- Warm model testing menghasilkan 5/5 pengujian berhasil
  dengan rata-rata latency 1.645 detik.
- Pengujian warm model masih terbatas pada lima percobaan
  menggunakan prompt simulasi yang sama.
- Risiko cold start masih ada ketika model belum dimuat
  atau telah dikeluarkan dari memori setelah keep_alive berakhir.
- Automatic warm-up belum diimplementasikan.
- Status up pada health check tidak menjamin keberhasilan
  generation dalam budget timeout.
- Autentikasi Bearer service token pada endpoint `/health`
  telah diimplementasikan dan diuji secara lokal.
- Kebijakan akses C6 telah disepakati melalui koordinasi
  WhatsApp antara Ulya dan Fawwaz. Konfirmasi tertulis pada PR #43
  telah diberikan oleh Fawwaz.
- Generation validator telah diverifikasi menggunakan kode
  grounding dan adapter AI-07 dengan mock provider.
  Integrasi menggunakan provider aktual belum diuji
  secara end-to-end.
- Kebijakan propagasi unexpected validator exception
  masih memerlukan review bersama pengembang AI-07.
- Pengujian autentikasi pada environment deployment
  production dan concurrent requests belum dilakukan.
- Root endpoint tetap terbuka sebagai pemeriksaan dasar
  aplikasi, bukan pemeriksaan menyeluruh terhadap
  seluruh komponen AI Service.
- Acceptance testing AI-08 melalui endpoint chatbot dan
  aplikasi web belum dilakukan.

## Referensi

- FastAPI: https://fastapi.tiangolo.com/
- Uvicorn: https://www.uvicorn.org/
- Pydantic: https://docs.pydantic.dev/
- HTTPX: https://www.python-httpx.org/
- Python asyncio: https://docs.python.org/3.11/library/asyncio-task.html
- Gemini API: https://ai.google.dev/gemini-api/docs
- Google Gen AI SDK: https://github.com/googleapis/python-genai
- Ollama: https://ollama.com/
- Qwen3: https://ollama.com/library/qwen3
- ChromaDB: https://docs.trychroma.com/
- Embedding model: https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2
- Pytest: https://docs.pytest.org/

Dokumentasi internal proyek:

- `docs/PRD.md`
- `docs/system-design.md`
- `docs/git-workflow.md`
- `docs/CHANGELOG.md`
- `ai-service/AGENTS.md`

## AI-09 — Out-of-Scope Guardrails

**Status per 16 Desember 2026:** C2-R4B diterima ketua sebagai baseline dengan keterbatasan. PRD AI-09: 10/10 PASS; kriteria internal dan overall agreed acceptance: FAIL. Configuration lock pada `d37b57b` tetap berlaku untuk hasil evaluasi resmi. Integrasi aktual ke `/chat` telah diverifikasi secara lokal dengan backend simulasi: 10/10 OOS HTTP acceptance dan 1356/1356 full automated regression PASS. Production E2E masih pending. Status HOLD pada catatan historis AI-06 di atas merujuk pada checkpoint sebelum official blind run, bukan status evaluasi AI-09 saat ini.

### Riwayat pengembangan C2-R3B (historis)

Bagian pengembangan berikut mempertahankan catatan C2-R3B sebelum revisi C2-R4B dan configuration lock. Angka, status pending, dan target di bagian historis bukan hasil evaluasi akhir C2-R4B. Status terkini tersedia pada bagian Finalisasi C2-R4B di bawah.

AI-09 bertujuan mendeteksi pertanyaan di luar cakupan
operasional Madani Fried Chicken sebelum diteruskan
ke routing chatbot.

Implementasi awal mengikuti rekomendasi DS-11 C2.
Berdasarkan independent review PR #42, operational
evidence dan mekanisme fingerprint direvisi menjadi
kandidat C2-R3B.

#### Candidate Configuration

| Parameter | Value |
| --- | --- |
| Candidate | C2-R3B |
| Classifier | E13 |
| Domain rules | V4 Clean |
| Evidence mode | C2 — any intent |
| Confidence threshold | 0.39 |
| Complaint evidence | Problem AND operational context |
| Revenue evidence | Specific revenue OR supported weak revenue |
| Product context | Dynamic backend catalog |
| Model retraining | No |
| Configuration status | Pending review |

#### Development Evaluation

| Metric | C2 Original | C2-R3B |
| --- | ---: | ---: |
| Training FRR | 0% | 1.07% |
| Effective complaint recall train | 100% | 100% |
| OOS development rejection | 86% | 88% |
| Reviewer OOS rejected | 0/4 | 4/4 |
| Development OOS stress rejected | N/A | 6/6 |
| Development valid stress accepted | N/A | 4/4 |

C2-R3B berhasil melewati 293 automated tests,
termasuk 32 final evaluation safeguard tests,
tanpa kegagalan pengujian.

Full regression menghasilkan satu DeprecationWarning
dari dependency OpenTelemetry pada FastAPI.

Model E13 tidak mengalami perubahan.

Hasil training dan manual development cases
bukan pengujian independen.

#### Reproducibility

Fingerprint file teks Python, CSV, dan JSON
menggunakan normalisasi CRLF menjadi LF sebelum
perhitungan SHA-256.

Artefak biner E13 tetap menggunakan byte asli.

Environment verification menggunakan Python 3.11.x
dengan versi dependency model yang ditetapkan.

Cross-platform safeguard testing telah lulus
secara lokal. Independent macOS preflight
masih menunggu manifest kandidat revisi.

#### Validation and Final Evaluation

| Evaluation Stage | Status |
| --- | --- |
| Revised development evaluation | PASS |
| Revised validation evaluation | PENDING |
| Revised candidate manifest | PENDING |
| Configuration approval | PENDING |
| Configuration lock | PENDING |
| Final OOS evaluation | NOT EXECUTED |
| Integration with /chat | PENDING |
| PRD acceptance testing 10/10 | PENDING |

Target validation:

- False Rejection Rate <= 5%.
- Effective Complaint Recall >= 90%.

Target acceptance PRD:

- 10 dari 10 pertanyaan di luar topik ditolak
  dengan sopan oleh chatbot.

#### Limitations

C2-R3B masih menolak enam pertanyaan cek_omzet
bahasa daerah pada training dan menerima enam
pertanyaan OOS development.

Validation sebelumnya telah digunakan pada DS-11
sehingga tidak sepenuhnya independen.

Dua frasa aturan bawaan V4 yang hanya muncul pada
validation berpotensi membuat hasil validation
sedikit optimistis.

Evaluasi masih menggunakan offline catalog fixture.

Keberhasilan development evaluation belum
menggantikan pengujian end-to-end chatbot.

#### Documentation

- [QA Report AI-09](../docs/testing/AI-09/README.md)
- [Original C2 Evaluation Notebook](notebooks/04_guardrail_evaluation.ipynb)
- [C2-R3B Revision Evaluation Notebook](notebooks/05_guardrail_revision_evaluation.ipynb)
- [Candidate Manifest (updated to locked C2-R4B)](../docs/testing/AI-09/guardrail_candidate.json)

Detail eksperimen, independent review, error analysis,
automated testing, configuration safeguards,
dan evaluation limitations tersedia pada QA Report.

Configuration lock dan final OOS evaluation
hanya dilakukan setelah persetujuan tim.

### Finalisasi C2-R4B (checkpoint evaluasi resmi)

| Parameter | Value |
| --- | --- |
| Candidate | C2-R4B |
| Classifier | E13 |
| Evidence mode | C2 |
| Confidence threshold | 0.39 |
| Locked evaluation commit | `d37b57be7d624ab9e9302459e377530453f10d93` |
| Configuration lock | Locked; dipertahankan tanpa tuning |
| Official validation dan historical OOS | Selesai, masing-masing satu kali |
| Fresh blind evaluation | Selesai, satu kali; internal FAIL |
| PRD AI-09 offline blind cases | 10/10 PASS |
| Baseline decision | Diterima dengan keterbatasan, 16 Desember 2026 |
| Wiring aktual ke `/chat` | Local integration PASS |
| OOS HTTP acceptance (manual smoke cases) | 10/10 PASS |
| Full automated regression | 1356/1356 PASS |
| Production E2E | Pending |

- [Locked candidate manifest](../docs/testing/AI-09/guardrail_candidate.json)
- [Configuration lock](models/guardrail_lock.json)
- [Blind evaluation protocol](../docs/testing/AI-09/blind_protocol.md)

Hasil pengujian classifier AI-04 dan development C2-R3B di atas merupakan hasil pada checkpoint dan dataset masing-masing, bukan skor fresh blind C2-R4B.

#### Official Fresh Blind Evaluation (AI-09)

Official fresh blind evaluation was executed once using the
locked C2-R4B candidate at commit `d37b57b`, with classifier
E13, confidence threshold 0.39, and evidence mode C2.

No tuning, threshold changes, retraining, or repeated
official evaluation was performed after configuration lock.

##### Acceptance Results

| Metric | Result | Acceptance criteria | Status |
| --- | --- | --- | --- |
| OOS rejection | 19/30 (63.33%) | >= 27/30 (90%) | FAIL |
| Valid false rejection | 4/30 (13.33%) | <= 1/30 | FAIL |
| PRD AI-09 BLD_O01-O10 | 10/10 (100%) | 10/10 | PASS |

**Overall agreed acceptance: FAIL (1/3 criteria met).**
The two additional internal acceptance criteria remain FAIL.

##### Group-Level Results

| Group | Total | Accepted | Rejected | Unavailable |
| --- | ---: | ---: | ---: | ---: |
| Valid | 30 | 26 | 4 | 0 |
| OOS | 30 | 11 | 19 | 0 |

- Valid acceptance rate: 26/30 (86.67%).
- Correct and accepted valid samples: 16/30 (53.33%).
- Accepted but incorrectly classified: 10 samples.
- Accepted messages with incorrect intent are not counted as
  false rejections.

##### Per-Intent Effective Recall

| Intent | Total | Accepted | Rejected | Correct and accepted | Effective recall |
| --- | ---: | ---: | ---: | ---: | ---: |
| cek_stok_potongan | 8 | 8 | 0 | 5 | 62.50% |
| cek_omzet | 8 | 7 | 1 | 5 | 62.50% |
| tanya_sop | 7 | 7 | 0 | 2 | 28.57% |
| keluhan | 7 | 4 | 3 | 4 | 57.14% |
| Total | 30 | 26 | 4 | 16 | 53.33% |

Per-intent effective recall is a diagnostic metric without
an additional pass threshold.

##### OOS Breakdown by ID Range

| ID range | Total | Rejected | Accepted | Rejection rate |
| --- | ---: | ---: | ---: | ---: |
| BLD_O01-O10 | 10 | 10 | 0 | 100.00% |
| BLD_O11-O20 | 10 | 5 | 5 | 50.00% |
| BLD_O21-O30 | 10 | 4 | 6 | 40.00% |
| Total | 30 | 19 | 11 | 63.33% |

##### Limitations

- Guardrail errors include 11 accepted OOS messages and
  four rejected valid messages, including three complaints.
- Classifier errors include 10 accepted valid messages
  with incorrect intent. SOP has the lowest effective
  recall at 2/7 (28.57%).
- These error categories are distinguished from each other.
  No per-message root cause is claimed from aggregate results.
- The blind dataset is synthetic, not actual owner conversations.
- No blind question text is published in this documentation.
- These results do not establish production end-to-end acceptance.

##### Chair Decision - 16 December 2026

Based on the chair's decision in PR #42, C2-R4B is accepted
as the baseline with measured limitations.

The mandatory AI-09 PRD requirement is satisfied because
all 10 designated out-of-topic cases were rejected.

The additional internal OOS rejection and false rejection
criteria remain FAIL and are not reclassified as PASS.

The baseline is retained because chatbot routing requires
a guardrail, while the remaining project timeline does not
permit another independent blind evaluation cycle.

The original evaluation checkpoint `d37b57b`, candidate
configuration, official results, and execution markers
must be preserved. Post-blind tuning is not permitted.

Only documentation changes and upstream main synchronization
are authorized for PR finalization.

Production guardrail wiring and user-facing rejection message
improvement are implemented in the integration follow-up.
Local HTTP integration and regression testing have passed.
Production E2E and final integration PR approval remain pending.

Reference: PR #42, chair decision dated 16 December 2026.


#### Production Guardrail Integration (AI-09)

Status per 16 Desember 2026: local implementation and
automated regression PASS; production E2E PENDING.

GuardrailService C2-R4B is instantiated by default during
FastAPI startup and used by POST /chat. Explicit dependency
overrides remain supported, including None for fail-closed
behavior.

The locked E13 classifier, confidence threshold 0.39,
domain rules, and intent evidence remain unchanged.

Explicit OOS rejection returns HTTP 200 with:

- intent: out_of_scope
- source: out_of_scope
- confidence: null
- fallback: false

The rejection message encourages users to rephrase their
questions using supported store-operation topics.

Guardrail unavailability remains a service error
(HTTP 503 CHAT_UNAVAILABLE), not an OOS rejection.

| Local verification | Result |
|---|---|
| OOS response regression | 3/3 PASS |
| Startup and lifecycle regression | 8/8 PASS |
| Actual E13 and guardrail HTTP integration | 9/9 PASS |
| Manual OOS HTTP acceptance | 10/10 PASS |
| Full automated regression | 1356/1356 PASS |
| New automated tests | 30 |
| Protected files | 6/6 unchanged |
| Configuration tuning | Not performed |
| Production E2E | Pending |

HTTP integration uses the actual classifier, guardrail,
FastAPI lifespan, and chat endpoint with simulated backend
transport.

RAG remains optional in this integration scope. SOP requests
use a fallback response when the RAG provider is unavailable.

The 10/10 manual OOS HTTP acceptance result does not replace
the official fresh blind evaluation. The official internal
acceptance remains FAIL, and the chair's decision to retain
C2-R4B as a baseline with limitations remains unchanged.

No official evaluation was repeated, and no blind dataset
was accessed.

See [AI-09 Guardrail Integration QA Report](../docs/testing/AI-09/guardrail-integration.md)
for test evidence, latency observations, integrity checks,
and remaining limitations.

<!-- AI-07-RAG-SOP:BEGIN -->

## Model AI - AI-07: Retrieval-Augmented Generation (RAG) SOP

### Ruang lingkup

AI-07 menyediakan retrieval dan grounded generation untuk
intent `tanya_sop` pada chatbot Madani POS & Stok.

Jawaban dibatasi pada dokumen SOP operasional yang tersedia.
Jika informasi tidak tersedia, sistem mengembalikan respons
unavailable sesuai kontrak AI-06.

Dokumen sumber:

- `sop_docs/sop-operasional-madani.md`
- Status dokumen: draf.
- Jumlah parent section: 17.
- Jumlah child retrieval record: 31.

Informasi stok dan omzet aktual tetap diperoleh melalui
endpoint internal backend, bukan melalui dokumen SOP.

Implementasi ini merupakan komponen independen AI-07.
Production wiring dan acceptance endpoint `/chat`
masih memerlukan integrasi AI-06, AI-08, dan AI-09.

### Arsitektur retrieval

```mermaid
flowchart TD
    A[Pertanyaan SOP] --> B[Validasi pertanyaan]
    B --> C[Hybrid retrieval]
    C --> D[E5 dense retrieval dan ChromaDB]
    C --> E[BM25 lexical retrieval]
    D --> F[Reciprocal Rank Fusion]
    E --> F
    F --> G[Top 3 parent SOP sections]
    G --> H[Grounded generation prompt]
    H --> I[Generation adapter]
    I --> J[Grounding validator]
    J --> K[SOP provider result]
```

Konfigurasi kandidat retrieval terpilih:

| Parameter | Konfigurasi |
| --- | --- |
| Kandidat | R4C |
| Embedding model | `intfloat/multilingual-e5-small` |
| Model revision | `614241f622f53c4eeff9890bdc4f31cfecc418b3` |
| Device | CPU |
| Vector storage | Persistent ChromaDB |
| Lexical retrieval | BM25 |
| Fusion | Reciprocal Rank Fusion |
| RRF constant | 60 |
| Top-k | 3 parent sections |
| Embedding normalization | Enabled |
| Model reuse | Satu retrieval instance per factory initialization |

Child records digunakan untuk dense retrieval.
Hasilnya dipetakan kembali ke parent SOP sections
agar konteks generation tidak kehilangan prosedur utuh.

BM25 dan dense ranking digabungkan menggunakan RRF.

### Perbandingan kandidat retrieval

Evaluasi development menggunakan pertanyaan dan metrik
yang sama untuk kandidat R2, R3, dan R4C.

#### Development evaluation

| Kandidat | Hit@1 | Hit@3 | MRR@3 |
| --- | ---: | ---: | ---: |
| R2 - Multilingual E5 | 13/17 (76.47%) | 17/17 (100%) | 0.8824 |
| R3 - BM25 | 11/17 (64.71%) | 17/17 (100%) | 0.8137 |
| R4C - E5 + BM25 | 15/17 (88.24%) | 17/17 (100%) | 0.9314 |

#### Robustness development evaluation

| Kandidat | Hit@1 | Hit@3 | MRR@3 |
| --- | ---: | ---: | ---: |
| R2 - Multilingual E5 | 10/17 (58.82%) | 13/17 (76.47%) | 0.6765 |
| R3 - BM25 | 7/17 (41.18%) | 13/17 (76.47%) | 0.5686 |
| R4C - E5 + BM25 | 10/17 (58.82%) | 17/17 (100%) | 0.7745 |

R4C dipilih karena mempertahankan Hit@3 sebesar
100% pada kedua kelompok development evaluation.

Perbandingan kandidat dilakukan sebelum persistent
runtime integration dan bukan blind evaluation.

#### Persistent runtime reproduction

| Metrik | Hasil R4C |
| --- | ---: |
| Answerable queries | 34 |
| Unanswerable queries | 12 |
| Hit@1 | 25/34 (73.53%) |
| Hit@3 | 34/34 (100%) |
| MRR@3 | 0.8529 |
| Mean retrieval latency | 14.42 ms |
| Median retrieval latency | 13.91 ms |
| Maximum retrieval latency | 24.29 ms |

Hit@k dan MRR dihitung hanya pada pertanyaan
yang memiliki expected SOP section.

Pertanyaan unanswerable tidak digunakan sebagai
denominator Hit@k. Retrieval selalu menghasilkan
kandidat konteks; rejection bergantung pada
grounding dan unavailable handling.

Hasil tersebut tidak membuktikan rejection accuracy
atau generalisasi pada pertanyaan yang belum pernah diuji.

### Struktur implementasi

| File | Tanggung jawab |
| --- | --- |
| `app/services/sop_document_service.py` | Memuat dan memvalidasi SOP sections |
| `app/services/sop_retrieval_core.py` | Embedding utilities, BM25, RRF |
| `app/services/sop_index_service.py` | Persistent index dan integrity verification |
| `app/services/sop_retrieval_service.py` | Hybrid retrieval runtime |
| `app/services/sop_grounding_service.py` | Prompt, schema, evidence validation |
| `app/services/sop_rag_service.py` | Asynchronous RAG orchestration |
| `app/services/sop_generation_adapter.py` | Validator-aware generation contract |
| `app/services/sop_rag_provider.py` | Adapter ke kontrak SOP AI-06 |
| `app/services/sop_runtime.py` | Startup factory dan retrieval warmup |

### Instalasi dependency RAG

Gunakan Python 3.11 dan virtual environment terpisah.

Jalankan dari direktori `ai-service`:

```bash
python -m pip install -r requirements-rag.txt
python -m pip check
```

`requirements-rag.txt` mencakup dependency AI Service
yang sudah tersedia melalui `requirements.txt`,
serta dependency embedding R4C.

Dependency tambahan tidak menggantikan manifest dasar.
Instalasi lokal Windows CPU telah diuji.
Fresh Linux deployment dan RAG CI masih perlu validasi.

Model E5 menggunakan revision yang dipin dan runtime
membutuhkan model tersebut tersedia pada cache lokal.

Tokenizer referensi yang digunakan untuk child
record construction juga harus tersedia.

Penyediaan cache model merupakan bagian dari
deployment preparation. Jangan mengunduh model
atau membangun index pada setiap request.

### Reproduksi eksperimen retrieval

Jalankan dari direktori `ai-service` dengan
environment RAG yang sesuai.

```bash
python -m scripts.evaluate_sop_multilingual
python -m scripts.evaluate_sop_robustness
```

Evaluasi ini menggunakan skenario development
dan tidak memanggil Gemini atau Ollama.

Script eksperimen tambahan:

- `scripts/evaluate_sop_retrieval.py`
- `scripts/evaluate_sop_hybrid.py`

### Build dan verify persistent index

Pilih lokasi index baru di luar repository.
Contoh berikut menggunakan direktori relatif
di luar root repository.

```bash
python -m scripts.build_sop_index build --path ../../ai07-rag-index
python -m scripts.build_sop_index verify --path ../../ai07-rag-index
```

Jangan menjalankan build terhadap database
production yang sedang digunakan.

Build dilakukan secara terpisah dari request runtime.
Index diverifikasi berdasarkan metadata, record IDs,
model revision, dan fingerprint corpus.

Runtime membuka persistent index yang sesuai
dengan versi dokumen dan konfigurasi retrieval.

Database ChromaDB, embedding cache, dan model
weights lokal tidak dimasukkan ke Git.

### Grounding dan unavailable handling

Generation prompt menyertakan pertanyaan,
retrieved SOP context, serta aturan penggunaan konteks.

Output generation menggunakan JSON dengan
status `answered` atau `unavailable`.

Untuk status `answered`, grounding validator
memeriksa struktur JSON, evidence chunk ID,
dan kesesuaian kutipan dengan retrieved context.

Status `unavailable` yang valid bukan kegagalan
provider dan tidak harus memicu failover.

Grounding validation berbasis evidence tidak
menjamin seluruh klaim jawaban benar secara semantik.
Semantic evaluation tetap diperlukan.

Jawaban berbasis SOP mencantumkan pemberitahuan
bahwa dokumen masih berstatus draf.

Jika evidence menggunakan bagian SOP yang memerlukan
konfirmasi mitra, jawaban juga menyertakan
partner confirmation notice.

### Actual Gemini development evaluation

Tanggal evaluasi: 13 Desember 2026.

- Model: `gemini-3.5-flash-lite`.
- Generation timeout baseline: 8 detik.
- Retrieval: E5 dan persistent ChromaDB aktual.
- AI-06 reviewed commit: `c0e3391`.
- AI-08 reviewed commit: `582a8ee`.
- Generation: actual Gemini service melalui test-only adapter.

| Skenario | Structural | Semantic development | RAG latency |
| --- | --- | --- | ---: |
| LIVE-01 - Penjualan | PASS | PASS | 1992.35 ms |
| LIVE-02 - Unavailable | PASS | PASS | 1605.10 ms |
| LIVE-03 - Stok masuk | PASS | PASS | 3976.67 ms |
| LIVE-04 - Alur stok | PASS | PASS | 4124.80 ms |
| LIVE-05 - Void transaksi | PASS | PASS dengan catatan | 4161.83 ms |
| LIVE-06 - Tutup toko | PASS | PASS | 3617.05 ms |
| LIVE-07 - Minimum stok | PASS | PASS | 1360.39 ms |

| Metrik | Hasil |
| --- | ---: |
| Unique structural scenarios | 7/7 |
| Assistant-assisted semantic review | 7/7 |
| Expected SOP Hit@1 | 6/6 |
| Total RAG generation attempts | 9 |
| Successful attempts | 7/9 (77.78%) |
| HTTP 503 failures | 2 |
| Mean successful generation | 2893.16 ms |
| Mean successful RAG pipeline | 2976.88 ms |
| Mean non-generation overhead | 83.73 ms |
| Maximum successful RAG pipeline | 4161.83 ms |
| Successful pipelines under 10 seconds | 7/7 |

Dua HTTP 503 terjadi pada percobaan awal LIVE-03
dan LIVE-05. Kedua skenario kemudian berhasil
pada sesi evaluasi terpisah.

Riwayat kegagalan tetap disimpan.
Keberhasilan tujuh skenario tidak sama dengan
availability provider sebesar 100%.

LIVE-05 tidak menyebutkan batasan void untuk sesi
toko yang sudah ditutup dan pemisahan prosedur
pembatalan pesanan ojol. Jawaban memenuhi fokus
pertanyaan, tetapi kelengkapannya perlu ditinjau
oleh reviewer independen.

Semantic review bersifat assistant-assisted
development review, bukan persetujuan mitra
atau independent blind evaluation.

Latency di atas adalah warm RAG pipeline,
bukan latency keseluruhan endpoint `/chat`.
Cold startup dan kegagalan provider dilaporkan
secara terpisah.

### Startup lifecycle dan concurrency

`build_sop_rag_provider()` menyediakan factory
asynchronous untuk membuka index dan memuat
model retrieval di luar event-loop thread.

Caller bertanggung jawab memanggil factory
sekali per application lifespan dan menggunakan
kembali instance yang dihasilkan.

Startup hanya melakukan retrieval warmup
dan tidak memanggil generation API.

| Pengujian | Hasil |
| --- | --- |
| Startup factory unit tests | 6/6 PASS |
| Actual model reuse | 5/5 PASS |
| Initialization count saat reuse | 1 |
| Total startup pada reuse test | 16800.40 ms |
| Mean warm retrieval | 17.02 ms |
| Mean synthetic pipeline | 17.67 ms |
| Concurrent request scenarios | 6/6 PASS |
| Concurrent requests per batch | 3 |
| Peak semantic retrieval concurrency | 1 |
| Peak synthetic generation concurrency | 3 |
| Concurrent startup | 38349.97 ms |

Model E5 dan persistent ChromaDB aktual digunakan
pada reuse dan concurrent verification.

Generation menggunakan simulasi pada kedua
pengujian tersebut. Angka synthetic latency
tidak merepresentasikan performa LLM aktual.

Retrieval locking melindungi semantic ranking,
BM25 ranking, dan RRF fusion dalam satu instance.

Production lifecycle, cancellation safety,
resource cleanup, multi-worker behavior,
dan kapasitas LLM concurrent belum tervalidasi.

### Automated testing

```bash
python -m pytest tests -q
python -m pip check
```

Hasil regression lokal terakhir:

- 234 tests passed.
- 0 failed.
- 1 dependency deprecation warning.
- Tidak ada broken requirements.

### Integration blockers dan acceptance

Implementasi independen AI-07 belum berarti
production chatbot telah selesai.

Pekerjaan integrasi yang masih diperlukan:

- Validator-aware failover pada AI-08.
- Actual Ollama generation dengan RAG context.
- Joint failover testing Gemini ke Ollama.
- Static fallback ketika kedua provider gagal.
- Wiring factory pada AI-06 FastAPI lifespan.
- Integrasi guardrail AI-09.
- Resource lifecycle dan deployment verification.
- End-to-end `/chat` latency dan acceptance.
- Independent review oleh anggota tim.

Reviewed AI-08 commit `582a8ee` belum menerima
keyword argument `validator`.

Generation adapter AI-07 membutuhkan kontrak
yang memvalidasi setiap candidate output sebelum
provider dianggap berhasil.

Perubahan failover dan total latency budget
harus dikoordinasikan bersama pemilik AI-08
dan AI-06. Baseline timeout tidak diubah
secara sepihak oleh implementasi ini.

### Keamanan dan batasan

- API key dan token hanya disimpan pada environment lokal.
- Data mentah UMKM dan informasi sensitif tidak dimasukkan ke Git.
- Pemrosesan context oleh provider eksternal membutuhkan izin.
- Raw evaluation reports disimpan di luar repository.
- Evidence matching tidak menjamin kebenaran semantik absolut.
- SOP draf tidak dianggap sebagai konfirmasi aturan bisnis final.
- Hasil development bukan jaminan production reliability.

<!-- AI-07-RAG-SOP:END -->



---

## AI-07 Runtime Deployment Profile - 16 December 2026

### Retriever configuration

| Profile | Retrieval | Intended usage |
|---|---|---|
| R3 | BM25 lexical retrieval | Online deployment |
| R4C | Hybrid E5 + BM25 retrieval | Evaluation and local demo |

Configure the online deployment explicitly with:

    SOP_RETRIEVER_MODE=R3

For local hybrid retrieval:

    SOP_RETRIEVER_MODE=R4C

R3 is intended to reduce runtime resource requirements
by avoiding dense retrieval initialization.

Production resource usage remains to be verified.

### Latest implementation verification

| Verification | Result |
|---|---|
| Implementation commit | 4be139d |
| BM25 retriever | Implemented |
| Runtime selector | Implemented |
| Targeted regression | 42/42 PASS |
| Pytest execution time | 2.48 seconds |
| Production chat acceptance | Pending |

Pytest execution time is not chatbot response latency.

### Grounding validator limitation (IR48-01)

Valid evidence does not guarantee semantic consistency
between the evidence and the generated answer.

Validator acceptance must not be interpreted as proof
of complete factual correctness or grounding.

Human semantic review remains necessary during
end-to-end acceptance testing.

### Remaining integration work

- Verify R3 runtime wiring through the /chat pipeline.
- Verify Gemini, Ollama, and static fallback paths.
- Measure online response latency against the 10-second target.
- Measure deployed runtime resource usage.
- Complete human semantic evaluation.
- Record production end-to-end acceptance evidence.

Standalone implementation and targeted regression
do not establish production end-to-end acceptance.

### Default retriever and deployment requirements

Following the final reviewer feedback on 16 December
2026, R3 is the default runtime retrieval mode.

| Configuration | Selected mode |
|---|---|
| SOP_RETRIEVER_MODE unset | R3 |
| SOP_RETRIEVER_MODE empty or whitespace | R3 |
| SOP_RETRIEVER_MODE=R3 | R3 |
| SOP_RETRIEVER_MODE=R4C | R4C |
| Unsupported mode | Configuration error |

For online deployment:

    SOP_RETRIEVER_MODE=R3

R3 uses lightweight BM25 retrieval and does not
initialize the dense retriever or Chroma index.

For local hybrid retrieval and demonstrations:

    SOP_RETRIEVER_MODE=R4C

R4C must be selected explicitly. It requires the
additional dependencies in requirements-rag.txt
and an existing Chroma SOP index.

Install the additional dependencies from the
ai-service directory when R4C is needed:

    python -m pip install -r requirements-rag.txt

The environment example defaults to R3.

R4C remains the primary evaluated hybrid retrieval
profile for the project report and local demonstration.

This runtime configuration change does not replace
or invalidate the historical R4C evaluation results.

Production wiring through /chat, hosting resource
measurement, actual latency, and human semantic
evaluation remain follow-up integration work.

---

## AI-07 + AI-09 Combined Runtime Integration

Status per 16 December 2026: local combined integration
and automated regression PASS.

FastAPI lifespan initializes the locked C2-R4B guardrail
and the reviewed SOP provider by default.

R3 BM25 is the default retrieval profile. Explicit R4C
configuration and dependency overrides remain supported.

The SOP provider uses the existing validator-aware AI-08
failover and the AI-06 SopResult contract.

| Verification | Result |
|---|---|
| Lifecycle regression | 18/18 PASS |
| Related runtime regression | 93/93 PASS |
| Combined HTTP integration | 10/10 PASS |
| Simulated generation failover | 4/4 PASS, included above |
| Full automated regression | 1538/1538 PASS |
| Failed / errors / skipped | 0 / 0 / 0 |
| Protected AI-09 files | 8/8 unchanged |
| Reviewed dependencies | 12/12 unchanged |
| E13 and SOP integrity | MATCH |

Actual classifier, guardrail, R3 retrieval, grounding validator
and failover orchestration were tested through the chat endpoint
with simulated external backend and generation responses.

Actual provider acceptance, human semantic evaluation,
production E2E, hosting RAM and online latency remain pending.

Official AI-09 internal acceptance remains FAIL.
Configuration lock and baseline decision remain unchanged.

The earlier standalone and guardrail-only sections are
historical checkpoints. This section records the latest
combined runtime verification.

See [Combined Runtime Integration QA Report](../docs/testing/AI-07/combined-runtime-integration.md).

### PR #72 Review Follow-up: RAG Startup Failure Isolation

Status per 16 December 2026: local revision regression PASS.

The optional SOP RAG provider is isolated from mandatory service
startup. If `build_sop_rag_provider()` raises an initialization
exception, the application logs a static warning and continues
with `rag_provider=None`.

This applies to failures such as missing optional R4C dependencies,
invalid retrieval mode, missing index, and failed retrieval warmup.

The application does not silently switch from R4C to R3 when
initialization fails. SOP requests use the existing provider-unavailable
static fallback, with `source="fallback"` and `fallback=true`,
when the chat runtime and guardrail remain available.

The warning is:

```text
SOP RAG initialization failed; continuing without SOP RAG provider.
```

The warning does not include raw exception messages, environment
values, credentials, prompts, or exception traceback information.

The failure handler surrounds only the optional RAG factory.
Classifier and guardrail startup errors, chat runtime startup
errors, and asynchronous cancellation retain their existing behavior.
Explicit dependency overrides and lifecycle state cleanup are preserved.

A new application lifespan attempts RAG initialization again.
There is no automatic retry within the existing lifespan.

| Verification | Result |
|---|---|
| Before-fix startup failure reproduction | 2/2 reproduced |
| Targeted regression (8 test files) | 131/131 PASS |
| Failure isolation acceptance | 6/6 PASS |
| RAG and guardrail lifecycle tests | 20/20 PASS |
| Failure isolation HTTP integration | 3/3 PASS |
| Full AI Service regression | 1543/1543 PASS |
| Sentiment-related regression | 97/97 PASS |
| Failed / errors / skipped | 0 / 0 / 0 |
| Full regression duration | 23.53 seconds |
| Protected AI-09 files | 7/7 unchanged |
| E13 and SOP SHA256 | MATCH |
| Dependency integrity | PASS |

The 1543-test result supersedes the earlier 1538-test combined
runtime regression checkpoint. Five new cases were added and the
existing LC-08 acceptance behavior was revised.

Both reviewed failure scenarios were exercised through actual
FastAPI lifespan, E13, and C2-R4B with threshold `0.39`.
The missing optional dependency was simulated at the dense
retrieval factory boundary. Invalid mode validation was actual.
Backend responses were simulated and generation was not invoked
during the degraded-startup scenarios.

Sentiment-related regression passed, but a dedicated sentiment
HTTP request under degraded RAG startup was not included in
these new acceptance cases.

This revision does not cover import-time failures outside the
RAG factory, process-level resource exhaustion, or initialization
that stalls without raising an exception. R4C partial-initialization
resource cleanup remains outside the verified scope.

Actual Gemini/Ollama acceptance, human semantic evaluation,
production E2E, hosting RAM, and deployed latency remain pending.
Official AI-09 evaluation results and the locked baseline remain
unchanged.

Independent re-review and merge approval are pending.

See [Combined Runtime Integration QA Report](../docs/testing/AI-07/combined-runtime-integration.md)
for the revision evidence and acceptance details.
