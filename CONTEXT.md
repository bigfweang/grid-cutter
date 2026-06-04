# Grid Cutter Context

## Product Definition

Grid Cutter is a local desktop tool for automatically cutting AI-generated grid images, multi-panel images, character expression sheets, and comic panels into separate image files.

It is designed for users who generate images containing multiple panels separated by black lines, white gaps, borders, or visibly distinct regions.

The first version should make one workflow work well:

```text
open local image
-> automatically detect panels
-> preview crop regions
-> adjust parameters if needed
-> export separate PNG files
```

## Non-Goals For Version 1

- No cloud processing.
- No uploaded images.
- No deep learning model.
- No Photoshop plugin.
- No complex asset manager.
- No batch folder monitoring.
- No manual drag editing of boxes.

## Primary Users

The primary user is someone using AI image tools to generate:

- Nine-grid images.
- Multi-grid character sheets.
- Character expression sheets.
- Comic panels.
- Storyboard-like images.

## Core Concepts

### Crop Region

The final rectangle that will be cut and exported as a separate PNG.

### Raw Detected Region

An initial rectangle found by the detection algorithm before padding, filtering, or final cleanup.

### Padding

An inward shrink applied to crop regions to avoid exporting visible border lines.

### Reading Order

The export order: top to bottom, then left to right within each row.

### Auto Grid Lines

The default detection mode. It detects horizontal and vertical separators, then derives crop regions.

### Auto Boxes

A detection mode for closed black frames or comic-style panel borders.

### Fixed Grid

A fallback mode that cuts the image into user-provided rows and columns.

## First-Version Requirements

- Python implementation.
- OpenCV-based detection.
- Pillow-based image saving where useful.
- Tkinter GUI.
- Windows local running.
- Support `png`, `jpg`, `jpeg`, and `webp` input files.
- Export PNG files.
- Preview detected regions before export.
- Allow parameter adjustment and re-preview.

## Detection Strategy

The detector should use multiple techniques instead of relying on one method:

- grayscale conversion
- optional Gaussian blur
- black-line thresholding
- Canny edge detection
- morphology for horizontal and vertical line extraction
- contour detection
- candidate filtering
- line-coordinate fallback

The system should handle imperfect grids where cell widths differ, borders are slightly broken, or margins are uneven.

## User-Facing Failure Guidance

If no valid grid is detected, suggest:

- increase `black_threshold`
- lower `min_area`
- adjust `line_sensitivity`
- switch to `Auto Boxes`
- use `Fixed Grid`

If too many regions are detected, suggest:

- increase `min_area`
- lower `black_threshold`
- increase `min_width` or `min_height`

