"""
Command-line interface for USPTO patent application XML parser.

Provides a CLI for parsing bulk application XML files, filtering for ASU
affiliation, and saving output to JSON files.
"""

import argparse
import logging
import sys
from pathlib import Path

# Support running as script
if __name__ == "__main__" and __package__ is None:
    # Add parent directory to path
    import os

    sys.path.insert(
        0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
    )
    from app_xmlparser.parser import ApplicationParser
else:
    from .parser import ApplicationParser

# Version
__version__ = "1.0.0"


def setup_logging(verbose: bool = False, quiet: bool = False) -> None:
    """
    Set up logging configuration.

    Args:
        verbose: Enable verbose logging
        quiet: Suppress progress logging (only errors and summary)
    """
    if quiet:
        level = logging.ERROR
    elif verbose:
        level = logging.DEBUG
    else:
        level = logging.INFO

    logging.basicConfig(
        level=level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def parse_args() -> argparse.Namespace:
    """
    Parse command-line arguments.

    Returns:
        Parsed arguments
    """
    parser = argparse.ArgumentParser(
        description="Parse USPTO patent application XML files and filter for ASU affiliation",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Parse single file, save only ASU applications
  python -m app_xmlparser input.xml -o output_dir

  # Parse multiple files with error logging
  python -m app_xmlparser file1.xml file2.xml -o output_dir -e errors.log

  # Save all applications (ASU and non-ASU)
  python -m app_xmlparser input.xml -o output_dir --save-all

  # Verbose output
  python -m app_xmlparser input.xml -o output_dir -v

  # Quiet mode (only show summary)
  python -m app_xmlparser input.xml -o output_dir -q
        """,
    )

    parser.add_argument(
        "input_files",
        nargs="+",
        help="Input XML file(s) to parse",
    )

    parser.add_argument(
        "-o",
        "--output-dir",
        required=True,
        help="Output directory for parsed JSON files",
    )

    parser.add_argument(
        "-e",
        "--error-log",
        help="Error log file path (optional)",
    )

    parser.add_argument(
        "--save-non-asu",
        action="store_true",
        help="Save non-ASU applications in addition to ASU applications",
    )

    parser.add_argument(
        "--save-all",
        action="store_true",
        help="Save all applications (equivalent to --save-non-asu)",
    )

    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Enable verbose logging",
    )

    parser.add_argument(
        "-q",
        "--quiet",
        action="store_true",
        help="Quiet mode - suppress progress logging, only show summary",
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )

    return parser.parse_args()


def main() -> int:
    """
    Main entry point for the CLI.

    Returns:
        Exit code (0 for success, 1 for error)
    """
    args = parse_args()

    # Setup logging
    setup_logging(args.verbose, args.quiet)
    logger = logging.getLogger(__name__)

    logger.info(f"USPTO Application XML Parser v{__version__}")
    logger.info(f"Input files: {len(args.input_files)}")
    logger.info(f"Output directory: {args.output_dir}")

    # Validate input files
    for input_file in args.input_files:
        if not Path(input_file).exists():
            logger.error(f"Input file not found: {input_file}")
            return 1

    # Initialize parser
    try:
        parser = ApplicationParser(
            error_log_file=args.error_log,
            verbose=args.verbose,
        )
    except Exception as e:
        logger.error(f"Failed to initialize parser: {e}")
        return 1

    # Process each input file
    for input_file in args.input_files:
        try:
            logger.info(f"\nProcessing: {input_file}")
            parser.parse_file(
                input_file=input_file,
                output_dir=args.output_dir,
                save_non_asu=args.save_non_asu,
                save_all=args.save_all,
            )
        except Exception as e:
            logger.error(f"Error processing {input_file}: {e}", exc_info=True)
            continue

    # Print summary
    parser.print_summary()

    # Check for errors
    stats = parser.get_statistics()
    if stats["parse_errors"] > 0:
        logger.warning(f"\nCompleted with {stats['parse_errors']} parse errors")
        if args.error_log:
            logger.warning(f"See error log for details: {args.error_log}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
