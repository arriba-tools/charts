"""Compares every graph with the SVG stored for it in golden.

    python3 -m unittest discover tests
    UPDATE=1 python3 -m unittest discover tests    # store what is drawn now
"""

import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
from xml.dom import minidom

ROOT = pathlib.Path(__file__).resolve().parent.parent
GOLDEN = ROOT / "tests" / "golden"
sys.path.insert(0, str(ROOT))

import arriba_charts  # noqa: E402
from arriba_charts import charts as c  # noqa: E402
from arriba_charts import parts as g  # noqa: E402

WIDTH = 760
BUILDS = ["1.0", "2.0", "2.1"]


def ms(v):
    return f"{v:.1f} ms"


def line_graph(svg):
    y = g.caption(svg, 16, 24, "Scan time by number of files", "2.1 failed at 4,000 files")
    rows = [("scan", {"1.0": {1: 4.0, 2: 8.1, 4: 16.3, 8: 33.0, 16: 65.0},
                      "2.0": {1: 3.8, 2: 7.0, 4: 12.2, 8: 21.0, 16: 38.0},
                      "2.1": {1: 3.9, 2: 6.1, 8: 15.5, 16: 27.0}})]
    return c.line_graph(svg, 16, y, WIDTH - 32, 240, rows, BUILDS, "time per scan",
                        "files (thousands)", str, ms)


def dot_table(svg):
    y = g.caption(svg, 16, 24, "Decompression time by input", "small failed on images")
    rows = [("text", {"zlib": 10.0, "fast": 6.1, "small": 11.4}),
            ("logs", {"zlib": 24.0, "fast": 13.0, "small": 23.9}),
            ("images", {"zlib": 8.0, "fast": 7.7, "small": "failed"})]
    tools = [("zlib", "1.3"), ("fast", "2.0"), ("small", "0.9")]
    return c.dot_table(svg, 16, y, WIDTH - 32, rows, tools, "zlib", "fast",
                       "decompression time", ms)[0]


def bar_table(svg, **kw):
    y = g.caption(svg, 16, 24, "Time per workload",
                  "Each workload ran 3 or 4 times, 2.1 failed on search")
    g.legend(svg, WIDTH - 16, 24, zip(BUILDS, g.SERIES), mark="\u25a0")
    rows = [("startup", {"1.0": [51.0, 52.5, 50.2, 58.0], "2.0": [40.1, 41.0, 39.9, 44.0],
                         "2.1": [31.0, 30.2, 30.9, 37.5]}),
            ("search", {"1.0": [120.0, 118.0, 125.0], "2.0": [131.0, 129.5, 133.0],
                        "2.1": "failed"})]
    return c.bar_table(svg, 16, y, WIDTH - 32, rows, BUILDS, "Time", ms, **kw)[0]


def bar_table_fastest(svg):
    return bar_table(svg, bar=("Fastest", min))


def change_bars(svg):
    y = g.caption(svg, 16, 24, "Update size by release",
                  "In order of release, against the one before")
    rows = [("1.1", -42.5, ("10 MB", "5.75 MB")), ("1.2", 12.0, ("3 MB", "3.36 MB")),
            ("1.3", -99.99, ("9 GB", "0.9 MB")), ("1.4", "failed", ("1 MB", "none"))]
    return c.change_bars(svg, 16, y, WIDTH - 32, rows, ("Before", "After"), better="smaller",
                         worse="larger", kind="Release")


STEPS = [("cache the config", -13.3), ("load plugins late", -9.6), ("scan in parallel", -6.1),
         ("check every file", 4.8)]


def waterfall(svg, steps=STEPS, end=26.2, **kw):
    y = g.caption(svg, 16, 24, "Startup time from 1.0 to 2.0 by change",
                  "Measured after each change, in the order they were made")
    return c.waterfall(svg, 16, y, WIDTH - 32, ("1.0", 52.0), steps, ("2.0", end), ms,
                       whole="whole startup", **kw)


