"""Aplikasi desktop AI Pathfinding Simulator - UAS Kecerdasan Buatan.

Antarmuka Tkinter yang tipis: logika grid ada di model.py, algoritma di
algorithms.py, dan pemformatan hasil di report.py.
"""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from algorithms import ALGORITHMS, FREE, WALL, GRASS, MUD, TERRAIN_COST, run_all
from model import GridModel
from report import HELP_TEXT, format_comparison, format_single, export_csv

ROWS, COLS = 20, 20
CELL = 28
START, GOAL = (1, 1), (18, 18)
BG = "#eef2f7"
COLORS = {
    "empty": "#f8fafc", "wall": "#263445", "grass": "#bbf7d0", "mud": "#c9a27a",
    "start": "#16a34a", "goal": "#dc2626", "visited": "#bfdbfe",
    "path": "#facc15", "grid": "#cbd5e1",
}
TERRAIN_FILL = {FREE: COLORS["empty"], WALL: COLORS["wall"],
                GRASS: COLORS["grass"], MUD: COLORS["mud"]}
# Mode klik -> nilai sel yang dilukis (start/goal menangani posisi, bukan sel).
PAINT_MODES = {"wall": WALL, "grass": GRASS, "mud": MUD}
MODE_LABELS = (("wall", "Rintangan"), ("grass", "Rumput (biaya 3)"),
               ("mud", "Lumpur (biaya 5)"), ("start", "Titik START"),
               ("goal", "Titik GOAL"))
COMPARE_REPEATS = 5
PANEL_W = 320  # lebar panel pengaturan (kiri) dan panel hasil (kanan)
SHORT_SCREEN = 800  # layar lebih pendek dari ini: legenda disembunyikan
VIEW_ALGOS = tuple(ALGORITHMS)


