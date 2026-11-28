# AGENTS.md — backend/ (Full-Stack: Fawwaz, Raditya)

Baca `AGENTS.md` di root dulu. Tugas folder ini ada di `docs/PRD.md` bagian Full-Stack (FS-01, FS-02, FS-04 s.d. FS-12, FS-14, FS-15).

Bagian dokumen yang relevan: `docs/system-design.md` → Keputusan arsitektur (D1, D2, D3, D7), Alur utama, Skema database, Kontrak API, Deployment dan keamanan.

Aturan khusus:
- Express + Joi; semua endpoint diawali `/api/v1` dan memakai format respons `{ success, data }` / `{ success, error: { code, message, details } }`.
- Cek role di setiap endpoint sesuai tabel kontrak API.
- Perubahan stok hanya lewat fungsi Postgres (`fn_move_stock`, `fn_create_transaction`, `fn_correct_stock`, `fn_close_store`); total transaksi dihitung dari harga di database, bukan dari frontend.
- Endpoint baru/berubah → perbarui kontrak API di `docs/system-design.md` dan minta review AI.
- `supabase/`: perubahan skema, fungsi, atau view butuh review 1 FS + 1 DS dan pembaruan bagian Skema database.
- Saat AI service mati, balas 503 `AI_UNAVAILABLE`; fitur lain tetap jalan.
