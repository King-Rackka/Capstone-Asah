# Git Workflow — Tim A26-CS177

16 Nov 2026 · Abdur Rachman (ketua)

## Aturan inti

Repo tim (**upstream**) di akun GitHub ketua hanya menerima perubahan ke `main` lewat pull request (PR). Anggota bekerja dari **fork** pribadi; ketua, yang tidak bisa mem-fork repo miliknya sendiri, bekerja dengan **branch langsung di upstream**. Tidak ada yang push langsung ke `main`.

1. **Upstream = repo tim di akun GitHub ketua.** Lima anggota lain bekerja di fork masing-masing (origin); ketua bekerja di branch di upstream.
2. **Anggota tidak pernah push ke upstream**, termasuk branch; semua perubahan masuk lewat PR dari fork. **Ketua boleh push branch ke upstream, tetapi tidak ke `main`.** Branch `main` **tidak** diproteksi lewat pengaturan GitHub; larangan push langsung ke `main` dan merge tanpa review dijaga lewat kesepakatan tim (aturan 6) dan juga berlaku untuk ketua.
3. **`main` di fork dan di laptop hanya cermin `upstream/main`.** Jangan pernah commit di `main`; semua kerja di branch.
4. **Satu branch untuk satu kode tugas PRD** (mis. `DS-03`, `AI-04`, `FS-07`), dibuat dari `main` upstream terbaru. Usahakan di-merge paling lama 3 hari setelah dibuat.
5. **Sinkronkan dengan upstream setiap mulai kerja** (tutorial di bagian berikut).
6. **PR wajib direview sebelum merge, dan hanya ketua yang melakukan merge.**
   - **PR anggota:** ketua mereview dan menekan **Approve** di GitHub sebelum merge, supaya jejak review tercatat di PR. Perubahan kontrak API wajib disetujui FS dan AI, dan perubahan skema database wajib disetujui FS dan DS: ketua menunggu approval pemilik path itu sebelum merge.
   - **PR ketua:** boleh di-merge ketua tanpa approval anggota lain, termasuk bila menyentuh kontrak API, skema database, atau PRD. Sebagai gantinya, setelah merge ketua mengumumkan PR itu di grup tim beserta ringkasan perubahannya. Anggota yang path-nya terdampak wajib sync fork, membaca perubahannya, lalu membalas di grup atau di PR bahwa sudah membaca. Keberatan disampaikan lewat komentar di PR atau PR koreksi.
   - Semua PR juga wajib lulus CI otomatis: check **CI lulus** harus hijau (bagian "CI (GitHub Actions)"). Karena `main` tidak diproteksi, aturan ini dijaga ketua dengan tidak menekan merge selama check itu merah atau belum selesai.
7. **Merge memakai squash merge**, lalu branch tugas dihapus (di fork untuk anggota, di upstream untuk ketua).
8. **Rahasia dan data mentah tidak pernah di-commit:** file `.env`, key Supabase, token service, dan data asli dari Mas Fawad.
9. **Setiap PR menyebut kode tugasnya** di judul, supaya progres di PRD dan Notion bisa dilacak dari GitHub.

Dengan fork, eksperimen tiap anggota tidak mengotori repo tim dan riwayat upstream hanya berisi hasil yang sudah direview. Konsekuensinya, setiap anggota wajib rajin menyinkronkan fork-nya dengan upstream; caranya ada di bagian "Fork dan upstream".

## Struktur repo

Satu folder per service dan satu folder per path, sesuai keputusan D8 di dokumen system design; setiap anggota hampir selalu bekerja di dalam foldernya sendiri.

