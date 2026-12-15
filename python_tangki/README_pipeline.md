# Pipeline validasi proyek tangki

## 1. Prasyarat data eksperimen

Setiap CSV eksperimen harus menyimpan data mentah dari Serial Monitor dan mempertahankan metadata pada komentar. Header minimal:

```text
waktu_s,tinggi_cm,volume_L,debit_mL_s,bocor
```

Header keluaran sketch terbaru memiliki tambahan `alarm_status`:

```text
waktu_s,tinggi_cm,volume_L,debit_mL_s,bocor,alarm_status
```

Tambahkan metadata yang benar-benar diukur, bukan nilai bawaan, misalnya:

```text
# metadata: H_cm=...; A_cm2=...; h0_cm=...; d_lubang_cm=...; Cd=...
# metadata: ada_bocor=tidak; t_bocor_s=...; d_bocor_cm=...; Cd_bocor=...
```

Simpan satu file untuk satu ulangan dan gunakan nama yang memuat kondisi serta nomor ulangan.

## 2. Desain minimum yang direkomendasikan

Rencana yang masih harus disetujui dosen: dua parameter, sedikitnya tiga nilai tiap parameter, dan sedikitnya lima ulangan independen per kombinasi. Kandidat yang sudah didukung kode adalah diameter lubang dan tinggi awal air. Kode tidak menganggap data sintetis sebagai bukti terpenuhinya desain eksperimen.

## 3. Menjalankan pengolahan

```bash
python3 pengolahan.py /path/kondisi_d030_ulang_*.csv --keluar hasil_d030
```

Jika metadata tidak tersedia, nilai dapat dioverride sementara melalui `--diameter`, `--h0`, `--t-bocor`, `--diam-bocor`, `--cd`, dan `--cd-bocor`. Untuk laporan final, metadata per file lebih dapat ditelusuri daripada parameter global.

Keluaran utama:

- `ringkasan_hasil.json`: metadata, nilai `Cd`, galat uji, ketidakpastian, alarm, dan konvergensi RK4;
- `ringkasan_hasil.txt`: ringkasan baca manusia;
- `*_ht.dat`, `*_vt.dat`, `*_qh_eksp.dat`, `*_qh_model.dat`: sumber grafik.

Fit `Cd` menggunakan segmen sebelum `t_bocor_s` atau sebelum marker alarm pertama. Model teori dan RK4 menggunakan model piecewise yang sama: lubang utama sebelum kebocoran tambahan, lalu luas efektif total sesudahnya.

## 4. Uji pipeline

```bash
python3 -m py_compile pengolahan.py buat_csv_uji.py test_pipeline.py
python3 test_pipeline.py
```

Test suite memeriksa:

1. solusi analitik piecewise terhadap generator sintetis;
2. konvergensi RK4 terhadap solusi analitik;
3. pembacaan diameter berbeda dari metadata masing-masing file;
4. ketidakpastian antarulangan dengan lima ulangan;
5. status alarm persisten setelah dua event berturut-turut.

## 5. Data sintetis untuk smoke test saja

```bash
python3 buat_csv_uji.py --keluar data_sintetis.csv --seed 1
python3 pengolahan.py data_sintetis.csv --keluar hasil_sintetis
```

Semua file dari perintah ini bertanda `SINTETIS`. Nilainya hanya memvalidasi perangkat lunak; jangan dipindahkan ke tabel Results eksperimen.

## 6. Membuat grafik

Dari folder `gnuplot_tangki`:

```bash
gnuplot -e "folder='../python_tangki/hasil_d030'; nama='kondisi_d030_ulang_1'; keluaran='hasil'; sint=0" grafik.gp
```

Keluaran yang dicari oleh laporan adalah `grafik/hasil_ht.pdf`, `grafik/hasil_vt.pdf`, dan `grafik/hasil_qh.pdf`. Untuk data sintetis, gunakan `sint=1` agar label grafik menyatakan bahwa data bukan eksperimen.

## 7. Kriteria validitas

Pipeline software dinyatakan lulus bila test suite lulus, metadata tiap file terbaca, satuan konsisten, model Python dan Arduino memakai definisi kebocoran yang sama, RK4 konvergen, serta grafik dapat dibuat ulang. Validitas eksperimen fisik belum dapat dinyatakan sebelum tersedia data sensor nyata, kalibrasi, dokumentasi rangkaian, ulangan independen, dan parameter yang benar-benar diukur.
