#!/usr/bin/env python
"""
Launcher script for Parking Slot Calibration System.
Usage:
    python run_calibration.py                  # Launch interactive GUI calibrator
    python run_calibration.py validate         # Validate slot_coordinates.json
    python run_calibration.py export           # Generate parking_map_calibrated.png
    python run_calibration.py stats            # Display summary statistics
"""

import sys
from calibration.cli import main

if __name__ == "__main__":
    if len(sys.argv) == 1:
        # Default to calibrate subcommand if no arguments provided
        sys.argv.append("calibrate")
    main() 
    
    
