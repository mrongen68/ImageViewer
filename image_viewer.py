"""
Image Viewer with File Browser and EXIF Info Panel
Supports: JPG, PNG, TIFF, BMP
"""

import os
import json
import ctypes
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from PIL import Image, ImageTk
from PIL.ExifTags import TAGS
import datetime

CONFIG_FILE = os.path.join(os.path.expanduser("~"), ".image_viewer_config.json")


def load_config() -> dict:
    if os.path.isfile(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def save_config(data: dict):
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except Exception:
        pass


SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".tiff", ".tif", ".bmp"}

EXIF_TAG_NAMES = {v: k for k, v in TAGS.items()}

BG_DARK       = "#1e1e2e"
BG_PANEL      = "#181825"
BG_ITEM_HOVER = "#313244"
BG_SELECTED   = "#45475a"
FG_TEXT       = "#cdd6f4"
FG_MUTED      = "#6c7086"
FG_ACCENT     = "#89b4fa"
FG_LABEL      = "#a6e3a1"
BORDER        = "#313244"


def get_exif_data(image_path: str) -> dict:
    """Extract EXIF data from an image file."""
    exif_dict = {}
    try:
        img = Image.open(image_path)

        # Basic file info
        exif_dict["File Name"] = os.path.basename(image_path)
        exif_dict["File Size"] = _format_size(os.path.getsize(image_path))
        exif_dict["Format"] = img.format or os.path.splitext(image_path)[1].upper().lstrip(".")
        exif_dict["Mode"] = img.mode
        exif_dict["Width"] = f"{img.width} px"
        exif_dict["Height"] = f"{img.height} px"

        mtime = os.path.getmtime(image_path)
        exif_dict["Modified"] = datetime.datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M")

        # EXIF data (mainly JPEG/TIFF)
        raw_exif = None
        if hasattr(img, "_getexif") and img._getexif():
            raw_exif = img._getexif()
        elif hasattr(img, "getexif"):
            raw_exif = img.getexif()

        if raw_exif:
            for tag_id, value in raw_exif.items():
                tag_name = TAGS.get(tag_id, f"Tag {tag_id}")
                if isinstance(value, bytes) and len(value) > 64:
                    continue
                if isinstance(value, bytes):
                    try:
                        value = value.decode("utf-8", errors="replace").strip("\x00")
                    except Exception:
                        continue
                if isinstance(value, tuple):
                    value = _format_rational(value)
                exif_dict[tag_name] = str(value)

        # Build the priority "Photo Info" block
        exif_dict["__photo_info__"] = _build_photo_info(img, raw_exif or {})

    except Exception as e:
        exif_dict["Error"] = str(e)

    return exif_dict


def _format_size(size: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024:
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} TB"


def _format_rational(value):
    """Format IFDRational or tuple of rationals."""
    try:
        if len(value) == 2 and isinstance(value[0], int):
            num, den = value
            if den == 0:
                return "0"
            result = num / den
            return f"{result:.4f}".rstrip("0").rstrip(".")
        return ", ".join(_format_rational(v) if isinstance(v, tuple) else str(v) for v in value)
    except Exception:
        return str(value)


def _fmt_exposure(value) -> str:
    try:
        if hasattr(value, "numerator") and hasattr(value, "denominator"):
            num, den = int(value.numerator), int(value.denominator)
        elif isinstance(value, tuple) and len(value) == 2:
            num, den = int(value[0]), int(value[1])
        else:
            f = float(value)
            return f"1/{round(1/f)} s" if 0 < f < 1 else f"{f:.1f} s"
        if den == 0 or num == 0:
            return "0 s"
        if den == 1:
            return f"{num} s"
        from math import gcd
        g = gcd(num, den)
        return f"{num // g}/{den // g} s"
    except Exception:
        return str(value)


def _fmt_aperture(value) -> str:
    try:
        return f"f/{float(value):.1f}"
    except Exception:
        return str(value)


def _fmt_focal(value) -> str:
    try:
        f = float(value)
        return f"{f:.0f} mm" if f == int(f) else f"{f:.1f} mm"
    except Exception:
        return str(value)


