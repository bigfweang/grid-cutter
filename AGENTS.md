# Grid Cutter Agent Guide

## Project Overview

Grid Cutter is a local Python desktop tool for automatically cutting AI-generated grid images, multi-panel images, character expression sheets, and comic panels into separate image files.

The first version should focus on automatic detection of grid lines, separators, and black panel borders. Fixed row/column cutting is only a fallback mode, not the main product.

## Agent skills

### Issue tracker

Issues and PRDs are tracked in GitHub Issues for `bigfweang/grid-cutter`. See `docs/agents/issue-tracker.md`.

### Triage labels

Triage labels use the default five-role vocabulary. See `docs/agents/triage-labels.md`.

### Domain docs

This repo uses a single-context domain docs layout. See `docs/agents/domain.md`.

## Product Scope

Version 1 is a local-only tool:

- No cloud processing.
- No deep learning model.
- No Photoshop plugin.
- No large image management workflow.
- Windows local running is required.

The core workflow is:

```text
AI image generator creates a multi-panel image
-> user opens it in Grid Cutter
-> Grid Cutter detects crop regions
-> user previews the result
-> user exports separate PNG files
```

## Technical Direction

Use:

- Python
- OpenCV for detection
- Pillow for image loading/saving where useful
- NumPy for image operations
- Tkinter for the first local GUI

Avoid PySide6 in the first version unless the user explicitly changes the scope.

## First Version Modes

Implement these modes:

- `Auto Grid Lines`: default mode; detects horizontal and vertical grid lines.
- `Auto Boxes`: detects closed black frames, useful for comic panels.
- `Fixed Grid`: fallback mode using rows and columns.

## Expected Project Structure

Use this structure unless there is a strong reason to adjust it:

```text
grid-cutter/
+-- main.py
+-- requirements.txt
+-- README.md
+-- grid_cutter/
|   +-- __init__.py
|   +-- detector.py
|   +-- cropper.py
|   +-- exporter.py
|   +-- sorting.py
|   +-- ui.py
+-- tests/
    +-- sample_images/
```

## Detection Requirements

Detection should use a multi-stage image-processing strategy:

- Read image and convert to grayscale.
- Optionally blur/noise-reduce.
- Detect dark lines with thresholding.
- Detect edges with Canny.
- Extract horizontal and vertical line structures with morphology.
- Merge line masks.
- Find contours and candidate boxes.
- Filter by minimum width, height, area, and aspect ratio.
- Shrink crop regions inward with padding so exported images avoid visible borders.
- Sort boxes in reading order: top to bottom, left to right.

If contour-based detection fails, implement a line-coordinate fallback:

- Project horizontal masks to find `y_lines`.
- Project vertical masks to find `x_lines`.
- Build crop regions from adjacent x/y line pairs.
- Filter out cells that are too small.

## Default Parameters

Start with these defaults:

- `black_threshold`: `60`
- `canny_low`: `50`
- `canny_high`: `150`
- `line_sensitivity`: `30`
- `min_area`: `5000`
- `min_width`: `80`
- `min_height`: `80`
- `padding`: `6`
- `rows`: `3`
- `cols`: `3`

## GUI Requirements

The first GUI should support:

- Select input image.
- Select output folder.
- Pick detection mode.
- Edit detection parameters.
- Preview detection.
- Draw numbered crop regions over the preview.
- Export crops.
- Show status messages and useful failure guidance.

Preview colors:

- Red: final crop region.
- Yellow: raw detected region if available.

## Export Rules

If the input file is `cat_grid.png` and the user selects `D:/output`, export to:

```text
D:/output/cat_grid/
```

Use simple numbered filenames for version 1:

```text
cat_grid_001.png
cat_grid_002.png
cat_grid_003.png
```

Always export crops as PNG in version 1.

## Acceptance Criteria

Version 1 is acceptable when:

- The GUI opens.
- The user can select a local image.
- The user can preview detected crop regions.
- The user can adjust parameters and preview again.
- The user can export all crop regions.
- Obvious 3x3 grid images are detected.
- Black-framed comic panels are detected.
- Export order is top to bottom, left to right.
- Exported images do not include obvious border lines.
- PNG, JPG, JPEG, and WEBP inputs are supported.
- The app runs locally on Windows.
