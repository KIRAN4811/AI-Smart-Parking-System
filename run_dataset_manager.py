#!/usr/bin/env python
"""
Launcher script for Synthetic Dataset Management System.
Usage:
    python run_dataset_manager.py prepare             # Run complete dataset preparation pipeline
    python run_dataset_manager.py prepare --seed 42    # Reproducible dataset split
"""

import sys
from dataset_management.cli import main

if __name__ == "__main__":
    if len(sys.argv) == 1:
        sys.argv.append("prepare")
    main()
