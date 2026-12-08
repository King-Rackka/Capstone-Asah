# AI service (AI)

AI service Madani Fried Chicken menggunakan FastAPI untuk
mendukung klasifikasi intent, routing chatbot, RAG dokumen SOP,
dan sentiment analysis.

## Status pengembangan

Tahap AI-03 mencakup setup environment, FastAPI, Gemini API,
eksplorasi Ollama SLM cadangan, dan ChromaDB.

Komponen dasar telah diuji secara lokal.

Revisi AI-03 mencakup penerapan pembatas waktu aplikasi
Gemini sesuai keputusan C1, pembaruan dokumentasi endpoint
diagnostik, serta penambahan pengujian timeout Gemini.

Implementasi classifier intent, routing chatbot, RAG lengkap,
guardrails, failover otomatis, dan deployment dilakukan pada
tahap pengembangan berikutnya.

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
│       ├── gemini_service.py
│       └── ollama_service.py
├── models/
├── sop_docs/
├── tests/
│   ├── check_chroma.py
│   ├── test_config.py
│   └── test_setup.py
├── .env.example
├── requirements.txt
├── AGENTS.md
└── README.md
```

- `models/`: artefak model kecil; model besar lewat
  GitHub Releases.
- `sop_docs/`: dokumen SOP sumber RAG.
- `chroma_db/`: database lokal yang dapat dibangun ulang
  dari dokumen SOP setelah pipeline ingestion tersedia.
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

Penerapan failover otomatis dan total budget generation
20 detik dilanjutkan pada AI-08.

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

Endpoint `GET /` tidak membutuhkan parameter.

Expected response HTTP 200:

```json
{
  "message": "MFC AI Service is running"
}
```

Root endpoint digunakan sebagai pemeriksaan dasar
bahwa aplikasi berjalan.

Endpoint ini bukan pengganti endpoint `/health`
yang akan diimplementasikan pada AI-08.

Endpoint ini juga tidak memeriksa status Gemini API,
Ollama, ChromaDB, atau model klasifikasi intent.

Endpoint pengujian sementara Gemini dan Ollama telah
dihapus setelah integrasi berhasil diverifikasi.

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

## Keterbatasan

- Pengujian masih dilakukan secara lokal.
- Failover otomatis Gemini ke Ollama belum diterapkan dan akan
  dilanjutkan pada AI-08.
- Total budget generation 20 detik belum diterapkan dan akan
  dilanjutkan pada AI-08 sesuai keputusan C1.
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
- Cold start Ollama mendekati batas `SLM_TIMEOUT_SECONDS=8`,
  sehingga strategi warm-up dan konfigurasi keep_alive perlu
  dievaluasi pada AI-08.
- Timeout HTTP client Ollama belum merupakan pembatas waktu
  keseluruhan pemanggilan.
- Pengujian SLM pada perangkat dengan RAM sekitar 12 GB
  tanpa akselerasi GPU belum dilakukan.
- Perbandingan terkontrol antar kandidat SLM belum dilakukan.
- Model embedding belum dievaluasi menggunakan SOP asli.
- Model klasifikasi intent belum diintegrasikan.
- Endpoint chatbot sesuai kontrak API belum tersedia.
- Konektivitas Ollama dari AI service online belum diuji.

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