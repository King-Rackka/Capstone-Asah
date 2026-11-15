# AGENTS.md — ai-service/ (Gen AI: Ulya, Meiza)

Baca `AGENTS.md` di root dulu. Tugas folder ini ada di `docs/PRD.md` bagian Gen AI (AI-01 s.d. AI-12).

Bagian dokumen yang relevan: `docs/system-design.md` → Keputusan arsitektur (D3, D4), Alur utama (routing chatbot), Kontrak API (AI service), Penanganan kegagalan.

Aturan khusus:
- FastAPI dengan validasi Pydantic: input tidak valid → 422; Swagger harus bisa dicoba di `/docs`.
- 4 intent sementara: `cek_stok_potongan`, `cek_omzet`, `tanya_sop`, `keluhan`; pertanyaan di luar topik ditolak sopan (`source: out_of_scope`).
- Data stok/omzet diambil lewat endpoint internal backend dengan token service, bukan akses database langsung.
- SLM (Ollama) timeout atau mati → balas 200 dengan `fallback: true`, jangan crash.
- Dataset diambil dari `data-science/datasets/` (dibuat DS); jangan membuat ulang dataset sendiri tanpa koordinasi DS.
- Perbandingan minimal 2 model dengan split dan metrik yang sama, hasilnya ditulis di README bagian Model AI.
- Endpoint baru/berubah → perbarui kontrak API di `docs/system-design.md` dan minta review FS.