def _fmt_ev(value) -> str:
    try:
        f = float(value)
        return f"{f:+.1f} EV"
    except Exception:
        return str(value)


def _build_photo_info(img, raw_exif: dict) -> dict:
    """Return ordered dict of priority photo fields with friendly labels."""
    def get_tag(name):
        for tag_id, tag_name in TAGS.items():
            if tag_name == name and tag_id in raw_exif:
                return raw_exif[tag_id]
        return None

    info = {}

    # Camera (avoid repeating make inside model)
    make  = str(get_tag("Make")  or "").strip()
    model = str(get_tag("Model") or "").strip()
    if make and model.upper().startswith(make.upper()):
        camera = model
    else:
        camera = " ".join(filter(None, [make, model]))
    if camera:
        info["Camera"] = camera

    # Lens
    lens = get_tag("LensModel")
    if lens:
        info["Lens"] = str(lens).strip()

    # Author
    author = get_tag("Artist") or get_tag("XPAuthor")
    if author:
        if isinstance(author, bytes):
            author = author.decode("utf-16-le", errors="replace").strip("\x00")
        info["Author"] = str(author).strip()

    # Date taken
    date = get_tag("DateTimeOriginal") or get_tag("DateTime")
    if date:
        info["Date Taken"] = str(date)

    # Dimensions (always present)
    info["Dimensions"] = f"{img.width} \u00d7 {img.height} px"

    # ISO
    iso = get_tag("ISOSpeedRatings") or get_tag("PhotographicSensitivity")
    if iso is not None:
        info["ISO"] = str(iso)

    # Exposure time
    et = get_tag("ExposureTime")
    if et is not None:
        info["Exposure Time"] = _fmt_exposure(et)

    # Exposure bias
    eb = get_tag("ExposureBiasValue")
    if eb is not None:
        info["Exposure Bias"] = _fmt_ev(eb)

    # Aperture
    fn = get_tag("FNumber")
    if fn is not None:
        info["Aperture"] = _fmt_aperture(fn)

    # Focal length
    fl = get_tag("FocalLength")
    if fl is not None:
        info["Focal Length"] = _fmt_focal(fl)

    return info


# ---------------------------------------------------------------------------
# Fullscreen Window
# ---------------------------------------------------------------------------

