import unittest

from PIL import Image

from grid_cutter.cropper import crop_image
from grid_cutter.models import Box


class RoundedCropTests(unittest.TestCase):
    def test_rounded_crop_exports_transparent_corners(self):
        image = Image.new("RGB", (100, 100), "red")
        box = Box(x=10, y=10, w=80, h=80)

        crop = crop_image(image, box, rounded_corners=True, corner_radius=20)

        self.assertEqual(crop.mode, "RGBA")
        self.assertEqual(crop.size, (80, 80))
        self.assertEqual(crop.getpixel((0, 0))[3], 0)
        self.assertEqual(crop.getpixel((40, 40))[3], 255)

    def test_rounded_radius_is_clamped_to_crop_size(self):
        image = Image.new("RGB", (40, 40), "blue")
        box = Box(x=0, y=0, w=40, h=40)

        crop = crop_image(image, box, rounded_corners=True, corner_radius=999)

        self.assertEqual(crop.mode, "RGBA")
        self.assertEqual(crop.getpixel((0, 0))[3], 0)


if __name__ == "__main__":
    unittest.main()
