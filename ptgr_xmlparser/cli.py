"""Command-Line Interface for PTGR XML Parser.

This module provides a command-line interface for parsing USPTO patent grant
XML files, filtering for ASU patents, and saving them in standardized JSON format.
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
    from ptgr_xmlparser.parser import PatentParser
else:
    from .parser import PatentParser


def setup_logging(verbose: bool = False, quiet: bool = False) -> None:
    """Setup logging configuration.

    Args:
        verbose: Enable verbose (DEBUG) logging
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


def main():
    """Main entry point for the CLI."""
    parser = argparse.ArgumentParser(
        description="Parse USPTO patent grant XML files and filter for ASU patents.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Parse a bulk XML file and save ASU patents to output/
  %(prog)s input.xml -o output/

  # Parse with error logging
  %(prog)s input.xml -o output/ --error-log errors.log

  # Verbose output
  %(prog)s input.xml -o output/ -v

  # Quiet mode (only show summary)
  %(prog)s input.xml -o output/ -q

  # Specify custom output directory
  %(prog)s input.xml -o /path/to/output --error-log errors.log
        """,
    )

    parser.add_argument(
        "input",
        type=str,
        help="Input XML file containing patent grant data",
    )

    parser.add_argument(
        "-o",
        "--output",
        type=str,
        required=True,
        help="Output directory for individual ASU patent JSON files",
    )

    parser.add_argument(
        "--error-log",
        "-e",
        type=str,
        default=None,
        help="Path to error log file (optional)",
    )

    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable verbose output",
    )

    parser.add_argument(
        "--quiet",
        "-q",
        action="store_true",
        help="Quiet mode - suppress progress logging, only show summary",
    )

    parser.add_argument(
        "--version",
        action="version",
        version="%(prog)s 1.0.2",
    )

    args = parser.parse_args()

    # Setup logging
    setup_logging(args.verbose, args.quiet)
    logger = logging.getLogger(__name__)

    # Validate input file exists
    input_path = Path(args.input)
    if not input_path.exists():
        logger.error(f"Input file does not exist: {args.input}")
        sys.exit(1)

    if not input_path.is_file():
        logger.error(f"Input path is not a file: {args.input}")
        sys.exit(1)

    # Create output directory if it doesn't exist
    output_path = Path(args.output)
    try:
        output_path.mkdir(parents=True, exist_ok=True)
    except Exception as e:
        logger.error(f"Failed to create output directory: {e}")
        sys.exit(1)

    # Check if output directory already has files
    existing_files = list(output_path.glob("*.json"))
    if existing_files:
        logger.warning(
            f"Output directory contains {len(existing_files)} existing JSON files. "
            "They will not be overwritten unless they have the same patent number."
        )

    # Initialize parser
    logger.info("Initializing patent parser...")
    patent_parser = PatentParser(output_dir=args.output)

    # Parse the bulk file
    try:
        logger.info(f"Processing: {args.input}")
        stats = patent_parser.parse_bulk_file(args.input, args.error_log)

        # Print summary
        print("\n" + "=" * 70)
        print(f"PARSING SUMMARY - {args.input}")
        print("=" * 70)
        print(f"Total patents processed:    {stats['total_processed']:>10,}")
        print(f"ASU patents found:          {stats['asu_patents']:>10,}")
        print(f"Non-ASU patents (skipped):  {stats['non_asu_patents']:>10,}")
        print(f"Non-patent documents:       {stats['non_patent_documents']:>10,}")
        print(f"Parse errors:               {stats['parse_errors']:>10,}")
        print(f"Unknown version:            {stats['version_unknown']:>10,}")
        print("=" * 70)

        if stats["asu_patents"] > 0:
            print(f"\nASU patents saved to: {args.output}")

        if stats["parse_errors"] > 0:
            print(f"\nWarning: {stats['parse_errors']} errors occurred during parsing.")
            if args.error_log:
                print(f"Check error log: {args.error_log}")
            else:
                print("Use --error-log to save error details to a file.")

        # Exit with appropriate code
        if stats["parse_errors"] > 0:
            sys.exit(2)  # Partial success
        elif stats["asu_patents"] == 0:
            logger.warning("No ASU patents found in input file")
            sys.exit(0)  # Success but no results
        else:
            sys.exit(0)  # Success

    except KeyboardInterrupt:
        logger.info("\nInterrupted by user")
        sys.exit(130)
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
