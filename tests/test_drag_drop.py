import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import tkinter as tk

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


if __name__ == "__main__":
    unittest.main()
