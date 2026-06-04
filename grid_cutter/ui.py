from pathlib import Path
import tkinter as tk
from tkinter import filedialog, ttk

from PIL import ImageTk

from grid_cutter.cropper import crop_all
from grid_cutter.detector import detect_fixed_grid
from grid_cutter.exporter import export_crops
from grid_cutter.image_loader import SUPPORTED_IMAGE_EXTENSIONS, LoadedImagePreview, load_image_preview
from grid_cutter.models import Box


PREVIEW_MAX_SIZE = (860, 560)


class GridCutterApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Grid Cutter")
        self.root.minsize(920, 680)

        self.loaded_image: LoadedImagePreview | None = None
        self.preview_photo: ImageTk.PhotoImage | None = None
        self.detected_boxes: list[Box] = []
        self.preview_scale = 1.0
        self.preview_origin = (0, 0)

        self.status_var = tk.StringVar(value="Select an image to begin.")
        self.file_info_var = tk.StringVar(value="No image selected.")
        self.output_dir_var = tk.StringVar(value="No output folder selected.")
        self.rows_var = tk.StringVar(value="3")
        self.cols_var = tk.StringVar(value="3")
        self.padding_var = tk.StringVar(value="6")

        self._build_layout()

    def _build_layout(self) -> None:
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(2, weight=1)

        toolbar = ttk.Frame(self.root, padding=(12, 12, 12, 8))
        toolbar.grid(row=0, column=0, sticky="ew")
        toolbar.columnconfigure(1, weight=1)

        choose_button = ttk.Button(toolbar, text="Select Image", command=self.select_image)
        choose_button.grid(row=0, column=0, sticky="w")

        info_label = ttk.Label(toolbar, textvariable=self.file_info_var, anchor="w")
        info_label.grid(row=0, column=1, sticky="ew", padx=(12, 0))

        controls = ttk.Frame(self.root, padding=(12, 0, 12, 8))
        controls.grid(row=1, column=0, sticky="ew")
        controls.columnconfigure(9, weight=1)

        ttk.Label(controls, text="Rows").grid(row=0, column=0, sticky="w")
        ttk.Spinbox(controls, from_=1, to=20, width=5, textvariable=self.rows_var).grid(row=0, column=1, sticky="w", padx=(4, 12))

        ttk.Label(controls, text="Columns").grid(row=0, column=2, sticky="w")
        ttk.Spinbox(controls, from_=1, to=20, width=5, textvariable=self.cols_var).grid(row=0, column=3, sticky="w", padx=(4, 12))

        ttk.Label(controls, text="Padding").grid(row=0, column=4, sticky="w")
        ttk.Spinbox(controls, from_=0, to=100, width=5, textvariable=self.padding_var).grid(row=0, column=5, sticky="w", padx=(4, 12))

        ttk.Button(controls, text="Preview Fixed Grid", command=self.preview_fixed_grid).grid(row=0, column=6, sticky="w", padx=(0, 8))
        ttk.Button(controls, text="Select Output Folder", command=self.select_output_dir).grid(row=0, column=7, sticky="w", padx=(0, 8))
        ttk.Button(controls, text="Export PNG", command=self.export_png).grid(row=0, column=8, sticky="w")

        ttk.Label(controls, textvariable=self.output_dir_var, anchor="w").grid(row=0, column=9, sticky="ew", padx=(12, 0))

        preview_frame = ttk.Frame(self.root, padding=(12, 0, 12, 8))
        preview_frame.grid(row=2, column=0, sticky="nsew")
        preview_frame.columnconfigure(0, weight=1)
        preview_frame.rowconfigure(0, weight=1)

        self.preview_canvas = tk.Canvas(preview_frame, bg="#f5f5f5", highlightthickness=1, highlightbackground="#d0d0d0")
        self.preview_canvas.grid(row=0, column=0, sticky="nsew")
        self.preview_canvas.create_text(
            430,
            280,
            text="Image preview will appear here.",
            fill="#666666",
            anchor="center",
            tags=("placeholder",),
        )

        status_bar = ttk.Label(self.root, textvariable=self.status_var, padding=(12, 6), anchor="w")
        status_bar.grid(row=3, column=0, sticky="ew")

    def select_image(self) -> None:
        filetypes = [
            ("Supported images", " ".join(f"*{ext}" for ext in sorted(SUPPORTED_IMAGE_EXTENSIONS))),
            ("All files", "*.*"),
        ]
        selected = filedialog.askopenfilename(title="Select image", filetypes=filetypes)
        if not selected:
            return

        self.load_image(selected)

    def load_image(self, path: str | Path) -> None:
        try:
            loaded = load_image_preview(path, PREVIEW_MAX_SIZE)
        except Exception as exc:
            self.status_var.set(str(exc))
            return

        self.loaded_image = loaded
        self.detected_boxes = []
        self.file_info_var.set(
            f"{loaded.filename} | {loaded.width} x {loaded.height} | {loaded.format}"
        )
        self.status_var.set("Image loaded. Use Preview Fixed Grid to draw crop regions.")
        self._draw_preview(loaded)

    def _draw_preview(self, loaded: LoadedImagePreview) -> None:
        self.preview_canvas.delete("all")
        self.preview_photo = ImageTk.PhotoImage(loaded.preview)

        canvas_width = max(self.preview_canvas.winfo_width(), PREVIEW_MAX_SIZE[0])
        canvas_height = max(self.preview_canvas.winfo_height(), PREVIEW_MAX_SIZE[1])
        x = canvas_width // 2
        y = canvas_height // 2
        self.preview_origin = (x - loaded.preview.width // 2, y - loaded.preview.height // 2)
        self.preview_scale = loaded.preview.width / loaded.width

        self.preview_canvas.create_image(x, y, image=self.preview_photo, anchor="center")
        self._draw_boxes()

    def select_output_dir(self) -> None:
        selected = filedialog.askdirectory(title="Select output folder")
        if not selected:
            return
        self.output_dir_var.set(selected)

    def preview_fixed_grid(self) -> None:
        if self.loaded_image is None:
            self.status_var.set("Select an image before previewing a grid.")
            return

        try:
            rows, cols, padding = self._read_grid_settings()
            self.detected_boxes = detect_fixed_grid(
                width=self.loaded_image.width,
                height=self.loaded_image.height,
                rows=rows,
                cols=cols,
                padding=padding,
            )
        except Exception as exc:
            self.status_var.set(str(exc))
            return

        self._draw_preview(self.loaded_image)
        self.status_var.set(f"Fixed Grid preview ready: {len(self.detected_boxes)} crop regions.")

    def export_png(self) -> None:
        if self.loaded_image is None:
            self.status_var.set("Select an image before exporting.")
            return
        if not self.detected_boxes:
            self.status_var.set("Preview a grid before exporting.")
            return

        output_dir = self.output_dir_var.get()
        if output_dir == "No output folder selected.":
            self.status_var.set("Select an output folder before exporting.")
            return

        base_name = Path(self.loaded_image.filename).stem
        crops = crop_all(self.loaded_image.image, self.detected_boxes)
        exported = export_crops(crops, boxes=self.detected_boxes, output_dir=output_dir, base_name=base_name)
        self.status_var.set(f"Export complete: {len(exported)} PNG files saved to {Path(output_dir) / base_name}.")

    def _read_grid_settings(self) -> tuple[int, int, int]:
        rows = int(self.rows_var.get())
        cols = int(self.cols_var.get())
        padding = int(self.padding_var.get())
        return rows, cols, padding

    def _draw_boxes(self) -> None:
        if not self.detected_boxes:
            return

        origin_x, origin_y = self.preview_origin
        for index, box in enumerate(self.detected_boxes, start=1):
            x1 = origin_x + box.x * self.preview_scale
            y1 = origin_y + box.y * self.preview_scale
            x2 = origin_x + box.x2 * self.preview_scale
            y2 = origin_y + box.y2 * self.preview_scale
            self.preview_canvas.create_rectangle(x1, y1, x2, y2, outline="#e53935", width=2)
            self.preview_canvas.create_text(
                x1 + 6,
                y1 + 6,
                text=f"{index:03d}",
                fill="#e53935",
                anchor="nw",
                font=("Segoe UI", 10, "bold"),
            )


def run_app() -> None:
    root = tk.Tk()
    GridCutterApp(root)
    root.mainloop()
