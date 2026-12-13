"""Algoritma pencarian jalur (BFS, Dijkstra, A*) pada grid dua dimensi.

Nilai sel pada grid:
    0 (FREE)  -> sel kosong,   biaya masuk 1
    1 (WALL)  -> rintangan,    tidak dapat dilewati
    2 (GRASS) -> rumput,       biaya masuk 3
    3 (MUD)   -> lumpur,       biaya masuk 5

Biaya sebuah langkah adalah biaya sel yang DIMASUKI. Gerakan empat arah.
Jika grid hanya berisi 0 dan 1, semua langkah berbiaya 1 (perilaku awal proyek).

Setiap algoritma mengembalikan dictionary dengan kunci:
    algorithm, found, path, order, visited, expanded, generated,
    frontier_max, steps, cost, time_ms
``order`` adalah daftar sel menurut urutan ekspansi yang sebenarnya, sehingga
antarmuka dapat menganimasikan proses pencarian secara akurat.
"""
from collections import deque
import heapq
import itertools
import statistics
import time

FREE, WALL, GRASS, MUD = 0, 1, 2, 3
TERRAIN_COST = {FREE: 1, GRASS: 3, MUD: 5}
# Biaya langkah minimum; dipakai agar heuristik Manhattan tetap admissible.
MIN_STEP_COST = min(TERRAIN_COST.values())


# --------------------------------------------------------------------------
# Utilitas bersama
# --------------------------------------------------------------------------
def validate_problem(grid, start, goal):
    """Memeriksa grid, Start, dan Goal. Mengembalikan (jumlah_baris, jumlah_kolom)."""
    if not grid or not grid[0]:
        raise ValueError("Grid tidak boleh kosong.")
    cols = len(grid[0])
    if any(len(row) != cols for row in grid):
        raise ValueError("Semua baris grid harus memiliki panjang yang sama.")
    rows = len(grid)
    for row in grid:
        for value in row:
            if value != WALL and value not in TERRAIN_COST:
                raise ValueError("Nilai sel tidak dikenal: %r." % (value,))
    for label, pos in (("Start", start), ("Goal", goal)):
        if not (isinstance(pos, tuple) and len(pos) == 2):
            raise ValueError("%s harus berupa tuple (baris, kolom)." % label)
        r, c = pos
        if not (0 <= r < rows and 0 <= c < cols):
            raise ValueError("%s %r berada di luar grid." % (label, pos))
    if grid[start[0]][start[1]] == WALL or grid[goal[0]][goal[1]] == WALL:
        raise ValueError("Titik awal dan tujuan tidak boleh berupa rintangan.")
    return rows, cols


def _neighbors(node, rows, cols, grid):
    """Menghasilkan (tetangga, biaya_masuk) untuk gerakan atas-kanan-bawah-kiri."""
    r, c = node
    for nr, nc in ((r - 1, c), (r, c + 1), (r + 1, c), (r, c - 1)):
        if 0 <= nr < rows and 0 <= nc < cols:
            value = grid[nr][nc]
            if value != WALL:
                yield (nr, nc), TERRAIN_COST[value]


def _reconstruct_path(parent, start, goal):
    if goal != start and goal not in parent:
        return []
    path = [goal]
    while path[-1] != start:
        path.append(parent[path[-1]])
    path.reverse()
    return path


def path_cost(grid, path):
    """Total biaya sebuah jalur (biaya sel yang dimasuki; sel Start tidak dihitung)."""
    return sum(TERRAIN_COST[grid[r][c]] for r, c in path[1:])


