# AI Pathfinding Simulator — UAS Kecerdasan Buatan (Kategori A: Intelligent Search)

Aplikasi desktop (Python + Tkinter) untuk memvisualisasikan dan membandingkan pencarian jalur pada grid
20 × 20 dengan **BFS**, **Dijkstra**, dan **A\*** (heuristik Manhattan), lengkap dengan rintangan dan medan berbiaya.

Mahasiswa: Ahmad Fikri Murtado (NIM 241011401839) · Universitas Pamulang · Teknik Informatika

## 1. Dependensi
- **Python 3.9 atau lebih baru.**
- **Tkinter** (antarmuka grafis). Sudah termasuk pada instalasi Python di Windows dan macOS.
  Pada Linux Debian/Ubuntu: `sudo apt install python3-tk`.
- **Tidak ada paket pihak ketiga.** Tidak perlu `pip install`. Lihat `requirements.txt`.

## 2. Instruksi menjalankan
1. Ekstrak ZIP, lalu buka terminal (Command Prompt/PowerShell di Windows) di folder `uas_intelligent_search`.
2. Cek Python: `python --version` (di Windows boleh `py --version`).
3. Jalankan aplikasi:
   ```bash
   python app.py          # Windows: py app.py
   ```
4. Jalankan tes otomatis (81 tes, harus tertulis `OK`):
   ```bash
   python -m unittest discover -s tests -v
   ```
5. Jalankan benchmark (200 peta acak, seed tetap 2026):
   ```bash
   python benchmark.py
   ```
6. Opsional, buat ulang peta contoh: `python buat_contoh_peta.py`.

Jika muncul `No module named 'tkinter'`, pasang Tkinter seperti pada bagian Dependensi.

## 3. Data / contoh input
Folder `contoh_peta/` berisi 6 peta JSON siap pakai beserta hasil yang diharapkan
(lihat `contoh_peta/README.md`). Cara memakai: jalankan `python app.py` → **Muat peta** → pilih berkas →
**Bandingkan semua**. Format berkas sama dengan hasil **Simpan peta**.

## 4. Basis pengetahuan
Sistem ini adalah sistem pencarian (Intelligent Search), jadi pengetahuannya berupa ruang keadaan,
biaya sel, heuristik, dan aturan validasi input, bukan aturan JIKA-MAKA.
Rincian lengkap ada di [`BASIS_PENGETAHUAN.md`](BASIS_PENGETAHUAN.md).

**Ruang keadaan**
- Keadaan: sel (baris, kolom) pada grid 20 × 20.
- Keadaan awal: sel Start. Uji tujuan: sel sama dengan Goal.
- Operator: pindah ke atas, bawah, kiri, atau kanan, dengan syarat sel tujuan di dalam grid dan bukan rintangan.
- Biaya langkah: biaya sel yang dimasuki.

**Fakta (data peta)**

| Jenis sel | Kode | Biaya masuk |
|-----------|------|-------------|
| Kosong | 0 | 1 |
| Rintangan | 1 | tidak dapat dilewati |
| Rumput | 2 | 3 |
| Lumpur | 3 | 5 |

**Pengetahuan pengendali pencarian**
- BFS: urutan kedalaman (antrean FIFO), langkah paling sedikit.
- Dijkstra: g(n) = biaya dari Start, biaya total minimum.
- A\*: f(n) = g(n) + h(n), dengan h(n) = jarak Manhattan × biaya langkah minimum (admissible dan konsisten).
- Aturan seri: bila biaya sama, dipilih jalur dengan langkah lebih sedikit.

**Aturan validasi input**
1. Start dan Goal tidak boleh di rintangan dan tidak boleh di sel yang sama.
2. Rintangan tidak boleh diletakkan di Start atau Goal.
3. Kepadatan acak: tiap nilai 0–100% dan jumlahnya tidak lebih dari 100%.
4. Bila tidak ada jalur, hasil dilaporkan "tidak ada jalur".

