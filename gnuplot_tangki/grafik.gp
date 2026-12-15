# grafik.gp - Grafik h-t, V-t, dan Q-h untuk pipeline tangki
# Pemakaian dari folder ini:
# gnuplot -e "folder='../python_tangki/hasil'; nama='data_sintetis'; keluaran='hasil'; sint=1" grafik.gp

if (!exists("folder"))   folder = '../python_tangki/hasil'
if (!exists("nama"))     nama = 'data_sintetis'
if (!exists("keluaran")) keluaran = nama
if (!exists("sint"))     sint = 0
if (!exists("galatQ"))   galatQ = 1

f_ht = sprintf("%s/%s_ht.dat", folder, nama)
f_vt = sprintf("%s/%s_vt.dat", folder, nama)
f_qe = sprintf("%s/%s_qh_eksp.dat", folder, nama)
f_qm = sprintf("%s/%s_qh_model.dat", folder, nama)

lab_eksp = sint ? "Data sintetis (BUKAN eksperimen)" : "Eksperimen (disaring)"
lab_mentah = sint ? "Mentah (sintetis)" : "Mentah"
set datafile missing "nan"
set grid lc rgb "#cccccc"
set border lw 1
set key below center box maxcols 2 samplen 2.5 font ",9"
set bmargin 6.5
set xlabel offset 0,0.3
set style line 1 lc rgb "#d62728" pt 7 ps 0.8
set style line 2 lc rgb "#1f77b4" lt 1 lw 2
set style line 3 lc rgb "#2ca02c" lt 1 lw 2 dt 2
set style line 4 lc rgb "#999999" pt 6 ps 0.7
set style line 5 lc rgb "#ff7f0e" pt 7 ps 0.8
set style line 6 lc rgb "#9467bd" lt 1 lw 2 dt 3
peringatan = sint ? "DATA SINTETIS - bukan hasil eksperimen" : ""

system("mkdir -p grafik")
do for [fmt in "pdf png"] {
  if (fmt eq "pdf") { set terminal pdfcairo size 15cm,10cm font "Helvetica,10" enhanced }
  if (fmt eq "png") { set terminal pngcairo size 1000,680 font "Helvetica,12" enhanced }
  set label 99 peringatan at graph 0.02, graph 0.04 tc rgb "#d62728" font ",9"

  set output sprintf("grafik/%s_ht.%s", keluaran, fmt)
  set title "Tinggi air terhadap waktu"
  set xlabel "t (s)"; set ylabel "h (cm)"
  plot f_ht u 1:2 w p ls 4 t lab_mentah, \
       f_ht u 1:3:4 w yerrorbars ls 1 t lab_eksp, \
       f_ht u 1:5 w l ls 2 t "Simulasi RK4 (Cd fit, piecewise)", \
       f_ht u 1:6 w l ls 3 t "Teori analitik (Cd acuan, piecewise)"

  set output sprintf("grafik/%s_vt.%s", keluaran, fmt)
  set title "Volume air di atas lubang terhadap waktu"
  set xlabel "t (s)"; set ylabel "V (L)"
  plot f_vt u 1:2:3 w yerrorbars ls 1 t lab_eksp, \
       f_vt u 1:4 w l ls 2 t "Simulasi RK4", \
       f_vt u 1:5 w l ls 3 t "Teori analitik"

  set output sprintf("grafik/%s_qh.%s", keluaran, fmt)
  set title "Debit terhadap tinggi air"
  set xlabel "h (cm)"; set ylabel "Q (mL/s)"
  if (galatQ) {
    plot f_qe u 1:($5==0 ? $2 : 1/0):3 w yerrorbars ls 1 t lab_eksp." - event normal", \
         f_qe u 1:($5>0 ? $2 : 1/0):3 w yerrorbars ls 5 t lab_eksp." - event bocor", \
         f_qm u 1:2 w l ls 2 t "Model normal (Cd fit)", \
         f_qm u 1:3 w l ls 6 t "Model bocor (Cd fit)", \
         f_qm u 1:4 w l ls 3 t "Acuan normal", \
         f_qm u 1:5 w l ls 3 t "Acuan bocor"
  } else {
    plot f_qe u 1:($5==0 ? $2 : 1/0) w p ls 1 t lab_eksp." - normal", \
         f_qe u 1:($5>0 ? $2 : 1/0) w p ls 5 t lab_eksp." - bocor", \
         f_qm u 1:2 w l ls 2 t "Model normal", f_qm u 1:3 w l ls 6 t "Model bocor", \
         f_qm u 1:4 w l ls 3 t "Acuan normal", f_qm u 1:5 w l ls 3 t "Acuan bocor"
  }
  unset label 99
}
unset output
print sprintf("Selesai: grafik/%s_ht, %s_vt, %s_qh (.pdf dan .png)", keluaran, keluaran, keluaran)
