"""
Configuration Settings for Synthetic Parking Dataset Generator
"""

import os

# Base Project Directories
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MODULE_DIR = os.path.dirname(os.path.abspath(__file__))

# Database & Background Image Paths
DATABASE_PATH = os.path.join(BASE_DIR, "smart_parking.db")
BACKGROUND_IMAGE_PATH = os.path.join(BASE_DIR, "frontend", "static", "images", "parking_map.png")

# Asset & Output Paths
CAR_IMAGES_DIR = os.path.join(MODULE_DIR, "car_images")
OUTPUT_DIR = os.path.join(MODULE_DIR, "output")
OUTPUT_IMAGES_DIR = os.path.join(OUTPUT_DIR, "images")
OUTPUT_LABELS_DIR = os.path.join(OUTPUT_DIR, "labels")

# Dataset Generator Configurable Defaults
NUMBER_OF_IMAGES = 50
MIN_OCCUPIED_SLOTS = 5
MAX_OCCUPIED_SLOTS = 45
RANDOM_SEED = 42  # Set to an integer for reproducible generation, or None for random

# Fixed Parking Map Target Dimensions
IMAGE_WIDTH = 1535
IMAGE_HEIGHT = 1024

# YOLO Class Assignment (0 = car / vehicle)
YOLO_CLASS_ID = 0
