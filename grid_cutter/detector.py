from grid_cutter.models import Box
from grid_cutter.sorting import sort_boxes_reading_order


def detect_fixed_grid(width: int, height: int, rows: int, cols: int, padding: int = 0) -> list[Box]:
    if rows <= 0 or cols <= 0:
        raise ValueError("Rows and columns must be greater than zero.")
    if width <= 0 or height <= 0:
        raise ValueError("Image width and height must be greater than zero.")
    if padding < 0:
        raise ValueError("Padding must be zero or greater.")

    cell_width = width / cols
    cell_height = height / rows
    boxes: list[Box] = []

    for row_index in range(rows):
        for col_index in range(cols):
            x1 = round(col_index * cell_width) + padding
            y1 = round(row_index * cell_height) + padding
            x2 = round((col_index + 1) * cell_width) - padding
            y2 = round((row_index + 1) * cell_height) - padding

            if x2 <= x1 or y2 <= y1:
                raise ValueError("Padding is too large for the selected grid size.")

            boxes.append(
                Box(
                    x=x1,
                    y=y1,
                    w=x2 - x1,
                    h=y2 - y1,
                    row=row_index + 1,
                    col=col_index + 1,
                )
            )

    return sort_boxes_reading_order(boxes)