```text
Capstone-Asah/
├── frontend/            # React + Vite + Tailwind                  → FS
├── backend/             # Express + Joi                            → FS
│   └── supabase/        # migrasi SQL, fungsi stok, view, seed     → FS + DS
├── ai-service/          # FastAPI, model intent & sentimen, RAG    → AI
│   ├── models/          # artefak model kecil (yang besar via Releases)
│   └── sop_docs/        # dokumen SOP sumber RAG
├── data-science/        #                                          → DS
│   ├── notebooks/       # wrangling, EDA, model prediksi
│   ├── datasets/        # data bersih: seed, intent, sentimen (train/test)
│   ├── scripts/         # impor seed, job prediksi stok
│   └── dashboard/       # Streamlit
├── docs/                # PRD, system design, OpenAPI, data dictionary, user guide, CHANGELOG
├── .github/             # PR template, CODEOWNERS, workflow CI
├── AGENTS.md            # instruksi untuk AI assistant (ada juga di tiap folder service)
├── CLAUDE.md            # pintu masuk Claude Code ke AGENTS.md
├── .gitignore
└── README.md            # dokumen utama untuk penilai
```

Repo tim: `rachmankirin/Capstone-Asah`. Setiap folder service punya `README.md` singkat (cara menjalankan) dan `.env.example`; README di root merangkum semuanya sesuai isi wajib di Project Plan (arsitektur, kamus data, evaluasi model, uji out-of-scope).

## Fork dan upstream

Setiap anggota selain ketua punya tiga salinan repo: upstream (repo tim), origin (fork milikmu di GitHub), dan lokal (folder di laptop); perubahan selalu mengalir upstream → lokal → origin → PR ke upstream. Ketua cukup punya upstream dan lokal (lihat "Khusus ketua" di akhir bagian ini).

| Nama | Apa | Contoh alamat |
| --- | --- | --- |
| upstream | Repo tim di akun GitHub ketua; sumber kebenaran, hanya ketua yang merge ke `main` | `https://github.com/rachmankirin/Capstone-Asah` |
| origin | Fork milikmu; tempat push branch tugas | `https://github.com/<username-kamu>/Capstone-Asah` |
| lokal | Folder hasil clone fork di laptop | `~/capstone/Capstone-Asah` |

![Alur fork: upstream, lokal, origin](img/alur-fork.png)

Garis putus-putus hanya dilakukan sekali saat setup; garis utuh adalah putaran harian: tarik dari upstream, kerjakan di lokal, push ke origin, lalu PR ke upstream.

**Setup sekali di awal (tiap anggota selain ketua, sebelum 20 Nov):**

1. Buka repo upstream di GitHub → tombol **Fork** → owner = akun pribadimu → **Create fork**.
2. Clone fork-mu (bukan upstream) ke laptop.
3. Daftarkan repo tim sebagai remote bernama `upstream`.
4. Kunci push ke upstream sebagai pengaman, supaya `git push upstream` selalu ditolak.
5. Arahkan `main` lokal ke `upstream/main`, supaya `git pull` di `main` selalu mengambil dari repo tim.
6. Cek hasilnya dengan `git remote -v`.

```bash
# 2. clone fork milikmu
git clone https://github.com/<username-kamu>/Capstone-Asah.git
cd Capstone-Asah

# 3. tambahkan repo tim sebagai upstream
git remote add upstream https://github.com/rachmankirin/Capstone-Asah.git

# 4. pengaman: tolak semua push ke upstream
git remote set-url --push upstream no_push

# 5. main lokal mengikuti upstream/main
git fetch upstream
git branch --set-upstream-to=upstream/main main

# 6. cek
git remote -v
# origin    https://github.com/<username-kamu>/Capstone-Asah.git (fetch)
# origin    https://github.com/<username-kamu>/Capstone-Asah.git (push)
# upstream  https://github.com/rachmankirin/Capstone-Asah.git (fetch)
# upstream  no_push (push)
```

**Masalah yang sering terjadi:**

