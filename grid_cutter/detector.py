from PIL import Image
import numpy as np

from grid_cutter.models import Box
from grid_cutter.sorting import sort_boxes_reading_order


def detect_black_boxes(
    image: Image.Image,
    black_threshold: int = 60,
    min_width: int = 80,
    min_height: int = 80,
    min_area: int = 5000,
    padding: int = 6,
) -> list[Box]:
    if padding < 0:
        raise ValueError("Padding must be zero or greater.")
    if min_width <= 0 or min_height <= 0 or min_area <= 0:
        raise ValueError("Minimum size settings must be greater than zero.")

    grayscale = image.convert("L")
    mask = np.array(grayscale) <= black_threshold

    component_boxes = _detect_closed_frame_components(
        mask=mask,
        min_width=min_width,
        min_height=min_height,
        min_area=min_area,
        padding=padding,
    )
    line_boxes = _detect_line_grid(
        mask=mask,
        min_width=min_width,
        min_height=min_height,
        min_area=min_area,
        padding=padding,
    )

    boxes = line_boxes if len(line_boxes) > len(component_boxes) else component_boxes
    return _assign_row_cols(sort_boxes_reading_order(boxes))


def detect_content_cards(
    image: Image.Image,
    min_width: int = 70,
    min_height: int = 70,
    min_area: int = 3500,
    padding: int = 0,
) -> list[Box]:
    if padding < 0:
        raise ValueError("Padding must be zero or greater.")
    if min_width <= 0 or min_height <= 0 or min_area <= 0:
        raise ValueError("Minimum size settings must be greater than zero.")

    array = np.array(image.convert("RGB"))
    brightness = array.mean(axis=2)
    colorfulness = array.max(axis=2) - array.min(axis=2)
    edge_strength = _color_edge_strength(array)
    mask = (
        (colorfulness > 28)
        | ((brightness > 75) & (edge_strength > 12))
        | (edge_strength > 45)
    )
    mask = _morphological_close(mask, radius=2)

    boxes = _boxes_from_mask(
        mask=mask,
        min_width=min_width,
        min_height=min_height,
        min_area=min_area,
        padding=padding,
    )
    brightness_boxes = _boxes_from_mask(
        mask=brightness > 55,
        min_width=min_width,
        min_height=min_height,
        min_area=min_area,
        padding=padding,
    )
    boxes.extend(brightness_boxes)
    boxes = _remove_overlapping_boxes(boxes)
    return _assign_row_cols(sort_boxes_reading_order(boxes))


def detect_auto_regions(image: Image.Image, padding: int = 6) -> list[Box]:
    black_boxes = detect_black_boxes(image, padding=padding)
    card_boxes = detect_content_cards(image, padding=0)

    if not black_boxes:
        return card_boxes
    if card_boxes and _black_detection_is_suspicious(black_boxes, image.size):
        return card_boxes
    return black_boxes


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


def _color_edge_strength(array: np.ndarray) -> np.ndarray:
    edge = np.zeros(array.shape[:2], dtype=np.float64)
    horizontal = np.abs(array[:, 1:].astype(int) - array[:, :-1].astype(int)).mean(axis=2)
    vertical = np.abs(array[1:, :].astype(int) - array[:-1, :].astype(int)).mean(axis=2)
    edge[:, 1:] = np.maximum(edge[:, 1:], horizontal)
    edge[1:, :] = np.maximum(edge[1:, :], vertical)
    return edge


def _morphological_close(mask: np.ndarray, radius: int) -> np.ndarray:
    dilated = _dilate(mask, radius=radius)
    return _erode(dilated, radius=radius)


def _dilate(mask: np.ndarray, radius: int) -> np.ndarray:
    if radius <= 0:
        return mask.copy()
    padded = np.pad(mask, radius, mode="constant", constant_values=False)
    result = np.zeros(mask.shape, dtype=bool)
    size = radius * 2 + 1
    for y_offset in range(size):
        for x_offset in range(size):
            result |= padded[y_offset : y_offset + mask.shape[0], x_offset : x_offset + mask.shape[1]]
    return result


