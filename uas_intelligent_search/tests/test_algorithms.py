import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algorithms import (ALGORITHMS, FREE, GRASS, MUD, TERRAIN_COST, WALL, astar,
                        bfs, dijkstra, path_cost, run_all)

ALL = (bfs, dijkstra, astar)


def reference_min_cost(grid, start, goal):
    """Oracle independen: relaksasi berulang (Bellman-Ford) tanpa priority queue."""
    rows, cols = len(grid), len(grid[0])
    inf = float("inf")
    dist = [[inf] * cols for _ in range(rows)]
    dist[start[0]][start[1]] = 0
    changed = True
    while changed:
        changed = False
        for r in range(rows):
            for c in range(cols):
                if dist[r][c] == inf:
                    continue
                for nr, nc in ((r-1, c), (r+1, c), (r, c-1), (r, c+1)):
                    if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] != WALL:
                        nd = dist[r][c] + TERRAIN_COST[grid[nr][nc]]
                        if nd < dist[nr][nc]:
                            dist[nr][nc] = nd
                            changed = True
    value = dist[goal[0]][goal[1]]
    return None if value == inf else value


def random_grid(rng, rows, cols, wall_p, terrain_p):
    grid = [[FREE] * cols for _ in range(rows)]
    for r in range(rows):
        for c in range(cols):
            x = rng.random()
            if x < wall_p:
                grid[r][c] = WALL
            elif x < wall_p + terrain_p:
                grid[r][c] = rng.choice((GRASS, MUD))
    return grid


class TestPathfinding(unittest.TestCase):
    """Lima skenario asli proyek (tetap dipertahankan)."""

    def setUp(self):
        self.open_grid = [[0] * 10 for _ in range(10)]

    def test_open_grid_all_find_optimal_path(self):
        for fn in ALL:
            result = fn(self.open_grid, (0, 0), (9, 9))
            self.assertTrue(result["found"])
            self.assertEqual(result["cost"], 18)
            self.assertEqual(result["path"][0], (0, 0))
            self.assertEqual(result["path"][-1], (9, 9))

    def test_wall_forces_detour(self):
        grid = [[0] * 5 for _ in range(5)]
        for r in range(4):
            grid[r][2] = 1
        for fn in ALL:
            result = fn(grid, (0, 0), (0, 4))
            self.assertTrue(result["found"])
            self.assertEqual(result["cost"], 12)

    def test_unreachable_goal(self):
        grid = [[0] * 5 for _ in range(5)]
        for r in range(5):
            grid[r][2] = 1
        for fn in ALL:
            result = fn(grid, (2, 0), (2, 4))
            self.assertFalse(result["found"])
            self.assertEqual(result["path"], [])
            self.assertIsNone(result["cost"])

    def test_start_equals_goal(self):
        for fn in ALL:
            result = fn(self.open_grid, (3, 3), (3, 3))
            self.assertTrue(result["found"])
            self.assertEqual(result["cost"], 0)
            self.assertEqual(result["path"], [(3, 3)])

    def test_start_or_goal_on_wall_raises(self):
        grid = [[0] * 4 for _ in range(4)]
        grid[0][0] = 1
        for fn in ALL:
            with self.assertRaises(ValueError):
                fn(grid, (0, 0), (3, 3))


class TestInputValidation(unittest.TestCase):
    def test_invalid_inputs_raise(self):
        good = [[0] * 4 for _ in range(4)]
        ragged = [[0] * 4, [0] * 3]
        bad_value = [[0, 7], [0, 0]]
        cases = {
            "grid kosong": ([], (0, 0), (0, 0)),
            "baris kosong": ([[]], (0, 0), (0, 0)),
            "baris tidak rata": (ragged, (0, 0), (1, 2)),
            "nilai sel tidak dikenal": (bad_value, (0, 0), (1, 1)),
            "start di luar grid": (good, (9, 9), (3, 3)),
            "start negatif": (good, (-1, 0), (3, 3)),
            "goal di luar grid": (good, (0, 0), (4, 0)),
            "start bukan tuple": (good, [0, 0], (3, 3)),
        }
        for name, (grid, s, g) in cases.items():
            for fn in ALL:
                with self.subTest(case=name, algo=fn.__name__):
                    with self.assertRaises(ValueError):
                        fn(grid, s, g)