## 5. Fitur
- Grid 20 × 20 dengan rintangan, medan berbiaya (rumput 3, lumpur 5), serta Start dan Goal yang dapat dipindah.
- Lukis dengan klik/seret; klik kanan atau seret kanan menghapus.
- Animasi mengikuti urutan ekspansi sebenarnya dengan pengatur kecepatan; jalur kuning bernomor langkah.
- Perbandingan BFS / Dijkstra / A\*: biaya, langkah, node diekspansi, waktu (median 5 kali jalan), ringkasan otomatis,
  dan rincian biaya (mis. `12×1 + 1×5 = 17`).
- Peta acak yang dijamin memiliki jalur, dengan slider kepadatan; simpan/muat peta (JSON); ekspor hasil (CSV).
- Tombol **Petunjuk penggunaan**, baris status (merah = input ditolak beserta alasannya), dan tombol
  **BFS | Dijkstra | A\*** untuk berpindah tampilan tanpa menghitung ulang.
- Tata letak tiga kolom: pengaturan (kiri), grid (tengah), hasil pencarian (kanan).

## 6. Cara menggunakan
1. Pilih **mode klik**: Rintangan, Rumput, Lumpur, Titik START, atau Titik GOAL, lalu klik atau seret pada grid.
2. Pilih algoritma lalu **Jalankan**, atau **Bandingkan semua** untuk melihat ketiganya.
3. Tombol **BFS | Dijkstra | A\*** memindahkan tampilan antarhasil.
4. **Peta acak**, **Hapus rintangan**, **Reset tampilan**, **Simpan/Muat peta**, dan **Ekspor CSV** ada di panel kiri.
5. **Petunjuk penggunaan** menjelaskan arti biaya, langkah, dan node.

## 7. Metode
Gerakan empat arah. Biaya sebuah langkah = biaya sel yang **dimasuki**; sel Start tidak dihitung.

| Algoritma | Struktur data | Optimal untuk |
|-----------|---------------|---------------|
| BFS | antrean FIFO | jumlah langkah (biaya hanya optimal bila seragam) |
| Dijkstra | priority queue berdasarkan g(n) | biaya total |
| A\* | priority queue berdasarkan f = g + h | biaya total, dengan ekspansi lebih sedikit |

A\* memakai `h(n) = Manhattan × biaya_langkah_minimum` sehingga admissible dan konsisten.

**Tie-break biaya lalu langkah.** Dijkstra dan A\* membandingkan biaya gabungan `biaya × K + 1` per langkah
(K = jumlah sel + 1), sehingga di antara jalur berbiaya minimum dipilih yang langkahnya paling sedikit.
Dijkstra dan A\* selalu melaporkan (biaya, langkah) yang sama; BFS selalu meminimalkan langkah.

## 8. Struktur folder
```text
uas_intelligent_search/
├── app.py                 # antarmuka Tkinter
├── algorithms.py          # BFS, Dijkstra, A*, run_all
├── model.py               # GridModel: aturan penyuntingan, acak, simpan/muat
├── report.py              # format hasil, rincian biaya, teks petunjuk, ekspor CSV
├── benchmark.py           # benchmark reproducible
├── buat_contoh_peta.py    # pembuat contoh_peta/*.json
├── contoh_peta/           # 6 peta contoh (JSON) + README.md penjelasan
├── BASIS_PENGETAHUAN.md   # representasi pengetahuan sistem
├── requirements.txt       # dependensi (tidak ada paket pihak ketiga)
├── ANALISIS.md            # analisis proyek dan daftar perubahan
├── flowchart.mmd          # diagram alur A*
├── test_results.txt       # keluaran tes terakhir
└── tests/                 # test_algorithms, test_model, test_report, test_contoh_peta, test_gui_smoke
```

## 9. Batasan
- Tanpa gerakan diagonal; ukuran grid tetap 20 × 20 pada GUI.
- Waktu eksekusi bergantung pada perangkat; gunakan jumlah node sebagai pembanding utama.
- `tests/test_gui_smoke.py` memakai Tkinter tiruan sehingga hanya menguji alur logika. Tampilan visual perlu dicoba manual.
