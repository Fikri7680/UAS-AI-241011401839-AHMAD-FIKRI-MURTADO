"""Benchmark BFS, Dijkstra, dan A* pada banyak peta acak (hasil dapat direproduksi).

Pemakaian:
    python benchmark.py                 # 200 peta per skenario
    python benchmark.py --maps 500 --seed 1 --csv hasil_benchmark.csv
"""
import argparse
import csv
import random
import statistics

from algorithms import ALGORITHMS, run_all
from model import GridModel

SCENARIOS = (
    ("Seragam, rintangan 10%", 0.10, 0.0),
    ("Seragam, rintangan 25%", 0.25, 0.0),
    ("Berbobot, rintangan 15%", 0.15, 0.30),
    ("Berbobot, rintangan 25%", 0.25, 0.30),
)


def run_benchmark(maps=200, seed=2026, size=20, repeats=3):
    rng = random.Random(seed)
    rows = []
    for label, wall_p, terrain_p in SCENARIOS:
        stats = {name: {"expanded": [], "time": [], "cost": [], "optimal": 0} for name in ALGORITHMS}
        solved = 0
        for _ in range(maps):
            model = GridModel(size, size, (1, 1), (size - 2, size - 2))
            model.randomize(wall_p, terrain_p, rng=rng, ensure_path=True)
            results = run_all(model.snapshot(), model.start, model.goal, repeats)
            if not results[0]["found"]:
                continue
            solved += 1
            best = min(r["cost"] for r in results)
            for r in results:
                s = stats[r["algorithm"]]
                s["expanded"].append(r["expanded"])
                s["time"].append(r["time_ms"])
                s["cost"].append(r["cost"])
                s["optimal"] += r["cost"] == best
        for name, s in stats.items():
            rows.append({
                "skenario": label, "algoritma": name, "peta": solved,
                "rata2_node": round(statistics.mean(s["expanded"]), 1),
                "rata2_biaya": round(statistics.mean(s["cost"]), 2),
                "rata2_waktu_ms": round(statistics.mean(s["time"]), 4),
                "optimal_%": round(100 * s["optimal"] / solved, 1),
            })
    return rows


def print_table(rows):
    header = "%-26s %-9s %5s %9s %11s %12s %9s" % (
        "Skenario", "Algoritma", "Peta", "Node rata2", "Biaya rata2", "Waktu rata2", "Optimal")
    print(header)
    print("-" * len(header))
    last = None
    for r in rows:
        if last and r["skenario"] != last:
            print()
        last = r["skenario"]
        print("%-26s %-9s %5d %9.1f %11.2f %9.4f ms %8.1f%%" % (
            r["skenario"], r["algoritma"], r["peta"], r["rata2_node"],
            r["rata2_biaya"], r["rata2_waktu_ms"], r["optimal_%"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--maps", type=int, default=200)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--csv", help="simpan hasil ke berkas CSV")
    args = parser.parse_args()
    rows = run_benchmark(args.maps, args.seed)
    print_table(rows)
    if args.csv:
        with open(args.csv, "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        print("\nTersimpan:", args.csv)


if __name__ == "__main__":
    main()
