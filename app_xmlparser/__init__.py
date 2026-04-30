"""APP XML Parser - Parser for USPTO patent application XML files.

This package provides tools for parsing USPTO patent application XML files,
filtering for Arizona State University (ASU) applications, and saving them
in standardized JSON format.

Main components:
- cli: Command-line interface
- parser: Main application parser orchestrator
- version_detector: Automatic XML version detection
- asu_filter: ASU affiliation filtering
- parsers: Version-specific parsers (v4.x, PAP)
"""

__version__ = "1.0.0"
__author__ = "USPTO-ASU Project Team"

from .parser import ApplicationParser
from .version_detector import VersionDetector

__all__ = ["ApplicationParser", "VersionDetector"]
