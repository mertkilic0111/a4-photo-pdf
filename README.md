# A4 Photo PDF

A tiny Windows desktop tool that arranges multiple images on A4 pages and
exports them to a single, print-ready PDF at 300 DPI.

Pick how many photos go on each page (1×2 up to 3×3), choose portrait or
landscape, set page margins and cell spacing, drag your images in, and
hit **Create PDF**. A live preview shows the exact layout before you
export.

![A4 Photo PDF](docs/screenshot.png)

## Features

- **Grid layouts** — 1×2, 2×1, 2×2, 2×3, 3×2, 2×4, 4×2, 3×3
- **Portrait or landscape** A4 pages
- **Configurable margins** (page edge) and **cell spacing** (between
  images), in millimetres
- **Live preview** — see the exact page layout as you tweak settings
- **Drag & drop** images or whole folders into the app
- **Multi-language UI** — English and Turkish; OS locale auto-detected on
  first launch
- **300 DPI output** suitable for printing
- **Standalone Windows executable** — no Python install needed for end
  users

## For end users (no installation needed)

1. Go to the [Releases](../../releases) page.
2. Download **`A4PhotoPDF.exe`** from the latest release.
3. Double-click the file. That's it — no install required.

> The first launch may take a few seconds while Windows scans the file.

## For developers

### Requirements

- Python 3.10 or newer
- Windows 10 / 11 (the GUI uses Tk + tkinterdnd2; cross-platform with
  minor tweaks)

### Run from source

```bat
python -m pip install -r requirements.txt
python app.py
```

### Build a standalone executable

PyInstaller bundles everything into one `.exe`. Just run:

```bat
build.bat
```

The result lands in `dist\A4PhotoPDF.exe` — a single file you can hand to
anyone.

## Project layout

```
.
├── app.py            # Tkinter GUI
├── pdf_builder.py    # Image-to-PDF core (also runnable on its own)
├── i18n.py           # UI translations (en, tr)
├── build.bat         # Windows build script
├── requirements.txt  # Python dependencies
└── README.md
```

The `pdf_builder` module can be imported and used without the GUI:

```python
from pathlib import Path
from pdf_builder import PageLayout, generate_pdf

generate_pdf(
    [Path("a.jpg"), Path("b.jpg"), Path("c.jpg"), Path("d.jpg")],
    Path("out.pdf"),
    PageLayout(columns=2, rows=2, margin_mm=5, gutter_mm=2),
)
```

## Adding a language

Open `i18n.py`, copy one of the existing dictionaries inside
`TRANSLATIONS`, translate the values (keep the `{placeholders}` intact),
and register your language code in `LANGUAGE_NAMES`. The UI picks it up
automatically.

## License

[MIT](LICENSE)
