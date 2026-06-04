from PIL import Image

from grid_cutter.models import Box


def crop_image(image: Image.Image, box: Box) -> Image.Image:
    return image.crop((box.x, box.y, box.x2, box.y2))


def crop_all(image: Image.Image, boxes: list[Box]) -> list[Image.Image]:
    return [crop_image(image, box) for box in boxes]

