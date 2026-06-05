# Grid Cutter

Grid Cutter is a local Python desktop tool for splitting AI-generated grid images, multi-panel character sheets, and comic-style panel images into separate files.

Version 1 is local-only. It does not upload images, use cloud processing, or rely on a deep learning model.

## Current Slice

The app currently supports the first automatic export workflow:

- open the app
- select a local image
- automatically detect black frames, thin 1 px borders, shared grid lines, and screenshot content cards
- show filename, dimensions, and format
- show a scaled image preview with row/column crop labels
- estimate the detected black border width
- export with the black border kept or removed
- export with row/column names or animation-friendly sequence names
- optionally export rounded-corner PNG crops with transparent corners
- drag an image onto the preview area when drag-and-drop support is installed
- confirm whether the red crop regions are correct before export
- select an output folder
- export PNG files

If automatic detection is wrong, use the row/column controls as the manual `Fixed Grid` fallback.

## Install

Create and activate a Python environment, then install dependencies:

```powershell
pip install -r requirements.txt
```

## Run

Windows 正常使用时，直接双击项目根目录里的：

```text
启动 Grid Cutter.bat
```

不要直接双击 `main.py`。它只是代码入口，不会准备当前本地环境需要的 Tkinter 运行路径。

开发时，如果已经安装 Python 和依赖，也可以运行：

```powershell
python main.py
```

## Supported Input Formats

- PNG
- JPG
- JPEG
- WEBP

## Export Workflow

1. Select an image.
   You can also drag a supported image into the preview area.
2. Grid Cutter automatically detects crop regions and previews the red crop regions.
3. Choose whether exported crops should keep or remove the detected black border.
4. Optionally enable rounded corners and set a corner radius.
5. Optionally enter a filename prefix and choose `Position` or `Sequence` naming.
6. Select an output folder.
7. Click `Export PNG`.
8. Confirm that the red crop regions are correct.

If the red crop regions are wrong:

1. Cancel the export confirmation.
2. Set `Rows`, `Columns`, and `Padding`.
3. Click `Preview Fixed Grid`.
4. Click `Export PNG` again.

If the input image is `cat_grid.png` and the output folder is `D:/output`, files are saved to:

```text
D:/output/cat_grid/
```

The filenames use row/column naming:

```text
r01_c01.png
r01_c02.png
r01_c03.png
r02_c01.png
```

If the prefix is `walk`, position naming exports:

```text
walk_r01_c01.png
walk_r01_c02.png
```

Sequence naming is useful for animation frames:

```text
walk_0001.png
walk_0002.png
walk_0003.png
```

## Development Checks

Run the current test suite:

```powershell
python -m unittest discover -s tests
```
