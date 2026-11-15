# AGENTS.md — data-science/ (Data Science: Abdur, Anggun)

Baca `AGENTS.md` di root dulu. Tugas folder ini ada di `docs/PRD.md` bagian Data Science (DS-01 s.d. DS-12).

Bagian dokumen yang relevan: `docs/PRD.md` → Alur utama dan aturan bisnis; `docs/system-design.md` → Skema database, Alur data Data Science.

Aturan khusus:
- Data dummy wajib diberi penanda `is_dummy = true` dan dijelaskan cara pembuatan serta keterbatasannya di README bagian Data.
- Data mentah dari UMKM tidak masuk repo; `datasets/` hanya berisi data bersih tanpa identitas.
- Pembagian train/test: berbasis waktu untuk prediksi harian; tanpa teks duplikat lintas train/test untuk dataset intent dan sentimen.
- Validasi data: tanpa missing value, tanpa duplikat, stok tidak negatif.
- View untuk dashboard memakai nama `v_*` sesuai system design; prediksi ditulis ke tabel `stock_forecasts`.
- Kolom atau dataset baru/berubah → perbarui `docs/data-dictionary.md`; perubahan di `backend/supabase/` butuh review FS.
