"""A4 Photo PDF - Tkinter GUI.

Lets the user pick a grid layout, page orientation, margins and cell
spacing, drop in images, preview the result live, and export to PDF.
The UI is translated through :mod:`i18n` (English / Turkish out of the
box; OS locale is auto-detected on first launch).
"""

from __future__ import annotations

import os
import sys
import threading
import traceback
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
import tkinter as tk

from tkinterdnd2 import DND_FILES, TkinterDnD

from i18n import LANGUAGE_NAMES, TRANSLATIONS, Translator, detect_default_language
from pdf_builder import PageLayout, VALID_EXTENSIONS, generate_pdf, mm_to_px


DEFAULT_OUTPUT_NAME = "output.pdf"

# (translation_key, columns, rows)
LAYOUT_OPTIONS: list[tuple[str, int, int]] = [
    ("layout_1x2", 1, 2),
    ("layout_2x1", 2, 1),
    ("layout_2x2", 2, 2),
    ("layout_2x3", 2, 3),
    ("layout_3x2", 3, 2),
    ("layout_2x4", 2, 4),
    ("layout_4x2", 4, 2),
    ("layout_3x3", 3, 3),
]
DEFAULT_LAYOUT_INDEX = 2  # 2x2

COLOR_BG = "#f7f8fb"
COLOR_PANEL = "#ffffff"
COLOR_BORDER = "#dde1ea"
COLOR_ACCENT = "#3b6bd9"
COLOR_ACCENT_DARK = "#2c52ad"
COLOR_TEXT = "#1d2433"
COLOR_MUTED = "#5a6478"
COLOR_DROP_BG = "#eef2fb"
COLOR_CELL_FILLED = "#eaf0fb"
COLOR_CELL_BORDER = "#b7c4e0"
COLOR_CELL_EMPTY = "#f4f6fb"
COLOR_CELL_EMPTY_BORDER = "#d8deea"
COLOR_PAGE_SHADOW = "#d6dae4"
COLOR_NUMBER_EMPTY = "#aeb6c6"


