from pathlib import Path

from PIL import Image

from grid_cutter.models import Box
from grid_cutter.sorting import sort_boxes_reading_order


def export_crops(
    crops: list[Image.Image],
    boxes: list[Box],
    output_dir: str | Path,
    base_name: str,
    filename_prefix: str = "",
    naming_mode: str = "position",
    filename_overrides: dict[int, str] | None = None,
) -> list[Path]:
    if len(crops) != len(boxes):
        raise ValueError("Crops and boxes must have the same length.")
    if naming_mode not in {"position", "sequence"}:
        raise ValueError("Naming mode must be 'position' or 'sequence'.")

    target_dir = Path(output_dir) / base_name
    target_dir.mkdir(parents=True, exist_ok=True)

    ordered_boxes = sort_boxes_reading_order(boxes)
    row_cols = _box_row_cols(ordered_boxes)
    crop_by_box = {id(box): crop for crop, box in zip(crops, boxes)}
    prefix = _safe_filename_prefix(filename_prefix)
    if naming_mode == "sequence" and not prefix:
        prefix = _safe_filename_prefix(base_name) or "frame"

    exported: list[Path] = []
    used_filenames: set[str] = set()
    filename_overrides = filename_overrides or {}
    for index, (box, (row, col)) in enumerate(zip(ordered_boxes, row_cols), start=1):
        crop = crop_by_box[id(box)]
        custom_name = safe_filename_stem(filename_overrides.get(id(box), ""))
        if custom_name:
            filename = f"{custom_name}.png"
        else:
            filename = _export_filename(
                row=row,
                col=col,
                index=index,
                prefix=prefix,
                naming_mode=naming_mode,
            )
        filename = _unique_filename(filename, used_filenames)
        path = target_dir / filename
        crop.save(path, format="PNG")
        exported.append(path)

    return exported


def _export_filename(row: int, col: int, index: int, prefix: str, naming_mode: str) -> str:
    if naming_mode == "sequence":
        return f"{prefix}_{index:04d}.png"

    position_name = f"r{row:02d}_c{col:02d}"
    if prefix:
        return f"{prefix}_{position_name}.png"
    return f"{position_name}.png"


def _safe_filename_prefix(prefix: str) -> str:
    return safe_filename_stem(prefix)


def safe_filename_stem(name: str) -> str:
    cleaned = "".join(char if char.isalnum() or char in {"-", "_"} else "_" for char in name.strip())
    return cleaned.strip("._ ")


def _unique_filename(filename: str, used_filenames: set[str]) -> str:
    path = Path(filename)
    stem = path.stem
    suffix = path.suffix or ".png"
    candidate = f"{stem}{suffix}"
    counter = 2
    while candidate.lower() in used_filenames:
        candidate = f"{stem}_{counter}{suffix}"
        counter += 1
    used_filenames.add(candidate.lower())
    return candidate


def _box_row_cols(boxes: list[Box]) -> list[tuple[int, int]]:
    if all(box.row is not None and box.col is not None for box in boxes):
        return [(box.row or 0, box.col or 0) for box in boxes]

    if not boxes:
        return []

    average_height = sum(box.h for box in boxes) / len(boxes)
    row_tolerance = max(1, average_height * 0.3)
    rows: list[list[Box]] = []

    for box in boxes:
        for row in rows:
            row_y = sum(existing.y for existing in row) / len(row)
            if abs(box.y - row_y) <= row_tolerance:
                row.append(box)
                break
        else:
            rows.append([box])

    row_col_by_box: dict[int, tuple[int, int]] = {}
    for row_index, row in enumerate(rows, start=1):
        for col_index, box in enumerate(sorted(row, key=lambda item: item.x), start=1):
            row_col_by_box[id(box)] = (row_index, col_index)

    return [row_col_by_box[id(box)] for box in boxes]