class FullscreenViewer(tk.Toplevel):
    """Fullscreen image viewer with zoom (scroll wheel) and pan (drag)."""

    DRAG_THRESHOLD = 5   # pixels — below this a press+release counts as a click

    def __init__(self, parent, image_path: str, exif_data: dict,
                 image_list: list = None, current_index: int = 0):
        super().__init__(parent)
        self.image_path = image_path
        self.exif_data = exif_data
        self._image_list = image_list or [image_path]
        self._index = current_index
        self._photo = None
        self._original_image = None
        self._popup = None
        self._zoom = 1.0      # 1.0 = fit to window
        self._pan_x = 0
        self._pan_y = 0
        self._drag_start = None
        self._pan_start = (0, 0)
        self._closing = False

        self.configure(bg="black")
        self.title("Image Viewer — Fullscreen")
        self.state("zoomed")

        self.canvas = tk.Canvas(self, bg="black", highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)

        # Hint bar at bottom
        self._hint = tk.Label(
            self.canvas,
            text="Scroll=zoom  |  Drag=pan  |  Click=next  |  ←/→=prev/next  |  0=fit  |  Right-click=EXIF  |  ESC=close",
            bg="black", fg="#555577", font=("Segoe UI", 11)
        )
        self._hint.place(relx=0.5, rely=0.98, anchor="s")

        # Close button top-left
        self._close_btn = tk.Button(
            self.canvas, text="✕  Close",
            command=self._close,
            bg="#2a0000", fg="#ff6666",
            font=("Segoe UI", 12, "bold"), padx=10, pady=4,
            relief="flat", cursor="hand2",
            activebackground="#550000", activeforeground="white"
        )
        self._close_btn.place(relx=0.0, rely=0.0, anchor="nw", x=10, y=10)

        # Zoom % indicator top-right
        self._zoom_lbl = tk.Label(
            self.canvas, text="100%",
            bg="#111122", fg="#89b4fa",
            font=("Segoe UI", 12, "bold"), padx=8, pady=3
        )
        self._zoom_lbl.place(relx=1.0, rely=0.0, anchor="ne", x=-10, y=10)

        # Key bindings on both the window and the canvas so they fire
        # regardless of which widget currently holds focus.
        for widget in (self, self.canvas):
            widget.bind("<Escape>",  lambda e: self._close())
            widget.bind("<Right>",   lambda e: self._next_image())
            widget.bind("<Left>",    lambda e: self._prev_image())
            widget.bind("<Key-0>",   lambda e: self._reset_zoom())

        self.canvas.bind("<Configure>",      self._on_resize)
        self.canvas.bind("<MouseWheel>",     self._on_mousewheel)
        self.canvas.bind("<ButtonPress-1>",  self._on_press)
        self.canvas.bind("<B1-Motion>",      self._on_drag)
        self.canvas.bind("<ButtonRelease-1>",self._on_release)
        self.canvas.bind("<Button-3>",       self._toggle_exif_popup)

        # Give canvas focus so key events land here after mouse interaction
        self.canvas.focus_set()

        # Route title-bar X button through _close() so main window is restored properly
        self.protocol("WM_DELETE_WINDOW", self._close)

        self._load_image()

    def _close(self):
        if self._closing:
            return
        self._closing = True
        try:
            hwnd = ctypes.windll.user32.GetAncestor(self.winfo_id(), 2)  # GA_ROOT=2
            ctypes.windll.user32.ShowWindow(hwnd, 0)  # SW_HIDE
        except Exception:
            pass
        self.master.lift()
        self.master.focus_force()
        self.after_idle(self.destroy)
        # Re-enable the main canvas click after a short delay so the close
        # click cannot accidentally re-open the viewer.
        self.master.after(300, lambda: setattr(self.master, '_viewer_open', False))

    # ------------------------------------------------------------------
    # Zoom & pan
    # ------------------------------------------------------------------

    def _on_mousewheel(self, event):
        factor = 1.15 if event.delta > 0 else (1.0 / 1.15)
        self._zoom = max(0.05, min(20.0, self._zoom * factor))
        self._redraw()

    def _reset_zoom(self):
        self._zoom = 1.0
        self._pan_x = 0
        self._pan_y = 0
        self._redraw()

    def _on_press(self, event):
        self._drag_start = (event.x, event.y)
        self._pan_start = (self._pan_x, self._pan_y)

    def _on_drag(self, event):
        if self._drag_start is None:
            return
        self._pan_x = self._pan_start[0] + (event.x - self._drag_start[0])
        self._pan_y = self._pan_start[1] + (event.y - self._drag_start[1])
        self._redraw()

    def _on_release(self, event):
        if self._drag_start is None or self._closing:
            return
        dx = abs(event.x - self._drag_start[0])
        dy = abs(event.y - self._drag_start[1])
        self._drag_start = None
        if dx < self.DRAG_THRESHOLD and dy < self.DRAG_THRESHOLD:
            self._next_image()

    # ------------------------------------------------------------------
    # Image navigation
    # ------------------------------------------------------------------

    def _next_image(self):
        if len(self._image_list) <= 1:
            return
        self._index = (self._index + 1) % len(self._image_list)
        self._load_image_at_index()

    def _prev_image(self):
        if len(self._image_list) <= 1:
            return
        self._index = (self._index - 1) % len(self._image_list)
        self._load_image_at_index()

    def _load_image_at_index(self):
        self.image_path = self._image_list[self._index]
        self.exif_data = get_exif_data(self.image_path)
        self._zoom = 1.0
        self._pan_x = 0
        self._pan_y = 0
        self._load_image()
        w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
        if w > 1 and h > 1:
            self._render(w, h)
        if self._popup and self._popup.winfo_exists():
            self._popup.destroy()
            self._popup = None
            self._show_exif_popup()

    def _load_image(self):
        try:
            self._original_image = Image.open(self.image_path)
        except Exception as e:
            messagebox.showerror("Error", str(e), parent=self)
            self.destroy()

    def _on_resize(self, event):
        self._render(event.width, event.height)

    def _redraw(self):
        w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
        if w > 1 and h > 1:
            self._render(w, h)

    def _render(self, w, h):
        if not self._original_image:
            return
        img_w, img_h = self._original_image.size
        # fit scale so zoom=1.0 fills the window without cropping
        fit = min(w / img_w, h / img_h)
        scale = fit * self._zoom
        new_w = max(1, int(img_w * scale))
        new_h = max(1, int(img_h * scale))

        img = self._original_image.resize((new_w, new_h), Image.LANCZOS)
        self._photo = ImageTk.PhotoImage(img)

        cx = w // 2 + self._pan_x
        cy = h // 2 + self._pan_y
        self.canvas.delete("img")
        self.canvas.create_image(cx, cy, anchor="center", image=self._photo, tags="img")

        self._zoom_lbl.configure(text=f"{int(scale * 100)}%")

    # ------------------------------------------------------------------
    # EXIF popup
    # ------------------------------------------------------------------

    def _toggle_exif_popup(self, event):
        if self._popup and self._popup.winfo_exists():
            self._popup.destroy()
            self._popup = None
            return
        self._show_exif_popup()

    def _show_exif_popup(self):
        popup = tk.Toplevel(self)
        self._popup = popup
        popup.title("EXIF Information")
        popup.configure(bg=BG_DARK)
        popup.attributes("-topmost", True)

        popup.geometry("380x520+{}+{}".format(
            self.winfo_screenwidth() - 410, 40
        ))
        popup.resizable(True, True)

        header = tk.Label(
            popup,
            text=f"EXIF Info — {os.path.basename(self.image_path)}",
            bg=BG_PANEL, fg=FG_ACCENT,
            font=("Segoe UI", 13, "bold"),
            padx=10, pady=8, anchor="w"
        )
        header.pack(fill=tk.X)

        container = tk.Frame(popup, bg=BG_DARK)
        container.pack(fill=tk.BOTH, expand=True)

        canvas = tk.Canvas(container, bg=BG_DARK, highlightthickness=0)
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
        scrollable = tk.Frame(canvas, bg=BG_DARK)

        scrollable.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scrollable, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        _populate_exif_rows(scrollable, self.exif_data)

        close_btn = tk.Button(
            popup, text="Close",
            command=popup.destroy,
            bg=BG_SELECTED, fg=FG_TEXT,
            relief="flat", padx=12, pady=4,
            font=("Segoe UI", 11),
            activebackground=FG_ACCENT, activeforeground="black"
        )
        close_btn.pack(pady=6)


