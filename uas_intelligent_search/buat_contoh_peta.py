"""Membuat 6 peta contoh di folder contoh_peta/ (format JSON yang sama dengan 'Simpan peta').

Jalankan:  python buat_contoh_peta.py
Peta ini dipakai sebagai skenario uji (lihat tests/test_contoh_peta.py).
"""
import random
from pathlib import Path

from algorithms import FREE, WALL, MUD
from model import GridModel

OUT = Path(__file__).resolve().parent / "contoh_peta"
N = 20


def kosong():
    return GridModel(N, N, (1, 1), (18, 18))


def peta_01_grid_kosong():
    return kosong()


def peta_02_dinding_memutar():
    """Tiga dinding vertikal dengan celah bergantian memaksa jalur berkelok."""
    m = kosong()
    for col, gap in ((5, 17), (10, 2), (15, 17)):
        for r in range(N):
            if r != gap:
                m.grid[r][col] = WALL
    return m


def peta_03_tanpa_jalur():
    """Dinding vertikal penuh memisahkan Start dan Goal."""
    m = kosong()
    for r in range(N):
        m.grid[r][10] = WALL
    return m


def peta_04_lumpur():
    """Pita lumpur lebar 5 sel: BFS menembus lumpur, Dijkstra/A* memutar."""
    m = GridModel(N, N, (2, 2), (11, 10))
    for r in range(0, 17):
        for c in range(4, 9):
            m.grid[r][c] = MUD
    return m


def peta_05_goal_terkurung():
    """Goal dikelilingi rintangan di keempat sisinya."""
    m = kosong()
    for r, c in ((17, 18), (19, 18), (18, 17), (18, 19)):
        m.grid[r][c] = WALL
    return m


def peta_06_campuran_acak():
    m = kosong()
    m.randomize(0.20, 0.25, rng=random.Random(2026))
    return m


PETA = (
    ("01_grid_kosong", peta_01_grid_kosong),
    ("02_dinding_memutar", peta_02_dinding_memutar),
    ("03_tanpa_jalur", peta_03_tanpa_jalur),
    ("04_lumpur", peta_04_lumpur),
    ("05_goal_terkurung", peta_05_goal_terkurung),
    ("06_campuran_acak", peta_06_campuran_acak),
)


def main():
    OUT.mkdir(exist_ok=True)
    for nama, buat in PETA:
        model = buat()
        model.save(OUT / (nama + ".json"))
        print("dibuat:", nama + ".json")


if __name__ == "__main__":
    main()