def heatmap(svg):
    y = g.caption(svg, 16, 24, "Change by input and level",
                  "Confirmed when past the noise of 5 passes")
    g.heat_key(svg, WIDTH - 16, 24, floor=1, known="known issue: slow disk")
    cols = [("text", "1"), ("text", "6"), ("text", "9"), ("logs", "1"), ("logs", "9")]
    g.heat_header(svg, 120, y + 6, cols, 90)
    changes = {"x86": [(-31.0, True), (-12.0, True), (-4.0, False), (0.3, True), (18.0, True)],
               "arm": [(-8.0, True), (26.0, True), (3.0, False), (-0.6, False), (-15.0, True)]}
    for i, (name, cells) in enumerate(changes.items()):
        svg.text(16, y + 50 + 28 * i, name, fill=g.INK)
        for k, (change, real) in enumerate(cells):
            g.heat_cell(svg, 120 + 90 * k, y + 32 + 28 * i, 90, 28, change, real,
                        f"{name}: {change}%", floor=1, known=change in (26.0, -8.0, 18.0))
    return y + 32 + 28 * len(changes)


def scatter(svg):
    y = g.caption(svg, 16, 24, "Speed against size", "One marker per level")
    xmap, ymap = g.axes(svg, 70, y, 560, 260, (0, 100), (1, 1000, "log"),
                        "space saved (%)", "throughput (MB/s)")
    g.better_hint(svg, 70, y, 560, 260, "corner")
    points = [(8 + 9 * k, 700 / 1.7 ** k) for k in range(10)]
    spots = [(xmap(a), ymap(b)) for a, b in points]
    for a, b in zip(spots, spots[1:]):
        svg.line(*a, *b, g.SERIES[0], 2)
    for k, (px, py) in enumerate(spots):
        g.marker(svg, g.SHAPES[k % len(g.SHAPES)], px, py, g.SERIES[k], f"level {k}")
    g.outline(svg, spots[2:6], 210, y + 170, "Levels 2 to 5", "what most people use")
    g.callout(svg, *spots[8], "slowest worth using", dx=-40, dy=30)
    return y + 300


def timeline(svg):
    y = g.caption(svg, 16, 24, "Time in each step", "One build from clean")
    x = 16
    for k, (name, width) in enumerate([("compile", 300), ("link", 120), ("test", 220), ("x", 6)]):
        g.segment(svg, x, x + width, y, 24, g.SERIES[k], f"{name}: {width} s",
                  label=[f"{name}, {width} s", name])
        x += width
    g.better_hint(svg, 16, y, x - 16, 32, "below", "faster", reverse=True)
    return y + 52


GRAPHS = [line_graph, dot_table, bar_table, bar_table_fastest, change_bars, waterfall, heatmap,
          scatter, timeline]


def draw(graph):
    svg = g.Svg(WIDTH)
    height = g.footnote(svg, ["example 1.0", "example 2.0"], "Example CPU, 16 GB",
                        ["made-up numbers"], int(graph(svg)) + 16,
                        repo_url="https://github.com/arriba-tools/charts",
                        command="UPDATE=1 python3 -m unittest discover tests")
    return svg.finish(height)


class Graphs(unittest.TestCase):
    def test_golden(self):
        for graph in GRAPHS:
            with self.subTest(graph.__name__):
                text = draw(graph)
                minidom.parseString(text)
                path = GOLDEN / f"{graph.__name__}.svg"
                if os.environ.get("UPDATE"):
                    path.write_bytes(text.encode())
                self.assertEqual(text, path.read_bytes().decode())

    def test_dark_mode_covers_the_theme(self):
        for color in (g.SURFACE, g.INK, g.INK_SOFT, g.GRID, g.WARN, g.OUTLINE):
            self.assertIn(color, g.DARK)

    def test_surface_override(self):
        svg = g.Svg(100, surface="#ffffff", dark_surface="#000000")
        g.marker(svg, "circle", 10, 10, g.SERIES[0], "a < b")
        text = svg.finish(20)
        self.assertNotIn(g.SURFACE, text)
        self.assertIn('[fill="#ffffff"]{fill:#000000}', text)
        self.assertIn("a &lt; b", text)


