"""Tes asap GUI memakai Tkinter palsu (tanpa jendela, tanpa display).

Tujuan: memastikan wiring logika app.py (klik, seret, animasi, bandingkan,
simpan/muat) berjalan benar dan tidak ada AttributeError/NameError.
Tes ini TIDAK menilai tampilan visual; itu tetap perlu dicoba manual.
"""
import importlib
import sys
import tempfile
import types
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class FakeVar:
    def __init__(self, value=None):
        self._v = value

    def get(self):
        return self._v

    def set(self, value):
        self._v = value


class FakeCanvas:
    """Menyimpan konfigurasi item agar dapat diperiksa oleh tes."""

    def __init__(self, *a, **k):
        self.items, self._next = {}, 0

    def _new(self, **cfg):
        self._next += 1
        self.items[self._next] = cfg
        return self._next

    def create_rectangle(self, *coords, **cfg):
        return self._new(**cfg)

    def create_text(self, *coords, **cfg):
        return self._new(**cfg)

    def itemconfig(self, item, **cfg):
        self.items[item].update(cfg)

    def __getattr__(self, name):  # pack, bind, dst.
        return mock.MagicMock()


class FakeText:
    def __init__(self, *a, **k):
        self.content = ""
        self.yscrollcommand = k.get("yscrollcommand")
        self.yview = mock.MagicMock()

    def insert(self, _idx, text):
        self.content = text

    def delete(self, *a):
        self.content = ""

    def __getattr__(self, name):
        return mock.MagicMock()


class FakeRoot(mock.MagicMock):
    pass


def build_fake_tk(dialog_paths):
    tk = types.ModuleType("tkinter")
    tk.TclError = type("TclError", (Exception,), {})
    tk.StringVar = FakeVar
    tk.IntVar = FakeVar
    tk.Canvas = FakeCanvas
    tk.Text = FakeText
    for name in ("Frame", "Label", "Tk"):
        setattr(tk, name, mock.MagicMock())
    ttk = types.ModuleType("tkinter.ttk")
    for name in ("Style", "Combobox", "Radiobutton", "Scale", "Button", "Separator", "Scrollbar"):
        setattr(ttk, name, mock.MagicMock())
    messagebox = types.ModuleType("tkinter.messagebox")
    messagebox.showinfo = mock.MagicMock()
    messagebox.showerror = mock.MagicMock()
    filedialog = types.ModuleType("tkinter.filedialog")
    filedialog.asksaveasfilename = lambda **k: dialog_paths.pop(0)
    filedialog.askopenfilename = lambda **k: dialog_paths.pop(0)
    tk.ttk, tk.messagebox, tk.filedialog = ttk, messagebox, filedialog
    return tk, ttk, messagebox, filedialog


def make_root():
    """Root palsu yang menyimpan callback after() agar animasi dapat dijalankan manual."""
    root = FakeRoot()
    root.pending = []
    root.winfo_screenwidth.return_value = 1920
    root.winfo_screenheight.return_value = 1080
    root.after.side_effect = lambda ms, fn: (root.pending.append(fn), len(root.pending))[1]
    root.after_cancel.side_effect = lambda job: root.pending.clear()
    return root


def event(row, col, cell=28):
    return SimpleNamespace(x=col * cell + 5, y=row * cell + 5)


