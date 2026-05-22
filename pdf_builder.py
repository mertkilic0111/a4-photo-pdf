"""Core image-to-A4-PDF logic.

Composes images into a configurable grid (columns x rows) on A4 pages
and exports the result as a print-ready PDF at 300 DPI. Used by the
GUI in ``app.py`` and also runnable from the command line on its own.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable, Sequence

from PIL import Image


DPI = 300
A4_SHORT_EDGE_PX = 2480   # 210 mm @ 300 DPI
A4_LONG_EDGE_PX = 3508    # 297 mm @ 300 DPI

VALID_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}


def mm_to_px(millimeters: float) -> int:
    return round(millimeters * DPI / 25.4)


@dataclass(frozen=True)
class PageLayout:
    """User-selectable page composition: grid, orientation, margins."""

    columns: int
    rows: int
    landscape: bool = False
    margin_mm: float = 0.0
    gutter_mm: float = 0.0

    def cells_per_page(self) -> int:
        return self.columns * self.rows

    def page_size_px(self) -> tuple[int, int]:
        if self.landscape:
            return A4_LONG_EDGE_PX, A4_SHORT_EDGE_PX
        return A4_SHORT_EDGE_PX, A4_LONG_EDGE_PX

    def cell_size_px(self) -> tuple[int, int]:
        page_w, page_h = self.page_size_px()
        margin = mm_to_px(self.margin_mm)
        gutter = mm_to_px(self.gutter_mm)
        inner_w = page_w - 2 * margin - gutter * (self.columns - 1)
        inner_h = page_h - 2 * margin - gutter * (self.rows - 1)
        return max(1, inner_w // self.columns), max(1, inner_h // self.rows)

    def cell_positions_px(self) -> list[tuple[int, int]]:
        margin = mm_to_px(self.margin_mm)
        gutter = mm_to_px(self.gutter_mm)
        cell_w, cell_h = self.cell_size_px()
        positions: list[tuple[int, int]] = []
        for row in range(self.rows):
            for col in range(self.columns):
                x = margin + col * (cell_w + gutter)
                y = margin + row * (cell_h + gutter)
                positions.append((x, y))
        return positions


def fit_image_to_cell(source: Image.Image, cell_w: int, cell_h: int) -> Image.Image:
    """Scale ``source`` to fit inside a cell while preserving aspect ratio."""
    src = source.convert("RGB")
    scale = min(cell_w / src.width, cell_h / src.height)
    new_w = max(1, round(src.width * scale))
    new_h = max(1, round(src.height * scale))
    scaled = src.resize((new_w, new_h), Image.LANCZOS)
    cell = Image.new("RGB", (cell_w, cell_h), "white")
    offset_x = (cell_w - new_w) // 2
    offset_y = (cell_h - new_h) // 2
    cell.paste(scaled, (offset_x, offset_y))
    return cell


def build_page(file_paths: Sequence[Path], layout: PageLayout) -> Image.Image:
    page_w, page_h = layout.page_size_px()
    page = Image.new("RGB", (page_w, page_h), "white")
    cell_w, cell_h = layout.cell_size_px()
    positions = layout.cell_positions_px()
    for index, file_path in enumerate(file_paths):
        with Image.open(file_path) as image:
            cell = fit_image_to_cell(image, cell_w, cell_h)
        page.paste(cell, positions[index])
    return page


def generate_pdf(
    file_paths: Iterable[Path],
    output_path: Path,
    layout: PageLayout,
    progress_callback: Callable[[int, int], None] | None = None,
) -> int:
    """Render a multi-page PDF from ``file_paths``. Returns the page count."""
    inputs = list(file_paths)
    if not inputs:
        raise ValueError("No images to process.")

    per_page = layout.cells_per_page()
    pages: list[Image.Image] = []
    total = len(inputs)
    for start in range(0, total, per_page):
        batch = inputs[start:start + per_page]
        pages.append(build_page(batch, layout))
        if progress_callback:
            progress_callback(min(start + per_page, total), total)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    pages[0].save(
        output_path,
        save_all=True,
        append_images=pages[1:],
        resolution=DPI,
        format="PDF",
    )
    return len(pages)


def images_in_folder(folder: Path) -> list[Path]:
    return sorted(
        item for item in folder.iterdir()
        if item.is_file() and item.suffix.lower() in VALID_EXTENSIONS
    )


def main() -> None:
    here = Path(__file__).resolve().parent
    inputs = images_in_folder(here)
    if not inputs:
        print("No image files in the current folder.")
        return
    default_layout = PageLayout(columns=2, rows=2)
    output = here / "output.pdf"
    page_count = generate_pdf(inputs, output, default_layout)
    print(f"Created: {output}  ({page_count} pages, {len(inputs)} images)")


if __name__ == "__main__":
    main()
