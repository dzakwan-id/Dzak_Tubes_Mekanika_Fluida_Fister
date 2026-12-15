# Simulasi Wokwi: pemantauan tangki dan deteksi kebocoran

## Status data
Wokwi tidak mensimulasikan aliran air. Saat `MODE_SIMULASI 1`, tinggi air dibangkitkan dari model Torricelli di dalam sketch. Keluaran tersebut adalah **data sintetis untuk uji perangkat lunak**, bukan data eksperimen. Jangan memasukkannya ke bagian Results sebagai pengukuran.

## Rangkaian

| Komponen | Pin komponen | Arduino Uno |
|---|---|---|
| HC-SR04 | VCC | 5V |
| HC-SR04 | GND | GND |
| HC-SR04 | TRIG | D9 |
| HC-SR04 | ECHO | D10 |
| Buzzer | positif | D8 |
| Buzzer | negatif | GND |

## Model dan parameter uji

- `H = TINGGI_SENSOR = 30 cm`: jarak sensor ke pusat lubang.
- `A = LUAS = 300 cm2`: luas penampang tangki.
- `H0 = 20 cm`: tinggi awal air di atas lubang.
- `CD = 0,60`, `DIAM_LUBANG = 0,30 cm`: lubang utama.
- `T_BOCOR = 60 s`, `DIAM_BOCOR = 0,80 cm`, `CD_BOCOR = 0,60`: lubang tambahan pada mode simulasi.
- `SELANG = 5 s`, `BATAS = 0,5 cm` per interval.
- `KONFIRMASI_BOCOR = 2`: dua event berturut-turut diperlukan sebelum alarm aktif.
- `ALARM_PERSISTEN = true`: setelah aktif, alarm tetap aktif sampai Arduino di-reset.

Setiap CSV memiliki kolom:

```text
waktu_s,tinggi_cm,volume_L,debit_mL_s,bocor,alarm_status
```

`bocor` adalah event pada interval tersebut. `alarm_status` adalah status latch persisten. Baris berawalan `#` berisi metadata dan dilewati oleh Python.

## Menjalankan di Wokwi

1. Buka <https://wokwi.com> dan buat proyek Arduino Uno.
2. Salin `sketch.ino` dan `diagram.json` dari folder ini.
3. Jalankan proyek dan buka Serial Monitor.
4. Salin keluaran CSV ke berkas baru. Simpan komentar `#` karena komentar tersebut membawa metadata.
5. Untuk mode sensor, ubah `#define MODE_SIMULASI 1` menjadi `0`.
6. Pada mode sensor/Wokwi, ubah slider HC-SR04 perlahan dan ulangi pengujian dengan kondisi tanpa kebocoran, perubahan besar, perubahan kecil, dan gangguan permukaan.

## Pengujian perangkat lunak yang dapat direproduksi

Dari folder `python_tangki`:

```bash
python3 buat_csv_uji.py --keluar data_sintetis.csv --seed 1
python3 pengolahan.py data_sintetis.csv --keluar hasil_sintetis
python3 test_pipeline.py
```

Perintah terakhir memeriksa kesesuaian solusi piecewise Python dengan generator, konvergensi RK4, pembacaan diameter dari metadata, lima ulangan untuk `u_A` antarulangan, dan latch alarm. Semua keluaran tetap berlabel sintetis.

## Batasan yang harus ditulis dalam laporan

- Wokwi hanya memeriksa logika Arduino, format CSV, dan respons alarm; Wokwi bukan validasi sensor air nyata.
- Data sintetis tidak boleh menggantikan minimal lima ulangan eksperimen untuk setiap kondisi.
- `BATAS` mendeteksi penurunan cepat per interval. Kebocoran sangat lambat dapat tidak memicu event meskipun status sistem belum pernah aktif.
- Kalibrasi HC-SR04, geometri tangki, diameter lubang, foto rangkaian, dan data eksperimen nyata harus berasal dari pengukuran aktual.