| Gejala | Penyebab | Cara memperbaiki |
| --- | --- | --- |
| `git push upstream` ditolak | Memang disengaja (langkah 4) | Push ke `origin`, lalu buka PR |
| Halaman fork bertuliskan "X commits behind" | Fork belum disinkronkan | Jalankan langkah sinkron di Alur kerja harian, atau tombol **Sync fork** di halaman fork |
| Terlanjur commit di `main` | Lupa membuat branch | `git branch fs/FS-xx-nama` (simpan commit ke branch baru), lalu `git switch main`, `git reset --hard upstream/main`, `git push --force origin main`. Force push hanya boleh ke fork sendiri, tidak pernah ke upstream |
| PR berisi commit lama yang sudah di-merge | Branch dibuat dari `main` yang belum disinkronkan | Di branch itu jalankan `git fetch upstream` lalu `git merge upstream/main`, push lagi |
| Konflik saat `git merge upstream/main` | Ada perubahan di file yang sama | Selesaikan di folder path sendiri; konflik di folder path lain ditanyakan ke pemiliknya dulu |
| `git branch -d` menolak menghapus branch setelah PR di-merge | Squash merge membuat commit baru di upstream | Pakai `git branch -D <nama-branch>` setelah memastikan PR sudah merged |

**Khusus ketua:** ketua meng-clone upstream langsung, sehingga `origin` miliknya adalah upstream itu sendiri. Branch tugas di-push ke upstream, lalu PR dibuka dari branch itu ke `main` di repo yang sama dan di-merge ketua sendiri, diikuti pengumuman di grup (aturan 6). Langkah 3–5 di atas dilewati, dan jangan pernah menjalankan `git push origin main`.

```bash
# setup sekali
git clone https://github.com/rachmankirin/Capstone-Asah.git
cd Capstone-Asah

# tiap tugas
git switch main
git pull origin main
git switch -c docs/readme-kerangka
# ... commit ...
git push -u origin docs/readme-kerangka
# buka PR: base main ← compare docs/readme-kerangka

# setelah PR di-merge
git switch main
git pull origin main
git branch -D docs/readme-kerangka
```

## Alur kerja harian

Sembilan langkah dari ambil tugas sampai merge, setelah setup fork selesai; langkah 2 (sinkron dengan upstream) dan langkah terakhir (mengabari tim) yang paling sering lupa.

1. **Ambil tugas** yang kolom Menunggu-nya kosong di PRD, ubah statusnya jadi In Progress di Notion.
2. **Sinkronkan `main`** lokal dengan upstream, lalu dorong ke `main` fork-mu supaya ikut terbaru.
3. **Buat branch** dari `main` yang sudah sinkron, dengan nama sesuai format (bagian berikut).
4. **Commit kecil dan sering.** Cek `git status` sebelum `git add`; jangan asal `git add .` supaya `.env` atau data tidak ikut.
5. **Ikuti perubahan upstream** kalau branch sudah lebih dari sehari atau ada PR lain yang baru di-merge di folder yang sama: gabungkan `upstream/main` ke branch-mu.
6. **Push branch ke origin** (fork-mu), bukan ke upstream.
7. **Buka PR dari fork ke upstream:** base repository = repo tim, base = `main`; head repository = fork-mu, compare = branch tugasmu. Centang **Allow edits by maintainers**, lalu isi template PR.
8. **Tanggapi review** dengan commit baru di branch yang sama lalu push ke origin; PR ikut ter-update otomatis.
9. **Setelah PR di-merge:** hapus branch di fork, sinkronkan `main` lagi, hapus branch lokal, ubah status di Notion jadi Done, dan kabari anggota di kolom Ditunggu oleh.

```bash
# 2. sinkron main dengan upstream, lalu perbarui fork
git switch main
git pull upstream main
git push origin main

# 3. buat branch tugas
git switch -c fs/FS-07-pos-kasir

# 4. commit
git status
git add frontend/src/pages/Kasir.jsx
git commit -m "feat(fs): FS-07 halaman kasir memotong stok etalase"

# 5. ikuti perubahan upstream (di dalam branch tugas)
git fetch upstream
git merge upstream/main

# 6. push ke fork, lalu buka PR di GitHub (tombol Compare & pull request)
git push -u origin fs/FS-07-pos-kasir

# 9. setelah PR di-merge
git switch main
git pull upstream main
git push origin main
git branch -D fs/FS-07-pos-kasir
```

