import unittest

from grid_cutter.ui import _fit_preview_size


class PreviewScalingTests(unittest.TestCase):
    def test_preview_grows_with_canvas_while_preserving_aspect_ratio(self):
        small = _fit_preview_size((1000, 500), (600, 400), padding=20)
        large = _fit_preview_size((1000, 500), (1200, 800), padding=20)

        self.assertGreater(large[0], small[0])
        self.assertGreater(large[1], small[1])
        self.assertAlmostEqual(small[0] / small[1], 2.0, places=1)
        self.assertAlmostEqual(large[0] / large[1], 2.0, places=1)

    def test_preview_fits_inside_canvas_padding(self):
        width, height = _fit_preview_size((1384, 920), (900, 700), padding=24)

        self.assertLessEqual(width, 900 - 48)
        self.assertLessEqual(height, 700 - 48)


if __name__ == "__main__":
    unittest.main()
