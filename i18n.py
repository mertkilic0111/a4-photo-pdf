"""UI translations for A4 Photo PDF.

Adding a new language: copy one of the dictionaries below, translate the
values (keep the placeholders like ``{n}`` intact), and register the code
in :data:`LANGUAGE_NAMES`.
"""

from __future__ import annotations

import locale


TRANSLATIONS: dict[str, dict[str, str]] = {
    "en": {
        "app_title": "A4 Photo PDF",
        "subtitle": "Add images, pick a layout, preview, and export a print-ready PDF.",
        "language_label": "Language:",

        "section_layout": "Layout",
        "layout_label": "Images per page:",
        "orientation_label": "Page orientation:",
        "orient_portrait": "Portrait",
        "orient_landscape": "Landscape",
        "margin_label": "Page margin (mm):",
        "gutter_label": "Cell spacing (mm):",

        "section_images": "Images",
        "drop_zone": "Drag images here",
        "btn_add_files": "Add images...",
        "btn_add_folder": "Add folder...",
        "btn_remove_selected": "Remove selected",
        "btn_clear_list": "Clear list",
        "image_count": "{n} images",

        "section_preview": "Preview",
        "preview_orient_portrait": "portrait",
        "preview_orient_landscape": "landscape",
        "preview_info": "A4 {orient}  ·  {cells} cells / page",
        "preview_info_with_pages": "A4 {orient}  ·  {cells} cells / page  ·  {pages} page(s)",

        "btn_generate": "Create PDF",
        "status_ready": "Ready.",
        "status_added": "Added {added} image(s). Total {total} images, {pages} page(s).",
        "status_removed": "Removed {n} image(s).",
        "status_cleared": "List cleared.",
        "status_processing": "Processing: {done} / {total} images",
        "status_done": "Done. {imgs} image(s), {pages} page(s).",
        "status_error": "An error occurred.",

        "dlg_pick_images": "Select images",
        "dlg_pick_folder": "Select folder",
        "dlg_save_pdf": "Save PDF",
        "dlg_image_files": "Image files",
        "dlg_all_files": "All files",
        "dlg_pdf_files": "PDF file",

        "msg_no_images_title": "No images",
        "msg_no_images_body": "Please add at least one image first.",
        "msg_done_title": "PDF created",
        "msg_done_body": "{filename} was created ({pages} page(s)).\nOpen the output folder?",
        "msg_error_title": "Error",

        "layout_1x2": "1 × 2  —  2 images (stacked)",
        "layout_2x1": "2 × 1  —  2 images (side by side)",
        "layout_2x2": "2 × 2  —  4 images",
        "layout_2x3": "2 × 3  —  6 images",
        "layout_3x2": "3 × 2  —  6 images",
        "layout_2x4": "2 × 4  —  8 images",
        "layout_4x2": "4 × 2  —  8 images",
        "layout_3x3": "3 × 3  —  9 images",
    },
    "tr": {
        "app_title": "A4 Fotoğraf PDF",
        "subtitle": "Resimleri ekleyin, düzeni seçin, önizleyin ve baskıya hazır PDF oluşturun.",
        "language_label": "Dil:",

        "section_layout": "Düzen",
        "layout_label": "Sayfa başına resim:",
        "orientation_label": "Sayfa yönü:",
        "orient_portrait": "Dikey",
        "orient_landscape": "Yatay",
        "margin_label": "Kenar boşluğu (mm):",
        "gutter_label": "Hücre arası boşluk (mm):",

        "section_images": "Resimler",
        "drop_zone": "Resimleri buraya sürükleyin",
        "btn_add_files": "Resim ekle...",
        "btn_add_folder": "Klasör ekle...",
        "btn_remove_selected": "Seçileni sil",
        "btn_clear_list": "Listeyi temizle",
        "image_count": "{n} resim",

        "section_preview": "Önizleme",
        "preview_orient_portrait": "dikey",
        "preview_orient_landscape": "yatay",
        "preview_info": "A4 {orient}  ·  {cells} hücre / sayfa",
        "preview_info_with_pages": "A4 {orient}  ·  {cells} hücre / sayfa  ·  {pages} sayfa",

        "btn_generate": "PDF Oluştur",
        "status_ready": "Hazır.",
        "status_added": "{added} resim eklendi. Toplam {total} resim, {pages} sayfa.",
        "status_removed": "{n} resim silindi.",
        "status_cleared": "Liste temizlendi.",
        "status_processing": "İşleniyor: {done} / {total} resim",
        "status_done": "Hazır. {imgs} resim, {pages} sayfa.",
        "status_error": "Hata oluştu.",

        "dlg_pick_images": "Resim seçin",
        "dlg_pick_folder": "Klasör seçin",
        "dlg_save_pdf": "PDF kaydet",
        "dlg_image_files": "Resim dosyaları",
        "dlg_all_files": "Tüm dosyalar",
        "dlg_pdf_files": "PDF dosyası",

        "msg_no_images_title": "Resim yok",
        "msg_no_images_body": "Önce en az bir resim ekleyin.",
        "msg_done_title": "PDF oluşturuldu",
        "msg_done_body": "{filename} oluşturuldu ({pages} sayfa).\nÇıktı klasörünü açmak ister misiniz?",
        "msg_error_title": "Hata",

        "layout_1x2": "1 × 2  —  2 resim (alt alta)",
        "layout_2x1": "2 × 1  —  2 resim (yan yana)",
        "layout_2x2": "2 × 2  —  4 resim",
        "layout_2x3": "2 × 3  —  6 resim",
        "layout_3x2": "3 × 2  —  6 resim",
        "layout_2x4": "2 × 4  —  8 resim",
        "layout_4x2": "4 × 2  —  8 resim",
        "layout_3x3": "3 × 3  —  9 resim",
    },
}

LANGUAGE_NAMES: dict[str, str] = {
    "en": "English",
    "tr": "Türkçe",
}


def detect_default_language() -> str:
    """Pick a default language code based on the OS locale."""
    try:
        loc = locale.getlocale()[0] or ""
        if loc.lower().startswith("tr"):
            return "tr"
    except Exception:
        pass
    return "en"


class Translator:
    """Tiny lookup helper with optional ``str.format`` substitution."""

    def __init__(self, language: str = "en") -> None:
        self.language = language if language in TRANSLATIONS else "en"

    def set_language(self, language: str) -> None:
        if language in TRANSLATIONS:
            self.language = language

    def t(self, key: str, **fmt: object) -> str:
        text = (TRANSLATIONS[self.language].get(key)
                or TRANSLATIONS["en"].get(key, key))
        if fmt:
            try:
                return text.format(**fmt)
            except (KeyError, IndexError):
                return text
        return text