Kalau `git merge upstream/main` menimbulkan konflik di folder path lain, jangan diselesaikan sendiri; tanya pemilik folder itu dulu. Masalah umum lainnya ada di tabel bagian "Fork dan upstream".

## Penamaan branch dan commit

Nama branch dan pesan commit selalu memuat kode tugas PRD, supaya siapa pun bisa tahu tugas mana yang sedang dikerjakan hanya dari daftar branch.

**Branch:** `<path>/<KODE>-<deskripsi-singkat>`, huruf kecil kecuali kode tugas, kata dipisah tanda hubung.

| Branch | Untuk |
| --- | --- |
| `fs/FS-07-pos-kasir` | Tugas Full-Stack |
| `ai/AI-04-model-intent` | Tugas Gen AI |
| `ds/DS-03-data-wrangling` | Tugas Data Science |
| `docs/readme-evaluasi-model` | Dokumentasi lintas path |
| `hotfix/stok-negatif-di-kasir` | Perbaikan mendesak di `main` (alur PR sama, review dipercepat) |

**Commit:** `<type>(<scope>): <KODE> <ringkasan>`. Scope = `fs`, `ai`, `ds`, atau `docs`. Ringkasan berupa kalimat perintah, maksimal 72 karakter, boleh bahasa Indonesia.

| Type | Dipakai untuk | Contoh |
| --- | --- | --- |
| feat | Fitur baru | `feat(fs): FS-06 mutasi goreng freezer ke etalase` |
| fix | Perbaikan bug | `fix(fs): FS-07 tolak transaksi saat stok etalase kurang` |
| data | Dataset, seed, kamus data | `data(ds): DS-05 tambah 40 contoh intent keluhan` |
| model | Training, evaluasi, artefak model | `model(ai): AI-04 bandingkan logreg dan indobert` |
| test | Menambah atau mengubah pengujian | `test(ai): AI-09 uji 10 pertanyaan out-of-scope` |
| docs | README, dokumen di docs/ | `docs: tambah data dictionary transaksi` |
| refactor | Ubah struktur kode tanpa ubah perilaku | `refactor(fs): pisah service stok dari controller` |
| chore | Konfigurasi, dependensi, CI | `chore: tambah workflow build frontend` |

Nama model di contoh commit `model(ai)` hanya ilustrasi format; pilihan model tetap keputusan AI di AI-04.

## Pull request dan review

Reviewer adalah rekan satu path untuk perubahan di dalam path, dan perwakilan path lain untuk perubahan di titik sambungan (kontrak API, skema DB, dataset); review diberikan paling lambat 1 hari setelah diminta.

**Judul PR:** `[KODE] ringkasan`, mis. `[FS-07] POS kasir memotong stok etalase`. Hanya ketua yang menekan merge (aturan 6): PR anggota setelah approval yang dibutuhkan lengkap, PR ketua setelah selesai direview ketua sendiri.

**Dokumentasi wajib ikut di PR yang sama** (tabel lengkap di PRD bagian "Perubahan dan fitur baru"). Reviewer menolak PR yang mengubah perilaku tanpa memperbarui dokumennya.

**CHANGELOG ditulis ketua setelah merge, bukan di PR.** PR yang terbuka bersamaan selalu konflik kalau semuanya menambah baris di posisi yang sama, jadi:

- PR **tidak mengubah** `docs/CHANGELOG.md`. Penulis PR menulis usulan barisnya di bagian **Baris CHANGELOG** pada deskripsi PR (tanpa tanggal).
- Setelah squash merge, ketua menyalin baris itu ke `docs/CHANGELOG.md` dengan tanggal merge, lewat PR ketua `[docs] CHANGELOG ...`. Satu PR boleh memuat beberapa baris sekaligus, paling lambat di akhir hari merge.
- PR ketua lain boleh langsung menulis barisnya sendiri di `docs/CHANGELOG.md`, asalkan di-merge sebelum PR anggota berikutnya.

