from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageTk

from grid_cutter.cropper import crop_all
from grid_cutter.detector import detect_auto_regions, detect_fixed_grid
from grid_cutter.exporter import export_crops
from grid_cutter.image_loader import SUPPORTED_IMAGE_EXTENSIONS, LoadedImagePreview, load_image_preview
from grid_cutter.models import Box


PREVIEW_MAX_SIZE = (860, 560)
PREVIEW_PADDING = 24

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
except ImportError:
    DND_FILES = ""
    TkinterDnD = None


class GridCutterApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Grid Cutter")
        self.root.minsize(920, 680)

        self.loaded_image: LoadedImagePreview | None = None
        self.preview_photo: ImageTk.PhotoImage | None = None
        self.detected_boxes: list[Box] = []
        self.custom_box_names: dict[int, str] = {}
        self.label_item_to_box_id: dict[int, int] = {}
        self.active_name_editor: tk.Entry | None = None
        self.active_name_editor_window: int | None = None
        self.preview_scale = 1.0
        self.preview_origin = (0, 0)

        self.status_var = tk.StringVar(value="请选择一张图片开始。")
        self.file_info_var = tk.StringVar(value="尚未选择图片。")
        self.output_dir_var = tk.StringVar(value="尚未选择输出文件夹。")
        self.rows_var = tk.StringVar(value="3")
        self.cols_var = tk.StringVar(value="3")
        self.padding_var = tk.StringVar(value="6")
        self.border_mode_var = tk.StringVar(value="include")
        self.filename_prefix_var = tk.StringVar(value="")
        self.naming_mode_var = tk.StringVar(value="position")
        self.rounded_mode_var = tk.StringVar(value="auto")
        self.corner_radius_var = tk.StringVar(value="16")
        self.manual_controls: list[tk.Widget] = []
        self.border_controls: list[tk.Widget] = []
        self.corner_radius_controls: list[tk.Widget] = []

        self._build_layout()
        self._setup_drag_and_drop()

    def _build_layout(self) -> None:
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(2, weight=1)

        toolbar = ttk.Frame(self.root, padding=(12, 12, 12, 8))
        toolbar.grid(row=0, column=0, sticky="ew")
        toolbar.columnconfigure(1, weight=1)

        choose_button = ttk.Button(toolbar, text="选择图片", command=self.select_image)
        choose_button.grid(row=0, column=0, sticky="w")

        info_label = ttk.Label(toolbar, textvariable=self.file_info_var, anchor="w")
        info_label.grid(row=0, column=1, sticky="ew", padx=(12, 0))

        controls = ttk.Frame(self.root, padding=(12, 0, 12, 8))
        controls.grid(row=1, column=0, sticky="ew")
        controls.columnconfigure(23, weight=1)

        rows_label = ttk.Label(controls, text="行数")
        rows_label.grid(row=0, column=0, sticky="w")
        rows_spinbox = ttk.Spinbox(controls, from_=1, to=20, width=5, textvariable=self.rows_var)
        rows_spinbox.grid(row=0, column=1, sticky="w", padx=(4, 12))

        cols_label = ttk.Label(controls, text="列数")
        cols_label.grid(row=0, column=2, sticky="w")
        cols_spinbox = ttk.Spinbox(controls, from_=1, to=20, width=5, textvariable=self.cols_var)
        cols_spinbox.grid(row=0, column=3, sticky="w", padx=(4, 12))

        padding_label = ttk.Label(controls, text="内缩")
        padding_label.grid(row=0, column=4, sticky="w")
        padding_spinbox = ttk.Spinbox(controls, from_=0, to=100, width=5, textvariable=self.padding_var)
        padding_spinbox.grid(row=0, column=5, sticky="w", padx=(4, 12))

        ttk.Button(controls, text="自动识别区域", command=self.preview_auto_boxes).grid(row=0, column=6, sticky="w", padx=(0, 8))
        manual_preview_button = ttk.Button(controls, text="手动行列预览", command=self.preview_fixed_grid)
        manual_preview_button.grid(row=0, column=7, sticky="w", padx=(0, 8))
        ttk.Button(controls, text="选择输出文件夹", command=self.select_output_dir).grid(row=0, column=8, sticky="w", padx=(0, 8))
        ttk.Button(controls, text="导出 PNG", command=self.export_png).grid(row=0, column=9, sticky="w")

        ttk.Label(controls, text="前缀").grid(row=0, column=10, sticky="w", padx=(4, 4))
        ttk.Entry(controls, width=14, textvariable=self.filename_prefix_var).grid(row=0, column=11, sticky="w", padx=(0, 8))
        ttk.Radiobutton(controls, text="位置", value="position", variable=self.naming_mode_var).grid(row=0, column=12, sticky="w")
        ttk.Radiobutton(controls, text="序列", value="sequence", variable=self.naming_mode_var).grid(row=0, column=13, sticky="w", padx=(0, 8))

        ttk.Label(controls, text="圆角").grid(row=0, column=14, sticky="w", padx=(4, 4))
        ttk.Radiobutton(
            controls,
            text="自动",
            value="auto",
            variable=self.rounded_mode_var,
            command=self._sync_corner_radius_controls,
        ).grid(row=0, column=15, sticky="w")
        ttk.Radiobutton(
            controls,
            text="关闭",
            value="off",
            variable=self.rounded_mode_var,
            command=self._sync_corner_radius_controls,
        ).grid(row=0, column=16, sticky="w")
        ttk.Radiobutton(
            controls,
            text="手动",
            value="manual",
            variable=self.rounded_mode_var,
            command=self._sync_corner_radius_controls,
        ).grid(row=0, column=17, sticky="w", padx=(0, 4))
        radius_label = ttk.Label(controls, text="半径")
        radius_label.grid(row=0, column=18, sticky="w")
        radius_spinbox = ttk.Spinbox(controls, from_=0, to=200, width=5, textvariable=self.corner_radius_var)
        radius_spinbox.grid(row=0, column=19, sticky="w", padx=(4, 8))

        border_label = ttk.Label(controls, text="边框")
        border_label.grid(row=0, column=20, sticky="w", padx=(4, 4))
        include_border_radio = ttk.Radiobutton(controls, text="保留", value="include", variable=self.border_mode_var)
        include_border_radio.grid(row=0, column=21, sticky="w")
        exclude_border_radio = ttk.Radiobutton(controls, text="去掉", value="exclude", variable=self.border_mode_var)
        exclude_border_radio.grid(row=0, column=22, sticky="w", padx=(0, 8))

        ttk.Label(controls, textvariable=self.output_dir_var, anchor="w").grid(row=0, column=23, sticky="ew", padx=(12, 0))
        self.manual_controls = [
            rows_label,
            rows_spinbox,
            cols_label,
            cols_spinbox,
            padding_label,
            padding_spinbox,
            manual_preview_button,
        ]
        self.border_controls = [
            border_label,
            include_border_radio,
            exclude_border_radio,
        ]
        self.corner_radius_controls = [
            radius_label,
            radius_spinbox,
        ]
        self._hide_manual_controls()
        self._hide_border_controls()
        self._sync_corner_radius_controls()

        preview_frame = ttk.Frame(self.root, padding=(12, 0, 12, 8))
        preview_frame.grid(row=2, column=0, sticky="nsew")
        preview_frame.columnconfigure(0, weight=1)
        preview_frame.rowconfigure(0, weight=1)

        self.preview_canvas = tk.Canvas(preview_frame, bg="#f5f5f5", highlightthickness=1, highlightbackground="#d0d0d0")
        self.preview_canvas.grid(row=0, column=0, sticky="nsew")
        self.preview_canvas.bind("<Configure>", self._on_preview_canvas_resize)
        self.preview_canvas.create_text(
            430,
            280,
            text="图片预览会显示在这里。",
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
        selected = filedialog.askopenfilename(title="选择图片", filetypes=filetypes)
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
        self.custom_box_names = {}
        self.file_info_var.set(
            f"{loaded.filename} | {loaded.width} x {loaded.height} | {loaded.format}"
        )
        self._draw_preview(loaded)
        self.preview_auto_boxes()

    def _setup_drag_and_drop(self) -> None:
        if not hasattr(self.root, "drop_target_register"):
            return

        for widget in (self.root, self.preview_canvas):
            widget.drop_target_register(DND_FILES)
            widget.dnd_bind("<<Drop>>", self._on_file_drop)

    def _on_file_drop(self, event: tk.Event) -> None:
        dropped_files = self.root.tk.splitlist(event.data)
        if not dropped_files:
            return

        for dropped_file in dropped_files:
            path = Path(dropped_file)
            if path.suffix.lower() in SUPPORTED_IMAGE_EXTENSIONS:
                self.load_image(path)
                return

        self.status_var.set("没有找到支持的图片文件。")

    def _draw_preview(self, loaded: LoadedImagePreview) -> None:
        self.preview_canvas.delete("all")
        canvas_width = self.preview_canvas.winfo_width()
        canvas_height = self.preview_canvas.winfo_height()
        if canvas_width <= 1 or canvas_height <= 1:
            canvas_width, canvas_height = PREVIEW_MAX_SIZE

        preview_width, preview_height = _fit_preview_size(
            image_size=(loaded.width, loaded.height),
            canvas_size=(canvas_width, canvas_height),
            padding=PREVIEW_PADDING,
        )
        preview_image = loaded.image.resize((preview_width, preview_height), Image.Resampling.LANCZOS)
        self.preview_photo = ImageTk.PhotoImage(preview_image)

        x = canvas_width // 2
        y = canvas_height // 2
        self.preview_origin = (x - preview_width // 2, y - preview_height // 2)
        self.preview_scale = preview_width / loaded.width

        self.preview_canvas.create_image(x, y, image=self.preview_photo, anchor="center")
        self._draw_boxes()

    def _on_preview_canvas_resize(self, event: tk.Event) -> None:
        if self.loaded_image is None:
            self.preview_canvas.delete("all")
            self.preview_canvas.create_text(
                max(event.width // 2, 1),
                max(event.height // 2, 1),
                text="图片预览会显示在这里。",
                fill="#666666",
                anchor="center",
                tags=("placeholder",),
            )
            return
        self._draw_preview(self.loaded_image)

    def select_output_dir(self) -> bool:
        selected = filedialog.askdirectory(title="选择输出文件夹")
        if not selected:
            return False
        self.output_dir_var.set(selected)
        return True

    def preview_auto_boxes(self) -> None:
        if self.loaded_image is None:
            self.status_var.set("请先选择图片。")
            return

        try:
            _, _, padding = self._read_grid_settings()
            self.detected_boxes = detect_auto_regions(self.loaded_image.image, padding=padding)
            self.custom_box_names = {}
        except Exception as exc:
            self.status_var.set(str(exc))
            return

        self._draw_preview(self.loaded_image)
        if self.detected_boxes:
            self._hide_manual_controls()
            if _average_border_width(self.detected_boxes) > 0:
                self._show_border_controls()
            else:
                self._hide_border_controls()
            self.status_var.set(_auto_detection_status(self.detected_boxes))
        else:
            self._hide_border_controls()
            self._show_manual_controls()
            self.status_var.set("没有自动识别到黑色框。请填写行数和列数，再点“手动行列预览”。")

    def preview_fixed_grid(self) -> None:
        if self.loaded_image is None:
            self.status_var.set("请先选择图片。")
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
            self.custom_box_names = {}
        except Exception as exc:
            self.status_var.set(str(exc))
            return

        self._draw_preview(self.loaded_image)
        self._hide_border_controls()
        self.status_var.set(f"手动行列预览完成：共 {len(self.detected_boxes)} 个区域。导出前会请你确认红框是否正确。")

    def export_png(self) -> None:
        if self.loaded_image is None:
            self.status_var.set("请先选择图片。")
            return
        if not self.detected_boxes:
            self.status_var.set("还没有可导出的区域。请先自动识别，或填写行数和列数后手动预览。")
            return

        output_dir = self.output_dir_var.get()
        if output_dir == "尚未选择输出文件夹。":
            if not self.select_output_dir():
                self.status_var.set("已取消导出。请先选择输出文件夹。")
                return
            output_dir = self.output_dir_var.get()

        confirmed = messagebox.askyesno(
            title="确认切图区域",
            message=f"当前红框共 {len(self.detected_boxes)} 个区域。\n这些区域正确吗？",
        )
        if not confirmed:
            self._show_manual_controls()
            self.status_var.set("已取消导出。请填写正确的行数和列数，再点“手动行列预览”。")
            return

        base_name = Path(self.loaded_image.filename).stem
        include_border = self.border_mode_var.get() == "include"
        crops = crop_all(
            self.loaded_image.image,
            self.detected_boxes,
            include_border=include_border,
            rounded_mode=self.rounded_mode_var.get(),
            corner_radius=self._read_corner_radius(),
        )
        exported = export_crops(
            crops,
            boxes=self.detected_boxes,
            output_dir=output_dir,
            base_name=base_name,
            filename_prefix=self.filename_prefix_var.get(),
            naming_mode=self.naming_mode_var.get(),
            filename_overrides=self.custom_box_names,
        )
        self.status_var.set(f"导出完成：{len(exported)} 张 PNG 已保存到 {Path(output_dir) / base_name}。")

    def _read_grid_settings(self) -> tuple[int, int, int]:
        rows = int(self.rows_var.get())
        cols = int(self.cols_var.get())
        padding = int(self.padding_var.get())
        return rows, cols, padding

    def _read_corner_radius(self) -> int:
        return max(0, int(self.corner_radius_var.get()))

    def _hide_manual_controls(self) -> None:
        for widget in self.manual_controls:
            widget.grid_remove()

    def _show_manual_controls(self) -> None:
        for widget in self.manual_controls:
            widget.grid()

    def _hide_border_controls(self) -> None:
        for widget in self.border_controls:
            widget.grid_remove()

    def _show_border_controls(self) -> None:
        for widget in self.border_controls:
            widget.grid()

    def _sync_corner_radius_controls(self) -> None:
        if self.rounded_mode_var.get() == "manual":
            for widget in self.corner_radius_controls:
                widget.grid()
            return
        for widget in self.corner_radius_controls:
            widget.grid_remove()

    def _draw_boxes(self) -> None:
        self._close_name_editor(save=False)
        self.label_item_to_box_id = {}
        if not self.detected_boxes:
            return

        origin_x, origin_y = self.preview_origin
        for index, box in enumerate(self.detected_boxes, start=1):
            x1 = origin_x + box.x * self.preview_scale
            y1 = origin_y + box.y * self.preview_scale
            x2 = origin_x + box.x2 * self.preview_scale
            y2 = origin_y + box.y2 * self.preview_scale
            self.preview_canvas.create_rectangle(x1, y1, x2, y2, outline="#e53935", width=2)
            label_item = self.preview_canvas.create_text(
                x1 + 6,
                y1 + 6,
                text=self._box_display_label(box, index),
                fill="#e53935",
                anchor="nw",
                font=("Segoe UI", 10, "bold"),
            )
            self.label_item_to_box_id[label_item] = id(box)
            self.preview_canvas.tag_bind(
                label_item,
                "<Double-Button-1>",
                lambda event, item=label_item, box_id=id(box): self._start_name_editor(event, item, box_id),
            )

    def _box_display_label(self, box: Box, index: int) -> str:
        custom_name = self.custom_box_names.get(id(box), "").strip()
        if custom_name:
            return custom_name
        return _box_label(box, index)

    def _start_name_editor(self, event: tk.Event, label_item: int, box_id: int) -> None:
        self._close_name_editor(save=False)
        label_bbox = self.preview_canvas.bbox(label_item)
        if label_bbox is None:
            return

        current_name = self.custom_box_names.get(box_id, self.preview_canvas.itemcget(label_item, "text"))
        editor = ttk.Entry(self.preview_canvas, width=max(10, min(28, len(current_name) + 4)))
        editor.insert(0, current_name)
        editor.select_range(0, tk.END)
        editor.focus_set()

        x1, y1, _, _ = label_bbox
        window = self.preview_canvas.create_window(x1, y1, anchor="nw", window=editor)
        self.active_name_editor = editor
        self.active_name_editor_window = window

        editor.bind("<Return>", lambda _event: self._close_name_editor(save=True, box_id=box_id))
        editor.bind("<FocusOut>", lambda _event: self._close_name_editor(save=True, box_id=box_id))
        editor.bind("<Escape>", lambda _event: self._close_name_editor(save=False))

    def _close_name_editor(self, save: bool, box_id: int | None = None) -> None:
        editor = self.active_name_editor
        if editor is not None and save and box_id is not None:
            new_name = editor.get().strip()
            if new_name:
                self.custom_box_names[box_id] = new_name
            else:
                self.custom_box_names.pop(box_id, None)

        if self.active_name_editor_window is not None:
            self.preview_canvas.delete(self.active_name_editor_window)

        if editor is not None:
            editor.destroy()

        self.active_name_editor = None
        self.active_name_editor_window = None
        if save and self.loaded_image is not None:
            self._draw_preview(self.loaded_image)


def _box_label(box: Box, index: int) -> str:
    if box.row is not None and box.col is not None:
        return f"r{box.row:02d}_c{box.col:02d}"
    return f"{index:03d}"


def _average_border_width(boxes: list[Box]) -> int:
    widths = [box.border_width for box in boxes if box.border_width > 0]
    if not widths:
        return 0
    return round(sum(widths) / len(widths))


def _auto_detection_status(boxes: list[Box]) -> str:
    border_width = _average_border_width(boxes)
    if border_width > 0:
        return f"自动识别完成：找到 {len(boxes)} 个区域，黑边约 {border_width} px。请选择保留或去掉边框后导出。"
    return f"自动识别完成：找到 {len(boxes)} 个内容区域。"


def _fit_preview_size(
    image_size: tuple[int, int],
    canvas_size: tuple[int, int],
    padding: int = PREVIEW_PADDING,
) -> tuple[int, int]:
    image_width, image_height = image_size
    canvas_width, canvas_height = canvas_size
    available_width = max(1, canvas_width - padding * 2)
    available_height = max(1, canvas_height - padding * 2)
    scale = min(available_width / image_width, available_height / image_height)
    preview_width = max(1, round(image_width * scale))
    preview_height = max(1, round(image_height * scale))
    return preview_width, preview_height


def run_app() -> None:
    root = TkinterDnD.Tk() if TkinterDnD is not None else tk.Tk()
    GridCutterApp(root)
    root.mainloop()
