"""Model data grid (tanpa ketergantungan pada Tkinter) agar mudah diuji."""
import json
import random

from algorithms import FREE, WALL, GRASS, MUD, bfs

VALID_VALUES = (FREE, WALL, GRASS, MUD)
FORMAT_VERSION = 1


class GridModel:
    """Menyimpan grid, posisi Start, dan Goal beserta aturan penyuntingannya."""

    def __init__(self, rows=20, cols=20, start=(1, 1), goal=None):
        if rows < 2 or cols < 2:
            raise ValueError("Ukuran grid minimal 2 x 2.")
        self.rows, self.cols = rows, cols
        self.grid = [[FREE] * cols for _ in range(rows)]
        self.start = tuple(start)
        self.goal = tuple(goal) if goal is not None else (rows - 2, cols - 2)
        if not (self.in_bounds(self.start) and self.in_bounds(self.goal)):
            raise ValueError("Start/Goal berada di luar grid.")
        if self.start == self.goal:
            raise ValueError("Start dan Goal tidak boleh sama.")

    # -- akses dasar -------------------------------------------------------
    def in_bounds(self, pos):
        r, c = pos
        return 0 <= r < self.rows and 0 <= c < self.cols

    def get(self, pos):
        return self.grid[pos[0]][pos[1]]

    def snapshot(self):
        """Salinan grid agar algoritma tidak memodifikasi data asli."""
        return [row[:] for row in self.grid]

    def count(self, value):
        return sum(row.count(value) for row in self.grid)

    # -- penyuntingan ------------------------------------------------------
    # Setiap *_error mengembalikan alasan penolakan (str) atau None bila boleh.
    def cell_error(self, pos, value):
        if value not in VALID_VALUES:
            return "Nilai sel tidak valid."
        if not self.in_bounds(pos):
            return "Sel berada di luar grid."
        if value == WALL and pos == self.start:
            return "Titik START tidak boleh dijadikan rintangan."
        if value == WALL and pos == self.goal:
            return "Titik GOAL tidak boleh dijadikan rintangan."
        return None

    def start_error(self, pos):
        if not self.in_bounds(pos):
            return "Titik START harus berada di dalam grid."
        if pos == self.goal:
            return "START tidak boleh sama dengan GOAL."
        if self.get(pos) == WALL:
            return "START tidak boleh diletakkan pada rintangan."
        return None

    def goal_error(self, pos):
        if not self.in_bounds(pos):
            return "Titik GOAL harus berada di dalam grid."
        if pos == self.start:
            return "GOAL tidak boleh sama dengan START."
        if self.get(pos) == WALL:
            return "GOAL tidak boleh diletakkan pada rintangan."
        return None

    def set_cell(self, pos, value):
        """Mengatur isi sel. Mengembalikan True hanya jika isi sel benar-benar berubah.

        Nilai tidak valid memunculkan ValueError; sel Start/Goal tidak boleh
        dijadikan rintangan (alasannya dapat dibaca lewat ``cell_error``).
        """
        if value not in VALID_VALUES:
            raise ValueError("Nilai sel tidak valid: %r" % (value,))
        if self.cell_error(pos, value) or self.get(pos) == value:
            return False
        self.grid[pos[0]][pos[1]] = value
        return True

    def set_start(self, pos):
        if self.start_error(pos) or pos == self.start:
            return False
        self.start = pos
        return True

    def set_goal(self, pos):
        if self.goal_error(pos) or pos == self.goal:
            return False
        self.goal = pos
        return True

    def clear(self):
        self.grid = [[FREE] * self.cols for _ in range(self.rows)]

    def has_path(self):
        return bfs(self.snapshot(), self.start, self.goal)["found"]

    def randomize(self, wall_density=0.22, terrain_density=0.15, rng=None,
                  ensure_path=True, max_attempts=30):
        """Mengisi grid dengan rintangan dan medan acak.

        Jika ``ensure_path`` True, peta diulang (dengan kepadatan rintangan
        diturunkan bertahap) sampai Start dan Goal terhubung. Mengembalikan
        True jika peta akhir memiliki jalur.
        """
        for label, value in (("wall_density", wall_density), ("terrain_density", terrain_density)):
            if not 0 <= value <= 1:
                raise ValueError("%s harus di antara 0 dan 1." % label)
        if wall_density + terrain_density > 1:
            raise ValueError("Jumlah kepadatan rintangan dan medan tidak boleh melebihi 1.")
        rng = rng or random
        density = wall_density
        for _ in range(max_attempts):
            self.clear()
            for r in range(self.rows):
                for c in range(self.cols):
                    if (r, c) in (self.start, self.goal):
                        continue
                    x = rng.random()
                    if x < density:
                        self.grid[r][c] = WALL
                    elif x < density + terrain_density:
                        self.grid[r][c] = rng.choice((GRASS, MUD))
            if not ensure_path:
                return self.has_path()
            if self.has_path():
                return True
            density *= 0.95
        self.clear()  # cadangan: grid kosong selalu memiliki jalur
        return True

    # -- penyimpanan -------------------------------------------------------
    def to_dict(self):
        return {"version": FORMAT_VERSION, "rows": self.rows, "cols": self.cols,
                "start": list(self.start), "goal": list(self.goal), "grid": self.snapshot()}

    @classmethod
    def from_dict(cls, data):
        try:
            rows, cols = int(data["rows"]), int(data["cols"])
            grid = data["grid"]
            start, goal = tuple(data["start"]), tuple(data["goal"])
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError("Format peta tidak valid.") from exc
        if len(grid) != rows or any(len(row) != cols for row in grid):
            raise ValueError("Ukuran grid pada berkas tidak konsisten.")
        if any(v not in VALID_VALUES for row in grid for v in row):
            raise ValueError("Berkas peta memuat nilai sel yang tidak dikenal.")
        model = cls(rows, cols, start, goal)
        if grid[start[0]][start[1]] == WALL or grid[goal[0]][goal[1]] == WALL:
            raise ValueError("Start/Goal pada berkas berada di atas rintangan.")
        model.grid = [list(row) for row in grid]
        return model

    def save(self, path):
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(self.to_dict(), fh)

    @classmethod
    def load(cls, path):
        with open(path, "r", encoding="utf-8") as fh:
            return cls.from_dict(json.load(fh))