class PathfindingApp:
    def __init__(self, root, model=None):
        self.root = root
        self.model = model or GridModel(ROWS, COLS, START, GOAL)
        self.visited = set()
        self.path = set()
        self.path_steps = {}  # sel jalur -> nomor langkah (Start = 0)
        self.order = []
        self.final_path = []
        self.anim_index = 0
        self.animation_job = None
        self.running = False
        self.drag_value = None
        self.last_cell = None
        self.last_results = None
        self.results_cache = {}  # nama algoritma -> hasil untuk peta saat ini
        self.mode = tk.StringVar(value="wall")
        self.algorithm = tk.StringVar(value="A*")
        self.speed = tk.IntVar(value=6)
        self.wall_density = tk.IntVar(value=22)     # persen
        self.terrain_density = tk.IntVar(value=15)  # persen
        self.showing = tk.StringVar(value="")
        self.root.title("AI Pathfinding Simulator | Intelligent Search")
        screen_w, screen_h = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        width, height = min(1360, screen_w - 40), min(860, screen_h - 80)
        self.root.geometry("%dx%d" % (width, height))
        self.root.minsize(min(1180, width), min(620, height))
        # Ukuran sel menyusut pada layar pendek agar grid tidak terpotong.
        self.short_screen = screen_h < SHORT_SCREEN
        # Lebar grid = lebar jendela dikurangi dua panel samping dan jarak antarpanel.
        self.cell = max(16, min(CELL, (height - 230) // self.model.rows,
                                (width - 2 * PANEL_W - 120) // self.model.cols))
        self._build_ui()
        self.refresh_all()

    # ------------------------------------------------------------------ UI
    def _build_ui(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        self.root.configure(bg=BG)
        header = tk.Frame(self.root, bg="#14243a", padx=20, pady=12)
        header.pack(fill="x")
        tk.Label(header, text="AI PATHFINDING SIMULATOR", bg="#14243a", fg="white",
                 font=("Segoe UI", 17, "bold")).pack(anchor="w")
        tk.Label(header, text="Visualisasi algoritma BFS, Dijkstra, dan A* pada medan berbiaya",
                 bg="#14243a", fg="#cbd5e1", font=("Segoe UI", 10)).pack(anchor="w")

        body = tk.Frame(self.root, bg=BG, padx=14, pady=12)
        body.pack(fill="both", expand=True)
        # Tiga kolom: pengaturan (kiri) | grid (tengah) | hasil pencarian (kanan).
        # Urutan pack penting: kedua panel samping dipasang lebih dulu, grid mengisi sisanya.
        settings = tk.Frame(body, bg="white", padx=14, pady=12, width=PANEL_W)
        settings.pack(side="left", fill="y", padx=(0, 12))
        settings.pack_propagate(False)
        right = tk.Frame(body, bg="white", padx=14, pady=12, width=PANEL_W)
        right.pack(side="right", fill="y", padx=(12, 0))
        right.pack_propagate(False)
        left = tk.Frame(body, bg="white", padx=12, pady=12)
        left.pack(side="left", fill="both", expand=True)

        self.canvas = tk.Canvas(left, width=self.model.cols * self.cell,
                                height=self.model.rows * self.cell, bg="white", highlightthickness=0)
        self.canvas.pack(expand=True)
        tk.Label(left, textvariable=self.showing, bg="white", fg="#14243a",
                 font=("Segoe UI", 10, "bold")).pack(pady=(6, 0))
        self.status = tk.Label(left, text="", bg="white", fg="#475569", font=("Segoe UI", 9))
        self.status.pack(pady=(2, 0))
        self._build_cells()
        self.canvas.bind("<Button-1>", lambda e: self.on_press(e, None))
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        self.canvas.bind("<Button-3>", lambda e: self.on_press(e, FREE))
        self.canvas.bind("<B3-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-3>", self.on_release)

        # Panel hasil menempati seluruh kolom kanan dan dapat di-scroll.
        results = tk.Frame(right, bg="white")
        results.pack(fill="both", expand=True)
        self._label(results, "HASIL PENCARIAN", bold=True).pack(anchor="w")
        text_frame = tk.Frame(results, bg="white")
        text_frame.pack(fill="both", expand=True, pady=(4, 0))
        scrollbar = ttk.Scrollbar(text_frame, orient="vertical")
        scrollbar.pack(side="right", fill="y")
        self.result_text = tk.Text(text_frame, height=7, width=36, wrap="word",
                                   font=("Consolas", 9), bg="#f8fafc", relief="flat",
                                   yscrollcommand=scrollbar.set)
        self.result_text.pack(side="left", fill="both", expand=True)
        scrollbar.configure(command=self.result_text.yview)

        # Kontrol berada di area yang dapat di-scroll agar tidak terpotong pada layar pendek.
        holder = tk.Frame(settings, bg="white")
        holder.pack(side="top", fill="both", expand=True)
        ctrl_canvas = tk.Canvas(holder, bg="white", highlightthickness=0, width=PANEL_W - 60)
        ctrl_bar = ttk.Scrollbar(holder, orient="vertical", command=ctrl_canvas.yview)
        ctrl_canvas.configure(yscrollcommand=ctrl_bar.set)
        ctrl_bar.pack(side="right", fill="y")
        ctrl_canvas.pack(side="left", fill="both", expand=True)
        ctrl = tk.Frame(ctrl_canvas, bg="white")
        ctrl_window = ctrl_canvas.create_window((0, 0), window=ctrl, anchor="nw")
        ctrl.bind("<Configure>", lambda _e: ctrl_canvas.configure(scrollregion=ctrl_canvas.bbox("all")))
        ctrl_canvas.bind("<Configure>", lambda e: ctrl_canvas.itemconfigure(ctrl_window, width=e.width))
        self._bind_mousewheel(ctrl_canvas)

        self._label(ctrl, "PENGATURAN SIMULASI", bold=True).pack(anchor="w", pady=(0, 6))
        self._label(ctrl, "Algoritma").pack(anchor="w")
        self.algo_box = ttk.Combobox(ctrl, textvariable=self.algorithm,
                                     values=list(ALGORITHMS), state="readonly")
        self.algo_box.pack(fill="x", pady=(2, 8))

        self._label(ctrl, "Mode klik pada grid (klik kanan = hapus)").pack(anchor="w")
        modes = tk.Frame(ctrl, bg="white")
        modes.pack(fill="x", pady=(2, 6))
        for i, (value, label) in enumerate(MODE_LABELS):
            ttk.Radiobutton(modes, text=label, value=value, variable=self.mode).grid(
                row=i // 2, column=i % 2, sticky="w", padx=(0, 8), pady=1)

        self._label(ctrl, "Kecepatan animasi").pack(anchor="w")
        ttk.Scale(ctrl, from_=1, to=30, variable=self.speed, orient="horizontal").pack(fill="x", pady=(2, 8))

        for label, var in (("Kepadatan rintangan acak (%)", self.wall_density),
                           ("Kepadatan rumput/lumpur acak (%)", self.terrain_density)):
            row = tk.Frame(ctrl, bg="white")
            row.pack(fill="x")
            self._label(row, label).pack(side="left")
            value = self._label(row, "", fg="#14243a")
            value.configure(textvariable=var)
            value.pack(side="right")
            ttk.Scale(ctrl, from_=0, to=40, variable=var, orient="horizontal",
                      command=lambda _v, v=var: v.set(int(round(float(_v))))).pack(fill="x", pady=(0, 4))

        buttons = tk.Frame(ctrl, bg="white")
        buttons.pack(fill="x")
        buttons.columnconfigure((0, 1), weight=1, uniform="b")
        specs = (("Jalankan", self.run_selected), ("Bandingkan semua", self.compare),
                 ("Peta acak", self.random_map), ("Hapus rintangan", self.clear_map),
                 ("Reset tampilan", self.reset_view), ("Ekspor CSV", self.export_results),
                 ("Simpan peta", self.save_map), ("Muat peta", self.load_map),
                 ("Petunjuk penggunaan", self.show_help))
        for i, (text, command) in enumerate(specs):
            ttk.Button(buttons, text=text, command=command).grid(
                row=i // 2, column=i % 2, sticky="ew", padx=2, pady=2,
                columnspan=2 if text == "Petunjuk penggunaan" else 1)

        self._label(ctrl, "Pindah tampilan hasil").pack(anchor="w", pady=(6, 0))
        views = tk.Frame(ctrl, bg="white")
        views.pack(fill="x")
        views.columnconfigure((0, 1, 2), weight=1, uniform="v")
        for i, name in enumerate(VIEW_ALGOS):
            ttk.Button(views, text=name, command=lambda n=name: self.show_algorithm(n)).grid(
                row=0, column=i, sticky="ew", padx=2, pady=2)

        if not self.short_screen:  # layar pendek: legenda dihilangkan agar kontrol muat
            ttk.Separator(ctrl).pack(fill="x", pady=6)
            self._label(ctrl, "LEGENDA", bold=True).pack(anchor="w")
            legend = tk.Frame(ctrl, bg="white")
            legend.pack(fill="x")
            items = (("start", "Start"), ("goal", "Goal"), ("wall", "Rintangan"),
                     ("grass", "Rumput (3)"), ("mud", "Lumpur (5)"),
                     ("visited", "Dieksplorasi"), ("path", "Jalur (no. langkah)"))
            for i, (key, label) in enumerate(items):
                cell = tk.Frame(legend, bg="white")
                cell.grid(row=i // 2, column=i % 2, sticky="w", padx=(0, 10), pady=1)
                tk.Label(cell, bg=COLORS[key], width=3, relief="solid", bd=1).pack(side="left")
                self._label(cell, label, fg="#334155").pack(side="left", padx=5)

        self._set_result("Pilih algoritma lalu tekan Jalankan.\n\n"
                         "Klik kiri/seret: lukis sesuai mode.\nKlik kanan/seret: hapus.\n"
                         "Butuh bantuan? Tekan 'Petunjuk penggunaan'.")

        tk.Label(self.root, bg=BG, fg="#64748b", font=("Segoe UI", 9), pady=5,
                 text="Gerakan 4 arah | Biaya masuk sel: kosong 1, rumput 3, lumpur 5 | "
                      "Grid %d × %d" % (self.model.rows, self.model.cols)).pack(fill="x")

    def _bind_mousewheel(self, canvas):
        """Roda mouse menggulung panel kontrol saat kursor berada di atasnya (termasuk di atas tombol)."""
        def on_wheel(event):
            # Abaikan jika kursor berada di widget lain (mis. kotak hasil punya gulungan sendiri).
            if not str(event.widget).startswith(str(canvas)):
                return
            num, delta = getattr(event, "num", 0), getattr(event, "delta", 0)
            step = -1 if (num == 4 or delta > 0) else 1
            canvas.yview_scroll(step, "units")

        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.root.bind_all(seq, on_wheel, add="+")

    @staticmethod
    def _label(parent, text, bold=False, fg="#475569"):
        font = ("Segoe UI", 10, "bold") if bold else ("Segoe UI", 9)
        return tk.Label(parent, text=text, bg="white", fg="#14243a" if bold else fg, font=font)

    def _build_cells(self):
        """Membuat item kanvas satu kali; selanjutnya hanya diubah warnanya."""
        self.rects, self.labels = {}, {}
        for r in range(self.model.rows):
            for c in range(self.model.cols):
                x1, y1 = c * self.cell, r * self.cell
                self.rects[(r, c)] = self.canvas.create_rectangle(
                    x1, y1, x1 + self.cell, y1 + self.cell, fill=COLORS["empty"], outline=COLORS["grid"])
                self.labels[(r, c)] = self.canvas.create_text(
                    x1 + self.cell / 2, y1 + self.cell / 2, text="",
                    font=("Segoe UI", 9 if self.cell >= 24 else 7, "bold"))

    # ------------------------------------------------------------- drawing
    def _cell_style(self, pos):
        """Mengembalikan (warna, teks, warna_teks) menurut prioritas tampilan."""
        value = self.model.get(pos)
        if pos == self.model.start:
            return COLORS["start"], "S", "white"
        if pos == self.model.goal:
            return COLORS["goal"], "G", "white"
        cost = TERRAIN_COST.get(value, 1)
        text = str(cost) if cost > 1 else ""
        if pos in self.path:
            return COLORS["path"], str(self.path_steps.get(pos, "")), "#713f12"
        if pos in self.visited:
            return COLORS["visited"], text, "#1e3a8a"
        return TERRAIN_FILL[value], text, "#475569"

    def refresh_cell(self, pos):
        color, text, fg = self._cell_style(pos)
        self.canvas.itemconfig(self.rects[pos], fill=color)
        self.canvas.itemconfig(self.labels[pos], text=text, fill=fg)

    def refresh_all(self):
        for pos in self.rects:
            self.refresh_cell(pos)

    def _status(self, text="", error=False):
        """Pesan singkat di bawah grid: merah = ditolak, hijau = informasi."""
        self.status.configure(text=text, fg="#dc2626" if error else "#15803d")

    def show_help(self):
        messagebox.showinfo("Petunjuk penggunaan", HELP_TEXT)

    # -------------------------------------------------------------- events
    def _cell_from_event(self, event):
        pos = (event.y // self.cell, event.x // self.cell)
        return pos if self.model.in_bounds(pos) else None

    def on_press(self, event, forced_value):
        if self.running:
            return
        pos = self._cell_from_event(event)
        if pos is None:
            return
        mode = self.mode.get()
        if forced_value is None and mode in ("start", "goal"):
            error = self.model.start_error(pos) if mode == "start" else self.model.goal_error(pos)
            if error:
                self._status(error, error=True)
                return
            changed = self.model.set_start(pos) if mode == "start" else self.model.set_goal(pos)
            if changed:
                self._invalidate_results()
            self._status("")
            return
        if forced_value is not None:
            self.drag_value = forced_value
        else:
            brush = PAINT_MODES[mode]
            # Klik pada sel yang sudah berisi jenis yang sama = mulai menghapus (seret konsisten).
            self.drag_value = FREE if self.model.get(pos) == brush else brush
        self.last_cell = None
        self._paint(pos)

    def on_drag(self, event):
        if self.running or self.drag_value is None:
            return
        pos = self._cell_from_event(event)
        if pos is not None:
            self._paint(pos)

    def on_release(self, _event):
        self.drag_value = None
        self.last_cell = None

    def _paint(self, pos):
        if pos == self.last_cell:  # gerakan mouse di dalam sel yang sama diabaikan
            return
        self.last_cell = pos
        error = self.model.cell_error(pos, self.drag_value)
        if error:
            self._status(error, error=True)
            return
        self._status("")
        if self.model.set_cell(pos, self.drag_value):
            if self.visited or self.path:
                self._invalidate_results()
            else:
                self.refresh_cell(pos)

    # ------------------------------------------------------------- actions
    def _stop_animation(self):
        if self.animation_job is not None:
            self.root.after_cancel(self.animation_job)
            self.animation_job = None
        self.running = False

    def _invalidate_results(self):
        """Menghapus hasil lama setelah peta berubah."""
        self._stop_animation()
        self.visited, self.path, self.order = set(), set(), []
        self.path_steps = {}
        self.last_results = None
        self.results_cache = {}
        self.showing.set("")
        self.refresh_all()

    def reset_view(self):
        self._invalidate_results()

    def clear_map(self):
        self.model.clear()
        self._invalidate_results()
        self._set_result("Semua rintangan dan medan dihapus.")

    def random_map(self):
        if self.running:
            return
        self.model.randomize(self.wall_density.get() / 100, self.terrain_density.get() / 100)
        self._invalidate_results()
        self._status("")
        self._set_result("Peta acak dibuat (dijamin ada jalur).\nRintangan: %d\nRumput   : %d\nLumpur   : %d" % (
            self.model.count(WALL), self.model.count(GRASS), self.model.count(MUD)))

    def _set_result(self, text):
        self.result_text.configure(state="normal")
        self.result_text.delete("1.0", "end")
        self.result_text.insert("1.0", text)
        self.result_text.configure(state="disabled")

    def run_selected(self):
        if self.running:
            return
        name = self.algorithm.get()
        grid = self.model.snapshot()
        result = ALGORITHMS[name](grid, self.model.start, self.model.goal)
        self.results_cache[name] = result
        self._set_result(format_single(result, grid))
        self._animate(result)

    def compare(self):
        if self.running:
            return
        grid = self.model.snapshot()
        results = run_all(grid, self.model.start, self.model.goal, COMPARE_REPEATS)
        self.last_results = results
        self.results_cache = {r["algorithm"]: r for r in results}
        self._set_result(format_comparison(results, grid))
        chosen = self.algorithm.get()
        self._animate(next(r for r in results if r["algorithm"] == chosen))

    def show_algorithm(self, name):
        """Menampilkan hasil sebuah algoritma seketika (tanpa animasi)."""
        if self.running:
            return
        grid = self.model.snapshot()
        result = self.results_cache.get(name)
        if result is None:
            result = ALGORITHMS[name](grid, self.model.start, self.model.goal)
            self.results_cache[name] = result
        self.algorithm.set(name)
        self._stop_animation()
        self.order = list(result["order"])
        self.final_path = list(result["path"])
        self.anim_index = len(self.order)
        self.visited = set(self.order)
        self.path = set(self.final_path)
        self.path_steps = {pos: i for i, pos in enumerate(self.final_path)}
        self.refresh_all()
        self._describe(result)
        if self.last_results:
            self._set_result(format_comparison(self.last_results, grid))
        else:
            self._set_result(format_single(result, grid))

    def _describe(self, result):
        if result["found"]:
            self.showing.set("Menampilkan: %s | %d langkah | biaya %d | %d node" % (
                result["algorithm"], result["steps"], result["cost"], result["expanded"]))
        else:
            self.showing.set("Menampilkan: %s | tidak ada jalur | %d node" % (
                result["algorithm"], result["expanded"]))

    # ----------------------------------------------------------- animation
    def _animate(self, result):
        self._stop_animation()
        self._describe(result)
        self.visited, self.path = set(), set()
        self.path_steps = {}
        self.refresh_all()
        self.order = list(result["order"])  # urutan ekspansi yang sebenarnya
        self.final_path = list(result["path"])
        self.anim_index = 0
        self.running = True
        self._animate_step()

    def _animate_step(self):
        batch = max(1, int(self.speed.get()))
        chunk = self.order[self.anim_index:self.anim_index + batch]
        self.anim_index += len(chunk)
        for pos in chunk:
            self.visited.add(pos)
            self.refresh_cell(pos)
        if self.anim_index < len(self.order):
            self.animation_job = self.root.after(30, self._animate_step)
            return
        self.path = set(self.final_path)
        self.path_steps = {pos: i for i, pos in enumerate(self.final_path)}
        for pos in self.final_path:
            self.refresh_cell(pos)
        self.running = False
        self.animation_job = None

    # ---------------------------------------------------------- file I/O
    def export_results(self):
        if not self.last_results:
            messagebox.showinfo("Ekspor CSV", "Tekan 'Bandingkan semua' terlebih dahulu.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")])
        if path:
            try:
                export_csv(self.last_results, path)
            except OSError as exc:
                messagebox.showerror("Ekspor CSV", "Gagal menyimpan berkas:\n%s" % exc)

    def save_map(self):
        path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("Peta JSON", "*.json")])
        if path:
            try:
                self.model.save(path)
            except OSError as exc:
                messagebox.showerror("Simpan peta", "Gagal menyimpan berkas:\n%s" % exc)

    def load_map(self):
        if self.running:
            return
        path = filedialog.askopenfilename(filetypes=[("Peta JSON", "*.json")])
        if not path:
            return
        try:
            loaded = GridModel.load(path)
        except (OSError, ValueError) as exc:  # JSONDecodeError adalah subclass ValueError
            messagebox.showerror("Muat peta", "Berkas tidak dapat dimuat:\n%s" % exc)
            return
        if (loaded.rows, loaded.cols) != (self.model.rows, self.model.cols):
            messagebox.showerror("Muat peta", "Ukuran peta harus %d × %d." % (self.model.rows, self.model.cols))
            return
        self.model = loaded
        self._invalidate_results()


def main():
    root = tk.Tk()
    PathfindingApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
