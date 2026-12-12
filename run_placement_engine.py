#!/usr/bin/env python
"""
Launcher script for Intelligent Vehicle Placement Engine.
Usage:
    python run_placement_engine.py --num-images 5 --occupancy MEDIUM
    python run_placement_engine.py --occupancy NEARLY_FULL --output-dir outputs/high_occupancy
"""

import sys
from placement_engine.cli import main

if __name__ == "__main__":
    main()