def manhattan(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def terrain_breakdown(grid, path):
    """Rincian biaya jalur: {biaya_sel: jumlah_sel} (sel Start tidak dihitung).

    Contoh: {1: 12, 5: 1} berarti 12 sel biaya 1 dan 1 sel biaya 5 (total 17).
    """
    counts = {}
    for r, c in path[1:]:
        cost = TERRAIN_COST[grid[r][c]]
        counts[cost] = counts.get(cost, 0) + 1
    return dict(sorted(counts.items()))


def _tie_scale(rows, cols):
    """Pengali K untuk tie-break. Setiap langkah berbiaya ``biaya * K + 1``.

    Karena jumlah langkah jalur sederhana < rows*cols < K, perbandingan biaya
    gabungan identik dengan perbandingan (biaya, langkah) secara leksikografis:
    biaya diutamakan, lalu langkah paling sedikit. Dengan begitu Dijkstra dan A*
    selalu memilih jalur biaya-minimum yang juga paling pendek.
    """
    return rows * cols + 1


def _build_result(name, grid, path, order, generated, frontier_max, started):
    elapsed = (time.perf_counter() - started) * 1000
    found = bool(path)
    return {
        "algorithm": name,
        "found": found,
        "path": path,
        "order": order,
        "visited": set(order),
        "expanded": len(order),
        "generated": generated,
        "frontier_max": frontier_max,
        "steps": len(path) - 1 if found else None,
        "cost": path_cost(grid, path) if found else None,
        "time_ms": elapsed,
    }


# --------------------------------------------------------------------------
# Algoritma
# --------------------------------------------------------------------------
def bfs(grid, start, goal):
    """Breadth-First Search.

    Optimal untuk JUMLAH LANGKAH. Pada medan berbiaya berbeda, BFS tidak
    menjamin biaya total minimum karena mengabaikan bobot sel.
    """
    rows, cols = validate_problem(grid, start, goal)
    started = time.perf_counter()
    queue = deque([start])
    discovered = {start}
    parent = {}
    order = []
    frontier_max = 1
    found = False
    while queue:
        current = queue.popleft()
        order.append(current)
        if current == goal:
            found = True
            break
        for nxt, _ in _neighbors(current, rows, cols, grid):
            if nxt not in discovered:
                discovered.add(nxt)
                parent[nxt] = current
                queue.append(nxt)
        frontier_max = max(frontier_max, len(queue))
    path = _reconstruct_path(parent, start, goal) if found else []
    return _build_result("BFS", grid, path, order, len(discovered), frontier_max, started)


def dijkstra(grid, start, goal):
    """Dijkstra; menjamin biaya total minimum untuk bobot tidak negatif."""
    rows, cols = validate_problem(grid, start, goal)
    scale = _tie_scale(rows, cols)
    started = time.perf_counter()
    counter = itertools.count()
    pq = [(0, next(counter), start)]
    distance = {start: 0}
    parent = {}
    settled = set()
    order = []
    generated = 1
    frontier_max = 1
    while pq:
        dist, _, current = heapq.heappop(pq)
        if current in settled:
            continue
        settled.add(current)
        order.append(current)
        if current == goal:
            break
        for nxt, step in _neighbors(current, rows, cols, grid):
            new_dist = dist + step * scale + 1  # biaya gabungan (biaya, langkah)
            if new_dist < distance.get(nxt, float("inf")):
                distance[nxt] = new_dist
                parent[nxt] = current
                heapq.heappush(pq, (new_dist, next(counter), nxt))
                generated += 1
        frontier_max = max(frontier_max, len(pq))
    found = goal in settled
    path = _reconstruct_path(parent, start, goal) if found else []
    return _build_result("Dijkstra", grid, path, order, generated, frontier_max, started)


def astar(grid, start, goal):
    """A* dengan heuristik Manhattan.

    h(n) = jarak Manhattan * biaya langkah minimum, sehingga admissible dan
    konsisten untuk gerakan empat arah. Jika f sama, node dengan h lebih kecil
    (lebih dekat ke Goal) diprioritaskan agar pencarian lebih terarah.
    Biaya yang dibandingkan adalah biaya gabungan (biaya, langkah); lihat
    ``_tie_scale``.
    """
    rows, cols = validate_problem(grid, start, goal)
    scale = _tie_scale(rows, cols)
    unit = MIN_STEP_COST * scale + 1  # batas bawah biaya gabungan satu langkah

    def heuristic(node):
        return manhattan(node, goal) * unit

    started = time.perf_counter()
    counter = itertools.count()
    h0 = heuristic(start)
    pq = [(h0, h0, next(counter), 0, start)]  # (f, h, urutan, g, node)
    g_score = {start: 0}
    parent = {}
    closed = set()
    order = []
    generated = 1
    frontier_max = 1
    while pq:
        _, _, _, g, current = heapq.heappop(pq)
        if current in closed or g != g_score.get(current):
            continue
        closed.add(current)
        order.append(current)
        if current == goal:
            break
        for nxt, step in _neighbors(current, rows, cols, grid):
            tentative = g + step * scale + 1  # biaya gabungan (biaya, langkah)
            if tentative < g_score.get(nxt, float("inf")):
                g_score[nxt] = tentative
                parent[nxt] = current
                h = heuristic(nxt)
                heapq.heappush(pq, (tentative + h, h, next(counter), tentative, nxt))
                generated += 1
        frontier_max = max(frontier_max, len(pq))
    found = goal in closed
    path = _reconstruct_path(parent, start, goal) if found else []
    return _build_result("A*", grid, path, order, generated, frontier_max, started)


ALGORITHMS = {"BFS": bfs, "Dijkstra": dijkstra, "A*": astar}


def run_all(grid, start, goal, repeats=1):
    """Menjalankan semua algoritma pada masalah yang sama.

    Dengan ``repeats`` > 1, ``time_ms`` diganti median dari beberapa kali
    pengukuran agar perbandingan waktu lebih stabil.
    """
    results = []
    for fn in ALGORITHMS.values():
        runs = [fn(grid, start, goal) for _ in range(max(1, repeats))]
        result = runs[-1]
        result["time_ms"] = statistics.median(r["time_ms"] for r in runs)
        results.append(result)
    return results
