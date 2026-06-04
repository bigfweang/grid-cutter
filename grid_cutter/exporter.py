from pathlib import Path

from PIL import Image


def export_crops(crops: list[Image.Image], output_dir: str | Path, base_name: str) -> list[Path]:
    target_dir = Path(output_dir) / base_name
    target_dir.mkdir(parents=True, exist_ok=True)

    exported: list[Path] = []
    for index, crop in enumerate(crops, start=1):
        path = target_dir / f"{base_name}_{index:03d}.png"
        crop.save(path, format="PNG")
        exported.append(path)

    return exported
