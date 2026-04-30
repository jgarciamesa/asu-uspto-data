"""XML Version Detector - Identifies the version of USPTO patent grant XML files.

This module analyzes XML content to determine which DTD version or schema
is being used, allowing the appropriate parser to be selected.
"""

import re
from typing import Any, Dict, Optional

import xmltodict


class VersionDetector:
    """Detects the version of USPTO patent grant XML files."""

    # Version patterns and their identifiers
    VERSION_PATTERNS = {
        "ST32-2.4": r"ST\.32.*V2\.4",
        "ST32-2.5": r"ST\.32.*V2\.5",
        "v4.0": r"v4\.?0",
        "v4.1": r"v4\.?1",
        "v4.2": r"v4\.?2",
        "v4.3": r"v4\.?3",
        "v4.4": r"v4\.?4",
        "v4.5": r"v4\.?5",
        "v4.6": r"v4\.?6",
        "v4.7": r"v4\.?7",
    }

    @staticmethod
    def detect_version(xml_content: str) -> Optional[str]:
        """Detect the version of a patent XML document.

        Args:
            xml_content: Raw XML content as string

        Returns:
            Version identifier string (e.g., "v4.0", "ST32-2.5") or None if unknown
        """
        # Check if this is a sequence listing or other non-patent document
        if VersionDetector._is_non_patent_document(xml_content):
            return None

        # Try to parse as dict first to check structured attributes
        try:
            data = xmltodict.parse(xml_content)

            # Check for us-patent-grant format (v4.x)
            if "us-patent-grant" in data:
                dtd_version = data["us-patent-grant"].get("@dtd-version", "")
                if dtd_version:
                    # Extract version from dtd-version attribute
                    for (
                        version_key,
                        pattern,
                    ) in VersionDetector.VERSION_PATTERNS.items():
                        if re.search(pattern, dtd_version, re.IGNORECASE):
                            return version_key

                    # Try direct extraction (e.g., "v40 2004-12-02" -> "v4.0")
                    match = re.search(r"v(\d)\.?(\d)", dtd_version, re.IGNORECASE)
                    if match:
                        return f"v{match.group(1)}.{match.group(2)}"

            # Check for PATDOC format (ST32)
            elif "PATDOC" in data:
                dtd_attr = data["PATDOC"].get("@DTD", "")
                if dtd_attr:
                    if "2.5" in dtd_attr or "25" in dtd_attr:
                        return "ST32-2.5"
                    elif "2.4" in dtd_attr or "24" in dtd_attr:
                        return "ST32-2.4"

                # Check STATUS attribute which sometimes contains version info
                status = data["PATDOC"].get("@STATUS", "")
                if status:
                    if "2.5" in status:
                        return "ST32-2.5"
                    elif "2.4" in status:
                        return "ST32-2.4"

                # Default to 2.5 for PATDOC format
                return "ST32-2.5"

        except Exception:
            # If parsing fails, fall back to regex on raw content
            pass

        # Fallback: Search raw XML content for version indicators
        # Check for DOCTYPE declarations
        doctype_match = re.search(
            r'<!DOCTYPE\s+\w+\s+PUBLIC\s+"([^"]+)"',
            xml_content,
            re.IGNORECASE | re.MULTILINE,
        )
        if doctype_match:
            doctype_string = doctype_match.group(1)
            for version_key, pattern in VersionDetector.VERSION_PATTERNS.items():
                if re.search(pattern, doctype_string, re.IGNORECASE):
                    return version_key

        # Check for root element with dtd-version attribute
        root_match = re.search(
            r'<us-patent-grant[^>]*dtd-version="([^"]+)"', xml_content, re.IGNORECASE
        )
        if root_match:
            dtd_version = root_match.group(1)
            for version_key, pattern in VersionDetector.VERSION_PATTERNS.items():
                if re.search(pattern, dtd_version, re.IGNORECASE):
                    return version_key

        # Check for PATDOC root element
        if re.search(r"<PATDOC", xml_content, re.IGNORECASE):
            patdoc_match = re.search(
                r'<PATDOC[^>]*DTD="([^"]+)"', xml_content, re.IGNORECASE
            )
            if patdoc_match:
                dtd_value = patdoc_match.group(1)
                if "2.5" in dtd_value or "25" in dtd_value:
                    return "ST32-2.5"
                elif "2.4" in dtd_value or "24" in dtd_value:
                    return "ST32-2.4"
            # Default for PATDOC
            return "ST32-2.5"

        # If we found us-patent-grant but no specific version, try to infer
        if re.search(r"<us-patent-grant", xml_content, re.IGNORECASE):
            # Look for version-specific elements to help identify
            if re.search(r"<classifications-cpc", xml_content):
                # CPC classifications were added in v4.3
                return "v4.7"  # Use latest as default
            else:
                return "v4.0"  # Use earliest v4 as default

        return None

    @staticmethod
    def get_parser_family(version: Optional[str]) -> str:
        """Get the parser family for a given version.

        Args:
            version: Version string (e.g., "v4.0", "ST32-2.5")

        Returns:
            Parser family identifier ("st32" or "v4x")
        """
        if version and version.startswith("ST32"):
            return "st32"
        elif version and version.startswith("v"):
            return "v4x"
        else:
            return "unknown"

    @staticmethod
    def normalize_version(version: Optional[str]) -> str:
        """Normalize version string for consistent use.

        Args:
            version: Raw version string

        Returns:
            Normalized version string
        """
        if not version:
            return "unknown"

        # Normalize v4.x versions
        match = re.match(r"v(\d)\.?(\d)", version, re.IGNORECASE)
        if match:
            return f"v{match.group(1)}.{match.group(2)}"

        # Normalize ST32 versions
        if "st32" in version.lower():
            if "2.5" in version or "25" in version:
                return "ST32-2.5"
            elif "2.4" in version or "24" in version:
                return "ST32-2.4"

        return version

    @staticmethod
    def _is_non_patent_document(xml_content: str) -> bool:
        """Check if the XML content is a non-patent document.

        This includes sequence listings, corrections, or other supplemental documents
        that are not patent grants themselves.

        Args:
            xml_content: Raw XML content as string

        Returns:
            True if this is a non-patent document, False otherwise
        """
        # Check for sequence listings (most common non-patent document in bulk files)
        if re.search(r"<sequence-cwu", xml_content, re.IGNORECASE):
            return True

        # Check for sequence listing DTD
        if re.search(r"us-sequence-listing", xml_content, re.IGNORECASE):
            return True

        # Check for correction documents
        if re.search(r"<correction", xml_content, re.IGNORECASE):
            return True

        # Check if document is too small to be a valid patent (likely a separator/fragment)
        # Valid patents are typically at least 2KB
        if len(xml_content.strip()) < 2000:
            # But check if it has a patent root element
            if not re.search(r"<(us-patent-grant|PATDOC)", xml_content, re.IGNORECASE):
                return True

        return False
