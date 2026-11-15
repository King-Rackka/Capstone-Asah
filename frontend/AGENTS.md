# AGENTS.md — frontend/ (Full-Stack: Fawwaz, Raditya)

Baca `AGENTS.md` di root dulu. Tugas folder ini ada di `docs/PRD.md` bagian Full-Stack (FS-03, FS-05 s.d. FS-11, FS-13 s.d. FS-15).

Bagian dokumen yang relevan: `docs/system-design.md` → Arsitektur, Alur utama, Kontrak API (backend), Penanganan kegagalan.

Aturan khusus:
- Mobile-first: semua halaman harus nyaman dipakai di layar HP (pengguna tidak punya laptop di toko).
- Panggil hanya backend lewat Axios dengan `VITE_API_BASE_URL`; jangan memanggil Supabase atau AI service langsung.
- Setiap aksi menampilkan tanda jelas saat diproses, berhasil, atau gagal (checklist FS B6); pesan error mengikuti kode error di kontrak API.
- Halaman per role: Staf Dapur (stok), Kasir (POS), Owner (stock opname, dashboard, chatbot).
- Perubahan tampilan yang terlihat pengguna → perbarui README bagian fitur dan `docs/user-guide.md`, lampirkan screenshot HP di PR.