class Waterfall(unittest.TestCase):
    def draw(self, *args, **kw):
        svg = g.Svg(WIDTH)
        waterfall(svg, *args, **kw)
        return svg.finish(400)

    def test_explains_all(self):
        self.assertNotIn("unexplained", self.draw(end=52.0 - 13.3 - 9.6 - 6.1 + 4.8))
        self.assertIn("unexplained: -1.6 ms", self.draw())

    def test_step_without_a_change(self):
        text = self.draw([("cache", "failed"), ("scan", 0.01), ("check", -25.8)])
        self.assertIn(">failed<", text)
        self.assertIn(">0.0 ms<", text)
        self.assertNotIn("slower", text)
        self.assertNotIn("unexplained", text)

    def test_higher_is_better(self):
        text = self.draw([("cache", 8.0)], 60.0, lower_better=False)
        self.assertIn(f'fill="{g.SERIES[0]}"><title>cache: +8.0 ms', text)
        self.assertIn("faster \u2192", text)


class Package(unittest.TestCase):
    def test_exports(self):
        for name in arriba_charts.__all__:
            self.assertIs(getattr(arriba_charts, name), getattr(c, name, getattr(g, name, None)))

    def test_exports_all_but_the_helpers(self):
        helpers = {"BAR_H", "BAR_PITCH", "CHANGE_ROW", "DOT_ROW", "LABEL_GAP", "RUN_R", "STEP_ROW",
                   "dot_axis", "heat_stripes", "nearest_on", "smooth_path", "spread_cluster",
                   "spread_labels", "spread_runs"}
        names = {name for module in (c, g) for name, value in vars(module).items()
                 if not name.startswith("_") and not isinstance(value, types.ModuleType)}
        self.assertEqual(names - set(arriba_charts.__all__), helpers)

    def test_works_as_a_copied_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            shutil.copytree(ROOT / "arriba_charts", pathlib.Path(folder) / "arriba_charts",
                            ignore=shutil.ignore_patterns("__pycache__"))
            script = pathlib.Path(folder) / "graph.py"
            script.write_text("import arriba_charts\nprint(arriba_charts.__file__)\n")
            for command in ([str(script)], ["-m", "arriba_charts.render", "--help"],
                            ["arriba_charts/render.py", "--help"]):
                run = subprocess.run([sys.executable, "-B", *command], cwd=folder,
                                     capture_output=True, text=True)
                self.assertEqual(run.returncode, 0, run.stderr)


class Formats(unittest.TestCase):
    def test_changes(self):
        self.assertEqual(g.fmt_pct(-18.44), "-18.4%")
        self.assertEqual(g.fmt_pct(-0.01), "+0.0%")
        self.assertEqual(g.fmt_pct(-100), "-100.0%")
        self.assertEqual(g.fmt_pct(-99.99), "-99.99%")
        self.assertEqual(g.pct(3, 0), "")

    def test_units(self):
        self.assertEqual(g.fmt_speed(2.5e9), "2.50 GB/s")
        self.assertEqual(g.fmt_speed(5e6), "5 MB/s")
        self.assertEqual([g.fmt_bytes(n) for n in (5, 2048, 3 << 20)], ["5", "2K", "3M"])
        self.assertEqual([g.fmt_mem(n) for n in (2048, 3 << 20)], ["2.0 KiB", "3.00 MiB"])


class BadInput(unittest.TestCase):
    def test_raises(self):
        svg = g.Svg(WIDTH)
        rows = [("a", {"1.0": [1.0], "2.0": [2.0]})]
        for call in (
                lambda: g.axes(svg, 0, 0, 100, 100, (0, 1), (0, 1), "", "y"),
                lambda: g.better_hint(svg, 0, 0, 100, 100, "nowhere"),
                lambda: g.outline(svg, [], 0, 0, "empty"),
                lambda: c.change_bars(svg, 0, 0, 700, [("a", 1.0, ("x",))]),
                lambda: c.waterfall(svg, 0, 0, 100, ("a", 2.0), [], ("b", 1.0), ms),
                lambda: c.waterfall(svg, 0, 0, 700, ("a", 0), [], ("b", 1.0), ms),
                lambda: c.waterfall(svg, 0, 0, 700, ("a", 2.0), [("x", -3.0)], ("b", 1.0), ms),
                lambda: c.bar_table(svg, 0, 0, 100, rows, BUILDS[:2], "Time", ms),
                lambda: c.bar_table(svg, 0, 0, 700, rows, BUILDS[:1], "Time", ms),
                lambda: c.dot_table(svg, 0, 0, 700, [], [("a", "")], "a", "a", "time", ms)):
            with self.assertRaises(ValueError):
                call()


if __name__ == "__main__":
    unittest.main()