def _erode(mask: np.ndarray, radius: int) -> np.ndarray:
    if radius <= 0:
        return mask.copy()
    padded = np.pad(mask, radius, mode="constant", constant_values=False)
    result = np.ones(mask.shape, dtype=bool)
    size = radius * 2 + 1
    for y_offset in range(size):
        for x_offset in range(size):
            result &= padded[y_offset : y_offset + mask.shape[0], x_offset : x_offset + mask.shape[1]]
    return result


def _boxes_from_mask(
    mask: np.ndarray,
    min_width: int,
    min_height: int,
    min_area: int,
    padding: int,
) -> list[Box]:
    height, width = mask.shape
    visited = np.zeros(mask.shape, dtype=bool)
    boxes: list[Box] = []

    for start_y in range(height):
        for start_x in range(width):
            if visited[start_y, start_x] or not mask[start_y, start_x]:
                continue

            min_x, max_x, min_y, max_y, pixel_count = _flood_fill_dark_component(
                mask=mask,
                visited=visited,
                start_x=start_x,
                start_y=start_y,
            )
            box_width = max_x - min_x + 1
            box_height = max_y - min_y + 1
            box_area = box_width * box_height
            if box_width < min_width or box_height < min_height or box_area < min_area:
                continue
            if box_width > width * 0.85 or box_height > height * 0.85:
                continue
            if pixel_count / box_area < 0.12:
                continue

            box = _make_box_with_content(
                left=max(0, min_x - padding),
                top=max(0, min_y - padding),
                right=min(width, max_x + 1 + padding),
                bottom=min(height, max_y + 1 + padding),
                border_width=0,
                padding=0,
            )
            if box is not None:
                boxes.append(box)

    return boxes


def _remove_overlapping_boxes(boxes: list[Box]) -> list[Box]:
    ordered = sorted(boxes, key=lambda box: box.w * box.h, reverse=True)
    kept: list[Box] = []
    for box in ordered:
        if any(_overlap_ratio(box, existing) > 0.65 for existing in kept):
            continue
        if any(_contains_mostly(existing, box) for existing in kept):
            continue
        kept.append(box)
    return sort_boxes_reading_order(kept)


