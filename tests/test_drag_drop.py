import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import tkinter as tk

from grid_cutter.models import Box
from grid_cutter.ui import GridCutterApp


class DragDropTests(unittest.TestCase):
    def test_drop_event_loads_first_supported_image(self):
        root = tk.Tk()
        root.withdraw()
        app = GridCutterApp(root)
        app.load_image = Mock()
        event = SimpleNamespace(data="{C:/tmp/readme.txt} {C:/tmp/card.png} {C:/tmp/other.jpg}")

        app._on_file_drop(event)

        app.load_image.assert_called_once_with(Path("C:/tmp/card.png"))
        root.destroy()

    def test_custom_box_name_replaces_default_preview_label(self):
        root = tk.Tk()
        root.withdraw()
        app = GridCutterApp(root)
        box = Box(x=0, y=0, w=100, h=100, row=1, col=1)

        self.assertEqual(app._box_display_label(box, 1), "r01_c01")

        app.custom_box_names[id(box)] = "封面"

        self.assertEqual(app._box_display_label(box, 1), "封面")
        root.destroy()


if __name__ == "__main__":
    unittest.main()
