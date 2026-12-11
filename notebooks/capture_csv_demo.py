"""Capture actual executed notebook cells for the presentation (no solver rerun)."""
from pathlib import Path
import nbformat
from nbconvert import HTMLExporter
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
nb = nbformat.read(root / "notebooks/Solver Demo.ipynb", as_version=4)
assert all(c.execution_count is not None for c in nb.cells if c.cell_type == "code")
out = root / "docs" / "images" / "csv-demo"
out.mkdir(parents=True, exist_ok=True)
# Render subsets of the saved notebook using the standard notebook HTML exporter.
# Code and outputs are taken verbatim from the executed cells.
sections = [
    ("01-inputs", [0, 2, 3]),
    ("02-config", [4, 5]),
    ("03-fast", [6, 7]),
    ("04-best", [8, 9]),
    ("05-comparison", [10, 11]),
]
exporter = HTMLExporter(template_name="lab")
with sync_playwright() as p:
    browser = p.chromium.launch(args=["--no-sandbox"])
    page = browser.new_page(viewport={"width": 1440, "height": 950}, device_scale_factor=1)
    for name, indexes in sections:
        section = nbformat.v4.new_notebook(cells=[nb.cells[i] for i in indexes], metadata=nb.metadata)
        html, _ = exporter.from_notebook_node(section)
        page.set_content(html, wait_until="load")
        page.add_style_tag(content="body { background: white; } .jp-Notebook { padding: 24px !important; }")
        page.screenshot(path=str(out / f"{name}.png"), full_page=True)
    browser.close()
