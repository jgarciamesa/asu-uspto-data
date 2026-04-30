"""Patent Parser - Main orchestrator for parsing USPTO patent grant XML files.

This module provides the main PatentParser class that coordinates version detection,
parsing with appropriate version-specific parsers, ASU filtering, and output generation.
"""

import json
import logging
import os
from typing import Any, Dict, List, Optional, Tuple

import xmltodict

from .asu_filter import belongs_to_asu
from .parsers import ST32Parser, V4xParser
from .version_detector import VersionDetector

logger = logging.getLogger(__name__)


class PatentParser:
    """Main patent parser that orchestrates the parsing process."""

    def __init__(self, output_dir: str = "output"):
        """Initialize the patent parser.

        Args:
            output_dir: Directory where parsed JSON files will be saved
        """
        self.output_dir = output_dir
        self.version_detector = VersionDetector()
        self.stats = {
            "total_processed": 0,
            "asu_patents": 0,
            "non_asu_patents": 0,
            "parse_errors": 0,
            "version_unknown": 0,
            "non_patent_documents": 0,
        }

        # Create output directory if it doesn't exist
        os.makedirs(output_dir, exist_ok=True)

    def parse_bulk_file(
        self, input_file: str, error_log_file: Optional[str] = None
    ) -> Dict[str, int]:
        """Parse a bulk XML file containing multiple patent documents.

        Args:
            input_file: Path to input XML file
            error_log_file: Path to error log file (optional)

        Returns:
            Dictionary with parsing statistics
        """
        logger.info(f"Starting to parse bulk file: {input_file}")

        # Reset statistics
        self.stats = {
            "total_processed": 0,
            "asu_patents": 0,
            "non_asu_patents": 0,
            "parse_errors": 0,
            "version_unknown": 0,
            "non_patent_documents": 0,
        }

        # Open error log if specified
        error_log = None
        if error_log_file:
            error_log = open(error_log_file, "a", encoding="utf-8")

        try:
            # Read and split file by <?xml tags
            patents = self._split_bulk_file(input_file)
            logger.info(f"Found {len(patents)} patent documents in file")

            # Process each patent
            for idx, patent_xml in enumerate(patents, 1):
                if idx % 100 == 0:
                    logger.info(f"Processed {idx}/{len(patents)} patents...")

                self.stats["total_processed"] += 1

                try:
                    # Parse and filter patent
                    success = self.parse_single_patent(patent_xml)

                    if success:
                        self.stats["asu_patents"] += 1
                    else:
                        self.stats["non_asu_patents"] += 1

                except Exception as e:
                    self.stats["parse_errors"] += 1
                    error_msg = f"Error parsing patent {idx}: {str(e)}\n"
                    logger.error(error_msg, exc_info=True)

                    if error_log:
                        import traceback

                        error_log.write(error_msg)
                        error_log.write(f"Traceback:\n{traceback.format_exc()}\n")
                        # Optionally write the problematic XML
                        error_log.write(f"XML snippet: {patent_xml[:500]}...\n\n")

        finally:
            if error_log:
                error_log.close()

        logger.info(f"Parsing complete. Statistics: {self.stats}")
        return self.stats

    def parse_single_patent(self, xml_content: str) -> bool:
        """Parse a single patent XML document.

        Args:
            xml_content: XML content as string

        Returns:
            True if patent belongs to ASU and was saved, False otherwise
        """
        # Check if this is a non-patent document (sequence listing, etc.)
        if self.version_detector._is_non_patent_document(xml_content):
            self.stats["non_patent_documents"] += 1
            logger.debug("Skipping non-patent document (e.g., sequence listing)")
            return False

        # Detect version
        version = self.version_detector.detect_version(xml_content)

        if not version:
            logger.warning("Could not detect XML version for patent document")
            self.stats["version_unknown"] += 1
            return False

        # Parse XML to dictionary
        try:
            xml_data = xmltodict.parse(xml_content)
        except Exception as e:
            logger.error(f"Failed to parse XML: {e}")
            raise

        # Get appropriate parser
        parser = self._get_parser(version, xml_data)

        if not parser:
            logger.error(f"No parser available for version: {version}")
            return False

        # Parse patent data
        try:
            parsed_data = parser.parse()
        except Exception as e:
            logger.error(f"Parser failed for version {version}: {e}", exc_info=True)
            raise

        # Check if patent belongs to ASU
        assignees = parser.extract_assignees()
        applicants = parser.extract_applicants()
        inventors = parser.extract_inventor_names()

        if not belongs_to_asu(assignees, applicants, inventors):
            # Not an ASU patent, skip silently
            return False

        # Save ASU patent to individual JSON file
        self._save_patent(parsed_data)

        return True

    def _split_bulk_file(self, input_file: str) -> List[str]:
        """Split a bulk XML file into individual patent documents.

        Args:
            input_file: Path to input XML file

        Returns:
            List of individual patent XML strings
        """
        patents = []
        current_patent = ""
        first = True

        with open(input_file, "r", encoding="utf-8") as f:
            for line in f:
                if "<?xml" in line:
                    if first:
                        first = False
                        current_patent = line
                    else:
                        # Save previous patent
                        if current_patent.strip():
                            patents.append(current_patent)
                        # Start new patent
                        current_patent = line
                else:
                    current_patent += line

        # Don't forget the last patent
        if current_patent.strip():
            patents.append(current_patent)

        return patents

    def _get_parser(self, version: str, xml_data: Dict[str, Any]) -> Optional[object]:
        """Get the appropriate parser for the detected version.

        Args:
            version: Version identifier
            xml_data: Parsed XML data dictionary

        Returns:
            Parser instance or None
        """
        parser_family = self.version_detector.get_parser_family(version)

        if parser_family == "st32":
            return ST32Parser(xml_data)
        elif parser_family == "v4x":
            return V4xParser(xml_data)
        else:
            logger.warning(f"Unknown parser family for version: {version}")
            return None

    def _save_patent(self, patent_data: Dict[str, Any]) -> None:
        """Save patent data to individual JSON file.

        Args:
            patent_data: Parsed and normalized patent data
        """
        # Get patent info for filename in card format: {country}-{docnumber}-{kind}.json
        patent_info = patent_data.get("patent_info", {})
        country = patent_info.get("country", "US")
        doc_number = patent_info.get("patent_number", "UNKNOWN")
        kind_code = patent_info.get("kind_code", "")

        # Clean components for filename (remove spaces, special chars)
        safe_country = "".join(c for c in country if c.isalnum())
        safe_doc_number = "".join(
            c for c in doc_number if c.isalnum() or c in ["-", "_"]
        )
        safe_kind = "".join(c for c in kind_code if c.isalnum())

        # Use fallback if doc_number is missing
        if not safe_doc_number:
            safe_doc_number = f"patent_{id(patent_data)}"

        # Create filename in card format
        filename = f"{safe_country}-{safe_doc_number}-{safe_kind}.json"
        filepath = os.path.join(self.output_dir, filename)

        # Save to JSON file
        try:
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(patent_data, f, indent=2, ensure_ascii=False)
            logger.debug(f"Saved patent to {filepath}")
        except Exception as e:
            logger.error(f"Failed to save patent {doc_number}: {e}")
            raise

    def get_statistics(self) -> Dict[str, int]:
        """Get parsing statistics.

        Returns:
            Dictionary with statistics
        """
        return self.stats.copy()

    def reset_statistics(self) -> None:
        """Reset parsing statistics."""
        self.stats = {
            "total_processed": 0,
            "asu_patents": 0,
            "non_asu_patents": 0,
            "parse_errors": 0,
            "version_unknown": 0,
            "non_patent_documents": 0,
        }
