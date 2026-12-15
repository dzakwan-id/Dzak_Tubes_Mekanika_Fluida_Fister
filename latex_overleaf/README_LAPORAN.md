# Paket laporan LaTeX proyek tangki

## Isi

- `main.tex`: naskah utama dengan format kelas MDPI.
- `mathcomp.sty`: shim kompatibilitas untuk dependensi lama kelas MDPI.
- `kode/sketch.ino`: program Arduino Uno dan HC-SR04.
- `kode/pengolahan.py`: pipeline pengolahan data Python.
- `kode/grafik.gp`: script Gnuplot.
- `grafik/data_sintetis_*.pdf`: grafik validasi software berbasis data sintetis.
- `Definitions/`: folder template MDPI resmi yang dipertahankan.

## Status validitas

Konsistensi kode, model piecewise, alarm persisten, metadata, lima ulangan sintetis, uji konvergensi RK4, dan ekspor grafik telah diuji. Angka pada Results dan grafik yang disertakan adalah simulasi/data sintetis; bukan hasil pengukuran eksperimen fisik.

Eksperimen fisik masih memerlukan CSV serial asli, kalibrasi HC-SR04, foto atau skema rangkaian aktual, geometri terukur, spesifikasi alat, serta ulangan independen. Placeholder identitas, kontribusi, dan ucapan terima kasih sengaja dipertahankan.

## Alur pengembangan lanjutan

1. Isi identitas dan afiliasi penulis.
2. Jalankan rangkaian fisik dan simpan CSV mentah beserta metadata.
3. Kalibrasi sensor terhadap pengukuran rujukan.
4. Jalankan `pengolahan.py` pada minimal lima ulangan independen per kondisi.
5. Jalankan `grafik.gp` untuk data eksperimen yang sudah diperiksa.
6. Ganti grafik sintetis dan isi Results hanya dengan hasil pengukuran nyata.
7. Kompilasi ulang `main.tex` di Overleaf.
