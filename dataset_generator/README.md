# Synthetic Parking Dataset Generator Module

A modular, standalone synthetic dataset generator for the **AI-Based Smart Parking Guidance & Reservation System**.

This module reads calibrated parking slot coordinates directly from the SQLite database (`smart_parking.db`), overlays transparent top-view vehicle PNG images onto the parking map background, and generates matching YOLO bounding box annotations (`.txt`).

---

## 📁 Directory Structure

```text
dataset_generator/
│
├── config.py             # Configuration parameters (number of images, seed, resolution, paths)
├── database.py           # SQLite database reader for calibrated parking slot coordinates
├── image_utils.py        # Image compositing, car sprite auto-generation, scaling, jitter, & rotation
├── label_generator.py    # Bounding box calculation & YOLO (.txt) label exporter
├── generator.py          # Main executable script for generating synthetic dataset
├── README.md             # Dataset generator documentation & guide
├── car_images/           # Top-view vehicle PNG sprites with transparent background
└── output/               # Generated synthetic dataset output
    ├── images/           # Synthetic parking lot images (.jpg)
    └── labels/           # Matching YOLO annotation files (.txt)
```

---

## ⚙️ Configuration Options (`config.py`)

You can customize dataset generation settings by editing `dataset_generator/config.py`:

| Parameter | Default | Description |
| :--- | :--- | :--- |
| `NUMBER_OF_IMAGES` | `50` | Number of synthetic dataset images to generate. |
| `MIN_OCCUPIED_SLOTS` | `5` | Minimum number of occupied parking slots per image. |
| `MAX_OCCUPIED_SLOTS` | `45` | Maximum number of occupied parking slots per image. |
| `RANDOM_SEED` | `42` | Random seed for reproducible generation (`None` for random). |
| `IMAGE_WIDTH` | `1535` | Background parking map image width in pixels. |
| `IMAGE_HEIGHT` | `1024` | Background parking map image height in pixels. |
| `YOLO_CLASS_ID` | `0` | Class ID for vehicle annotation (`0` = car/vehicle). |
| `DATABASE_PATH` | `smart_parking.db` | Path to SQLite database containing calibrated slots. |
| `BACKGROUND_IMAGE_PATH` | `parking_map.png` | Path to clean parking map background image. |

---

## 🚗 Custom Vehicle Sprites (`car_images/`)

- The generator includes an automatic sprite generator that creates 8 distinct top-view vehicle PNGs (sedans, SUVs, hatchbacks, sports cars in red, blue, black, white, yellow, silver, green, and charcoal).
- You can add your own transparent top-view car PNG images into `dataset_generator/car_images/`. The generator will automatically detect and randomly sample them.

---

## 🚀 How to Run the Generator

Run the generator script directly from the project root directory:

```bash
python -m dataset_generator.generator
```

Or execute `generator.py` directly:

```bash
python dataset_generator/generator.py
```

---

## 🎯 Output Dataset Structure

Generated files are saved in `dataset_generator/output/`:

- **Images**: `dataset_generator/output/images/frame_0001.jpg`, `frame_0002.jpg`, etc.
- **YOLO Annotations**: `dataset_generator/output/labels/frame_0001.txt`, `frame_0002.txt`, etc.

### YOLO Label Format

Each `.txt` file contains one line per occupied slot:

```text
<class_id> <x_center> <y_center> <width> <height>
```

Values are normalized between `0.0` and `1.0` relative to total image width and height.

---

## 🔍 Fine-Tuning YOLO

The generated dataset is formatted for direct input into YOLO models (such as Ultralytics YOLOv11/YOLOv8) for custom fine-tuning specifically tailored to your parking lot layout.