def _black_detection_is_suspicious(boxes: list[Box], image_size: tuple[int, int]) -> bool:
    if not boxes:
        return True

    image_width, image_height = image_size
    average_border_width = sum(box.border_width for box in boxes) / len(boxes)
    if average_border_width > max(24, min(image_width, image_height) * 0.03):
        return True
    if any(box.border_width > max(36, min(box.w, box.h) * 0.2) for box in boxes):
        return True

    overlap_pairs = 0
    for index, box in enumerate(boxes):
        for other in boxes[index + 1 :]:
            if _overlap_ratio(box, other) > 0.25:
                overlap_pairs += 1
    return overlap_pairs >= max(2, len(boxes) // 4)


def _overlap_ratio(first: Box, second: Box) -> float:
    overlap_left = max(first.x, second.x)
    overlap_top = max(first.y, second.y)
    overlap_right = min(first.x2, second.x2)
    overlap_bottom = min(first.y2, second.y2)
    if overlap_right <= overlap_left or overlap_bottom <= overlap_top:
        return 0.0

    overlap_area = (overlap_right - overlap_left) * (overlap_bottom - overlap_top)
    smaller_area = min(first.w * first.h, second.w * second.h)
    if smaller_area <= 0:
        return 0.0
    return overlap_area / smaller_area


def _contains_mostly(outer: Box, inner: Box) -> bool:
    if outer.w * outer.h <= inner.w * inner.h:
        return False
    return _overlap_ratio(outer, inner) > 0.9


def _detect_closed_frame_components(
    mask: np.ndarray,
    min_width: int,
    min_height: int,
    min_area: int,
    padding: int,
) -> list[Box]:
    height, width = mask.shape
    visited = np.zeros(mask.shape, dtype=bool)
    boxes: list[Box] = []

    for start_y in range(height):
        for start_x in range(width):
            if visited[start_y, start_x] or not mask[start_y, start_x]:
                continue

            min_x, max_x, min_y, max_y, pixel_count = _flood_fill_dark_component(
                mask=mask,
                visited=visited,
                start_x=start_x,
                start_y=start_y,
            )
            raw_w = max_x - min_x + 1
            raw_h = max_y - min_y + 1
            raw_area = raw_w * raw_h

            if raw_w < min_width or raw_h < min_height or raw_area < min_area:
                continue
            if pixel_count > raw_area * 0.65:
                continue
            if not _looks_like_frame(mask[min_y : max_y + 1, min_x : max_x + 1]):
                continue

            border_width = _estimate_frame_border_width(mask[min_y : max_y + 1, min_x : max_x + 1])
            box = _make_box_with_content(
                left=min_x,
                top=min_y,
                right=max_x + 1,
                bottom=max_y + 1,
                border_width=border_width,
                padding=padding,
            )
            if box is not None:
                boxes.append(box)

    return boxes


def _flood_fill_dark_component(
    mask: np.ndarray,
    visited: np.ndarray,
    start_x: int,
    start_y: int,
) -> tuple[int, int, int, int, int]:
    stack = [(start_x, start_y)]
    visited[start_y, start_x] = True
    min_x = max_x = start_x
    min_y = max_y = start_y
    pixel_count = 0

    while stack:
        x, y = stack.pop()
        pixel_count += 1
        min_x = min(min_x, x)
        max_x = max(max_x, x)
        min_y = min(min_y, y)
        max_y = max(max_y, y)

        for next_x, next_y in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if (
                0 <= next_x < mask.shape[1]
                and 0 <= next_y < mask.shape[0]
                and not visited[next_y, next_x]
                and mask[next_y, next_x]
            ):
                visited[next_y, next_x] = True
                stack.append((next_x, next_y))

    return min_x, max_x, min_y, max_y, pixel_count


def _looks_like_frame(component_mask: np.ndarray) -> bool:
    height, width = component_mask.shape
    edge_thickness = max(1, min(8, min(width, height) // 80))

    top_density = component_mask[:edge_thickness, :].mean()
    bottom_density = component_mask[-edge_thickness:, :].mean()
    left_density = component_mask[:, :edge_thickness].mean()
    right_density = component_mask[:, -edge_thickness:].mean()

    edge_density = min(top_density, bottom_density, left_density, right_density)
    if edge_density < 0.45:
        return False

    if width <= edge_thickness * 2 or height <= edge_thickness * 2:
        return False

    inner = component_mask[edge_thickness:-edge_thickness, edge_thickness:-edge_thickness]
    inner_density = inner.mean()
    return inner_density < 0.75 and edge_density >= inner_density + 0.2


def _detect_line_grid(
    mask: np.ndarray,
    min_width: int,
    min_height: int,
    min_area: int,
    padding: int,
) -> list[Box]:
    horizontal_bands = _line_bands(mask.mean(axis=1), threshold=0.85)
    vertical_bands = _line_bands(mask.mean(axis=0), threshold=0.85)

    if len(horizontal_bands) < 2 or len(vertical_bands) < 2:
        return []

    boxes: list[Box] = []
    for row_index in range(len(horizontal_bands) - 1):
        raw_top = horizontal_bands[row_index][0]
        raw_bottom = horizontal_bands[row_index + 1][1] + 1
        content_top = horizontal_bands[row_index][1] + 1
        content_bottom = horizontal_bands[row_index + 1][0]
        for col_index in range(len(vertical_bands) - 1):
            raw_left = vertical_bands[col_index][0]
            raw_right = vertical_bands[col_index + 1][1] + 1
            content_left = vertical_bands[col_index][1] + 1
            content_right = vertical_bands[col_index + 1][0]
            border_width = _estimate_grid_border_width(
                horizontal_bands[row_index],
                horizontal_bands[row_index + 1],
                vertical_bands[col_index],
                vertical_bands[col_index + 1],
            )
            box = _make_box_with_content(
                left=raw_left,
                top=raw_top,
                right=raw_right,
                bottom=raw_bottom,
                border_width=border_width,
                padding=padding,
                content_left=content_left,
                content_top=content_top,
                content_right=content_right,
                content_bottom=content_bottom,
            )
            if box is None:
                continue
            if box.w < min_width or box.h < min_height or box.w * box.h < min_area:
                continue
            boxes.append(box)

    return boxes


def _line_bands(strengths: np.ndarray, threshold: float) -> list[tuple[int, int]]:
    indexes = np.flatnonzero(strengths >= threshold)
    if len(indexes) == 0:
        return []

    bands: list[tuple[int, int]] = []
    start = previous = int(indexes[0])
    for value in indexes[1:]:
        current = int(value)
        if current == previous + 1:
            previous = current
            continue
        bands.append((start, previous))
        start = previous = current
    bands.append((start, previous))
    return bands


def _make_box_with_content(
    left: int,
    top: int,
    right: int,
    bottom: int,
    border_width: int,
    padding: int,
    content_left: int | None = None,
    content_top: int | None = None,
    content_right: int | None = None,
    content_bottom: int | None = None,
) -> Box | None:
    if right <= left or bottom <= top:
        return None

    content_bounds_given = (
        content_left is not None
        or content_top is not None
        or content_right is not None
        or content_bottom is not None
    )
    inset = max(0, padding if content_bounds_given else border_width + padding)
    content_x1 = (content_left if content_left is not None else left) + inset
    content_y1 = (content_top if content_top is not None else top) + inset
    content_x2 = (content_right if content_right is not None else right) - inset
    content_y2 = (content_bottom if content_bottom is not None else bottom) - inset
    if content_x2 <= content_x1 or content_y2 <= content_y1:
        return None

    return Box(
        x=left,
        y=top,
        w=right - left,
        h=bottom - top,
        border_width=border_width,
        content_x=content_x1,
        content_y=content_y1,
        content_w=content_x2 - content_x1,
        content_h=content_y2 - content_y1,
    )


def _estimate_frame_border_width(component_mask: np.ndarray) -> int:
    top = _leading_dark_run(component_mask.mean(axis=1))
    bottom = _leading_dark_run(component_mask[::-1, :].mean(axis=1))
    left = _leading_dark_run(component_mask.mean(axis=0))
    right = _leading_dark_run(component_mask[:, ::-1].mean(axis=0))
    widths = [width for width in (top, bottom, left, right) if width > 0]
    if not widths:
        return 0
    return max(1, round(sum(widths) / len(widths)))


def _estimate_grid_border_width(
    top_band: tuple[int, int],
    bottom_band: tuple[int, int],
    left_band: tuple[int, int],
    right_band: tuple[int, int],
) -> int:
    widths = [
        top_band[1] - top_band[0] + 1,
        bottom_band[1] - bottom_band[0] + 1,
        left_band[1] - left_band[0] + 1,
        right_band[1] - right_band[0] + 1,
    ]
    return max(1, round(sum(widths) / len(widths)))


def _leading_dark_run(strengths: np.ndarray) -> int:
    count = 0
    for value in strengths:
        if value < 0.45:
            break
        count += 1
    return count


def _assign_row_cols(boxes: list[Box]) -> list[Box]:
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

    return [
        Box(
            x=box.x,
            y=box.y,
            w=box.w,
            h=box.h,
            row=row_col_by_box[id(box)][0],
            col=row_col_by_box[id(box)][1],
            score=box.score,
            border_width=box.border_width,
            content_x=box.content_x,
            content_y=box.content_y,
            content_w=box.content_w,
            content_h=box.content_h,
        )
        for box in boxes
    ]
