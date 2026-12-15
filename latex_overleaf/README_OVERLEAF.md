# Paket LaTeX Siap Diunggah ke Overleaf

## Cara unggah

1. Buka Overleaf.
2. Pilih **New Project → Upload Project**.
3. Unggah `laporan_latex_overleaf_ready.zip`.
4. Pastikan dokumen utama yang dipakai adalah `main.tex`.
5. Klik **Recompile**.

## Struktur paket

```text
main.tex
mathcomp.sty
Definitions/
  mdpi.cls
  mdpi.bst
  ...
kode/
  sketch.ino
  pengolahan.py
  grafik.gp
grafik/
  data_sintetis_ht.pdf
  data_sintetis_vt.pdf
  data_sintetis_qh.pdf
```

`Definitions/` dipertahankan dari template resmi MDPI. Berkas `mathcomp.sty` adalah shim kompatibilitas kecil untuk dependensi lama yang dimuat oleh kelas MDPI; berkas ini tidak mengubah `Definitions/mdpi.cls`. PDF logo di dalam `Definitions/` adalah aset turunan dari logo EPS resmi agar kompilasi berjalan konsisten.

## Status isi laporan

- Alur kerja proyek ditulis sebagai narasi, bukan daftar sembilan tahapan.
- Gnuplot, Python, Wokwi, model Torricelli, RK4, ketidakpastian, alarm persisten, tabel, grafik, dan referensi sudah dimasukkan.
- Tiga grafik yang disertakan adalah **data sintetis/validasi software**, bukan hasil eksperimen fisik.
- Placeholder identitas penulis, afiliasi, kontribusi, ucapan terima kasih, dan parameter eksperimen tetap dipertahankan.
- Data sensor nyata, kalibrasi, foto/skema rangkaian aktual, dimensi terukur, dan ulangan eksperimen harus ditambahkan sebelum naskah diklaim sebagai validasi fisik.

## Kompilasi lokal

Pada pemeriksaan lokal, `main.tex` berhasil dikompilasi dua pass dengan `pdflatex`. Overleaf biasanya menyediakan paket LaTeX yang lebih lengkap; jika Overleaf meminta dokumen utama, pilih `main.tex`.

## Catatan penting

- Jangan menghapus folder `Definitions/`.
- Jangan mengganti label `data sintetis` menjadi `data eksperimen` tanpa CSV sensor nyata.
- Ganti gambar sintetis hanya setelah grafik dari data sensor nyata tersedia.
- Opsi kelas menggunakan `sensors`, salah satu nama jurnal MDPI yang valid untuk naskah bertema sensor.
