# Chalkboard Lyric Video — Skill untuk Muse

Skill ini membuat video lirik vertikal bergaya tulisan kapur warna-warni di papan tulis hitam, lengkap dengan coretan kapur (not musik, hati, bintang, bunga, matahari, spiral, panah) yang digambar bertahap, tersinkron kata per kata dengan lagu.

Contoh hasil: video lirik "Yoru ni Kakeru" (YOASOBI) versi romaji, 40 detik, 540x960 @ 30fps, dirender dalam waktu sekitar 79 detik.

## Cara memasang

1. Salin folder `chalk_lyric_video` ini ke folder skill kustom Muse kamu, yaitu `~/workspace/custom-skills/`.
2. Pastikan tersedia di mesin kamu: Python 3 dengan Pillow dan numpy, FFmpeg, Node tidak diperlukan. Untuk penyelarasan lirik otomatis siapkan juga `faster-whisper` dan `yt-dlp`.
3. Unduh font tulisan tangan Caveat Bold dari Google Fonts (gratis) dan catat lokasinya. Untuk lirik Jepang, gunakan font Klee One.

## Cara memakai

Sebut saja lagunya ke Muse kamu, misalnya "buatkan video lirik kapur untuk lagu X". Muse akan mengikuti `SKILL.md`:

1. Mengambil lirik resmi dari LRCLIB dengan `scripts/fetch_lyrics.py`.
2. Mengunduh audio dan memotong bagian chorus sekitar 40 detik.
3. Menyelaraskan timing kata dengan `scripts/transcribe_lyrics.py` (faster-whisper).
4. Menyusun `project.json` berisi baris lirik, warna kapur, dan coretan, mengikuti contoh di `templates/project.template.json` dan panduan di `references/visual-style.md`.
5. Memeriksa proyek dengan quality gate `scripts/lint_chalk.py` sampai 0 error. Gate ini menolak lirik yang tidak persis sama dengan lirik resmi, warna yang kurang dari 4, dan timing yang tumpang tindih.
6. Merender video dengan `scripts/render_chalk.py` (Pillow + FFmpeg).

## Isi folder

- `SKILL.md` — aturan dan workflow utama
- `skill.yaml` — metadata skill
- `scripts/` — pengambil lirik, penyelarasan kata, quality gate, dan renderer
- `templates/` — contoh file proyek
- `references/` — panduan gaya visual dan catatan pelajaran produksi

## Lisensi

Gunakan dan ubah dengan bebas. Lirik dan audio lagu tetap milik pemegang hak ciptanya masing-masing, gunakan hasil video sesuai ketentuan platform tempat kamu mengunggahnya.