class A4PhotoApp:
    def __init__(self, root: TkinterDnD.Tk) -> None:
        self.root = root
        self.translator = Translator(detect_default_language())

        self.root.geometry("980x680")
        self.root.minsize(880, 600)
        self.root.configure(bg=COLOR_BG)

        self.selected_files: list[Path] = []
        self.generating = False

        self.layout_index_var = tk.IntVar(value=DEFAULT_LAYOUT_INDEX)
        self.orientation_var = tk.StringVar(value="portrait")
        self.margin_var = tk.DoubleVar(value=0.0)
        self.gutter_var = tk.DoubleVar(value=0.0)

        self._configure_styles()
        self._build_ui()
        self._register_dnd()
        self._apply_language()
        self._update_preview()

    # ------------------------------------------------------------- i18n shortcut
    def _t(self, key: str, **fmt: object) -> str:
        return self.translator.t(key, **fmt)

    # ----------------------------------------------------------------- styling
    def _configure_styles(self) -> None:
        style = ttk.Style()
        if "clam" in style.theme_names():
            style.theme_use("clam")

        style.configure(".", background=COLOR_BG, foreground=COLOR_TEXT,
                        font=("Segoe UI", 10))
        style.configure("TFrame", background=COLOR_BG)
        style.configure("Panel.TFrame", background=COLOR_PANEL)
        style.configure("TLabel", background=COLOR_BG, foreground=COLOR_TEXT)
        style.configure("Panel.TLabel", background=COLOR_PANEL, foreground=COLOR_TEXT)
        style.configure("Title.TLabel", background=COLOR_BG,
                        foreground=COLOR_TEXT, font=("Segoe UI", 18, "bold"))
        style.configure("Subtitle.TLabel", background=COLOR_BG,
                        foreground=COLOR_MUTED, font=("Segoe UI", 10))
        style.configure("Section.TLabel", background=COLOR_PANEL,
                        foreground=COLOR_TEXT, font=("Segoe UI", 10, "bold"))
        style.configure("Muted.TLabel", background=COLOR_PANEL,
                        foreground=COLOR_MUTED, font=("Segoe UI", 9))

        style.configure("TButton", padding=(10, 6), font=("Segoe UI", 9))
        style.configure("Generate.TButton", padding=(14, 10),
                        font=("Segoe UI", 12, "bold"))
        style.map("Generate.TButton",
                  background=[("!disabled", COLOR_ACCENT),
                              ("active", COLOR_ACCENT_DARK)],
                  foreground=[("!disabled", "white")])

        style.configure("TRadiobutton", background=COLOR_PANEL,
                        foreground=COLOR_TEXT, font=("Segoe UI", 10))
        style.configure("TProgressbar", troughcolor=COLOR_BORDER,
                        background=COLOR_ACCENT, borderwidth=0, thickness=6)

    # ----------------------------------------------------------------- layout
    def _build_ui(self) -> None:
        outer = ttk.Frame(self.root, padding=16)
        outer.pack(fill="both", expand=True)

        header = ttk.Frame(outer)
        header.pack(fill="x")

        title_block = ttk.Frame(header)
        title_block.pack(side="left", fill="x", expand=True)
        self.title_label = ttk.Label(title_block, text="", style="Title.TLabel")
        self.title_label.pack(anchor="w")
        self.subtitle_label = ttk.Label(title_block, text="", style="Subtitle.TLabel")
        self.subtitle_label.pack(anchor="w", pady=(2, 0))

        lang_block = ttk.Frame(header)
        lang_block.pack(side="right", anchor="ne")
        self.lang_label = ttk.Label(lang_block, text="")
        self.lang_label.pack(side="left", padx=(0, 6))
        self.lang_combo = ttk.Combobox(
            lang_block, state="readonly", width=12,
            values=[LANGUAGE_NAMES[code] for code in TRANSLATIONS],
        )
        self.lang_combo.set(LANGUAGE_NAMES[self.translator.language])
        self.lang_combo.pack(side="left")
        self.lang_combo.bind("<<ComboboxSelected>>", self._on_language_change)

        body = ttk.Frame(outer)
        body.pack(fill="both", expand=True, pady=(14, 0))
        body.columnconfigure(0, weight=0, minsize=320)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)

        self._build_left_panel(body)
        self._build_right_panel(body)

        footer = ttk.Frame(outer)
        footer.pack(fill="x", pady=(14, 0))
        self.progress = ttk.Progressbar(footer, mode="determinate")
        self.progress.pack(fill="x")
        self.status_label = ttk.Label(footer, text="", style="Subtitle.TLabel")
        self.status_label.pack(anchor="w", pady=(6, 10))
        self.generate_button = ttk.Button(footer, text="", style="Generate.TButton",
                                          command=self._generate_pdf)
        self.generate_button.pack(fill="x")

    def _panel(self, parent: tk.Misc) -> tk.Frame:
        return tk.Frame(parent, bg=COLOR_PANEL,
                        highlightbackground=COLOR_BORDER, highlightthickness=1)

    def _build_left_panel(self, parent: ttk.Frame) -> None:
        left = ttk.Frame(parent)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 12))

        layout_panel = self._panel(left)
        layout_panel.pack(fill="x")
        layout_inner = ttk.Frame(layout_panel, style="Panel.TFrame", padding=14)
        layout_inner.pack(fill="x")

        self.layout_section_label = ttk.Label(layout_inner, text="",
                                              style="Section.TLabel")
        self.layout_section_label.grid(row=0, column=0, columnspan=2,
                                        sticky="w", pady=(0, 8))

        self.layout_field_label = ttk.Label(layout_inner, text="",
                                            style="Panel.TLabel")
        self.layout_field_label.grid(row=1, column=0, sticky="w")
        self.layout_combo = ttk.Combobox(layout_inner, state="readonly", width=28)
        self.layout_combo.grid(row=1, column=1, sticky="ew",
                                pady=(0, 8), padx=(8, 0))
        self.layout_combo.bind("<<ComboboxSelected>>", self._on_layout_change)

        self.orientation_field_label = ttk.Label(layout_inner, text="",
                                                  style="Panel.TLabel")
        self.orientation_field_label.grid(row=2, column=0, sticky="w")
        orient_row = ttk.Frame(layout_inner, style="Panel.TFrame")
        orient_row.grid(row=2, column=1, sticky="w", padx=(8, 0), pady=(0, 8))
        self.orient_portrait_rb = ttk.Radiobutton(
            orient_row, text="", value="portrait",
            variable=self.orientation_var, command=self._update_preview)
        self.orient_portrait_rb.pack(side="left")
        self.orient_landscape_rb = ttk.Radiobutton(
            orient_row, text="", value="landscape",
            variable=self.orientation_var, command=self._update_preview)
        self.orient_landscape_rb.pack(side="left", padx=(12, 0))

        self.margin_field_label = ttk.Label(layout_inner, text="",
                                            style="Panel.TLabel")
        self.margin_field_label.grid(row=3, column=0, sticky="w")
        margin_spin = ttk.Spinbox(
            layout_inner, from_=0.0, to=50.0, increment=1.0,
            textvariable=self.margin_var, width=8,
            command=self._update_preview)
        margin_spin.grid(row=3, column=1, sticky="w",
                          padx=(8, 0), pady=(0, 8))
        margin_spin.bind("<KeyRelease>", lambda event: self._update_preview())

        self.gutter_field_label = ttk.Label(layout_inner, text="",
                                            style="Panel.TLabel")
        self.gutter_field_label.grid(row=4, column=0, sticky="w")
        gutter_spin = ttk.Spinbox(
            layout_inner, from_=0.0, to=20.0, increment=0.5,
            textvariable=self.gutter_var, width=8,
            command=self._update_preview)
        gutter_spin.grid(row=4, column=1, sticky="w", padx=(8, 0))
        gutter_spin.bind("<KeyRelease>", lambda event: self._update_preview())

        layout_inner.columnconfigure(1, weight=1)

        images_panel = self._panel(left)
        images_panel.pack(fill="both", expand=True, pady=(12, 0))
        images_inner = ttk.Frame(images_panel, style="Panel.TFrame", padding=14)
        images_inner.pack(fill="both", expand=True)

        header_row = ttk.Frame(images_inner, style="Panel.TFrame")
        header_row.pack(fill="x")
        self.images_section_label = ttk.Label(header_row, text="",
                                              style="Section.TLabel")
        self.images_section_label.pack(side="left")
        self.image_count_label = ttk.Label(header_row, text="", style="Muted.TLabel")
        self.image_count_label.pack(side="right")

        self.drop_frame = tk.Frame(images_inner, bg=COLOR_DROP_BG,
                                   highlightbackground=COLOR_CELL_BORDER,
                                   highlightthickness=1, height=64)
        self.drop_frame.pack(fill="x", pady=(10, 8))
        self.drop_frame.pack_propagate(False)
        self.drop_label = tk.Label(self.drop_frame, text="",
                                   bg=COLOR_DROP_BG, fg=COLOR_MUTED,
                                   font=("Segoe UI", 10))
        self.drop_label.pack(expand=True)

        btn_row_add = ttk.Frame(images_inner, style="Panel.TFrame")
        btn_row_add.pack(fill="x")
        self.add_files_btn = ttk.Button(btn_row_add, text="",
                                        command=self._select_files)
        self.add_files_btn.pack(side="left")
        self.add_folder_btn = ttk.Button(btn_row_add, text="",
                                          command=self._select_folder)
        self.add_folder_btn.pack(side="left", padx=(6, 0))

        btn_row_remove = ttk.Frame(images_inner, style="Panel.TFrame")
        btn_row_remove.pack(fill="x", pady=(6, 10))
        self.remove_btn = ttk.Button(btn_row_remove, text="",
                                      command=self._remove_selected)
        self.remove_btn.pack(side="left")
        self.clear_btn = ttk.Button(btn_row_remove, text="",
                                    command=self._clear_list)
        self.clear_btn.pack(side="left", padx=(6, 0))

        list_shell = tk.Frame(images_inner, bg=COLOR_PANEL,
                              highlightbackground=COLOR_BORDER,
                              highlightthickness=1)
        list_shell.pack(fill="both", expand=True)
        scrollbar = ttk.Scrollbar(list_shell, orient="vertical")
        self.file_listbox = tk.Listbox(
            list_shell, selectmode="extended", activestyle="dotbox",
            yscrollcommand=scrollbar.set, font=("Consolas", 9),
            borderwidth=0, highlightthickness=0,
            background=COLOR_PANEL, foreground=COLOR_TEXT,
            selectbackground=COLOR_ACCENT, selectforeground="white",
        )
        scrollbar.config(command=self.file_listbox.yview)
        scrollbar.pack(side="right", fill="y")
        self.file_listbox.pack(side="left", fill="both", expand=True)
        self.file_listbox.bind("<Delete>", lambda event: self._remove_selected())

    def _build_right_panel(self, parent: ttk.Frame) -> None:
        right = ttk.Frame(parent)
        right.grid(row=0, column=1, sticky="nsew")

        panel = self._panel(right)
        panel.pack(fill="both", expand=True)
        inner = ttk.Frame(panel, style="Panel.TFrame", padding=14)
        inner.pack(fill="both", expand=True)

        header_row = ttk.Frame(inner, style="Panel.TFrame")
        header_row.pack(fill="x")
        self.preview_section_label = ttk.Label(header_row, text="",
                                                style="Section.TLabel")
        self.preview_section_label.pack(side="left")
        self.preview_info_label = ttk.Label(header_row, text="",
                                             style="Muted.TLabel")
        self.preview_info_label.pack(side="right")

        self.preview_canvas = tk.Canvas(inner, bg=COLOR_PANEL,
                                         highlightthickness=0, borderwidth=0)
        self.preview_canvas.pack(fill="both", expand=True, pady=(10, 0))
        self.preview_canvas.bind("<Configure>",
                                  lambda event: self._update_preview())

    # ------------------------------------------------------------------ i18n
    def _apply_language(self) -> None:
        self.root.title(self._t("app_title"))
        self.title_label.config(text=self._t("app_title"))
        self.subtitle_label.config(text=self._t("subtitle"))
        self.lang_label.config(text=self._t("language_label"))

        self.layout_section_label.config(text=self._t("section_layout"))
        self.layout_field_label.config(text=self._t("layout_label"))
        self.orientation_field_label.config(text=self._t("orientation_label"))
        self.orient_portrait_rb.config(text=self._t("orient_portrait"))
        self.orient_landscape_rb.config(text=self._t("orient_landscape"))
        self.margin_field_label.config(text=self._t("margin_label"))
        self.gutter_field_label.config(text=self._t("gutter_label"))

        self.images_section_label.config(text=self._t("section_images"))
        self.drop_label.config(text=self._t("drop_zone"))
        self.add_files_btn.config(text=self._t("btn_add_files"))
        self.add_folder_btn.config(text=self._t("btn_add_folder"))
        self.remove_btn.config(text=self._t("btn_remove_selected"))
        self.clear_btn.config(text=self._t("btn_clear_list"))

        self.preview_section_label.config(text=self._t("section_preview"))
        self.generate_button.config(text=self._t("btn_generate"))

        current_index = self.layout_index_var.get()
        self.layout_combo["values"] = [self._t(key) for key, _, _ in LAYOUT_OPTIONS]
        self.layout_combo.current(current_index)

        self.status_label.config(text=self._t("status_ready"))
        self._refresh_file_count()
        self._update_preview()

    def _on_language_change(self, event: object = None) -> None:
        selected_name = self.lang_combo.get()
        for code, name in LANGUAGE_NAMES.items():
            if name == selected_name:
                self.translator.set_language(code)
                break
        self._apply_language()

    def _on_layout_change(self, event: object = None) -> None:
        self.layout_index_var.set(self.layout_combo.current())
        self._update_preview()

    # -------------------------------------------------------------- preview
    def _current_layout(self) -> PageLayout:
        index = self.layout_index_var.get()
        if not (0 <= index < len(LAYOUT_OPTIONS)):
            index = DEFAULT_LAYOUT_INDEX
        _, cols, rows = LAYOUT_OPTIONS[index]
        try:
            margin = max(0.0, float(self.margin_var.get()))
        except (tk.TclError, ValueError):
            margin = 0.0
        try:
            gutter = max(0.0, float(self.gutter_var.get()))
        except (tk.TclError, ValueError):
            gutter = 0.0
        return PageLayout(
            columns=cols, rows=rows,
            landscape=(self.orientation_var.get() == "landscape"),
            margin_mm=margin, gutter_mm=gutter,
        )

    def _update_preview(self) -> None:
        canvas = self.preview_canvas
        canvas.delete("all")
        canvas_w = canvas.winfo_width()
        canvas_h = canvas.winfo_height()
        if canvas_w < 20 or canvas_h < 20:
            return

        layout = self._current_layout()
        page_w, page_h = layout.page_size_px()
        pad = 16
        scale = min((canvas_w - 2 * pad) / page_w,
                    (canvas_h - 2 * pad) / page_h)
        view_w = page_w * scale
        view_h = page_h * scale
        x_origin = (canvas_w - view_w) / 2
        y_origin = (canvas_h - view_h) / 2

        canvas.create_rectangle(x_origin + 4, y_origin + 4,
                                x_origin + view_w + 4, y_origin + view_h + 4,
                                fill=COLOR_PAGE_SHADOW, outline="")
        canvas.create_rectangle(x_origin, y_origin,
                                x_origin + view_w, y_origin + view_h,
                                fill="white", outline=COLOR_BORDER, width=1)

        margin_px = mm_to_px(layout.margin_mm) * scale
        gutter_px = mm_to_px(layout.gutter_mm) * scale
        cell_w = (view_w - 2 * margin_px
                   - gutter_px * (layout.columns - 1)) / layout.columns
        cell_h = (view_h - 2 * margin_px
                   - gutter_px * (layout.rows - 1)) / layout.rows

        total_images = len(self.selected_files)
        per_page = layout.cells_per_page()
        first_page_filled = min(total_images, per_page)

        cell_index = 0
        for row in range(layout.rows):
            for col in range(layout.columns):
                x = x_origin + margin_px + col * (cell_w + gutter_px)
                y = y_origin + margin_px + row * (cell_h + gutter_px)
                filled = cell_index < first_page_filled
                fill_color = COLOR_CELL_FILLED if filled else COLOR_CELL_EMPTY
                border_color = COLOR_CELL_BORDER if filled else COLOR_CELL_EMPTY_BORDER
                canvas.create_rectangle(x, y, x + cell_w, y + cell_h,
                                        fill=fill_color, outline=border_color,
                                        width=1)
                text_color = COLOR_ACCENT if filled else COLOR_NUMBER_EMPTY
                font_size = max(10, int(min(cell_w, cell_h) / 6))
                canvas.create_text(x + cell_w / 2, y + cell_h / 2,
                                    text=str(cell_index + 1),
                                    fill=text_color,
                                    font=("Segoe UI", font_size, "bold"))
                cell_index += 1

        page_count = ((total_images + per_page - 1) // per_page
                       if total_images else 0)
        orient_key = ("preview_orient_landscape" if layout.landscape
                      else "preview_orient_portrait")
        orient_word = self._t(orient_key)
        if total_images:
            info = self._t("preview_info_with_pages",
                            orient=orient_word, cells=per_page, pages=page_count)
        else:
            info = self._t("preview_info", orient=orient_word, cells=per_page)
        self.preview_info_label.config(text=info)

    # --------------------------------------------------------------- dnd
    def _register_dnd(self) -> None:
        for target in (self.drop_frame, self.drop_label, self.file_listbox):
            target.drop_target_register(DND_FILES)
            target.dnd_bind("<<Drop>>", self._on_drop)

    def _on_drop(self, event: object) -> None:
        raw = event.data  # type: ignore[attr-defined]
        paths = self.root.tk.splitlist(raw)
        to_add: list[Path] = []
        for raw_path in paths:
            candidate = Path(raw_path)
            if candidate.is_dir():
                to_add.extend(self._images_in(candidate))
            elif (candidate.is_file()
                  and candidate.suffix.lower() in VALID_EXTENSIONS):
                to_add.append(candidate)
        self._add_files(to_add)

    # ------------------------------------------------------------- file flow
    def _select_files(self) -> None:
        extensions = " ".join(f"*{ext}" for ext in sorted(VALID_EXTENSIONS))
        chosen = filedialog.askopenfilenames(
            title=self._t("dlg_pick_images"),
            filetypes=[(self._t("dlg_image_files"), extensions),
                       (self._t("dlg_all_files"), "*.*")],
        )
        if chosen:
            self._add_files([Path(path) for path in chosen])

    def _select_folder(self) -> None:
        folder = filedialog.askdirectory(title=self._t("dlg_pick_folder"))
        if folder:
            self._add_files(self._images_in(Path(folder)))

    def _images_in(self, folder: Path) -> list[Path]:
        return [
            item for item in folder.iterdir()
            if item.is_file() and item.suffix.lower() in VALID_EXTENSIONS
        ]

    def _add_files(self, new_files: list[Path]) -> None:
        if not new_files:
            return
        existing = {path.resolve() for path in self.selected_files}
        added = 0
        for path in new_files:
            resolved = path.resolve()
            if resolved in existing:
                continue
            existing.add(resolved)
            self.selected_files.append(resolved)
            added += 1
        self.selected_files.sort(key=lambda path: path.name.lower())
        self._refresh_listbox()
        total = len(self.selected_files)
        per_page = self._current_layout().cells_per_page()
        pages = (total + per_page - 1) // per_page if total else 0
        self.status_label.config(
            text=self._t("status_added", added=added, total=total, pages=pages))
        self._update_preview()

    def _refresh_listbox(self) -> None:
        self.file_listbox.delete(0, "end")
        for index, path in enumerate(self.selected_files, start=1):
            self.file_listbox.insert("end", f"{index:>3}. {path.name}")
        self._refresh_file_count()

    def _refresh_file_count(self) -> None:
        self.image_count_label.config(
            text=self._t("image_count", n=len(self.selected_files)))

    def _remove_selected(self) -> None:
        indices = list(self.file_listbox.curselection())
        if not indices:
            return
        for index in reversed(indices):
            del self.selected_files[index]
        self._refresh_listbox()
        self.status_label.config(text=self._t("status_removed", n=len(indices)))
        self._update_preview()

    def _clear_list(self) -> None:
        if not self.selected_files:
            return
        self.selected_files.clear()
        self._refresh_listbox()
        self.status_label.config(text=self._t("status_cleared"))
        self._update_preview()

    # -------------------------------------------------------------- generation
    def _generate_pdf(self) -> None:
        if self.generating:
            return
        if not self.selected_files:
            messagebox.showwarning(self._t("msg_no_images_title"),
                                   self._t("msg_no_images_body"))
            return

        initial_dir = self.selected_files[0].parent
        output_path_str = filedialog.asksaveasfilename(
            title=self._t("dlg_save_pdf"),
            defaultextension=".pdf",
            initialdir=str(initial_dir),
            initialfile=DEFAULT_OUTPUT_NAME,
            filetypes=[(self._t("dlg_pdf_files"), "*.pdf")],
        )
        if not output_path_str:
            return

        layout = self._current_layout()
        self._set_generating(True)
        self.progress.config(value=0, maximum=len(self.selected_files))
        self.status_label.config(
            text=self._t("status_processing", done=0,
                          total=len(self.selected_files)))

        worker = threading.Thread(
            target=self._generation_worker,
            args=(list(self.selected_files), Path(output_path_str), layout),
            daemon=True,
        )
        worker.start()

    def _generation_worker(self, files: list[Path], output: Path,
                            layout: PageLayout) -> None:
        try:
            page_count = generate_pdf(
                files, output, layout,
                progress_callback=self._on_progress,
            )
            self.root.after(0,
                lambda: self._on_complete(output, page_count, len(files)))
        except Exception as exc:
            message = "".join(traceback.format_exception_only(
                type(exc), exc)).strip()
            self.root.after(0, lambda: self._on_failure(message))

    def _on_progress(self, done: int, total: int) -> None:
        def apply() -> None:
            self.progress.config(value=done, maximum=total)
            self.status_label.config(
                text=self._t("status_processing", done=done, total=total))
        self.root.after(0, apply)

    def _on_complete(self, output: Path, page_count: int,
                      image_count: int) -> None:
        self._set_generating(False)
        self.status_label.config(
            text=self._t("status_done", imgs=image_count, pages=page_count))
        self.progress.config(value=self.progress["maximum"])
        if messagebox.askyesno(
                self._t("msg_done_title"),
                self._t("msg_done_body",
                         filename=output.name, pages=page_count)):
            self._open_folder(output.parent)

    def _on_failure(self, message: str) -> None:
        self._set_generating(False)
        self.status_label.config(text=self._t("status_error"))
        messagebox.showerror(self._t("msg_error_title"), message)

    def _set_generating(self, busy: bool) -> None:
        self.generating = busy
        self.generate_button.config(state="disabled" if busy else "normal")

    def _open_folder(self, folder: Path) -> None:
        try:
            if sys.platform.startswith("win"):
                os.startfile(str(folder))
            elif sys.platform == "darwin":
                import subprocess
                subprocess.Popen(["open", str(folder)])
            else:
                import subprocess
                subprocess.Popen(["xdg-open", str(folder)])
        except Exception:
            pass


def main() -> None:
    root = TkinterDnD.Tk()
    A4PhotoApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
