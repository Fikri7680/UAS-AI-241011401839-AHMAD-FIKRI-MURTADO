"""Pemformatan hasil pencarian dan ekspor CSV (tanpa ketergantungan Tkinter)."""
import csv

from algorithms import terrain_breakdown

CSV_FIELDS = ["algoritma", "ditemukan", "biaya", "langkah", "node_diekspansi",
              "node_dibangkitkan", "frontier_maks", "waktu_ms"]


HELP_TEXT = """PETUNJUK PENGGUNAAN

1. Pilih MODE KLIK (Rintangan, Rumput, Lumpur, START, GOAL) lalu klik atau seret pada grid. Klik kanan / seret kanan menghapus.
2. Pilih ALGORITMA lalu tekan Jalankan, atau tekan Bandingkan semua untuk melihat BFS, Dijkstra, dan A* sekaligus.
3. Tombol BFS | Dijkstra | A* di panel pengaturan (kiri) berpindah tampilan antarhasil tanpa menghitung ulang.
4. Peta acak membuat peta baru (slider mengatur kepadatan); Simpan/Muat peta memakai berkas JSON (contoh ada di folder contoh_peta).
5. Ekspor CSV menyimpan tabel perbandingan.

ARTI ANGKA
- Biaya = jumlah biaya sel yang DIMASUKI (kosong 1, rumput 3, lumpur 5).
- Langkah = banyaknya perpindahan sel. Dua jalur bisa berbiaya sama tetapi berbeda langkah.
- Node = jumlah sel yang diekspansi algoritma (makin kecil makin efisien).
- BFS menjamin langkah paling sedikit, bukan biaya paling kecil. Dijkstra dan A* menjamin biaya minimum.
"""


def format_cost_breakdown(grid, result):
    """Rincian biaya, mis. '12x1 + 1x5 = 17'; None bila tidak ada jalur."""
    if not result["found"]:
        return None
    counts = terrain_breakdown(grid, result["path"])
    if not counts:
        return "0"
    parts = ["%d\u00d7%d" % (n, cost) for cost, n in counts.items()]
    return "%s = %d" % (" + ".join(parts), result["cost"])


def format_single(result, grid=None):
    if result["found"]:
        text = ("Algoritma : %s\nStatus    : SOLUSI DITEMUKAN\n"
                "Biaya     : %d\nLangkah   : %d\nNode      : %d\n"
                "Dibangkit : %d\nFrontier  : %d\nWaktu     : %.4f ms\n\n"
                "Jalur ditandai warna kuning." % (
                    result["algorithm"], result["cost"], result["steps"],
                    result["expanded"], result["generated"],
                    result["frontier_max"], result["time_ms"]))
        if grid is not None:
            text += "\nRincian   : %s" % format_cost_breakdown(grid, result)
        return text
    return ("Algoritma : %s\nStatus    : TIDAK ADA JALUR\nNode      : %d\n"
            "Waktu     : %.4f ms" % (result["algorithm"], result["expanded"], result["time_ms"]))


def _names(results, key, best):
    return ", ".join(r["algorithm"] for r in results if r[key] == best)


def format_comparison(results, grid=None):
    """Tabel teks rata untuk panel hasil, disertai ringkasan temuan.

    Bila ``grid`` diberikan, rincian biaya tiap jalur ikut ditampilkan.
    """
    lines = ["PERBANDINGAN ALGORITMA", "=" * 37,
             "%-9s %5s %7s %5s %7s" % ("Algoritma", "Biaya", "Langkah", "Node", "ms")]
    for r in results:
        if r["found"]:
            lines.append("%-9s %5d %7d %5d %7.3f" % (
                r["algorithm"], r["cost"], r["steps"], r["expanded"], r["time_ms"]))
        else:
            lines.append("%-9s %5s %7s %5d %7.3f" % (
                r["algorithm"], "-", "-", r["expanded"], r["time_ms"]))
    found = [r for r in results if r["found"]]
    lines.append("")
    if not found:
        lines.append("Tidak ada jalur dari Start ke Goal.")
        return "\n".join(lines)
    best_cost = min(r["cost"] for r in found)
    fewest = min(r["expanded"] for r in found)
    lines.append("Biaya terendah  : %s (%d)" % (_names(found, "cost", best_cost), best_cost))
    lines.append("Node tersedikit : %s (%d)" % (_names(found, "expanded", fewest), fewest))
    for r in found:
        if r["cost"] > best_cost:
            lines.append("%s tidak optimal: biaya +%d dari minimum." % (r["algorithm"], r["cost"] - best_cost))
    if grid is not None:
        lines.append("")
        lines.append("Rincian biaya (jumlah sel x biaya):")
        for r in found:
            lines.append("%-9s %s" % (r["algorithm"], format_cost_breakdown(grid, r)))
    lines.append("")
    lines.append("Waktu = median 5 kali jalan; dapat berubah menurut kondisi perangkat.")
    return "\n".join(lines)


def comparison_rows(results):
    return [{
        "algoritma": r["algorithm"],
        "ditemukan": "ya" if r["found"] else "tidak",
        "biaya": r["cost"] if r["found"] else "",
        "langkah": r["steps"] if r["found"] else "",
        "node_diekspansi": r["expanded"],
        "node_dibangkitkan": r["generated"],
        "frontier_maks": r["frontier_max"],
        "waktu_ms": "%.4f" % r["time_ms"],
    } for r in results]


def export_csv(results, path):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerows(comparison_rows(results))
