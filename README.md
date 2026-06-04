# Grid Cutter

Grid Cutter is a local Python desktop tool for splitting AI-generated grid images, multi-panel character sheets, and comic-style panel images into separate files.

Version 1 is local-only. It does not upload images, use cloud processing, or rely on a deep learning model.

## Current Slice

The app currently supports the first export workflow:

- open the app
- select a local image
- show filename, dimensions, and format
- show a scaled image preview
- set rows, columns, and padding for `Fixed Grid`
- preview numbered crop regions
- select an output folder
- export PNG files

Automatic detection modes will be added in later slices.

## Install

Create and activate a Python environment, then install dependencies:

```powershell
pip install -r requirements.txt
```

## Run

```powershell
python main.py
```

## Supported Input Formats

- PNG
- JPG
- JPEG
- WEBP

## Fixed Grid Export

1. Select an image.
2. Set `Rows`, `Columns`, and `Padding`.
3. Click `Preview Fixed Grid`.
4. Select an output folder.
5. Click `Export PNG`.

If the input image is `cat_grid.png` and the output folder is `D:/output`, files are saved to:

```text
D:/output/cat_grid/
```

The filenames use simple numbering:

```text
cat_grid_001.png
cat_grid_002.png
cat_grid_003.png
```

## Development Checks

Run the current test suite:

```powershell
python -m unittest discover -s tests
```
