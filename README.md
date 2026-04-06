# Webcam Color Correction

A Python desktop application for real-time webcam color correction and grading.

## Features

- **Live preview** of your webcam feed with real-time adjustments
- **Color controls**: brightness, contrast, gamma, saturation, hue shift
- **White balance**: color temperature adjustment (2000K-10000K)
- **RGB channel gains**: independent red, green, and blue gain controls
- **Multi-camera support**: detect and switch between multiple webcams
- **Presets**: save, load, and delete custom color correction presets

## Requirements

- Python 3.8+
- tkinter (`sudo apt install python3-tk` on Debian/Ubuntu)

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```bash
python main.py
```

Use the sliders on the right panel to adjust color settings in real-time.
Your changes are applied instantly to the live preview.

### Presets

- **Save Preset**: saves your current slider values with a custom name
- **Load Preset**: restores a previously saved preset
- **Reset Defaults**: returns all sliders to their default positions

## File Structure

- `main.py` - GUI application and webcam capture loop
- `color.py` - color correction pipeline (brightness, contrast, gamma, saturation, hue, white balance, RGB gains)
- `presets.py` - preset save/load/delete logic (JSON files)
- `presets/` - directory storing preset JSON files
