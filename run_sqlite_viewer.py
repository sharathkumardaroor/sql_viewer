#!/usr/bin/env python3
"""
Launcher script for SQLite Viewer & Editor
"""

import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Import and run the main application
from sqlite_viewer import main

if __name__ == "__main__":
    print("Starting SQLite Viewer & Editor...")
    print("Sample database available: sample_database.db")
    main()