| Yang diubah | Reviewer wajib |
| --- | --- |
| `frontend/`, `backend/` (selain `supabase/`) | FS lainnya (Fawwaz ↔ Raditya) |
| `backend/supabase/` (skema, fungsi stok, view) | 1 FS + 1 DS |
| `ai-service/` | AI lainnya (Ulya ↔ Meiza) |
| Kontrak API di `docs/` atau endpoint baru/berubah | 1 FS + 1 AI |
| `data-science/` | DS lainnya (Abdur ↔ Anggun) |
| `data-science/datasets/` untuk intent dan sentimen | 1 DS + 1 AI |
| `README.md` di root, `docs/` lainnya, `.github/` | Ketua |
| PR yang menyentuh lebih dari satu path | Ditambah ketua |

**Template PR** (disimpan sebagai `.github/pull_request_template.md`, otomatis muncul saat membuka PR):

```markdown
## Tugas
Kode tugas PRD: FS-xx / AI-xx / DS-xx
Issue usulan (khusus fitur di luar PRD): #

## Apa yang berubah
- 

## Cara menguji
- 

## Dokumentasi yang diperbarui
- 

## Checklist
- [ ] Memenuhi kolom "Selesai jika" di PRD
- [ ] Dokumentasi diperbarui sesuai tabel "Perubahan dan fitur baru" di PRD
- [ ] Baris CHANGELOG ditulis di bagian "Baris CHANGELOG" di bawah (jangan ubah `docs/CHANGELOG.md`)
- [ ] Fitur di luar PRD sudah disetujui ketua lewat issue usulan
- [ ] Tidak ada .env, key, token, atau data mentah yang ikut ter-commit
- [ ] Jika kontrak API / skema DB / dataset berubah, reviewer path terkait sudah diminta
- [ ] Untuk perubahan tampilan: screenshot dari layar HP dilampirkan

## Baris CHANGELOG
<!-- Satu baris, tanpa tanggal; ketua menyalinnya ke docs/CHANGELOG.md setelah merge -->
- [KODE] ringkasan · dokumen yang diperbarui

## Membuka tugas berikutnya
Tugas yang tidak lagi menunggu setelah PR ini di-merge: 
```

**CODEOWNERS** (disimpan sebagai `.github/CODEOWNERS`, GitHub otomatis meminta review dari pemilik folder). Ganti tanda kurung siku dengan username GitHub masing-masing:

```text
/frontend/                   @[fawwaz] @[raditya]
/backend/                    @[fawwaz] @[raditya]
/backend/supabase/           @[fawwaz] @[raditya] @[abdur] @[anggun]
/ai-service/                 @[ulya] @[meiza]
/data-science/               @[abdur] @[anggun]
/data-science/datasets/      @[abdur] @[anggun] @[ulya] @[meiza]
/docs/                       @[abdur] @[anggun]
/README.md                   @[abdur] @[anggun]
/.github/                    @[abdur] @[fawwaz]
```

Setiap folder punya minimal dua pemilik karena GitHub tidak mengizinkan penulis PR menyetujui PR-nya sendiri, sehingga PR anggota selalu bisa disetujui pemilik lain. PR ketua tidak butuh approval (aturan 6); permintaan review otomatis dari CODEOWNERS pada PR ketua berfungsi sebagai pemberitahuan ke pemilik folder.

## CI (GitHub Actions)

Setiap PR ke `main` dan setiap push ke `main` menjalankan `.github/workflows/ci.yml` (dipasang ketua, 8 Des); job per folder hanya jalan kalau folder itu berubah, dan check **CI lulus** merangkum hasil semuanya.

