#!/usr/bin/env python
"""
Launcher script for Automatic YOLO Label Generation System.
Usage:
    python run_yolo_label_generator.py check          # Verify 1-to-1 image-label consistency
    python run_yolo_label_generator.py visualize      # Generate debug preview images with drawn bboxes
    python run_yolo_label_generator.py report         # Generate dataset quality summary report
"""

import sys
from yolo_label_generator.cli import main

if __name__ == "__main__":
    if len(sys.argv) == 1:
        # Default to check subcommand if no arguments provided
        sys.argv.append("check")
    main()
