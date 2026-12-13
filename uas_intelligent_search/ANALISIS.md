# Analisis Proyek Intelligent Search — AI Pathfinding Simulator

## 1. Ringkasan proyek awal
Aplikasi Tkinter 20×20 yang membandingkan BFS, Dijkstra, dan A* (Manhattan) dengan gerakan 4 arah dan biaya
langkah seragam. Struktur sudah baik: logika algoritma terpisah dari GUI, ada 5 unit test, README, flowchart, dan
draf laporan BAB I–V.

**Kelebihan:** pemisahan modul, A* benar (admissible), validasi dasar, README jujur soal batasan.

## 2. Temuan pada versi awal
| # | Temuan | Dampak |
|---|--------|--------|
| 1 | Dengan biaya seragam, BFS = Dijkstra (396 node, identik pada grid kosong). Dijkstra tidak menunjukkan kelebihan apa pun. | Perbandingan kurang bermakna |
| 2 | A* mengekspansi 324 dari 400 sel pada grid kosong (tie-break `g` terkecil). | Heuristik hampir tidak berguna |
| 3 | `visited` BFS berisi sel antrean (398) sedangkan `expanded` 396; Dijkstra/A* berbeda definisi. | Metrik tidak konsisten |
| 4 | Animasi memakai `set` sehingga urutan eksplorasi acak. | Visualisasi tidak mencerminkan algoritma |
| 5 | Seret mouse memakai *toggle* → sel berkedip bolak-balik. | Bug interaksi |
| 6 | Start di luar grid tidak ditolak; nilai sel tidak dikenal dianggap kosong. | Validasi lemah |
| 7 | Seluruh 400 sel digambar ulang tiap frame animasi. | Tidak efisien |
| 8 | Hasil lama tetap tampil setelah peta diubah; peta acak bisa tanpa jalur. | UX membingungkan |
| 9 | `test_results.txt` berisi traceback tak terkait; `__pycache__` ikut terkirim. | Kurang rapi |
| 10 | Tes hanya 5 kasus, tanpa oracle independen dan tanpa uji GUI/pemodelan. | Cakupan sempit |

## 3. Pengembangan yang dilakukan
- **Medan berbiaya** (rumput 3, lumpur 5): Dijkstra/A* kini terbukti unggul dari BFS (ini yang disarankan laporan di 5.2).
- **Urutan ekspansi asli** (`order`) + metrik baru: `steps`, `generated`, `frontier_max`; definisi metrik seragam.
- **A\* diperbaiki**: heuristik dikalikan biaya minimum, tie-break berdasarkan `h`.
- **Tie-break (biaya, langkah)** pada Dijkstra dan A\* lewat biaya gabungan `biaya × K + 1`: dua jalur berbiaya sama
  tidak lagi berbeda jumlah langkah antaralgoritma (sebelumnya tampilan bisa menunjukkan 32 langkah vs jalur kuning 28 langkah).
- **Antarmuka**: Petunjuk penggunaan, baris status dengan alasan penolakan, slider kepadatan, label "Menampilkan", tombol
  BFS | Dijkstra | A\*, rincian biaya, layar pendek (legenda disembunyikan).
- **Contoh peta** (`contoh_peta/`) dengan nilai harapan yang dihitung manual.
- **Validasi** lengkap (grid kosong/tidak rata, nilai sel, koordinat di luar grid, Start/Goal di rintangan).
- **Refactor**: `model.py` (aturan grid, acak berjaminan jalur, simpan/muat JSON) dan `report.py` (format + CSV).
- **GUI**: lukis konsisten (tanpa toggle), klik kanan hapus, kecepatan animasi, render item kanvas sekali saja,
  hasil otomatis dibersihkan saat peta berubah, ringkasan perbandingan otomatis, ekspor CSV, simpan/muat peta.
- **Benchmark** `benchmark.py` (seed tetap, dapat direproduksi).

## 4. Hasil pengujian
- **81 tes lulus** (sebelumnya 5): algoritma, validasi, struktur hasil, medan berbobot, 250 grid acak
  dibandingkan **oracle Bellman-Ford independen**, model, laporan/CSV, dan alur GUI.
- **Uji mutasi**: 12 bug sengaja disisipkan (heuristik tidak admissible, bobot diabaikan, validasi dilepas,
  urutan animasi diacak, dll.); seluruhnya tertangkap kecuali 1 *equivalent mutant* (penjaga sel-sama yang hanya
  optimisasi). Satu celah tes (urutan animasi) ditemukan lewat proses ini dan sudah ditutup.
- **Benchmark** (200 peta 20×20 per skenario, seed 2026):

| Skenario | BFS node | Dijkstra node | A* node | Biaya rata2 BFS / Dijkstra / A* | BFS optimal |
|---|---|---|---|---|---|
| Seragam, rintangan 10% | 356.6 | 356.6 | **50.2** | 34.11 / 34.11 / 34.11 | 100% |
| Seragam, rintangan 25% | 287.1 | 287.1 | **70.0** | 34.66 / 34.66 / 34.66 | 100% |
| Berbobot, rintangan 15% | 335.9 | 328.1 | **181.6** | 69.82 / **44.62** / **44.62** | 0% |
| Berbobot, rintangan 25% | 288.3 | 278.5 | **199.0** | 75.16 / **56.57** / **56.57** | 1% |

- A* versi lama vs baru pada 295 peta (rintangan 15%): **227,2 → 56,3 node (−75%)**, biaya identik.

## 5. Kesimpulan analisis
1. Biaya seragam: ketiganya optimal, perbedaan hanya pada node/waktu; A* jauh lebih hemat.
2. Medan berbiaya: BFS meminimalkan langkah, bukan biaya (biaya rata-rata 33–56% lebih mahal pada benchmark di atas); Dijkstra dan A*
   selalu optimal, A* tetap mengekspansi paling sedikit.
3. Waktu eksekusi pada grid sekecil ini hanya sub-milidetik; **jumlah node** adalah pembanding yang lebih andal.

## 6. Yang belum dikerjakan / batasan jujur
- GUI **belum dapat dijalankan secara visual** di lingkungan pengembangan ini (Tkinter tidak tersedia). Alur logikanya
  diuji dengan Tkinter tiruan; tampilan, warna, dan tata letak perlu dicoba langsung di Windows.
- `laporan_uas.docx` belum diperbarui (masih memuat placeholder nama/NIM, screenshot, dan 5 skenario tes lama).
- Belum ada gerakan diagonal dan ukuran grid dinamis.

## 7. Perbaikan susulan (umpan balik pengguna)
Panel "Hasil pencarian" awalnya tidak memiliki scrollbar sehingga keluaran perbandingan terpotong, dan jendela
1200×860 melebihi tinggi layar laptop 768 px. Perbaikan: scrollbar pada panel hasil, panel hasil dipasang lebih dulu
agar selalu mendapat ruang, serta ukuran jendela dan sel grid menyesuaikan tinggi layar.

## 8. Tata letak tiga kolom
Atas permintaan pengguna, panel **Pengaturan simulasi** dipindah ke kiri, grid di tengah, dan panel **Hasil pencarian** tetap
di kanan (tinggi penuh). Lebar jendela menjadi maksimal 1360 px dan ukuran sel grid menyesuaikan lebar layar.
