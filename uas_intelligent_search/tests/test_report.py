import csv
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algorithms import MUD, run_all
from report import (CSV_FIELDS, HELP_TEXT, export_csv, format_comparison,
                    format_cost_breakdown, format_single)


def weighted_case():
    grid = [[0] * 5 for _ in range(3)]
    grid[1][2] = grid[2][2] = MUD
    return grid, (1, 0), (1, 4)


class TestReport(unittest.TestCase):
    def test_comparison_lists_every_algorithm_and_flags_bfs(self):
        text = format_comparison(run_all(*weighted_case()))
        for name in ("BFS", "Dijkstra", "A*"):
            self.assertIn(name, text)
        self.assertIn("BFS tidak optimal", text)

    def test_comparison_table_is_aligned(self):
        lines = format_comparison(run_all(*weighted_case())).splitlines()
        table = lines[2:6]
        self.assertEqual(len({len(line) for line in table}), 1, table)

    def test_no_path_is_reported(self):
        grid = [[0, 1, 0]]
        results = run_all(grid, (0, 0), (0, 2))
        self.assertIn("Tidak ada jalur", format_comparison(results))
        self.assertIn("TIDAK ADA JALUR", format_single(results[0]))

    def test_single_result_contains_metrics(self):
        text = format_single(run_all(*weighted_case())[1])
        self.assertIn("SOLUSI DITEMUKAN", text)
        self.assertIn("Biaya     : 6", text)

    def test_csv_export_has_header_and_three_rows(self):
        results = run_all(*weighted_case(), repeats=2)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "hasil.csv"
            export_csv(results, path)
            with open(path, encoding="utf-8") as fh:
                rows = list(csv.DictReader(fh))
        self.assertEqual(list(rows[0].keys()), CSV_FIELDS)
        self.assertEqual([r["algoritma"] for r in rows], ["BFS", "Dijkstra", "A*"])
        self.assertEqual([r["biaya"] for r in rows], ["8", "6", "6"])


class TestCostBreakdown(unittest.TestCase):
    def test_breakdown_string_adds_up(self):
        grid, start, goal = weighted_case()
        dij = run_all(grid, start, goal)[1]
        text = format_cost_breakdown(grid, dij)
        self.assertTrue(text.endswith("= %d" % dij["cost"]), text)

    def test_breakdown_exact_example(self):
        grid = [[0, 0, 0, 3, 0]]
        r = run_all(grid, (0, 0), (0, 4))[0]
        self.assertEqual(format_cost_breakdown(grid, r), "3\u00d71 + 1\u00d75 = 8")

    def test_no_path_has_no_breakdown(self):
        r = run_all([[0, 1, 0]], (0, 0), (0, 2))[0]
        self.assertIsNone(format_cost_breakdown([[0, 1, 0]], r))

    def test_single_and_comparison_include_breakdown_when_grid_given(self):
        grid, start, goal = weighted_case()
        results = run_all(grid, start, goal)
        self.assertIn("Rincian", format_single(results[1], grid))
        self.assertNotIn("Rincian", format_single(results[1]))
        self.assertIn("Rincian biaya", format_comparison(results, grid))

    def test_help_text_explains_cost_vs_steps(self):
        self.assertIn("Langkah", HELP_TEXT)
        self.assertIn("Biaya", HELP_TEXT)


if __name__ == "__main__":
    unittest.main()
