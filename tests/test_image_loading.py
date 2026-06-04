import tempfile
import unittest
from pathlib import Path

from PIL import Image

from grid_cutter.image_loader import load_image_preview


class ImageLoadingTests(unittest.TestCase):
    def test_loads_supported_image_metadata_and_scaled_preview(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            image_path = Path(temp_dir) / "sample_grid.png"
            Image.new("RGB", (800, 400), "white").save(image_path)

            loaded = load_image_preview(image_path, max_size=(200, 200))

            self.assertEqual(loaded.filename, "sample_grid.png")
            self.assertEqual(loaded.width, 800)
            self.assertEqual(loaded.height, 400)
            self.assertEqual(loaded.format, "PNG")
            self.assertLessEqual(loaded.preview.width, 200)
            self.assertLessEqual(loaded.preview.height, 200)
            self.assertEqual(loaded.preview.size, (200, 100))

    def test_rejects_unsupported_file_extension(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            image_path = Path(temp_dir) / "sample_grid.gif"
            image_path.write_bytes(b"not used")

            with self.assertRaisesRegex(ValueError, "Unsupported image format"):
                load_image_preview(image_path, max_size=(200, 200))

    def test_loads_all_version_one_supported_formats(self):
        cases = [
            ("png_grid.png", "PNG"),
            ("jpg_grid.jpg", "JPEG"),
            ("jpeg_grid.jpeg", "JPEG"),
            ("webp_grid.webp", "WEBP"),
        ]

        with tempfile.TemporaryDirectory() as temp_dir:
            for filename, expected_format in cases:
                with self.subTest(filename=filename):
                    image_path = Path(temp_dir) / filename
                    Image.new("RGB", (120, 80), "white").save(image_path)

                    loaded = load_image_preview(image_path, max_size=(60, 60))

                    self.assertEqual(loaded.filename, filename)
                    self.assertEqual(loaded.format, expected_format)
                    self.assertEqual(loaded.preview.size, (60, 40))


if __name__ == "__main__":
    unittest.main()
