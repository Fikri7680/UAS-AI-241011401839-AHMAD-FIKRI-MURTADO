import random
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algorithms import FREE, GRASS, MUD, WALL
from model import GridModel


class TestGridModel(unittest.TestCase):
    def setUp(self):
        self.m = GridModel(10, 10, (1, 1), (8, 8))

    def test_defaults_and_invalid_construction(self):
        self.assertEqual(GridModel(20, 20).goal, (18, 18))
        for kwargs in ({"rows": 1, "cols": 5}, {"start": (0, 0), "goal": (0, 0)},
                       {"start": (50, 0)}, {"goal": (0, 99)}):
            with self.assertRaises(ValueError):
                GridModel(**{"rows": 10, "cols": 10, **kwargs})

    def test_set_cell_reports_changes_only(self):
        self.assertTrue(self.m.set_cell((2, 2), WALL))
        self.assertFalse(self.m.set_cell((2, 2), WALL), "tidak berubah -> False")
        self.assertTrue(self.m.set_cell((2, 2), MUD))
        self.assertTrue(self.m.set_cell((2, 2), FREE))
        self.assertFalse(self.m.set_cell((99, 99), WALL), "di luar grid -> False")
        with self.assertRaises(ValueError):
            self.m.set_cell((2, 2), 9)

    def test_start_and_goal_cannot_become_walls(self):
        self.assertFalse(self.m.set_cell(self.m.start, WALL))
        self.assertFalse(self.m.set_cell(self.m.goal, WALL))
        self.assertTrue(self.m.set_cell(self.m.start, GRASS), "medan non-rintangan diperbolehkan")

    def test_set_start_goal_rules(self):
        self.m.set_cell((3, 3), WALL)
        self.assertFalse(self.m.set_start((3, 3)), "tidak boleh di atas rintangan")
        self.assertFalse(self.m.set_start(self.m.goal), "tidak boleh sama dengan goal")
        self.assertFalse(self.m.set_goal(self.m.start))
        self.assertFalse(self.m.set_start((-1, 0)))
        self.assertTrue(self.m.set_start((2, 2)))
        self.assertEqual(self.m.start, (2, 2))
        self.assertTrue(self.m.set_goal((7, 7)))

    def test_snapshot_is_a_deep_copy(self):
        snap = self.m.snapshot()
        snap[0][0] = WALL
        self.assertEqual(self.m.get((0, 0)), FREE)

    def test_randomize_guarantees_path_and_keeps_endpoints_clear(self):
        for seed in range(25):
            self.m.randomize(wall_density=0.45, rng=random.Random(seed))
            self.assertTrue(self.m.has_path(), "seed %d" % seed)
            self.assertNotEqual(self.m.get(self.m.start), WALL)
            self.assertNotEqual(self.m.get(self.m.goal), WALL)

    def test_randomize_without_guarantee_can_block(self):
        self.m.randomize(wall_density=1.0, terrain_density=0, rng=random.Random(1), ensure_path=False)
        self.assertFalse(self.m.has_path())

    def test_clear_and_count(self):
        self.m.set_cell((2, 2), WALL)
        self.m.set_cell((2, 3), MUD)
        self.assertEqual((self.m.count(WALL), self.m.count(MUD)), (1, 1))
        self.m.clear()
        self.assertEqual((self.m.count(WALL), self.m.count(MUD)), (0, 0))

    def test_save_and_load_roundtrip(self):
        self.m.set_cell((4, 4), WALL)
        self.m.set_cell((5, 5), GRASS)
        self.m.set_start((2, 3))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "peta.json"
            self.m.save(path)
            loaded = GridModel.load(path)
        self.assertEqual(loaded.grid, self.m.grid)
        self.assertEqual((loaded.start, loaded.goal), (self.m.start, self.m.goal))

    def test_from_dict_rejects_corrupt_data(self):
        good = self.m.to_dict()
        bad_cases = {
            "kunci hilang": {k: v for k, v in good.items() if k != "grid"},
            "ukuran tidak konsisten": {**good, "rows": 11},
            "nilai sel salah": {**good, "grid": [[9] * 10 for _ in range(10)]},
            "bukan dict": None,
            "start di atas rintangan": {**good, "grid": [[WALL] * 10 for _ in range(10)]},
        }
        for name, data in bad_cases.items():
            with self.subTest(name), self.assertRaises(ValueError):
                GridModel.from_dict(data)

    def test_load_invalid_json_raises_value_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "rusak.json"
            path.write_text("{bukan json", encoding="utf-8")
            with self.assertRaises(ValueError):
                GridModel.load(path)


class TestRejectionReasons(unittest.TestCase):
    def setUp(self):
        self.m = GridModel(6, 6, (0, 0), (5, 5))
        self.m.grid[2][2] = WALL

    def test_start_and_goal_errors_explain_why(self):
        self.assertIn("rintangan", self.m.start_error((2, 2)))
        self.assertIn("sama", self.m.start_error((5, 5)))
        self.assertIn("di dalam grid", self.m.start_error((9, 9)))
        self.assertIsNone(self.m.start_error((3, 3)))
        self.assertIn("rintangan", self.m.goal_error((2, 2)))
        self.assertIn("sama", self.m.goal_error((0, 0)))
        self.assertIsNone(self.m.goal_error((4, 4)))

    def test_cell_error_protects_start_and_goal_only_from_walls(self):
        self.assertIn("START", self.m.cell_error((0, 0), WALL))
        self.assertIn("GOAL", self.m.cell_error((5, 5), WALL))
        self.assertIsNone(self.m.cell_error((0, 0), MUD))
        self.assertIsNone(self.m.cell_error((3, 3), WALL))

    def test_setters_agree_with_errors(self):
        self.assertFalse(self.m.set_start((2, 2)))
        self.assertTrue(self.m.set_start((1, 1)))
        self.assertFalse(self.m.set_goal((1, 1)))

    def test_randomize_rejects_bad_densities(self):
        for walls, terrain in ((-0.1, 0), (1.5, 0), (0.7, 0.5), (0.2, -1)):
            with self.assertRaises(ValueError):
                self.m.randomize(walls, terrain)

    def test_randomize_without_path_guarantee_reports_connectivity(self):
        m = GridModel(6, 6, (0, 0), (5, 5))
        self.assertEqual(m.randomize(0.0, 0.0, ensure_path=False), True)
        import random
        result = m.randomize(0.9, 0.0, rng=random.Random(1), ensure_path=False)
        self.assertEqual(result, m.has_path())


if __name__ == "__main__":
    unittest.main()
