import unittest

from PIL import Image, ImageDraw

from grid_cutter.detector import detect_auto_regions, detect_content_cards


class ContentCardDetectionTests(unittest.TestCase):
    def test_detects_content_cards_without_black_borders(self):
        image = Image.new("RGB", (520, 280), (28, 28, 28))
        draw = ImageDraw.Draw(image)
        cards = [
            (40, 40, 150, 190, (220, 60, 80)),
            (190, 40, 320, 190, (30, 150, 180)),
            (360, 50, 470, 210, (180, 180, 185)),
        ]
        for left, top, right, bottom, color in cards:
            draw.rounded_rectangle((left, top, right, bottom), radius=8, fill=color)
            draw.rectangle((left + 24, top + 24, right - 24, bottom - 24), fill=(20, 40, 80))

        boxes = detect_content_cards(image, min_width=70, min_height=70, min_area=3500)

        self.assertEqual(len(boxes), 3)
        self.assertEqual([(box.row, box.col) for box in boxes], [(1, 1), (1, 2), (1, 3)])
        self.assertTrue(all(box.border_width == 0 for box in boxes))

    def test_auto_regions_falls_back_to_content_cards_when_black_detection_is_suspicious(self):
        image = Image.new("RGB", (620, 360), (24, 24, 24))
        draw = ImageDraw.Draw(image)
        draw.rectangle((0, 0, 120, 360), fill=(18, 28, 28))
        draw.rectangle((150, 60, 280, 220), fill=(220, 80, 120))
        draw.rectangle((310, 60, 440, 220), fill=(60, 170, 210))
        draw.rectangle((470, 60, 590, 220), fill=(190, 190, 190))

        boxes = detect_auto_regions(image, padding=0)

        self.assertEqual(len(boxes), 3)
        self.assertTrue(all(box.x >= 140 for box in boxes))
        self.assertTrue(all(box.border_width == 0 for box in boxes))


if __name__ == "__main__":
    unittest.main()
