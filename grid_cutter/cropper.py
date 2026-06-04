from PIL import Image

from grid_cutter.models import Box


def crop_image(image: Image.Image, box: Box, include_border: bool = False) -> Image.Image:
    crop_box = box if include_border else box.content_box
    return image.crop((crop_box.x, crop_box.y, crop_box.x2, crop_box.y2))


def crop_all(image: Image.Image, boxes: list[Box], include_border: bool = False) -> list[Image.Image]:
    return [crop_image(image, box, include_border=include_border) for box in boxes]