# ---------------------------------------------------------------------------
# Main Application
# ---------------------------------------------------------------------------

class ImageViewer(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Image Viewer")
        self.geometry("1280x800")
        self.minsize(900, 600)
        self.configure(bg=BG_DARK)

        self._current_path: str | None = None
        self._photo = None
        self._original_image = None
        self._config = load_config()
        default_folder = self._config.get("default_folder", "")
        self._current_dir: str = default_folder if os.path.isdir(default_folder) else os.path.expanduser("~")

        self._build_ui()
        self.state("zoomed")
        self._populate_tree(self._current_dir)

    # ------------------------------------------------------------------
    # UI Construction
    # ------------------------------------------------------------------

    def _build_ui(self):
        self._style()

        # Top toolbar: current path navigation
        toolbar = tk.Frame(self, bg=BG_PANEL, pady=4)
        toolbar.pack(fill=tk.X, side=tk.TOP)

        self._path_var = tk.StringVar(value=self._current_dir)
        path_entry = tk.Entry(
            toolbar, textvariable=self._path_var,
            bg=BG_DARK, fg=FG_TEXT, insertbackground=FG_TEXT,
            relief="flat", font=("Segoe UI", 12), bd=0
        )
        path_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(10, 4), ipady=4)
        path_entry.bind("<Return>", self._navigate_to_path)

        go_btn = tk.Button(
            toolbar, text="Go",
            command=self._navigate_to_path,
            bg=FG_ACCENT, fg="black", relief="flat",
            font=("Segoe UI", 13, "bold"), padx=10, pady=2,
            activebackground="#b4d0ff"
        )
        go_btn.pack(side=tk.LEFT, padx=(0, 6))

        # Settings bar: default folder
        settings_bar = tk.Frame(self, bg=BG_DARK, pady=3)
        settings_bar.pack(fill=tk.X, side=tk.TOP)

        tk.Label(
            settings_bar, text="Default folder:",
            bg=BG_DARK, fg=FG_MUTED, font=("Segoe UI", 11)
        ).pack(side=tk.LEFT, padx=(10, 4))

        self._default_folder_var = tk.StringVar(value=self._config.get("default_folder", ""))
        default_entry = tk.Entry(
            settings_bar, textvariable=self._default_folder_var,
            bg=BG_PANEL, fg=FG_TEXT, insertbackground=FG_TEXT,
            relief="flat", font=("Segoe UI", 11), bd=0
        )
        default_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4), ipady=3)

        browse_btn = tk.Button(
            settings_bar, text="Browse",
            command=self._browse_default_folder,
            bg=BG_SELECTED, fg=FG_TEXT, relief="flat",
            font=("Segoe UI", 12), padx=8, pady=1,
            activebackground=BG_ITEM_HOVER
        )
        browse_btn.pack(side=tk.LEFT, padx=(0, 4))

        save_btn = tk.Button(
            settings_bar, text="Save Default",
            command=self._save_default_folder,
            bg=FG_ACCENT, fg="black", relief="flat",
            font=("Segoe UI", 12, "bold"), padx=8, pady=1,
            activebackground="#b4d0ff"
        )
        save_btn.pack(side=tk.LEFT, padx=(0, 10))

        sep = tk.Frame(self, bg=BORDER, height=1)
        sep.pack(fill=tk.X)

        # Paned window: left (15%) | center (70%) | right (15%)
        self._paned = tk.PanedWindow(self, orient=tk.HORIZONTAL, bg=BORDER, sashwidth=4, sashrelief="flat")
        self._paned.pack(fill=tk.BOTH, expand=True)

        # --- Left: File browser ---
        left_frame = tk.Frame(self._paned, bg=BG_PANEL)
        self._paned.add(left_frame, minsize=120)
        self._build_file_browser(left_frame)

        # --- Center: Image canvas ---
        center_frame = tk.Frame(self._paned, bg=BG_DARK)
        self._paned.add(center_frame, minsize=300)
        self._build_image_area(center_frame)

        # --- Right: EXIF panel ---
        right_frame = tk.Frame(self._paned, bg=BG_PANEL)
        self._paned.add(right_frame, minsize=120)
        self._build_exif_panel(right_frame)

        # Set sash positions after window is drawn
        self.after(50, self._apply_layout_proportions)

    def _apply_layout_proportions(self):
        """Set sash positions so left=15%, center=70%, right=15%."""
        total = self._paned.winfo_width()
        if total < 10:
            self.after(50, self._apply_layout_proportions)
            return
        self._paned.sash_place(0, int(total * 0.15), 0)
        self._paned.sash_place(1, int(total * 0.85), 0)

    def _browse_default_folder(self):
        folder = filedialog.askdirectory(
            title="Select Default Folder",
            initialdir=self._default_folder_var.get() or self._current_dir,
            parent=self
        )
        if folder:
            self._default_folder_var.set(folder)

    def _save_default_folder(self):
        folder = self._default_folder_var.get().strip()
        if folder and not os.path.isdir(folder):
            messagebox.showwarning("Invalid folder", f"Folder does not exist:\n{folder}", parent=self)
            return
        self._config["default_folder"] = folder
        save_config(self._config)
        if folder and os.path.isdir(folder):
            self._populate_tree(folder)

    def _style(self):
        style = ttk.Style(self)
        style.theme_use("clam")

        style.configure("Treeview",
            background=BG_PANEL,
            foreground=FG_TEXT,
            fieldbackground=BG_PANEL,
            rowheight=28,
            font=("Segoe UI", 11),
            borderwidth=0
        )
        style.map("Treeview",
            background=[("selected", BG_SELECTED)],
            foreground=[("selected", FG_TEXT)]
        )
        style.configure("Treeview.Heading",
            background=BG_DARK,
            foreground=FG_MUTED,
            relief="flat",
            font=("Segoe UI", 12, "bold")
        )
        style.configure("Vertical.TScrollbar",
            background=BG_DARK,
            troughcolor=BG_DARK,
            arrowcolor=FG_MUTED,
            bordercolor=BG_DARK
        )

    def _set_exif_minimal(self):
        self._exif_mode = "minimal"
        self._btn_minimal.configure(bg=FG_ACCENT, fg="black", font=("Segoe UI", 10, "bold"))
        self._btn_all.configure(bg=BG_SELECTED, fg=FG_TEXT, font=("Segoe UI", 10))
        if self._current_path:
            self._load_exif(self._current_path)

    def _set_exif_all(self):
        self._exif_mode = "all"
        self._btn_all.configure(bg=FG_ACCENT, fg="black", font=("Segoe UI", 10, "bold"))
        self._btn_minimal.configure(bg=BG_SELECTED, fg=FG_TEXT, font=("Segoe UI", 10))
        if self._current_path:
            self._load_exif(self._current_path)

    def _build_file_browser(self, parent):
        header = tk.Label(
            parent, text="Files",
            bg=BG_PANEL, fg=FG_ACCENT,
            font=("Segoe UI", 12, "bold"),
            anchor="w", padx=10, pady=6
        )
        header.pack(fill=tk.X)

        sep = tk.Frame(parent, bg=BORDER, height=1)
        sep.pack(fill=tk.X)

        container = tk.Frame(parent, bg=BG_PANEL)
        container.pack(fill=tk.BOTH, expand=True)

        self.tree = ttk.Treeview(container, selectmode="browse", show="tree")
        vsb = ttk.Scrollbar(container, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)

        self.tree.bind("<<TreeviewSelect>>", self._on_tree_select)
        self.tree.bind("<Double-Button-1>", self._on_tree_double_click)

    def _build_image_area(self, parent):
        self.canvas = tk.Canvas(parent, bg=BG_DARK, highlightthickness=0, cursor="hand2")
        self.canvas.pack(fill=tk.BOTH, expand=True)

        self._placeholder = self.canvas.create_text(
            0, 0,
            text="Select an image from the file browser",
            fill=FG_MUTED, font=("Segoe UI", 15),
            anchor="center", tags="placeholder"
        )

        self.canvas.bind("<Configure>", self._on_canvas_resize)
        self.canvas.bind("<Button-1>", self._open_fullscreen)

        self._img_item = None

    def _build_exif_panel(self, parent):
        header = tk.Label(
            parent, text="EXIF Info",
            bg=BG_PANEL, fg=FG_ACCENT,
            font=("Segoe UI", 12, "bold"),
            anchor="w", padx=10, pady=6
        )
        header.pack(fill=tk.X)

        # Mode toggle buttons
        btn_bar = tk.Frame(parent, bg=BG_PANEL, pady=4)
        btn_bar.pack(fill=tk.X, padx=6)

        self._exif_mode = "minimal"

        self._btn_minimal = tk.Button(
            btn_bar, text="Minimal",
            command=self._set_exif_minimal,
            bg=FG_ACCENT, fg="black", relief="flat",
            font=("Segoe UI", 10, "bold"), padx=8, pady=2,
            activebackground="#b4d0ff"
        )
        self._btn_minimal.pack(side=tk.LEFT, padx=(0, 4))

        self._btn_all = tk.Button(
            btn_bar, text="Show All",
            command=self._set_exif_all,
            bg=BG_SELECTED, fg=FG_TEXT, relief="flat",
            font=("Segoe UI", 10), padx=8, pady=2,
            activebackground=BG_ITEM_HOVER
        )
        self._btn_all.pack(side=tk.LEFT)

        sep = tk.Frame(parent, bg=BORDER, height=1)
        sep.pack(fill=tk.X)

        container = tk.Frame(parent, bg=BG_DARK)
        container.pack(fill=tk.BOTH, expand=True)

        self.exif_canvas = tk.Canvas(container, bg=BG_DARK, highlightthickness=0)
        exif_vsb = ttk.Scrollbar(container, orient="vertical", command=self.exif_canvas.yview)
        self.exif_canvas.configure(yscrollcommand=exif_vsb.set)

        self.exif_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        exif_vsb.pack(side=tk.RIGHT, fill=tk.Y)

        self.exif_inner = tk.Frame(self.exif_canvas, bg=BG_DARK)
        self._exif_window = self.exif_canvas.create_window((0, 0), window=self.exif_inner, anchor="nw")
        self.exif_inner.bind("<Configure>", self._on_exif_inner_resize)
        self.exif_canvas.bind("<Configure>", self._on_exif_canvas_resize)

        # Mouse wheel scrolling
        self.exif_canvas.bind("<Enter>", lambda e: self.exif_canvas.bind_all("<MouseWheel>", self._on_mousewheel))
        self.exif_canvas.bind("<Leave>", lambda e: self.exif_canvas.unbind_all("<MouseWheel>"))

        self._show_exif_placeholder()

    # ------------------------------------------------------------------
    # File Browser Logic
    # ------------------------------------------------------------------

    def _populate_tree(self, directory: str):
        self.tree.delete(*self.tree.get_children())

        # Parent directory entry
        if os.path.dirname(directory) != directory:
            self.tree.insert("", "end", iid="__up__", text=".. (up)", tags=("dir",))

        try:
            entries = sorted(os.scandir(directory), key=lambda e: (not e.is_dir(), e.name.lower()))
        except PermissionError:
            return

        for entry in entries:
            ext = os.path.splitext(entry.name)[1].lower()
            if entry.is_dir():
                self.tree.insert("", "end", iid=entry.path, text=f"📁 {entry.name}", tags=("dir",))
            elif ext in SUPPORTED_EXTENSIONS:
                self.tree.insert("", "end", iid=entry.path, text=f"🖼 {entry.name}", tags=("img",))

        self._current_dir = directory
        self._path_var.set(directory)

        # Auto-load the first image in the folder
        first_image = next(
            (iid for iid in self.tree.get_children() if iid != "__up__" and os.path.isfile(iid)),
            None
        )
        if first_image:
            self.tree.selection_set(first_image)
            self.tree.see(first_image)
            self._load_image(first_image)

    def _on_tree_select(self, event):
        sel = self.tree.selection()
        if not sel:
            return
        iid = sel[0]
        if iid == "__up__":
            return
        if os.path.isfile(iid):
            self._load_image(iid)

    def _on_tree_double_click(self, event):
        sel = self.tree.selection()
        if not sel:
            return
        iid = sel[0]
        if iid == "__up__":
            parent = os.path.dirname(self._current_dir)
            self._populate_tree(parent)
        elif os.path.isdir(iid):
            self._populate_tree(iid)

    def _navigate_to_path(self, event=None):
        path = self._path_var.get().strip()
        if os.path.isdir(path):
            self._populate_tree(path)
        elif os.path.isfile(path):
            ext = os.path.splitext(path)[1].lower()
            if ext in SUPPORTED_EXTENSIONS:
                self._load_image(path)
        else:
            messagebox.showwarning("Not found", f"Path not found:\n{path}", parent=self)

    # ------------------------------------------------------------------
    # Image Display
    # ------------------------------------------------------------------

    def _load_image(self, path: str):
        self._current_path = path
        try:
            self._original_image = Image.open(path)
        except Exception as e:
            messagebox.showerror("Error opening image", str(e), parent=self)
            return

        self._render_image()
        self._load_exif(path)

    def _render_image(self):
        if not self._original_image:
            return
        w = self.canvas.winfo_width() or 600
        h = self.canvas.winfo_height() or 500
        img = self._original_image.copy()
        img.thumbnail((w - 20, h - 20), Image.LANCZOS)
        self._photo = ImageTk.PhotoImage(img)

        self.canvas.delete("all")
        self._img_item = self.canvas.create_image(w // 2, h // 2, anchor="center", image=self._photo, tags="image")
        self.canvas.tag_bind("image", "<Button-1>", self._open_fullscreen)

    def _on_canvas_resize(self, event):
        if self._original_image:
            self._render_image()
        else:
            self.canvas.coords(self._placeholder, event.width // 2, event.height // 2)

    def _open_fullscreen(self, event=None):
        if not self._current_path or getattr(self, '_viewer_open', False):
            return
        self._viewer_open = True
        image_list = [
            iid for iid in self.tree.get_children()
            if iid != "__up__" and os.path.isfile(iid)
        ]
        try:
            current_index = image_list.index(self._current_path)
        except ValueError:
            current_index = 0
        exif = get_exif_data(self._current_path)
        FullscreenViewer(self, self._current_path, exif, image_list, current_index)

    # ------------------------------------------------------------------
    # EXIF Panel
    # ------------------------------------------------------------------

    def _load_exif(self, path: str):
        for widget in self.exif_inner.winfo_children():
            widget.destroy()

        exif_data = get_exif_data(path)
        _populate_exif_rows(self.exif_inner, exif_data, mode=self._exif_mode)

    def _show_exif_placeholder(self):
        lbl = tk.Label(
            self.exif_inner,
            text="No image selected",
            bg=BG_DARK, fg=FG_MUTED,
            font=("Segoe UI", 12), pady=20
        )
        lbl.pack()

    def _on_exif_inner_resize(self, event):
        self.exif_canvas.configure(scrollregion=self.exif_canvas.bbox("all"))

    def _on_exif_canvas_resize(self, event):
        self.exif_canvas.itemconfig(self._exif_window, width=event.width)

    def _on_mousewheel(self, event):
        self.exif_canvas.yview_scroll(-1 * (event.delta // 120), "units")


# ---------------------------------------------------------------------------
# Shared helper
# ---------------------------------------------------------------------------

def _populate_exif_rows(parent: tk.Frame, exif_data: dict, mode: str = "minimal"):
    """Fill a frame with label/value rows for EXIF data.

    mode='minimal' shows only Photo Info (priority fields).
    mode='all'     shows Photo Info, File Info, and all raw EXIF tags.
    """
    FILE_KEYS  = ["File Name", "File Size", "Format", "Mode", "Modified"]
    SKIP_KEYS  = set(FILE_KEYS) | {"Width", "Height", "__photo_info__", "Error"}

    photo_info = exif_data.get("__photo_info__", {})
    sections = []
    if photo_info:
        sections.append(("Photo Info", photo_info))

    if mode == "all":
        sections.append(("File Info", {k: exif_data[k] for k in FILE_KEYS if k in exif_data}))
        remaining = {k: v for k, v in exif_data.items() if k not in SKIP_KEYS}
        if remaining:
            sections.append(("EXIF Data", remaining))

    if "Error" in exif_data:
        sections.append(("Error", {"Error": exif_data["Error"]}))

    for section_title, items in sections:
        if not items:
            continue

        sec_lbl = tk.Label(
            parent, text=section_title,
            bg=BG_PANEL, fg=FG_LABEL,
            font=("Segoe UI", 12, "bold"),
            anchor="w", padx=8, pady=3
        )
        sec_lbl.pack(fill=tk.X, pady=(6, 0))

        for key, value in items.items():
            row = tk.Frame(parent, bg=BG_DARK)
            row.pack(fill=tk.X, padx=4, pady=1)

            key_lbl = tk.Label(
                row, text=key,
                bg=BG_DARK, fg=FG_MUTED,
                font=("Segoe UI", 12),
                width=18, anchor="w", padx=4
            )
            key_lbl.pack(side=tk.LEFT)

            val_lbl = tk.Label(
                row, text=str(value),
                bg=BG_DARK, fg=FG_TEXT,
                font=("Segoe UI", 12),
                anchor="w", padx=4,
                wraplength=180, justify="left"
            )
            val_lbl.pack(side=tk.LEFT, fill=tk.X, expand=True)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    app = ImageViewer()
    app.mainloop()
