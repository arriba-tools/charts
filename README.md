# arriba-charts

[![Build](https://github.com/arriba-tools/charts/actions/workflows/build.yml/badge.svg)](https://github.com/arriba-tools/charts/actions/workflows/build.yml)
[![Lint](https://github.com/arriba-tools/charts/actions/workflows/lint.yml/badge.svg)](https://github.com/arriba-tools/charts/actions/workflows/lint.yml)
[![codecov](https://codecov.io/gh/arriba-tools/charts/graph/badge.svg)](https://codecov.io/gh/arriba-tools/charts)

Draws benchmark results and other data as standalone SVGs from Python. They follow the reader's light
or dark mode, on GitHub too. Standard library only.

```python
from arriba_charts import SERIES, Svg, bar_table, caption, legend

builds = ["1.0", "2.0"]
rows = [("startup", {"1.0": [51.0, 52.5, 50.2], "2.0": [40.1, 41.0, 39.9]}),
        ("search", {"1.0": [120.0, 118.0, 125.0], "2.0": [131.0, 129.5, 133.0]})]

svg = Svg(760)
top = caption(svg, 16, 24, "Time per workload", "Three runs of each")
legend(svg, 744, 24, zip(builds, SERIES), mark="■")
bottom, medians = bar_table(svg, 16, top, 728, rows, builds, "Time", lambda v: f"{v:.1f} ms")
with open("graph.svg", "w", encoding="utf-8") as f:
    f.write(svg.finish(bottom + 16))
```

- [Install](#install)
- [Charts](#charts): [line_graph](#line_graph), [dot_table](#dot_table), [bar_table](#bar_table),
  [change_bars](#change_bars), [waterfall](#waterfall)
- [Parts](#parts): [heatmaps](#heatmaps), [plots of your own](#plots-of-your-own)
- [Light and dark mode](#light-and-dark-mode)
- [Checking a graph](#checking-a-graph)
- [Use with Claude](#use-with-claude)

## Install

With [uv](https://docs.astral.sh/uv/), in a project with a `pyproject.toml`:

```
uv add git+https://github.com/arriba-tools/charts --tag <release>
```

Name a [release](https://github.com/arriba-tools/charts/releases), so that a later one can't change
your graphs.

For a script that has to run with nothing installed, copy the `arriba_charts` folder from the latest
release next to it:

```
gh release download -R arriba-tools/charts -p arriba_charts.zip
unzip -o arriba_charts.zip -d scripts
```

Keep the folder unchanged, so that a later release can replace it. Delete it when you install the
package, since Python uses the copy first.

Needs Python 3.9 or later.

## Charts

Each is one call that draws its own axes, headings, and labels. They are in `charts.py`.

| Chart | Shows |
|-------|-------|
| [`line_graph`](#line_graph) | How builds scale with a quantity such as input size |
| [`dot_table`](#dot_table) | Each tool's change against a baseline, one row per input |
| [`bar_table`](#bar_table) | Builds on workloads that each ran several times |
| [`change_bars`](#change_bars) | One percent change per row |
| [`waterfall`](#waterfall) | How much each step adds to a change |

- `x`, `y`, and `w` place the chart. A chart without enough room raises an error that names the width
  it needs.
- `fmt` turns a value into text with its unit.
- Pass `lower_better=False` when more is better, as for throughput.
- Give a text such as `"failed"` in place of a missing result, and the chart shows it. `line_graph`
  takes no text, so leave the point out.
- The docstring of each function has every option.

### line_graph

```python
line_graph(svg, x, y, w, h, rows, builds, measure, xlabel, xfmt, yfmt)
```

![Scan time of three builds by number of files](tests/golden/line_graph.svg)

- `rows` are `(label, {build: {x: value}})`. The first build is the baseline.
- The value axis turns to a log one when values span more than 10x.
- A line has a gap where its build has no value.

### dot_table

```python
dot_table(svg, x, y, w, rows, tools, base, head, measure, fmt)
```

![Decompression time of three tools on three inputs](tests/golden/dot_table.svg)

- `rows` are `(label, {tool: value})`, and `tools` are `(name, detail)`.
- `head` is the tool the graph is about. The last column is its change against `base`.
- The first row adds up the inputs every tool has a value for. Pass `total=None` to leave it out.

### bar_table

```python
bar_table(svg, x, y, w, rows, builds, measure, fmt)
```

![Time of three builds on two workloads, with every run as a dot](tests/golden/bar_table.svg)

- `rows` are `(label, {build: runs})`. The first build is the baseline.
- Bars show the median. Pass `bar=("Fastest", min)` for timings on a busy machine.
- Each row has its own scale.

### change_bars

```python
change_bars(svg, x, y, w, rows, columns)
```

![Change in update size of four releases](tests/golden/change_bars.svg)

- `rows` are `(label, change, cells)`, with a cell for each heading in `columns`.
- Better grows to the right, whichever its sign.

### waterfall

```python
waterfall(svg, x, y, w, start, steps, end, fmt)
```

![Startup time from 1.0 to 2.0, with a bar for what each change took off or added](tests/golden/waterfall.svg)

- `start` and `end` are `(label, value)`, and `steps` are `(label, change)` in the unit of the value.
- Make the changes one after another and measure after each. Changes measured on their own often
  don't add up.
- What the steps don't add up to gets a row of its own, `unexplained`.
- Bars start at zero, so small steps are hard to see. Use `change_bars` for those.

## Parts

What the charts are made of, for graphs they don't cover. They are in `parts.py`.

| Parts | Draw |
|-------|------|
| `Svg` | The canvas, which `finish` turns into the text of an SVG |
| `axes`, `Axis` | A plot frame with ticks and titles, linear or log |
| `marker`, `dodge_markers` | Points with a hover title, kept apart when they overlap |
| `segment`, `bar_path` | Parts of a stacked bar or timeline, and bars |
| `heat_cell`, `heat_header`, `heat_key` | A [heatmap](#heatmaps) of changes |
| `callout`, `outline` | A ring around one point, or a line around a stretch of a curve |
| `better_hint`, `better_arrow` | An arrow that says which way is better |
| `caption`, `legend`, `footnote` | The title, the key, and the sources |

`fmt_pct`, `pct`, `fmt_speed`, `fmt_mem`, and `fmt_bytes` format numbers, and `host_specs` names the
machine for the footnote.

### Heatmaps

![Change by input and level on two machines](tests/golden/heatmap.svg)

You decide which changes are real and pass that to `heat_cell`. With `floor`, the ones that aren't are
striped.

Pass `known=True` to fold the corner of a change that an existing issue causes, and name the issue in the
key with `heat_key(..., known="known issue: slow disk")`.

### Plots of your own

![Speed against size, with a stretch outlined and a point called out](tests/golden/scatter.svg)

`axes` returns two functions that turn values into pixels, for placing marks. The code for every image
here is in [`tests/test_graphs.py`](tests/test_graphs.py).

## Light and dark mode

- Use the colors in `parts.py`, such as `INK`, `GRID`, and `SERIES`. `finish` adds their dark
  counterparts to the SVG.
- Set colors as `fill` and `stroke` attributes. Dark mode doesn't reach classes and inline styles.
- For another background, pass `Svg(width, surface=..., dark_surface=...)`.

## Checking a graph

`render-svg` turns SVGs into PNGs with Chrome, Chromium, or Edge, and prints where it put them:

```
uvx --from git+https://github.com/arriba-tools/charts render-svg graph.svg
uvx --from git+https://github.com/arriba-tools/charts render-svg --dark graph.svg
```

## Use with Claude

The `graph-data` skill in [speedy-gonzales](https://github.com/arriba-tools/speedy-gonzales) covers
which chart to pick and how to label it:

```
/plugin marketplace add arriba-tools/speedy-gonzales
/plugin install arriba@speedy-gonzales
```

## Development

```
uv build
uv run python -m unittest discover tests
uv run ruff check
```

The tests compare each graph with an SVG in `tests/golden`. After a change to the drawing, store the
new ones and look them over:

```
UPDATE=1 uv run python -m unittest discover tests
```

## License

MIT
