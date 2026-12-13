# Data / Contoh Input — contoh_peta/

Enam peta contoh dalam format JSON, sama dengan hasil tombol **Simpan peta**.
Muat lewat tombol **Muat peta** di aplikasi, lalu tekan **Bandingkan semua**.
Dibuat ulang dengan `python buat_contoh_peta.py` dan diuji oleh `tests/test_contoh_peta.py`.

## Format berkas
```json
{
  "version": 1,
  "rows": 20,
  "cols": 20,
  "start": [baris, kolom],
  "goal":  [baris, kolom],
  "grid":  [[0, 0, 1, 2, 3, ...], ...]   // 20 baris x 20 angka
}
```
Kode sel: `0` kosong (biaya 1), `1` rintangan, `2` rumput (biaya 3), `3` lumpur (biaya 5).
Koordinat dihitung dari 0, dimulai dari pojok kiri atas (baris, kolom).

## Daftar peta dan hasil yang diharapkan
| Berkas | Tujuan skenario | BFS (biaya / langkah / node) | Dijkstra | A* |
|--------|-----------------|------------------------------|----------|----|
| 01_grid_kosong | Dasar: tanpa rintangan | 34 / 34 / 396 | 34 / 34 / 396 | 34 / 34 / 35 |
| 02_dinding_memutar | Jalur berkelok | 64 / 64 / 277 | 64 / 64 / 277 | 64 / 64 / 195 |
| 03_tanpa_jalur | Dinding penuh: tidak ada jalur | tidak ada jalur / 200 node | sama | sama |
| 04_lumpur | BFS tidak optimal pada medan berbiaya | 37 / 17 / 231 | 29 / 29 / 216 | 29 / 29 / 119 |
| 05_goal_terkurung | Goal dikelilingi rintangan | tidak ada jalur / 394 node | sama | sama |
| 06_campuran_acak | Rintangan, rumput, dan lumpur acak | 62 / 34 / 320 | 42 / 34 / 316 | 42 / 34 / 201 |

Waktu eksekusi tidak dicantumkan karena bergantung pada perangkat.
