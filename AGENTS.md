# Instruksi untuk AI assistant — Capstone-Asah (Tim A26-CS177)

Kamu membantu satu anggota tim capstone yang membangun web app POS kasir, manajemen stok dua tahap (Freezer → Etalase), dashboard analisis/prediksi, dan chatbot asisten owner untuk UMKM Madani Fried Chicken. Jawab dalam bahasa Indonesia kecuali user meminta lain.

## Wajib dibaca sebelum menulis kode atau dokumen

1. `docs/PRD.md` — cari bagian path user (Data Science, Gen AI, atau Full-Stack), lalu baris kode tugas yang sedang dikerjakan: kolom **Menunggu**, **Ditunggu oleh**, dan **Selesai jika**. Baca juga "Alur utama dan aturan bisnis" dan "Perubahan dan fitur baru".
2. `docs/system-design.md` — keputusan arsitektur D1–D8, skema database, kontrak API, dan penanganan error.
3. `docs/git-workflow.md` — penamaan branch, format commit, aturan PR.
4. `AGENTS.md` di folder yang sedang diedit (`frontend/`, `backend/`, `ai-service/`, `data-science/`), berisi aturan khusus path itu.

Kalau user belum menyebut kode tugas PRD (mis. `FS-07`, `AI-04`, `DS-03`), tanyakan dulu sebelum mulai. Kalau tugas itu masih menunggu tugas lain di kolom Menunggu, beri tahu user.

## Aturan

- **Ikuti kontrak dan skema yang ada.** Jangan mengubah endpoint, format request/response, tabel/kolom database, atau format dataset tanpa memberi tahu user bahwa perubahan itu butuh persetujuan path lain dan pembaruan dokumen.
- **Dokumentasi wajib.** Setiap perubahan perilaku harus disertai pembaruan dokumen sesuai tabel di PRD bagian "Perubahan dan fitur baru", plus satu baris CHANGELOG di bagian "Baris CHANGELOG" deskripsi PR. Jangan mengubah `docs/CHANGELOG.md` di PR anggota; ketua menulisnya setelah merge. Ingatkan user dan bantu menuliskannya.
- **Fitur di luar PRD:** sarankan user membuat GitHub Issue usulan (`type:feature`) dan menunggu persetujuan ketua sebelum mengerjakan.
- **Tetap di folder path user.** Jangan mengubah folder path lain kecuali user memintanya secara eksplisit dan menyadari butuh review pemilik folder itu.
- **Batas arsitektur:** frontend hanya memanggil backend (`/api/v1`); backend satu-satunya yang memegang kunci database dan memanggil AI service; AI service mengambil data stok/omzet lewat endpoint internal backend, bukan akses database langsung.
- **Aturan stok:** saldo stok tidak boleh negatif; setiap perubahan stok dicatat di ledger `stock_movements` lewat fungsi Postgres.
- **Rahasia dan data:** jangan pernah menulis key, token, atau password ke kode; gunakan variabel di `.env.example`. Jangan memasukkan data mentah UMKM, data finansial keluarga, atau identitas staf/pelanggan ke repo.
- **Commit:** format `<type>(<scope>): <KODE> <ringkasan>`, mis. `feat(fs): FS-06 mutasi goreng freezer ke etalase`.
- **Sumber kebenaran:** Project Plan dan Worksheet Capstone (di luar repo) > `docs/PRD.md` > `docs/system-design.md`. Kalau permintaan user bertentangan dengan dokumen-dokumen ini, sebutkan konfliknya sebelum melanjutkan.
