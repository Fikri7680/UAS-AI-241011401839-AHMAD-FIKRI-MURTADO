# Basis Pengetahuan — AI Pathfinding Simulator

Aplikasi ini adalah sistem **pencarian (Intelligent Search)**, bukan sistem pakar berbasis aturan JIKA-MAKA.
Pengetahuan sistem diwakili sebagai **ruang keadaan** beserta aturan biaya dan heuristik berikut.

## 1. Representasi masalah (ruang keadaan)
| Unsur | Isi pada aplikasi |
|-------|-------------------|
| Keadaan | Sel (baris, kolom) pada grid 20 × 20 |
| Keadaan awal | Sel Start (hijau, "S") |
| Uji tujuan | Sel sama dengan Goal (merah, "G") |
| Operator | Pindah ke sel tetangga: atas, bawah, kiri, kanan (4 arah) |
| Syarat operator | Sel tujuan berada di dalam grid dan bukan rintangan |
| Biaya langkah | Biaya sel yang dimasuki |

## 2. Fakta (data peta)
| Jenis sel | Kode | Biaya masuk |
|-----------|------|-------------|
| Kosong | 0 | 1 |
| Rintangan | 1 | tidak dapat dilewati |
| Rumput | 2 | 3 |
| Lumpur | 3 | 5 |

Peta disimpan sebagai berkas JSON (lihat folder `contoh_peta/`).

## 3. Pengetahuan pengendali pencarian
| Algoritma | Pengetahuan yang dipakai | Jaminan |
|-----------|--------------------------|---------|
| BFS | Urutan kedalaman (antrean FIFO), tanpa biaya | Langkah paling sedikit |
| Dijkstra | g(n): biaya dari Start | Biaya total minimum |
| A* | f(n) = g(n) + h(n) | Biaya total minimum, node lebih sedikit |

**Heuristik:** h(n) = jarak Manhattan ke Goal × biaya langkah minimum (1).
Heuristik ini *admissible* (tidak pernah melebihi biaya sebenarnya) dan *konsisten*, sehingga A* optimal.

**Aturan pemecah seri:** bila biaya sama, pilih jalur dengan langkah lebih sedikit
(biaya gabungan `biaya × K + 1`, K = jumlah sel + 1).

## 4. Aturan validasi (pengetahuan tentang input yang sah)
1. Start dan Goal tidak boleh diletakkan di rintangan, dan keduanya tidak boleh di sel yang sama.
2. Rintangan tidak boleh diletakkan di Start atau Goal.
3. Kepadatan acak: tiap nilai 0–100% dan jumlah kepadatan rintangan + medan tidak lebih dari 100%.
4. Bila tidak ada jalur dari Start ke Goal, hasil dilaporkan sebagai "tidak ada jalur" setelah seluruh sel terjangkau dijelajahi.

## 5. Bukti (pengujian terhadap basis pengetahuan)
Lihat `tests/` (81 tes `unittest`) dan `test_results.txt`.