class TestGuiSmoke(unittest.TestCase):
    def setUp(self):
        self.dialog_paths = []
        tk, ttk, mb, fd = build_fake_tk(self.dialog_paths)
        self.mb = mb
        patcher = mock.patch.dict(sys.modules, {
            "tkinter": tk, "tkinter.ttk": ttk, "tkinter.messagebox": mb, "tkinter.filedialog": fd})
        patcher.start()
        self.addCleanup(patcher.stop)
        sys.modules.pop("app", None)
        self.app_mod = importlib.import_module("app")
        self.addCleanup(sys.modules.pop, "app", None)
        self.root = make_root()
        self.app = self.app_mod.PathfindingApp(self.root)
        self.m = self.app.model

    def finish_animation(self):
        while self.root.pending:
            self.root.pending.pop(0)()

    def rect_color(self, pos):
        return self.app.canvas.items[self.app.rects[pos]]["fill"]

    def test_results_panel_is_wired_to_a_scrollbar(self):
        import tkinter
        scrollbar = tkinter.ttk.Scrollbar.return_value
        scrollbar.configure.assert_called_once_with(command=self.app.result_text.yview)
        self.assertIs(self.app.result_text.yscrollcommand, scrollbar.set)

    def test_small_screen_shrinks_window_and_cells(self):
        root = make_root()
        root.winfo_screenwidth.return_value = 1366
        root.winfo_screenheight.return_value = 768
        app = self.app_mod.PathfindingApp(root)
        w, h = [int(v) for v in root.geometry.call_args[0][0].split("x")]
        self.assertLessEqual(h, 768)
        self.assertLessEqual(w, 1366)
        self.assertLess(app.cell, 28)
        self.assertLessEqual(app.cell * app.model.rows, h - 200, "grid harus muat di jendela")
        # klik harus dipetakan memakai ukuran sel yang baru
        app.on_press(event(4, 4, app.cell), None)
        self.assertEqual(app.model.get((4, 4)), self.app_mod.WALL)

    def test_initial_render_marks_start_and_goal(self):
        self.assertEqual(self.rect_color(self.m.start), self.app_mod.COLORS["start"])
        self.assertEqual(self.rect_color(self.m.goal), self.app_mod.COLORS["goal"])
        self.assertEqual(len(self.app.rects), 400)

    def test_drag_paints_consistently_without_flicker(self):
        self.app.on_press(event(5, 5), None)
        # banyak event gerak di sel yang sama tidak boleh membalik status sel
        for _ in range(7):
            self.app.on_drag(event(5, 5))
        self.assertEqual(self.m.get((5, 5)), self.app_mod.WALL)
        self.app.on_drag(event(5, 6))
        self.app.on_drag(event(5, 7))
        self.app.on_release(None)
        self.assertEqual([self.m.get((5, c)) for c in (5, 6, 7)], [self.app_mod.WALL] * 3)
        self.assertEqual(self.rect_color((5, 6)), self.app_mod.COLORS["wall"])
        self.app.on_drag(event(5, 8))  # setelah dilepas, seret tidak melukis
        self.assertEqual(self.m.get((5, 8)), self.app_mod.FREE)

    def test_click_existing_wall_starts_erase_stroke(self):
        self.m.set_cell((6, 6), self.app_mod.WALL)
        self.m.set_cell((6, 7), self.app_mod.WALL)
        self.app.on_press(event(6, 6), None)
        self.app.on_drag(event(6, 7))
        self.assertEqual((self.m.get((6, 6)), self.m.get((6, 7))), (0, 0))

    def test_right_click_erases_and_terrain_mode_paints(self):
        self.m.set_cell((4, 4), self.app_mod.WALL)
        self.app.on_press(event(4, 4), self.app_mod.FREE)
        self.app.on_release(None)
        self.assertEqual(self.m.get((4, 4)), self.app_mod.FREE)
        self.app.mode.set("mud")
        self.app.on_press(event(4, 5), None)
        self.app.on_release(None)
        self.assertEqual(self.m.get((4, 5)), self.app_mod.MUD)
        self.assertEqual(self.app.canvas.items[self.app.labels[(4, 5)]]["text"], "5")

    def test_start_and_goal_modes_and_wall_protection(self):
        self.app.mode.set("start")
        self.app.on_press(event(3, 3), None)
        self.assertEqual(self.m.start, (3, 3))
        self.app.mode.set("wall")
        self.app.on_press(event(3, 3), None)  # tidak boleh jadi rintangan
        self.app.on_release(None)
        self.assertNotEqual(self.m.get((3, 3)), self.app_mod.WALL)

    def test_click_outside_canvas_is_ignored(self):
        self.app.on_press(SimpleNamespace(x=9999, y=9999), None)
        self.app.on_press(SimpleNamespace(x=-5, y=-5), None)
        self.assertEqual(self.m.count(self.app_mod.WALL), 0)

    def test_run_animates_in_expansion_order_then_shows_path(self):
        self.app.algorithm.set("A*")
        self.app.run_selected()
        self.assertTrue(self.app.running)
        self.app.on_press(event(9, 9), None)  # diabaikan saat animasi berjalan
        self.assertEqual(self.m.get((9, 9)), self.app_mod.FREE)
        self.finish_animation()
        self.assertFalse(self.app.running)
        self.assertGreater(len(self.app.path), 2)
        self.assertEqual(self.rect_color(self.app.final_path[3]), self.app_mod.COLORS["path"])
        self.assertIn("SOLUSI DITEMUKAN", self.app.result_text.content)

    def test_animation_reveals_cells_in_true_expansion_order(self):
        from algorithms import astar
        # Start kanan-bawah menuju Goal kiri-atas: urutan ekspansi menurun, bukan terurut.
        self.m.set_start((12, 12))
        self.m.set_goal((2, 2))
        expected = astar(self.m.snapshot(), self.m.start, self.m.goal)["order"]
        self.assertNotEqual(expected[:6], sorted(expected)[:6], "peta uji harus peka terhadap urutan")
        self.app.speed.set(3)
        self.app.algorithm.set("A*")
        self.app.run_selected()  # langkah animasi pertama langsung dijalankan
        self.assertEqual(self.app.visited, set(expected[:3]))
        self.root.pending.pop(0)()
        self.assertEqual(self.app.visited, set(expected[:6]))
        self.finish_animation()
        self.assertEqual(self.app.visited, set(expected))

    def label_text(self, pos):
        return self.app.canvas.items[self.app.labels[pos]]["text"]

    def test_path_cells_show_step_numbers(self):
        for pos in ((5, 5), (5, 6)):  # medan berbiaya di tengah rute
            self.m.set_cell(pos, self.app_mod.GRASS)
        self.app.algorithm.set("Dijkstra")
        self.app.run_selected()
        self.finish_animation()
        path = self.app.final_path
        self.assertEqual(self.label_text(path[0]), "S")
        self.assertEqual(self.label_text(path[-1]), "G")
        for i, pos in enumerate(path[1:-1], start=1):
            self.assertEqual(self.label_text(pos), str(i), "sel jalur ke-%d" % i)
        self.assertEqual(len(path) - 1, self.app.path_steps[path[-1]], "nomor akhir = jumlah langkah")
        self.assertIn("Langkah   : %d" % (len(path) - 1), self.app.result_text.content)

    def test_step_numbers_replace_terrain_cost_only_on_path_then_revert(self):
        self.m.set_cell((12, 12), self.app_mod.MUD)  # di luar jalur lurus kiri-atas
        self.m.set_start((2, 2))
        self.m.set_goal((2, 6))
        self.m.set_cell((2, 4), self.app_mod.MUD)
        self.app.algorithm.set("BFS")  # BFS lurus melewati lumpur
        self.app.run_selected()
        self.finish_animation()
        self.assertIn((2, 4), self.app.path)
        self.assertEqual(self.label_text((2, 4)), "2")      # nomor langkah, bukan "5"
        self.assertEqual(self.label_text((12, 12)), "5")     # luar jalur tetap menampilkan biaya
        self.app.reset_view()
        self.assertEqual(self.label_text((2, 4)), "5")       # kembali ke label medan
        self.assertEqual(self.app.path_steps, {})

    def test_editing_after_result_clears_stale_results(self):
        self.app.run_selected()
        self.finish_animation()
        self.assertTrue(self.app.visited)
        self.app.on_press(event(8, 8), None)
        self.app.on_release(None)
        self.assertEqual((self.app.visited, self.app.path), (set(), set()))

    def test_no_path_case_does_not_crash(self):
        for r in range(self.m.rows):
            self.m.set_cell((r, 10), self.app_mod.WALL)
        for name in ("BFS", "Dijkstra", "A*"):
            self.app.algorithm.set(name)
            self.app.run_selected()
            self.finish_animation()
            self.assertIn("TIDAK ADA JALUR", self.app.result_text.content)
            self.assertEqual(self.app.path, set())

    def test_compare_populates_results_and_exports_csv(self):
        self.app.compare()
        self.finish_animation()
        self.assertIn("PERBANDINGAN", self.app.result_text.content)
        self.assertEqual(len(self.app.last_results), 3)
        with tempfile.TemporaryDirectory() as tmp:
            self.dialog_paths.append(str(Path(tmp) / "o.csv"))
            self.app.export_results()
            self.assertTrue((Path(tmp) / "o.csv").exists())

    def test_export_without_results_shows_info(self):
        self.app.export_results()
        self.mb.showinfo.assert_called_once()

    def test_random_map_has_path_and_clear_empties(self):
        self.app.random_map()
        self.assertTrue(self.m.has_path())
        self.app.clear_map()
        self.assertEqual(self.m.count(self.app_mod.WALL), 0)

    def test_save_then_load_restores_map_and_rejects_bad_file(self):
        self.m.set_cell((7, 7), self.app_mod.WALL)
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "p.json")
            self.dialog_paths.append(path)
            self.app.save_map()
            self.app.clear_map()
            self.dialog_paths.append(path)
            self.app.load_map()
            self.assertEqual(self.app.model.get((7, 7)), self.app_mod.WALL)
            self.assertEqual(self.rect_color((7, 7)), self.app_mod.COLORS["wall"])
            bad = Path(tmp) / "rusak.json"
            bad.write_text("bukan json", encoding="utf-8")
            self.dialog_paths.append(str(bad))
            self.app.load_map()
            self.mb.showerror.assert_called_once()

    # ---- fitur v2 -------------------------------------------------------
    def status_text(self):
        return self.app.status.configure.call_args.kwargs

    def test_rejected_edit_shows_red_status_message(self):
        self.app.mode.set("start")
        self.m.set_cell((3, 3), self.app_mod.WALL)
        self.app.on_press(event(3, 3), None)
        self.assertEqual(self.m.start, (1, 1))
        kw = self.status_text()
        self.assertIn("rintangan", kw["text"])
        self.assertEqual(kw["fg"], "#dc2626")
        self.app.on_press(event(4, 4), None)  # penempatan valid menghapus pesan
        self.assertEqual(self.status_text()["text"], "")

    def test_painting_wall_on_start_is_explained(self):
        self.app.mode.set("wall")
        self.app.on_press(event(1, 1), None)
        self.app.on_release(None)
        self.assertIn("START", self.status_text()["text"])
        self.assertEqual(self.m.get((1, 1)), self.app_mod.FREE)

    def test_help_button_shows_help_text(self):
        from report import HELP_TEXT
        self.app.show_help()
        self.mb.showinfo.assert_called_once_with("Petunjuk penggunaan", HELP_TEXT)

    def test_random_map_uses_density_sliders(self):
        self.app.wall_density.set(0)
        self.app.terrain_density.set(0)
        self.app.random_map()
        self.assertEqual((self.m.count(self.app_mod.WALL), self.m.count(self.app_mod.GRASS),
                          self.m.count(self.app_mod.MUD)), (0, 0, 0))
        self.app.wall_density.set(30)
        self.app.terrain_density.set(10)
        self.app.random_map()
        self.assertGreater(self.m.count(self.app_mod.WALL), 40)
        self.assertTrue(self.m.has_path())

    def test_view_buttons_switch_result_without_recomputing(self):
        self.m.set_start((2, 2))   # pita lumpur lebar 5: BFS menembus, Dijkstra memutar
        self.m.set_goal((11, 10))
        for r in range(0, 17):
            for c in range(4, 9):
                self.m.set_cell((r, c), self.app_mod.MUD)
        self.app.compare()
        self.finish_animation()
        cached = dict(self.app.results_cache)
        with mock.patch.dict(self.app_mod.ALGORITHMS, {n: mock.MagicMock(side_effect=AssertionError)
                                                       for n in self.app_mod.ALGORITHMS}):
            for name in ("BFS", "Dijkstra", "A*"):
                self.app.show_algorithm(name)
                res = cached[name]
                self.assertEqual(self.app.final_path, res["path"])
                self.assertEqual(self.app.visited, set(res["order"]))
                self.assertIn("Menampilkan: %s" % name, self.app.showing.get())
                self.assertIn("%d langkah" % res["steps"], self.app.showing.get())
                self.assertIn("biaya %d" % res["cost"], self.app.showing.get())
                self.assertEqual(self.app.algorithm.get(), name)
        self.assertEqual((cached["BFS"]["cost"], cached["Dijkstra"]["cost"]), (37, 29))

    def test_view_button_computes_when_nothing_cached_and_edit_clears_label(self):
        self.app.show_algorithm("A*")
        self.assertTrue(self.app.path)
        self.assertTrue(self.app.showing.get().startswith("Menampilkan: A*"))
        self.app.on_press(event(8, 8), None)
        self.app.on_release(None)
        self.assertEqual((self.app.showing.get(), self.app.results_cache), ("", {}))

    def test_displayed_steps_match_yellow_path_for_every_algorithm(self):
        # Regresi: label "N langkah" harus sama dengan nomor langkah terakhir pada jalur kuning.
        for pos in ((5, 5), (5, 6), (6, 5)):
            self.m.set_cell(pos, self.app_mod.GRASS)
        for name in ("BFS", "Dijkstra", "A*"):
            self.app.show_algorithm(name)
            steps = int(self.app.showing.get().split("|")[1].split()[0])
            self.assertEqual(steps, self.app.path_steps[self.m.goal])

    def test_no_path_label_and_single_run_shows_cost_breakdown(self):
        self.app.algorithm.set("Dijkstra")
        self.m.set_cell((5, 5), self.app_mod.MUD)
        self.app.run_selected()
        self.finish_animation()
        self.assertIn("Rincian", self.app.result_text.content)
        for r in range(self.m.rows):
            self.m.set_cell((r, 10), self.app_mod.WALL)
        self.app.show_algorithm("BFS")
        self.assertIn("tidak ada jalur", self.app.showing.get())

    def test_short_screen_hides_legend_but_keeps_controls(self):
        root = make_root()
        root.winfo_screenheight.return_value = 768
        app = self.app_mod.PathfindingApp(root)
        self.assertTrue(app.short_screen)
        self.assertFalse(self.app.short_screen)

    def test_mousewheel_scrolls_controls_even_over_child_widgets(self):
        handlers = {c.args[0]: c.args[1] for c in self.root.bind_all.call_args_list}
        self.assertEqual(set(handlers), {"<MouseWheel>", "<Button-4>", "<Button-5>"})
        handler = handlers["<MouseWheel>"]
        canvas = handler.__closure__[handler.__code__.co_freevars.index("canvas")].cell_contents
        canvas.yview_scroll = mock.MagicMock()

        class Widget:
            def __init__(self, path):
                self.path = path

            def __str__(self):
                return self.path

        over_button = Widget(str(canvas) + ".!frame.!button")
        handler(SimpleNamespace(widget=over_button, delta=-120, num=0))
        canvas.yview_scroll.assert_called_once_with(1, "units")        # roda turun
        handler(SimpleNamespace(widget=over_button, delta=120, num=0))
        canvas.yview_scroll.assert_called_with(-1, "units")            # roda naik
        handlers["<Button-4>"](SimpleNamespace(widget=over_button, num=4))
        canvas.yview_scroll.assert_called_with(-1, "units")            # Linux
        canvas.yview_scroll.reset_mock()
        handler(SimpleNamespace(widget=Widget(".!frame.!text"), delta=-120, num=0))
        canvas.yview_scroll.assert_not_called()                        # di luar panel kontrol


if __name__ == "__main__":
    unittest.main()
