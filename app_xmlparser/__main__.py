"""
Entry point for running app_xmlparser as a module.

Allows running the application parser with:
    python -m app_xmlparser [args]
"""

from .cli import main

if __name__ == "__main__":
    exit(main())
