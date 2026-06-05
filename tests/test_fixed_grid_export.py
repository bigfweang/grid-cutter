import tempfile
import unittest
from pathlib import Path

from PIL import Image

from grid_cutter.cropper import crop_all
from grid_cutter.detector import detect_fixed_grid
from grid_cutter.exporter import export_crops
from grid_cutter.models import Box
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

    def test_exports_crops_to_base_name_folder_with_row_column_png_files(self):
        source_image = Image.new("RGB", (300, 200), "white")
        boxes = detect_fixed_grid(width=300, height=200, rows=2, cols=3, padding=5)
        crops = crop_all(source_image, boxes)

        with tempfile.TemporaryDirectory() as temp_dir:
            exported = export_crops(crops, boxes=boxes, output_dir=Path(temp_dir), base_name="sample_grid")

            self.assertEqual(len(exported), 6)
            self.assertEqual(exported[0].name, "r01_c01.png")
            self.assertEqual(exported[-1].name, "r02_c03.png")
            self.assertTrue((Path(temp_dir) / "sample_grid" / "r01_c01.png").exists())
            with Image.open(exported[0]) as exported_image:
                self.assertEqual(exported_image.size, (90, 90))

    def test_exports_position_files_with_optional_user_prefix(self):
        source_image = Image.new("RGB", (300, 200), "white")
        boxes = detect_fixed_grid(width=300, height=200, rows=2, cols=3, padding=5)
        crops = crop_all(source_image, boxes)

        with tempfile.TemporaryDirectory() as temp_dir:
            exported = export_crops(
                crops,
                boxes=boxes,
                output_dir=Path(temp_dir),
                base_name="sample_grid",
                filename_prefix="walk",
            )

            self.assertEqual(exported[0].name, "walk_r01_c01.png")
            self.assertEqual(exported[-1].name, "walk_r02_c03.png")

    def test_exports_sequence_files_for_animation_workflows(self):
        source_image = Image.new("RGB", (300, 200), "white")
        boxes = detect_fixed_grid(width=300, height=200, rows=2, cols=3, padding=0)
        crops = crop_all(source_image, boxes)

        with tempfile.TemporaryDirectory() as temp_dir:
            exported = export_crops(
                crops,
                boxes=boxes,
                output_dir=Path(temp_dir),
                base_name="sample_grid",
                filename_prefix="walk",
                naming_mode="sequence",
            )

            self.assertEqual([path.name for path in exported], [
                "walk_0001.png",
                "walk_0002.png",
                "walk_0003.png",
                "walk_0004.png",
                "walk_0005.png",
                "walk_0006.png",
            ])

    def test_sequence_files_default_to_base_name_when_prefix_is_empty(self):
        source_image = Image.new("RGB", (300, 200), "white")
        boxes = detect_fixed_grid(width=300, height=200, rows=1, cols=2, padding=0)
        crops = crop_all(source_image, boxes)

        with tempfile.TemporaryDirectory() as temp_dir:
            exported = export_crops(
                crops,
                boxes=boxes,
                output_dir=Path(temp_dir),
                base_name="sample grid",
                naming_mode="sequence",
            )

            self.assertEqual([path.name for path in exported], [
                "sample_grid_0001.png",
                "sample_grid_0002.png",
            ])

    def test_custom_filename_overrides_batch_naming_for_that_box(self):
        source_image = Image.new("RGB", (300, 100), "white")
        boxes = detect_fixed_grid(width=300, height=100, rows=1, cols=3, padding=0)
        crops = crop_all(source_image, boxes)

        with tempfile.TemporaryDirectory() as temp_dir:
            exported = export_crops(
                crops,
                boxes=boxes,
                output_dir=Path(temp_dir),
                base_name="sample_grid",
                filename_prefix="walk",
                naming_mode="sequence",
                filename_overrides={id(boxes[0]): "封面"},
            )

            self.assertEqual([path.name for path in exported], [
                "封面.png",
                "walk_0002.png",
                "walk_0003.png",
            ])

    def test_custom_filenames_are_sanitized_and_deduplicated(self):
        source_image = Image.new("RGB", (200, 100), "white")
        boxes = detect_fixed_grid(width=200, height=100, rows=1, cols=2, padding=0)
        crops = crop_all(source_image, boxes)

        with tempfile.TemporaryDirectory() as temp_dir:
            exported = export_crops(
                crops,
                boxes=boxes,
                output_dir=Path(temp_dir),
                base_name="sample_grid",
                filename_overrides={
                    id(boxes[0]): "封/面:?",
                    id(boxes[1]): "封_面__",
                },
            )

            self.assertEqual([path.name for path in exported], [
                "封_面.png",
                "封_面_2.png",
            ])

    def test_export_sorts_boxes_before_writing_row_column_files(self):
        source_image = Image.new("RGB", (300, 200), "white")
        boxes = detect_fixed_grid(width=300, height=200, rows=2, cols=3, padding=0)
        crops = crop_all(source_image, boxes)
        shuffled_indexes = [4, 2, 0, 5, 1, 3]
        shuffled_boxes = [boxes[index] for index in shuffled_indexes]
        shuffled_crops = [crops[index] for index in shuffled_indexes]

        with tempfile.TemporaryDirectory() as temp_dir:
            exported = export_crops(shuffled_crops, boxes=shuffled_boxes, output_dir=Path(temp_dir), base_name="sample_grid")

            self.assertEqual([path.name for path in exported], [
                "r01_c01.png",
                "r01_c02.png",
                "r01_c03.png",
                "r02_c01.png",
                "r02_c02.png",
                "r02_c03.png",
            ])

    def test_export_infers_row_column_names_when_boxes_do_not_have_grid_metadata(self):
        source_image = Image.new("RGB", (300, 200), "white")
        boxes = [
            Box(x=100, y=0, w=100, h=100),
            Box(x=0, y=100, w=100, h=100),
            Box(x=0, y=0, w=100, h=100),
        ]
        crops = crop_all(source_image, boxes)

        with tempfile.TemporaryDirectory() as temp_dir:
            exported = export_crops(crops, boxes=boxes, output_dir=Path(temp_dir), base_name="sample_grid")

            self.assertEqual([path.name for path in exported], [
                "r01_c01.png",
                "r01_c02.png",
                "r02_c01.png",
            ])


if __name__ == "__main__":
    unittest.main()
