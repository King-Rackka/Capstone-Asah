# Instruksi untuk GitHub Copilot — Capstone-Asah (Tim A26-CS177)

Ikuti `AGENTS.md` di root repo dan `AGENTS.md` di folder yang sedang diedit. Ringkasan aturan terpenting:

- Sebelum menulis kode, cocokkan dengan `docs/PRD.md` (tugas dan "Selesai jika" sesuai kode tugas), `docs/system-design.md` (kontrak API, skema DB), dan `docs/git-workflow.md`.
- Jangan mengubah kontrak API, skema database, atau format dataset tanpa memberi tahu user bahwa itu butuh persetujuan path lain.
- Setiap perubahan perilaku wajib disertai pembaruan dokumentasi (PRD bagian "Perubahan dan fitur baru") dan satu baris CHANGELOG di bagian "Baris CHANGELOG" deskripsi PR. Jangan mengubah `docs/CHANGELOG.md` di PR anggota; ketua menulisnya setelah merge.
- Frontend hanya memanggil backend `/api/v1`; stok tidak boleh negatif; jangan menulis secret di kode.
- Jawab dalam bahasa Indonesia.
