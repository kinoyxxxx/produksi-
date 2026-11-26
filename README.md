# funlive-render — Uji Route Render GitHub Actions

Tujuan: membuktikan render video PANJANG Fun Live (1920×1080) bisa jalan di
GitHub Actions, BUKAN di VM lokal (perintah user 2026-11-26). Paket ini adalah
UJI ROUTE skala kecil — bukan produksi beneran.

## Isi repo

| Berkas | Fungsi |
|---|---|
| `.github/workflows/render-test.yml` | Workflow `workflow_dispatch`: install ffmpeg + font dari repo → jalankan `render_test.py` → upload artifact `funlive-render-test` |
| `render_test.py` | Render uji pure-stdlib (hanya memanggil ffmpeg/ffprobe) |
| `assets/clips/clip1–4.mp4` | 4 klip sumber 1920×1080, ±7 dtk, total ±4,1 MB |
| `assets/thumb.jpg` | Frame pembuka statis 1920×1080 (judul Anton) |
| `assets/lut-tealgold.cube` | LUT produksi asli (dari video-244-cermin) |
| `assets/vignette.png` | Vignette overlay 1920×1080 |
| `assets/subs.ass` | Subtitle karaoke contoh (Poppins ExtraBold, pola produksi) |
| `assets/audio-bed.mp3` | Potongan Bed A (28 dtk) untuk uji loudnorm |
| `assets/fonts/` | Anton-Regular, Poppins-Bold, Poppins-ExtraBold |

Total repo ±5 MB (output/ di-gitignore).

## Rantai yang diuji (sama seperti produksi)

Frame statis 29 frame (hard cut) → 4 klip crossfade 6 frame (xfade) →
grade `eq saturation 1.10 → lut3d teal-gold → vignette overlay → grain
noise=alls=5:allf=t → watermark drawtext "FUN LIVE"` → **trim → setpts →
subtitles** (urutan wajib, pelajaran V216) → mux audio bed dengan loudnorm
dua pass I=-15/TP=-2. Target: 649 frame = 27,04 dtk @24fps, CRF 26 preset
medium (sama seperti produksi).

## Cara pakai (setelah repo ada di GitHub)

1. Tab **Actions** → workflow **render-test** → **Run workflow**.
2. Tunggu job selesai (± beberapa menit), unduh artifact
   **funlive-render-test** — isinya MP4 hasil + `render-log.txt` +
   `probe.json` + 2 still.

## Hasil uji lokal (dry-run di VM, 2026-11-26) — SKRIP TERBUKTI JALAN

- ffprobe: **1920×1080, 24/1 fps, h264 + AAC 48 kHz, durasi 27,042 dtk
  (persis 649 frame), 5.621.311 B**.
- Still @3s dan @14s terverifikasi visual: subtitle karaoke Poppins
  ExtraBold terbaca dengan highlight kuning per kata, LUT teal-gold aktif,
  vignette aktif, watermark "FUN LIVE" tampil.
- Waktu encode video lokal 522 dtk — TIDAK representatif (VM 1,5 CPU
  berbagi + sedang render V244 bersamaan). Angka resmi menunggu run CI.

## Status route GitHub: TERBLOKIR di pembuatan repo (2026-11-26)

- SSH git ke GitHub SEHAT: terautentikasi sebagai `kinoyxxxx`
  (ls-remote repo vault berhasil).
- `gh` CLI terpasang tapi TIDAK login; tidak ada GH_TOKEN/kredensial API
  di mesin → `gh repo create` gagal.
- `git push` ke repo yang belum ada → `ERROR: Repository not found`
  (GitHub memang tidak membuat repo lewat push).

### Langkah user yang dibutuhkan (salah satu, ±1 menit)

**Opsi A (paling cepat):** buka https://github.com/new — Owner `kinoyxxxx`,
nama `funlive-render`, pilih **Private**, TANPA centang README/gitignore →
Create repository. Setelah itu Fox push + picu workflow dari sini? Picu
`workflow_dispatch` tetap butuh API/web: user klik **Run workflow** di tab
Actions (atau lanjut Opsi B).

**Opsi B:** login-kan gh di mesin ini sekali saja: jalankan
`gh auth login` (GitHub.com → HTTPS → login via browser) — setelah itu Fox
bisa membuat repo, memicu workflow, dan mengunduh artifact sendiri,
end-to-end tanpa langkah user lagi.

## Ekstrapolasi kasar render 11 menit 1080p (estimasi, menunggu bukti CI)

Runner ubuntu-latest = 4 vCPU khusus. Rantai grade produksi (lut3d + grain
+ overlay + subtitle) di 1080p lazimnya ±15–35 fps → pass grade 15.840 frame
≈ 8–18 menit; ditambah encode segmen + loudnorm, total kasar **±15–30 menit
per video 11 menit**. Jauh di dalam batas job 6 jam; kuota Actions repo
privat (free 2.000 menit/bulan) cukup untuk ±60–100 render/bulan.
