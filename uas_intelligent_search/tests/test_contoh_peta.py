"""Skenario uji dari folder contoh_peta/. Nilai harapan 01-05 dihitung manual (lihat komentar)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from algorithms import run_all
from model import GridModel

# (biaya, langkah) per algoritma [BFS, Dijkstra, A*]; None = tidak ada jalur.
EXPECTED = {
    # |18-1| + |18-1| = 34 langkah, semua sel biaya 1
    "01_grid_kosong": [(34, 34), (34, 34), (34, 34)],
    # 3 dinding bercelah bergantian: 20 + 20 + 20 + 4 = 64 langkah
    "02_dinding_memutar": [(64, 64), (64, 64), (64, 64)],
    "03_tanpa_jalur": None,
    # BFS lurus: 17 langkah, 5 sel lumpur => 12*1 + 5*5 = 37.
    # Memutar lewat baris 17: 29 langkah, semua biaya 1 => 29.
    "04_lumpur": [(37, 17), (29, 29), (29, 29)],
    "05_goal_terkurung": None,
}


def load(name):
    return GridModel.load(ROOT / "contoh_peta" / (name + ".json"))


class TestContohPeta(unittest.TestCase):
    def run_map(self, name):
        m = load(name)
        return m, run_all(m.snapshot(), m.start, m.goal)

    def test_all_six_maps_exist_and_load(self):
        files = sorted(p.stem for p in (ROOT / "contoh_peta").glob("*.json"))
        self.assertEqual(len(files), 6)
        for name in files:
            self.assertEqual((load(name).rows, load(name).cols), (20, 20))

    def test_hand_computed_expectations(self):
        for name, expected in EXPECTED.items():
            with self.subTest(peta=name):
                _, results = self.run_map(name)
                if expected is None:
                    self.assertTrue(all(not r["found"] for r in results))
                else:
                    self.assertEqual([(r["cost"], r["steps"]) for r in results], expected)

    def test_astar_expands_far_fewer_nodes_on_empty_grid(self):
        _, (bfs, dij, astar) = self.run_map("01_grid_kosong")
        self.assertEqual(astar["expanded"], 35)  # hanya sel pada jalur lurus + 1 Goal
        self.assertGreater(bfs["expanded"], 10 * astar["expanded"])

    def test_mixed_map_bfs_is_costlier_but_dijkstra_equals_astar(self):
        _, (bfs, dij, astar) = self.run_map("06_campuran_acak")
        self.assertGreater(bfs["cost"], dij["cost"])
        self.assertEqual((dij["cost"], dij["steps"]), (astar["cost"], astar["steps"]))

    def test_unreachable_maps_still_explore_reachable_region(self):
        _, results = self.run_map("03_tanpa_jalur")
        self.assertEqual({r["expanded"] for r in results}, {200})  # separuh grid
        _, results = self.run_map("05_goal_terkurung")
        self.assertEqual({r["expanded"] for r in results}, {394})  # 400 - 4 dinding - Goal

    def test_generator_output_matches_committed_files(self):
        import buat_contoh_peta
        for name, build in buat_contoh_peta.PETA:
            with self.subTest(peta=name):
                self.assertEqual(build().to_dict(), load(name).to_dict())

    def test_maps_have_start_and_goal_not_on_walls(self):
        for p in (ROOT / "contoh_peta").glob("*.json"):
            m = GridModel.load(p)
            self.assertNotEqual(m.get(m.start), 1)
            self.assertNotEqual(m.get(m.goal), 1)

    def test_every_algorithm_returns_valid_path_on_solvable_maps(self):
        for name, expected in EXPECTED.items():
            if expected is None:
                continue
            m, results = self.run_map(name)
            for r in results:
                self.assertEqual(r["path"][0], m.start)
                self.assertEqual(r["path"][-1], m.goal)


if __name__ == "__main__":
    unittest.main()