class TestResultStructure(unittest.TestCase):
    def setUp(self):
        rng = random.Random(7)
        self.grid = random_grid(rng, 12, 12, 0.2, 0.15)
        self.grid[0][0] = self.grid[11][11] = FREE

    def test_order_is_consistent_with_other_metrics(self):
        for fn in ALL:
            r = fn(self.grid, (0, 0), (11, 11))
            with self.subTest(algo=fn.__name__):
                self.assertEqual(r["expanded"], len(r["order"]))
                self.assertEqual(r["visited"], set(r["order"]))
                self.assertEqual(len(r["order"]), len(set(r["order"])), "tidak boleh ada ekspansi ganda")
                self.assertEqual(r["order"][0], (0, 0))
                self.assertGreaterEqual(r["generated"], r["expanded"])
                self.assertGreaterEqual(r["frontier_max"], 1)
                if r["found"]:
                    self.assertEqual(r["order"][-1], (11, 11))
                    self.assertEqual(r["steps"], len(r["path"]) - 1)

    def test_path_is_valid_and_cost_matches_path(self):
        for fn in ALL:
            r = fn(self.grid, (0, 0), (11, 11))
            if not r["found"]:
                continue
            with self.subTest(algo=fn.__name__):
                for (r1, c1), (r2, c2) in zip(r["path"], r["path"][1:]):
                    self.assertEqual(abs(r1 - r2) + abs(c1 - c2), 1, "langkah harus ke tetangga")
                    self.assertNotEqual(self.grid[r2][c2], WALL)
                self.assertEqual(r["cost"], path_cost(self.grid, r["path"]))

    def test_astar_expands_fewer_nodes_on_open_grid(self):
        grid = [[0] * 20 for _ in range(20)]
        a, d = astar(grid, (1, 1), (18, 18)), dijkstra(grid, (1, 1), (18, 18))
        self.assertEqual(a["cost"], d["cost"])
        self.assertLess(a["expanded"], d["expanded"] // 3)

    def test_input_grid_is_not_mutated(self):
        before = [row[:] for row in self.grid]
        for fn in ALL:
            fn(self.grid, (0, 0), (11, 11))
        self.assertEqual(self.grid, before)

    def test_run_all_returns_every_algorithm_in_order(self):
        results = run_all(self.grid, (0, 0), (11, 11), repeats=3)
        self.assertEqual([r["algorithm"] for r in results], list(ALGORITHMS))
        self.assertTrue(all(r["time_ms"] >= 0 for r in results))


class TestWeightedTerrain(unittest.TestCase):
    def setUp(self):
        # Kolom 2 berlumpur kecuali baris 0. Lurus: 4 langkah, biaya 8.
        # Memutar lewat baris 0: 6 langkah, biaya 6.
        self.grid = [[FREE] * 5 for _ in range(3)]
        self.grid[1][2] = MUD
        self.grid[2][2] = MUD
        self.start, self.goal = (1, 0), (1, 4)

    def test_bfs_minimises_steps_but_not_cost(self):
        b = bfs(self.grid, self.start, self.goal)
        d = dijkstra(self.grid, self.start, self.goal)
        self.assertEqual((b["steps"], b["cost"]), (4, 8))
        self.assertEqual((d["steps"], d["cost"]), (6, 6))
        self.assertGreater(b["cost"], d["cost"])

    def test_dijkstra_and_astar_find_minimum_cost(self):
        for fn in (dijkstra, astar):
            self.assertEqual(fn(self.grid, self.start, self.goal)["cost"], 6)

    def test_start_cell_cost_is_not_charged(self):
        grid = [[MUD, FREE]]
        for fn in ALL:
            self.assertEqual(fn(grid, (0, 0), (0, 1))["cost"], 1)


class TestRandomizedCrossCheck(unittest.TestCase):
    """Membandingkan ketiga algoritma dengan oracle pada ratusan grid acak."""

    def test_costs_match_reference_oracle(self):
        rng = random.Random(2026)
        checked = unreachable = 0
        for _ in range(250):
            rows, cols = rng.randint(2, 9), rng.randint(2, 9)
            grid = random_grid(rng, rows, cols, rng.choice((0.1, 0.25, 0.4)), rng.choice((0, 0.2, 0.5)))
            start = (rng.randrange(rows), rng.randrange(cols))
            goal = (rng.randrange(rows), rng.randrange(cols))
            grid[start[0]][start[1]] = grid[goal[0]][goal[1]] = FREE
            expected = reference_min_cost(grid, start, goal)
            has_terrain = any(v in (GRASS, MUD) for row in grid for v in row)
            unreachable += expected is None
            for fn in (dijkstra, astar):
                with self.subTest(algo=fn.__name__, grid=grid, start=start, goal=goal):
                    r = fn(grid, start, goal)
                    self.assertEqual(r["found"], expected is not None)
                    self.assertEqual(r["cost"], expected)
            b = bfs(grid, start, goal)
            self.assertEqual(b["found"], expected is not None)
            if expected is not None:
                self.assertGreaterEqual(b["cost"], expected)  # BFS tidak pernah lebih murah dari optimum
                if not has_terrain:
                    self.assertEqual(b["cost"], expected)     # biaya seragam: BFS optimal
            checked += 1
        self.assertEqual(checked, 250)
        self.assertGreater(unreachable, 5, "sampel acak harus memuat kasus tanpa jalur")

    def test_astar_not_worse_than_dijkstra_in_aggregate(self):
        rng = random.Random(11)
        total_a = total_d = 0
        for _ in range(60):
            grid = random_grid(rng, 20, 20, 0.2, 0.0)
            grid[1][1] = grid[18][18] = FREE
            a, d = astar(grid, (1, 1), (18, 18)), dijkstra(grid, (1, 1), (18, 18))
            self.assertEqual(a["found"], d["found"])
            total_a += a["expanded"]
            total_d += d["expanded"]
        self.assertLess(total_a, total_d)


class TestTieBreakAndBreakdown(unittest.TestCase):
    def test_dijkstra_and_astar_agree_on_cost_and_steps(self):
        import random
        from model import GridModel
        rng = random.Random(7)
        for _ in range(150):
            m = GridModel(12, 12, (0, 0), (11, 11))
            m.randomize(rng.choice((0.1, 0.25)), rng.choice((0.0, 0.3)), rng=rng)
            d, a = dijkstra(m.snapshot(), m.start, m.goal), astar(m.snapshot(), m.start, m.goal)
            self.assertEqual((d["cost"], d["steps"]), (a["cost"], a["steps"]))
            b = bfs(m.snapshot(), m.start, m.goal)
            self.assertLessEqual(b["steps"], d["steps"])  # BFS = langkah minimum

    def test_equal_cost_paths_prefer_fewer_steps(self):
        # Lurus lewat rumput: biaya 3+1 = 4 dengan 2 langkah. Memutar lewat baris bawah:
        # 4 langkah berbiaya 4. Biaya sama, jadi harus dipilih yang 2 langkah.
        grid = [[0, 2, 0], [0, 0, 0]]
        for fn in (dijkstra, astar):
            r = fn(grid, (0, 0), (0, 2))
            self.assertEqual((r["cost"], r["steps"]), (4, 2))

    def test_terrain_breakdown_sums_to_cost(self):
        from algorithms import terrain_breakdown, GRASS, MUD
        grid = [[0, GRASS, MUD, 0]]
        r = bfs(grid, (0, 0), (0, 3))
        counts = terrain_breakdown(grid, r["path"])
        self.assertEqual(counts, {1: 1, 3: 1, 5: 1})
        self.assertEqual(sum(k * v for k, v in counts.items()), r["cost"])
        self.assertEqual(terrain_breakdown(grid, [(0, 0)]), {})


if __name__ == "__main__":
    unittest.main(verbosity=2)
