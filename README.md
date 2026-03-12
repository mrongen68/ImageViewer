# Image Viewer

A desktop image viewer with a file browser and EXIF info panel, built with Python and Tkinter.

## Requirements

- Python 3.10 or higher
- Pillow

## Installation

1. Make sure Python is installed on your system
2. Install dependencies:

```bash
pip install pillow
```

## Running the App

```bash
python image_viewer.py
```

## Supported Formats

JPG, JPEG, PNG, TIFF, BMP

## Features

- File browser with folder navigation
- Image preview with fit-to-window scaling
- Fullscreen viewer with zoom (scroll wheel) and pan (drag)
- Navigate between images with arrow keys or click
- EXIF info panel with minimal and full view modes
- Configurable default folder (saved between sessions)

## Fullscreen Controls

| Action | Input |
|---|---|
| Next image | Click or Right arrow |
| Previous image | Left arrow |
| Zoom in/out | Scroll wheel |
| Pan | Drag |
| Reset zoom | 0 |
| Show/hide EXIF | Right-click |
| Close | Escape |

## Building an Executable

Uses PyInstaller with the included spec file:

```bash
pyinstaller ImageViewer.spec
```

The executable will be placed in the `dist/ImageViewer/` folder.
