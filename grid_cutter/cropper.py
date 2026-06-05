from PIL import Image, ImageDraw

from grid_cutter.models import Box

ROUNDING_AUTO = "auto"
ROUNDING_OFF = "off"
ROUNDING_MANUAL = "manual"


def crop_image(
    image: Image.Image,
    box: Box,
    include_border: bool = False,
    rounded_corners: bool = False,
    corner_radius: int = 0,
    rounded_mode: str | None = None,
) -> Image.Image:
    crop_box = box if include_border else box.content_box
    crop = image.crop((crop_box.x, crop_box.y, crop_box.x2, crop_box.y2))
    mode = rounded_mode or (ROUNDING_MANUAL if rounded_corners else ROUNDING_OFF)
    if mode == ROUNDING_OFF:
        return crop
    if mode == ROUNDING_AUTO:
        corner_radius = estimate_corner_radius(crop)
    if corner_radius <= 0:
        return crop
    return _apply_rounded_alpha(crop, corner_radius)


def crop_all(
    image: Image.Image,
    boxes: list[Box],
    include_border: bool = False,
    rounded_corners: bool = False,
    corner_radius: int = 0,
    rounded_mode: str | None = None,
) -> list[Image.Image]:
    return [
        crop_image(
            image,
            box,
            include_border=include_border,
            rounded_corners=rounded_corners,
            corner_radius=corner_radius,
            rounded_mode=rounded_mode,
        )
        for box in boxes
    ]


def estimate_corner_radius(image: Image.Image) -> int:
    rgb_image = image.convert("RGB")
    width, height = rgb_image.size
    limit = min(width, height, max(4, min(width, height, 96) // 3))
    if limit <= 1:
        return 0
    estimates = [
        _estimate_single_corner_radius(rgb_image, "top_left", limit),
        _estimate_single_corner_radius(rgb_image, "top_right", limit),
        _estimate_single_corner_radius(rgb_image, "bottom_left", limit),
        _estimate_single_corner_radius(rgb_image, "bottom_right", limit),
    ]
    estimates = [radius for radius in estimates if radius > 0]
    if not estimates:
        return 0
    estimates.sort()
    radius = estimates[len(estimates) // 2]
    return min(radius, width // 2, height // 2)


def _estimate_single_corner_radius(image: Image.Image, corner: str, limit: int) -> int:
    width, height = image.size
    if corner == "top_left":
        corner_pixel = image.getpixel((0, 0))
        center_pixel = image.getpixel((min(limit, width - 1), min(limit, height - 1)))
        top_points = [(x, 0) for x in range(limit)]
        side_points = [(0, y) for y in range(limit)]
    elif corner == "top_right":
        corner_pixel = image.getpixel((width - 1, 0))
        center_pixel = image.getpixel((max(0, width - 1 - limit), min(limit, height - 1)))
        top_points = [(width - 1 - x, 0) for x in range(limit)]
        side_points = [(width - 1, y) for y in range(limit)]
    elif corner == "bottom_left":
        corner_pixel = image.getpixel((0, height - 1))
        center_pixel = image.getpixel((min(limit, width - 1), max(0, height - 1 - limit)))
        top_points = [(x, height - 1) for x in range(limit)]
        side_points = [(0, height - 1 - y) for y in range(limit)]
    else:
        corner_pixel = image.getpixel((width - 1, height - 1))
        center_pixel = image.getpixel((max(0, width - 1 - limit), max(0, height - 1 - limit)))
        top_points = [(width - 1 - x, height - 1) for x in range(limit)]
        side_points = [(width - 1, height - 1 - y) for y in range(limit)]

    if _color_distance(corner_pixel, center_pixel) < 25:
        return 0

    top_distance = _first_content_distance(image, top_points, corner_pixel)
    side_distance = _first_content_distance(image, side_points, corner_pixel)
    if top_distance is None or side_distance is None:
        return 0

    radius = round((top_distance + side_distance) / 2)
    if radius < 3 or radius >= limit - 1:
        return 0
    return radius


def _first_content_distance(
    image: Image.Image,
    points: list[tuple[int, int]],
    background_pixel: tuple[int, int, int],
) -> int | None:
    for distance, point in enumerate(points):
        if _color_distance(image.getpixel(point), background_pixel) > 30:
            return distance
    return None


def _color_distance(first: tuple[int, int, int], second: tuple[int, int, int]) -> int:
    return max(abs(first[index] - second[index]) for index in range(3))


def _apply_rounded_alpha(image: Image.Image, corner_radius: int) -> Image.Image:
    radius = min(max(0, corner_radius), image.width // 2, image.height // 2)
    if radius <= 0:
        return image

    rounded = image.convert("RGBA")
    mask = Image.new("L", rounded.size, 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle((0, 0, rounded.width, rounded.height), radius=radius, fill=255)
    rounded.putalpha(mask)
    return rounded
