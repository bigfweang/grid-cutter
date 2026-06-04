from dataclasses import dataclass
from pathlib import Path

from PIL import Image


SUPPORTED_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}


@dataclass(frozen=True)
class LoadedImagePreview:
    filename: str
    width: int
    height: int
    format: str
    preview: Image.Image
    image: Image.Image


def load_image_preview(path: str | Path, max_size: tuple[int, int]) -> LoadedImagePreview:
    image_path = Path(path)
    if image_path.suffix.lower() not in SUPPORTED_IMAGE_EXTENSIONS:
        supported = ", ".join(sorted(SUPPORTED_IMAGE_EXTENSIONS))
        raise ValueError(f"Unsupported image format. Supported formats: {supported}")

    image = Image.open(image_path)
    image.load()

    preview = image.copy()
    preview.thumbnail(max_size, Image.Resampling.LANCZOS)

    return LoadedImagePreview(
        filename=image_path.name,
        width=image.width,
        height=image.height,
        format=image.format or image_path.suffix.removeprefix(".").upper(),
        preview=preview,
        image=image,
    )
