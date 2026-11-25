# Changelog

Satu baris per PR yang di-merge, terbaru di atas, dikelompokkan per minggu Project Plan.

Format: `- YYYY-MM-DD · [KODE] ringkasan · dokumen yang diperbarui`

## Minggu 1 · 20–26 Nov 2026

- 2026-11-25 · [docs] Git workflow aturan 6: PR ketua boleh di-merge tanpa approval anggota (termasuk kontrak API, skema DB, PRD), diganti pengumuman di grup dan konfirmasi baca dari path yang terdampak; PR anggota tetap butuh approval ketua + pemilik path; rujukan di "Khusus ketua", judul PR, dan CODEOWNERS disesuaikan · git-workflow
- 2026-11-25 · [H-03] Data dictionary v1.2.1: rekonsiliasi 22 Nov dikembalikan ke 847 item = 796 potong ayam + 51 minuman (angka 847 sempat dihapus di v1.2.0 karena dikira tanpa sumber); rincian minuman dan status nasi dicatat sebagai butir terbuka · data-dictionary
- 2026-11-25 · [docs] Git workflow disesuaikan dengan praktik: `main` tidak diproteksi lewat Settings, ketua mereview + Approve lalu merge setiap PR, PR ketua tetap butuh approval anggota; repo private; checklist setup diperbarui · git-workflow
- 2026-11-25 · [H-03] Q1 diputuskan: menu paket mengikuti poster/brosur menu Madani (Paket Besar Dada/Paha Atas = Nasi + 1 potongan, Paket Hemat, Paket Sayap, Mix Platter); aturan PRD "minimal 2 potongan besar" diganti; contoh paket lama (Dada Atas ×2 + Es Teh ×2 + Perkedel ×2) di skema dan system design disamakan dengan data dictionary · PRD, open-questions, database-schema, system-design, README
- 2026-11-25 · [H-03] Data dictionary & format data antar-tim v1.2.0 (draf): master produk + resep paket, ambang stok per lokasi, format CSV transaksi dan mutasi stok, aturan impor header transaksi dan sesi tutup toko seed; usulan `track_stock` (F2) menunggu FS · data-dictionary, README
- 2026-11-25 · [H-01] Kontrak REST API FS–AI **diusulkan**: skema 4 endpoint AI + 2 endpoint internal, auth service token, pemetaan intent→source mengikuti AI-01, konvensi JSON, `AI_ERROR` 502, timeout/budget generation; I3 (`stock-summary`) diputuskan, sisa butir C1–C7 dicatat · system-design, open-questions, ai-service/.env.example, backend/.env.example
- 2026-11-24 · [AI-01] Dokumentasi final definisi empat intent, routing, parameter, format dataset intent dan sentimen, guardrail OOS, serta metrik evaluasi · docs/intent-definition.md
- 2026-11-24 · [AI-03] Selaraskan dengan Project Plan revisi 19 Nov: Gemini API engine utama generation, Ollama cadangan; urutan failover Gemini → Ollama → fallback response; env `GEMINI_*`; skenario uji failover diperbarui · system-design (D4), PRD, README, ai-service/AGENTS.md, ai-service/.env.example, open-questions
- 2026-11-24 · [AI-01] Label intent final: `cek_stok_potongan` dipertahankan (skenario uji Project Plan) dengan cakupan semua produk; tabel jawaban untuk OOS, produk tidak terdaftar, lokasi tidak sah, dan periode omzet yang belum didukung; keluhan dicatat (bukan diteruskan); kontrak `/internal/stock-summary` jadi pertanyaan terbuka I3 · system-design, PRD, ai-service/AGENTS.md, README, open-questions
- 2026-11-22 · [H-02] `closing_sessions` jadi satu baris per siklus (`session_no`); `business_date` tidak unik; `fn_reopen_store` & kolom `reopened_*` dihapus; `total_omzet` kumulatif. Jawaban Radit & Fawwaz: toko boleh tutup–buka di hari yang sama, jam tutup mengikuti kebijakan toko, pesanan WA/ojol lewat kasir yang sama · database-schema, system-design, PRD, open-questions
- 2026-11-21 · [H-02] **Koreksi atribusi**: semua klaim "jawaban Mas Fawad" pada 19–21 Nov dibatalkan — sumber sebenarnya adalah Radit & Fawwaz (FS, pemilik H-02) atau asumsi AI assistant. PRD, database-schema, system-design, open-questions (§0 baru), session-changes · docs/
- 2026-11-21 · [H-02] Revisi-01 Kelas A: revoke EXECUTE fungsi (`anon` tak bisa panggil RPC), `v_paket_availability` diperbaiki (NULL/`bool_and`/cast enum), `fn_sales_location`, R5 kasir hanya `salah_input`, `fn_settle_payment`, `fn_close_store` auto-buka sesi, opname ditolak saat toko buka, `client_ref` idempoten · database-schema, system-design
- 2026-11-21 · [H-02] Revisi-01 Kelas B: `POST /auth/refresh`, `PATCH /loss-settled`, `GET /chat-logs`, `GET /reviews`, `GET /opname/:id`, `DS_DATABASE_URL` (menggantikan `SUPABASE_READONLY_KEY` yang tidak ada), RLS tanpa policy, filter `is_dummy` default, catatan kategori nugget · database-schema, system-design, data-science/.env.example, open-questions
- 2026-11-21 · [H-02] Istilah "bundle" diganti "paket" di seluruh dokumen (`paket_items`, `is_from_paket`, `v_paket_availability`, `fn_paket_availability`, `GET /paket-availability`); kolom dan enum `paket_mode` dihapus karena hanya menyisakan satu nilai · database-schema, system-design, open-questions
- 2026-11-21 · [H-02] Pembatalan transaksi kini wajib `cancel_reason_code` + `cancel_reason` (≥5 karakter); `v_cancelled_transactions` sebagai buku kas pembatalan; `v_daily_losses` dipecah per kode alasan; penanggung kerugian diturunkan dari kode · database-schema, system-design, open-questions
- 2026-11-21 · [H-02] Catatan perubahan sesi + versi PDF (Times New Roman, monokrom) untuk system design, rancangan database, dan catatan perubahan · docs/session-changes.md, docs/pdf/

