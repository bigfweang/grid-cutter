import tempfile
import unittest
from pathlib import Path

from PIL import Image

from grid_cutter.cropper import crop_all
from grid_cutter.detector import detect_fixed_grid
from grid_cutter.exporter import export_crops
from grid_cutter.sorting import sort_boxes_reading_order


class FixedGridExportTests(unittest.TestCase):
    def test_fixed_grid_generates_padded_boxes_in_reading_order(self):
        boxes = detect_fixed_grid(width=300, height=200, rows=2, cols=3, padding=5)

        self.assertEqual(len(boxes), 6)
        self.assertEqual([(box.row, box.col) for box in boxes], [(1, 1), (1, 2), (1, 3), (2, 1), (2, 2), (2, 3)])
        self.assertEqual((boxes[0].x, boxes[0].y, boxes[0].w, boxes[0].h), (5, 5, 90, 90))
        self.assertEqual((boxes[-1].x, boxes[-1].y, boxes[-1].w, boxes[-1].h), (205, 105, 90, 90))

    def test_sorting_groups_boxes_top_to_bottom_then_left_to_right(self):
        boxes = detect_fixed_grid(width=300, height=200, rows=2, cols=3, padding=0)
        shuffled = [boxes[4], boxes[2], boxes[0], boxes[5], boxes[1], boxes[3]]

        sorted_boxes = sort_boxes_reading_order(shuffled)

        self.assertEqual([(box.row, box.col) for box in sorted_boxes], [(1, 1), (1, 2), (1, 3), (2, 1), (2, 2), (2, 3)])

    def test_exports_crops_to_base_name_folder_with_numbered_png_files(self):
        source_image = Image.new("RGB", (300, 200), "white")
        boxes = detect_fixed_grid(width=300, height=200, rows=2, cols=3, padding=5)
        crops = crop_all(source_image, boxes)

        with tempfile.TemporaryDirectory() as temp_dir:
            exported = export_crops(crops, output_dir=Path(temp_dir), base_name="sample_grid")

            self.assertEqual(len(exported), 6)
            self.assertEqual(exported[0].name, "sample_grid_001.png")
            self.assertEqual(exported[-1].name, "sample_grid_006.png")
            self.assertTrue((Path(temp_dir) / "sample_grid" / "sample_grid_001.png").exists())
            with Image.open(exported[0]) as exported_image:
                self.assertEqual(exported_image.size, (90, 90))


if __name__ == "__main__":
    unittest.main()
