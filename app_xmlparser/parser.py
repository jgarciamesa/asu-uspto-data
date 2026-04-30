"""
Main parser for USPTO patent application XML files.

Orchestrates parsing of bulk application XML files, detects versions,
applies ASU filtering, and saves output.
"""

import json
import logging
import os
import traceback
from pathlib import Path
from typing import Any, Dict, List, Optional

import xmltodict

from .asu_filter import ApplicationASUFilter
from .parsers.pap_parser import PAPParser
from .parsers.v4x_parser import V4xApplicationParser
from .version_detector import VersionDetector

logger = logging.getLogger(__name__)


class ApplicationParser:
    """
    Main parser for USPTO patent application XML files.

    Handles bulk application XML files, detects document versions,
    parses applications using appropriate version-specific parsers,
    applies ASU filtering, and saves output.
    """

    def __init__(self, error_log_file: Optional[str] = None, verbose: bool = False):
        """
        Initialize the application parser.

        Args:
            error_log_file: Path to error log file (optional)
            verbose: Enable verbose logging
        """
        self.error_log_file = error_log_file
        self.verbose = verbose
        self.error_logger = self._setup_error_logger()

        # Initialize parsers
        self.v4x_parser = V4xApplicationParser()
        self.pap_parser = PAPParser()
        self.version_detector = VersionDetector()
        self.asu_filter = ApplicationASUFilter()

        # Statistics
        self.stats = {
            "total_processed": 0,
            "asu_applications": 0,
            "non_asu_applications": 0,
            "parse_errors": 0,
            "version_unknown": 0,
            "non_application_documents": 0,
        }

    def _setup_error_logger(self) -> Optional[logging.Logger]:
        """Set up error logger for detailed error tracking."""
        if not self.error_log_file:
            return None

        error_logger = logging.getLogger("app_parser_errors")
        error_logger.setLevel(logging.ERROR)

        # Remove existing handlers
        error_logger.handlers = []

        # Add file handler
        handler = logging.FileHandler(self.error_log_file, mode="w")
        handler.setLevel(logging.ERROR)
        formatter = logging.Formatter(
            "%(asctime)s - %(levelname)s - %(message)s\n%(message)s\n"
        )
        handler.setFormatter(formatter)
        error_logger.addHandler(handler)

        return error_logger

    def parse_file(
        self,
        input_file: str,
        output_dir: str,
        save_non_asu: bool = False,
        save_all: bool = False,
    ) -> Dict[str, int]:
        """
        Parse a single application XML file.

        Args:
            input_file: Path to input XML file
            output_dir: Directory to save output JSON files
            save_non_asu: Save non-ASU applications
            save_all: Save all applications (ASU and non-ASU)

        Returns:
            Dictionary with processing statistics
        """
        logger.info(f"Processing file: {input_file}")

        # Create output directory
        Path(output_dir).mkdir(parents=True, exist_ok=True)

        # Read and split XML file
        try:
            with open(input_file, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()
        except Exception as e:
            logger.error(f"Error reading file {input_file}: {e}")
            if self.error_logger:
                self.error_logger.error(
                    f"File read error: {input_file}\n{traceback.format_exc()}"
                )
            return self.stats

        # Split into individual application documents
        documents = self._split_documents(content)
        logger.info(f"Found {len(documents)} documents in file")

        # Process each document
        for idx, doc_xml in enumerate(documents):
            self._process_document(doc_xml, output_dir, save_non_asu, save_all)

            if self.verbose and (idx + 1) % 100 == 0:
                logger.info(f"Processed {idx + 1}/{len(documents)} documents")

        return self.stats

    def _split_documents(self, content: str) -> List[str]:
        """
        Split bulk XML file into individual application documents.

        Args:
            content: XML file content

        Returns:
            List of individual document XML strings
        """
        documents = []

        # Split on various application root elements
        root_elements = [
            "us-patent-application",
            "patent-application-publication",
            "sequence-cwu",
        ]

        for root_element in root_elements:
            start_tag = f"<{root_element}"
            end_tag = f"</{root_element}>"

            pos = 0
            while True:
                start = content.find(start_tag, pos)
                if start == -1:
                    break

                end = content.find(end_tag, start)
                if end == -1:
                    break

                # Include DOCTYPE if present
                doc_start = start
                xml_decl_pos = content.rfind("<?xml", max(0, start - 500), start)
                if xml_decl_pos != -1:
                    doc_start = xml_decl_pos

                doctype_pos = content.rfind("<!DOCTYPE", doc_start, start)
                if doctype_pos != -1:
                    doc_start = doctype_pos

                doc_xml = content[doc_start : end + len(end_tag)]
                documents.append(doc_xml)

                pos = end + len(end_tag)

        return documents

    def _process_document(
        self,
        doc_xml: str,
        output_dir: str,
        save_non_asu: bool,
        save_all: bool,
    ) -> None:
        """
        Process a single application document.

        Args:
            doc_xml: XML string for the document
            output_dir: Output directory
            save_non_asu: Save non-ASU applications
            save_all: Save all applications
        """
        self.stats["total_processed"] += 1

        try:
            # Parse XML to dict
            xml_dict = xmltodict.parse(doc_xml, encoding="utf-8")

            # Detect version and document type
            detection = self.version_detector.detect_version(xml_dict)

            if self.verbose:
                logger.debug(
                    f"Document type: {detection['document_type']}, "
                    f"Version: {detection['version']}"
                )

            # Handle non-application documents
            if not detection["is_application"]:
                self.stats["non_application_documents"] += 1
                if self.verbose:
                    logger.debug(
                        f"Skipping non-application document: {detection['document_type']}"
                    )
                return

            # Parse based on version family
            parsed_data = None
            version_family = detection["version_family"]

            if version_family == "v4x":
                parsed_data = self.v4x_parser.parse(xml_dict)
            elif version_family == "pap":
                parsed_data = self.pap_parser.parse(xml_dict)
            else:
                # Unknown version
                self.stats["version_unknown"] += 1
                logger.warning(
                    f"Unknown application version: {detection['version']} "
                    f"(type: {detection['document_type']})"
                )
                if self.error_logger:
                    self.error_logger.error(
                        f"Unknown version: {detection['version']}\n"
                        f"Document type: {detection['document_type']}\n"
                        f"XML preview: {doc_xml[:500]}"
                    )
                return

            if not parsed_data:
                raise ValueError("Parser returned no data")

            # Add version metadata
            parsed_data["version_info"] = detection

            # Check ASU affiliation
            is_asu = self.asu_filter.has_asu_affiliation(parsed_data)

            if is_asu:
                self.stats["asu_applications"] += 1
            else:
                self.stats["non_asu_applications"] += 1

            # Determine if we should save this application
            should_save = False
            if save_all:
                should_save = True
            elif is_asu:
                should_save = True
            elif save_non_asu:
                should_save = True

            if should_save:
                self._save_application(parsed_data, output_dir, is_asu)

        except Exception as e:
            self.stats["parse_errors"] += 1
            logger.error(f"Error parsing document: {e}")
            if self.error_logger:
                self.error_logger.error(
                    f"Parse error: {e}\n{traceback.format_exc()}\n"
                    f"XML preview: {doc_xml[:1000]}"
                )

    def _save_application(
        self, parsed_data: Dict[str, Any], output_dir: str, is_asu: bool
    ) -> None:
        """
        Save parsed application data to JSON file.

        Args:
            parsed_data: Parsed application data
            output_dir: Output directory
            is_asu: Whether application has ASU affiliation
        """
        try:
            # Get publication info for card format: {country}-{docnumber}-{kind}.json
            pub_info = parsed_data.get("publication_info", {})
            app_info = parsed_data.get("application_info", {})

            # Prefer publication info if available, otherwise use application info
            country = pub_info.get("country") or app_info.get("country", "US")
            doc_number = pub_info.get("publication_number") or app_info.get(
                "application_number", ""
            )
            kind_code = pub_info.get("kind_code", "")

            # Clean components for filename (remove spaces, special chars)
            safe_country = "".join(c for c in country if c.isalnum())
            safe_doc_number = "".join(
                c for c in doc_number if c.isalnum() or c in ["-", "_"]
            )
            safe_doc_number = safe_doc_number.replace("/", "_").replace("\\", "_")
            safe_kind = "".join(c for c in kind_code if c.isalnum())

            # Use fallback if doc_number is missing
            if not safe_doc_number:
                safe_doc_number = f"app_{self.stats['total_processed']}"

            # Create filename in card format
            filename = f"{safe_country}-{safe_doc_number}-{safe_kind}.json"
            output_path = os.path.join(output_dir, filename)

            # Save to JSON
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(parsed_data, f, indent=2, ensure_ascii=False)

            if self.verbose:
                logger.debug(f"Saved application to {output_path}")

        except Exception as e:
            logger.error(f"Error saving application: {e}")
            if self.error_logger:
                self.error_logger.error(
                    f"Save error: {e}\n{traceback.format_exc()}\n"
                    f"Application data: {parsed_data.get('application_info', {})}"
                )

    def get_statistics(self) -> Dict[str, int]:
        """
        Get processing statistics.

        Returns:
            Dictionary with statistics
        """
        return self.stats.copy()

    def print_summary(self) -> None:
        """Print processing summary."""
        print("\n" + "=" * 60)
        print("Application Parser Summary")
        print("=" * 60)
        print(f"Total documents processed: {self.stats['total_processed']}")
        print(f"ASU applications: {self.stats['asu_applications']}")
        print(f"Non-ASU applications: {self.stats['non_asu_applications']}")
        print(f"Parse errors: {self.stats['parse_errors']}")
        print(f"Version unknown: {self.stats['version_unknown']}")
        print(f"Non-application documents: {self.stats['non_application_documents']}")
        print("=" * 60)

        if self.error_log_file:
            print(f"\nDetailed errors logged to: {self.error_log_file}")