## Persiapan (sebelum 20 Nov 2026)

- 2026-11-19 · [H-02] Audit akhir: `package_rules` dihapus, `fn_move_stock` diberi parameter sesi, perkedel bisa diproduksi pagi, tutup toko auto-koreksi, QR pending jadi `draft`, `loss_bearer`, endpoint user/threshold/reopen/payment · database-schema, system-design, open-questions
- 2026-11-19 · [H-02] Audit akhir: 3 endpoint hilang ditambahkan (`POST /users`, `PUT /stock/thresholds`, `PATCH /transactions/:id/payment`), `v_bundle_availability` memfilter komponen nonaktif, `is_dummy` di semua view analitik · system-design, database-schema
- 2026-11-19 · [H-02] Perbaikan bug pemblokir: DDL `stock_movements` di §6 belum memuat `closing_session_id` dan dua cabang constraint untuk sisa/produksi perkedel — tutup toko tidak akan bisa jalan · docs/database-schema.md
- 2026-11-19 · [H-02] Keputusan Radit & Fawwaz putaran 2 — **bukan mitra**: tutup toko masuk MVP (kasir/owner), void kerugian kasir tanpa refund, ojol batal dinilai kerugian, peringatan stok internal saja, menu CRUD, matriks hak akses. Rumus akurasi opname adalah usulan AI assistant yang ia setujui · database-schema, system-design, PRD, open-questions
- 2026-11-19 · [H-02] Tabel `closing_sessions`, status transaksi (`draft/confirmed/cancelled`), `loss_amount`, fungsi void & tutup toko, `v_daily_losses` · docs/database-schema.md
- 2026-11-19 · [H-02] Perbaikan bug H6: baris `stock_balances` dibuat di muka lewat trigger, opname kini menghitung produk bersaldo nol · docs/database-schema.md
- 2026-11-19 · [H-02] Pertanyaan terbuka: 9 untuk Mas Fawad (2 terjawab), 4 keputusan tim, 25 asumsi rancangan yang perlu dikonfirmasi · docs/open-questions.md, PRD, README
- 2026-11-19 · [H-02] Draf rancangan database: 13 tabel (termasuk resep bundle `bundle_items`), enum, fungsi stok, view DS — menunggu persetujuan FS + DS · docs/database-schema.md, docs/system-design.md
- 2026-11-19 · [H-02] Menu bundle: komposisi tetap, stok terpotong sesuai resep, bundle tidak bisa dipesan bila komponen kurang · docs/database-schema.md
- 2026-11-16 · [docs] Aturan perubahan & dokumentasi wajib, instruksi AI assistant (AGENTS.md) · PRD, git workflow, template PR, README
- 2026-11-16 · [setup] Skeleton repo, PRD, system design, git workflow · semua dokumen awal
