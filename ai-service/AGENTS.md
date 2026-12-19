# AGENTS.md — ai-service/ (Gen AI: Ulya, Meiza)

Baca `AGENTS.md` di root dulu. Tugas folder ini ada di `docs/PRD.md` bagian Gen AI (AI-01 s.d. AI-13).

Bagian dokumen yang relevan: `docs/system-design.md` → Keputusan arsitektur (D3, D4), Alur utama (routing chatbot), Kontrak API (AI service), Penanganan kegagalan.

Aturan khusus:
- FastAPI dengan validasi Pydantic: input tidak valid → 422; Swagger harus bisa dicoba di `/docs`.
- 4 intent final: `cek_stok_potongan` (cakupan semua produk, bukan hanya potongan ayam), `cek_omzet`, `tanya_sop`, `keluhan`; pertanyaan di luar topik ditolak sopan (`intent` dan `source`: `out_of_scope`). Kasus produk tidak terdaftar, lokasi tidak sah, dan periode omzet yang belum didukung ada di tabel bawah kontrak AI service di `docs/system-design.md`.
- Data stok/omzet diambil lewat endpoint internal backend dengan token service, bukan akses database langsung.
- Generation: Gemini API utama, Ollama cadangan (D4). Gemini gagal (error, timeout, kuota habis) → coba Ollama; keduanya gagal → balas 200 dengan `fallback: true`, jangan crash. API key Gemini hanya di `.env`.
- Dataset diambil dari `data-science/datasets/` (dibuat DS); jangan membuat ulang dataset sendiri tanpa koordinasi DS.
- Perbandingan minimal 2 model dengan split dan metrik yang sama, hasilnya ditulis di README bagian Model AI.
- Endpoint baru/berubah → perbarui kontrak API di `docs/system-design.md` dan minta review FS.
