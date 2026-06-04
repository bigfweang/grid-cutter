import unittest

from PIL import Image, ImageDraw

from grid_cutter.cropper import crop_image
from grid_cutter.detector import detect_black_boxes


class BlackBoxDetectionTests(unittest.TestCase):
    def test_detects_separate_black_frames_in_reading_order(self):
        image = Image.new("RGB", (360, 260), "white")
        draw = ImageDraw.Draw(image)
        frame_boxes = [
            (20, 20, 150, 110),
            (200, 20, 330, 110),
            (20, 150, 150, 240),
            (200, 150, 330, 240),
        ]
        for frame in frame_boxes:
            draw.rectangle(frame, outline="black", width=6)

        boxes = detect_black_boxes(image, min_width=80, min_height=60, min_area=4000, padding=8)

        self.assertEqual(len(boxes), 4)
        self.assertEqual([(box.row, box.col) for box in boxes], [(1, 1), (1, 2), (2, 1), (2, 2)])
        self.assertEqual((boxes[0].x, boxes[0].y), (20, 20))
        self.assertGreaterEqual(boxes[0].border_width, 5)
        self.assertEqual((boxes[0].content_x, boxes[0].content_y), (34, 34))
        self.assertGreater(crop_image(image, boxes[0], include_border=True).width, crop_image(image, boxes[0]).width)
        self.assertGreater(crop_image(image, boxes[0], include_border=True).height, crop_image(image, boxes[0]).height)

    def test_detects_shared_grid_lines_as_cells(self):
        image = Image.new("RGB", (300, 200), "white")
        draw = ImageDraw.Draw(image)
        for x in (0, 100, 200, 299):
            draw.line((x, 0, x, 199), fill="black", width=5)
        for y in (0, 100, 199):
            draw.line((0, y, 299, y), fill="black", width=5)

        boxes = detect_black_boxes(image, min_width=70, min_height=70, min_area=3000, padding=6)

        self.assertEqual(len(boxes), 6)
        self.assertEqual([(box.row, box.col) for box in boxes], [(1, 1), (1, 2), (1, 3), (2, 1), (2, 2), (2, 3)])
        self.assertGreaterEqual(boxes[0].border_width, 4)
        self.assertGreater(crop_image(image, boxes[0], include_border=True).width, crop_image(image, boxes[0]).width)

    def test_detects_thick_black_gutters_between_panels(self):
        image = Image.new("RGB", (360, 360), "black")
        draw = ImageDraw.Draw(image)
        for row in range(3):
            for col in range(3):
                left = 8 + col * 118
                top = 8 + row * 118
                draw.rectangle((left, top, left + 108, top + 108), fill="white")
                draw.rectangle((left + 30, top + 30, left + 70, top + 70), fill=(0, 60, 140))

        boxes = detect_black_boxes(image, min_width=80, min_height=80, min_area=6000, padding=6)

        self.assertEqual(len(boxes), 9)
        self.assertEqual((boxes[0].row, boxes[0].col), (1, 1))
        self.assertEqual((boxes[-1].row, boxes[-1].col), (3, 3))

    def test_detects_mixed_one_three_and_five_pixel_frames_and_crops_them(self):
        image = Image.new("RGB", (460, 220), "white")
        draw = ImageDraw.Draw(image)
        frames = [
            ((20, 20, 120, 120), 1),
            ((160, 30, 290, 150), 3),
            ((330, 40, 440, 200), 5),
        ]
        for frame, width in frames:
            draw.rectangle(frame, outline="black", width=width)
            left, top, right, bottom = frame
            draw.rectangle((left + 25, top + 25, right - 25, bottom - 25), fill=(0, 60, 140))

        boxes = detect_black_boxes(image, padding=0)

        self.assertEqual(len(boxes), 3)
        self.assertEqual([box.border_width for box in boxes], [1, 3, 5])
        for box in boxes:
            with_border = crop_image(image, box, include_border=True)
            without_border = crop_image(image, box, include_border=False)
            self.assertGreater(with_border.width, without_border.width)
            self.assertGreater(with_border.height, without_border.height)

    def test_ignores_small_black_marks(self):
        image = Image.new("RGB", (220, 160), "white")
        draw = ImageDraw.Draw(image)
        draw.rectangle((20, 20, 35, 35), fill="black")

        boxes = detect_black_boxes(image, min_width=80, min_height=60, min_area=4000, padding=6)

        self.assertEqual(boxes, [])


if __name__ == "__main__":
    unittest.main()
