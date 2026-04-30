"""Entry point for running ptgr-xmlparser as a module.

This allows the tool to be run with:
    python -m ptgr-xmlparser [args]
"""

from .cli import main

if __name__ == "__main__":
    main()