| Job | Jalan kalau berubah | Perintah (dijalankan dari dalam folder) |
| --- | --- | --- |
| backend | `backend/` | Node 22: `npm ci`, `npm run typecheck`, `npm test` |
| frontend | `frontend/` | Node 22: `npm ci`, `npx tsc -b`, `npx eslint src`, `npx vite build` |
| ai-service | `ai-service/` | Python 3.11: `pip install -r requirements.txt`, `python -m pytest tests -v` |
| data-science | `data-science/` | Python 3.11: `pip install -r requirements.txt -r dashboard/requirements.txt pytest==9.2.0`, `python -m pytest tests dashboard/tests -v` |
| CI lulus | selalu | Merah kalau ada job di atas yang gagal; job yang dilewati karena foldernya tidak berubah dihitung lulus |

Mengubah `.github/workflows/ci.yml` menjalankan keempat job sekaligus.

- **Sebelum push**, jalankan perintah job foldermu di laptop supaya CI tidak merah karena hal yang bisa dicek sendiri.
- **CI tidak memakai secret.** PR dari fork memang tidak menerima secret repo, jadi tes wajib memakai mock atau nilai dummy (backend: `tests/setup.ts`). Pengecekan yang butuh Gemini, Ollama, Supabase asli, atau unduhan model tetap jadi script manual di luar pola `test_*.py`, seperti `ai-service/tests/check_chroma.py`.
- **Kalau CI merah**, buka tab Checks di PR, klik job yang merah, perbaiki di branch yang sama, lalu push lagi.
- **Kalau `npm ci` gagal** karena `package-lock.json` tidak sinkron dengan `package.json`, jalankan `npm install` di laptop lalu commit kedua file itu bersama.

## Yang tidak boleh masuk repo

Rahasia, data mentah, folder hasil build, dan model berukuran besar tidak pernah di-commit; `.gitignore` di root di bawah ini menjaganya sejak commit pertama.

```gitignore
# Rahasia
.env
.env.*
!.env.example

# Node
node_modules/
dist/

# Python
__pycache__/
*.pyc
.venv/
venv/
.ipynb_checkpoints/

# Data mentah dan artefak besar
data-science/raw/
ai-service/chroma_db/
*.gguf
*.safetensors
*.pt
*.bin

# OS dan editor
.DS_Store
.vscode/
.idea/
```

- **Data mentah dari Mas Fawad** disimpan di Google Drive tim, bukan di repo. Yang masuk `data-science/datasets/` hanya data yang sudah dibersihkan dan bebas identitas.
- **Model:** artefak kecil yang dibutuhkan saat deploy boleh di-commit di `ai-service/models/`. GitHub menolak file di atas 100 MB, jadi model besar diunggah ke GitHub Releases dan tautannya ditulis di README.
- **ChromaDB** dibangun ulang dari `ai-service/sop_docs/` dengan script, bukan di-commit.
- **Notebook** final boleh disimpan bersama output-nya sebagai bukti analisis untuk penilai, tetapi jangan mencetak tabel data besar di output.
- **Kalau rahasia terlanjur ter-commit:** segera ganti key-nya (mis. di dashboard Supabase), lalu kabari ketua. Menghapus commit saja tidak cukup karena riwayat git tetap menyimpannya.

## Issue, label, dan rilis

Papan tugas tetap di Notion; GitHub Issues dipakai untuk bug dan temuan pengujian (sesuai catatan pengujian di Project Plan bagian F), dan setiap milestone ditandai tag rilis.

**Issue bug:** judul `[bug][KODE] ringkasan`, isi berupa langkah reproduksi, hasil yang diharapkan, hasil yang terjadi, dan screenshot dari HP. PR perbaikannya menulis `Closes #<nomor>` supaya issue tertutup otomatis saat merge.

| Label | Arti |
| --- | --- |
| path:fs, path:ai, path:ds | Path yang menangani |
| type:bug | Perilaku salah atau error |
| type:feature | Fitur atau tugas baru di luar PRD |
| wajib, tambahan | Mengikuti kolom Jenis di PRD |
| blocked | Menunggu tugas atau jawaban lain; sebutkan apa yang ditunggu di komentar |
| kontrak | Mengubah kontrak API, skema DB, atau format dataset; butuh review lintas path |

