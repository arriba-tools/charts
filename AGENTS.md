# Adding a graph

Add a chart here when another project could use it too. Keep a layout that suits one project in that
project.

1. Check `arriba_charts/charts.py` first. Extend a chart that is close rather than adding another.
2. Put whole charts in `charts.py` and the parts they share in `parts.py`, and export both from
   `__init__.py`. Use only the standard library and what Python 3.9 supports.
3. This repository is public. Use made-up numbers and names, never a project's data.
4. Add a function that draws the chart to `GRAPHS` in `tests/test_graphs.py`, and store its SVG:

   ```
   UPDATE=1 uv run python -m unittest discover tests
   ```

   This stores every graph again. If `git status` lists an SVG you didn't mean to change, fix that
   first.
5. Look at the SVG in light and dark mode, and check that no labels collide:

   ```
   uv run render-svg tests/golden/NAME.svg
   uv run render-svg --dark tests/golden/NAME.svg
   ```

6. Add the chart to the README: the list at the top, the table of charts, and a section that shows the
   stored SVG.
7. Run the tests and the linter:

   ```
   uv run python -m unittest discover tests
   uv run ruff check
   ```

8. Open one pull request per chart, and show the SVG in its description.
