"""PTGR XML Parser - A tool for parsing USPTO patent grant XML files.

This package provides a modular system for parsing different versions of USPTO
patent grant XML files, filtering for ASU-affiliated patents, and saving them
in a standardized JSON format.
"""

__version__ = "1.0.0"
__author__ = "USPTO-ASU Project"

from .asu_filter import belongs_to_asu
from .parser import PatentParser

__all__ = ["PatentParser", "belongs_to_asu"]