**Tag rilis** (dibuat ketua dari `main` setelah target minggu itu tercapai):

| Tag | Tanggal | Isi |
| --- | --- | --- |
| v0.1.0 | 26 Nov | Kontrak API, skema DB, dataset bersih, struktur repo (target Minggu 1) |
| v0.2.0 | 3 Des | Stok 2 tahap dan POS jalan, endpoint FastAPI di Swagger, EDA dan model prediksi (target Minggu 2); bahan Laporan Kemajuan 4–6 Des |
| v0.9.0 | 10 Des | Semua fitur utama end-to-end di URL publik (H-12) |
| v1.0.0 | 20 Des | Versi yang dikumpulkan sebagai final deliverables |

Tag dibuat ketua dari `main` upstream, lewat halaman GitHub **Releases → Draft a new release → Choose a tag** (ketik mis. `v0.1.0`, pilih *Create new tag on publish*) → target `main` → isi judul dan catatan dari kolom Isi di tabel → **Publish release**. Bisa juga dari clone ketua: `git switch main && git pull origin main`, lalu `git tag -a v0.1.0 -m "Minggu 1"` dan `git push origin v0.1.0`. Anggota cukup menjalankan `git fetch upstream --tags` untuk melihat tag baru.

## Setup awal repo oleh ketua

Selesaikan sebelum 19 Nov supaya semua anggota sudah memakai alur ini sejak hari pertama Minggu 1 (20 Nov).

- [x] Buat repo upstream di akun GitHub ketua: `rachmankirin/Capstone-Asah` (private).
- [x] Undang 5 anggota sebagai collaborator dengan akses **Write**. Akses ini dibutuhkan agar approval mereka dihitung dan CODEOWNERS berlaku; aturan tim melarang push langsung ke `main` dan melarang anggota push branch ke upstream.
- [ ] Commit awal langsung di `main` upstream (satu-satunya pengecualian): struktur folder, `.gitignore`, kerangka `README.md`, `.env.example` tiap service, `.github/pull_request_template.md`, `.github/CODEOWNERS` dengan username asli.
- [x] Proteksi `main`: **tidak dipasang di Settings** (keputusan ketua, 25 Nov). Merge dijaga ketua sesuai aturan 6. Kalau nanti dipasang: Settings → Rules/Branches → wajib PR sebelum merge, minimal 1 approval, wajib review Code Owners, wajib lulus status check **CI lulus**, larang force push dan penghapusan branch, dan pemilik repo tidak boleh ada di daftar bypass.
- [ ] Settings → General → Pull Requests: izinkan squash merge saja, aktifkan hapus branch otomatis setelah merge.
- [ ] Buat label sesuai tabel di atas.
- [ ] FS menghubungkan `frontend/` upstream ke Vercel. Preview untuk PR dari fork bisa tertahan sampai diotorisasi anggota tim di Vercel; cek setelan proteksi fork di proyek Vercel.
- [x] CI GitHub Actions dipasang ketua (8 Des) di `.github/workflows/ci.yml` untuk backend, frontend, ai-service, dan data-science; detail di bagian "CI (GitHub Actions)". Workflow dari PR fork tidak menerima secrets repo, jadi test tidak boleh bergantung pada key Supabase asli; kalau workflow tertahan "awaiting approval", setujui di tab Actions.
- [ ] Izinkan CI jalan di PR dari fork (repo private, default mati): Settings → Actions → General → *Fork pull request workflows in private repositories* → centang **Run workflows from fork pull requests**, tanpa mencentang *Send write tokens* dan *Send secrets*. Tanpa ini CI hanya jalan di PR ketua dan push ke `main`.
- [ ] Kirim link repo dan dokumen ini ke grup tim. Tiap anggota menjalankan setup di bagian "Fork dan upstream" lalu membuat satu PR latihan dari fork-nya (mis. menambah nama dan perannya di README); ketua membuat PR latihan dari branch. Target sebelum 20 Nov.
