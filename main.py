#!/usr/bin/env python3
"""
Library Management System
Main entry point for the application
"""

import sys
import os
from pathlib import Path

# Add src directory to Python path
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

from ui.main_window import MainWindow
from utils.config import Config
from utils.logger import setup_logger

def main():
    """Main application entry point"""
    try:
        # Setup logging
        logger = setup_logger()
        logger.info("Starting Library Management System")
        
        # Load configuration
        config = Config()
        
        # Create and run the main application window
        app = MainWindow(config)
        app.run()
        
    except Exception as e:
        print(f"Error starting application: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()