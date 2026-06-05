from PIL import Image, ImageDraw

from grid_cutter.models import Box


def crop_image(
    image: Image.Image,
    box: Box,
    include_border: bool = False,
    rounded_corners: bool = False,
    corner_radius: int = 0,
) -> Image.Image:
    crop_box = box if include_border else box.content_box
    crop = image.crop((crop_box.x, crop_box.y, crop_box.x2, crop_box.y2))
    if not rounded_corners or corner_radius <= 0:
        return crop
    return _apply_rounded_alpha(crop, corner_radius)


def crop_all(
    image: Image.Image,
    boxes: list[Box],
    include_border: bool = False,
    rounded_corners: bool = False,
    corner_radius: int = 0,
) -> list[Image.Image]:
    return [
        crop_image(
            image,
            box,
            include_border=include_border,
            rounded_corners=rounded_corners,
            corner_radius=corner_radius,
        )
        for box in boxes
    ]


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
