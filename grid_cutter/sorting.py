from grid_cutter.models import Box


def sort_boxes_reading_order(boxes: list[Box]) -> list[Box]:
    if not boxes:
        return []

    average_height = sum(box.h for box in boxes) / len(boxes)
    row_tolerance = max(1, average_height * 0.3)
    sorted_by_y = sorted(boxes, key=lambda box: (box.y, box.x))
    rows: list[list[Box]] = []

    for box in sorted_by_y:
        for row in rows:
            row_y = sum(existing.y for existing in row) / len(row)
            if abs(box.y - row_y) <= row_tolerance:
                row.append(box)
                break
        else:
            rows.append([box])

    ordered: list[Box] = []
    for row in sorted(rows, key=lambda group: min(box.y for box in group)):
        ordered.extend(sorted(row, key=lambda box: box.x))
    return ordered

