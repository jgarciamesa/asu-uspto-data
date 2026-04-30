"""XML Version Detector - Identifies the version of USPTO patent application XML files.

This module analyzes XML content to determine which DTD version or schema
is being used, allowing the appropriate parser to be selected.
"""

import re
from typing import Optional

import xmltodict


class VersionDetector:
    """Detects the version of USPTO patent application XML files."""

    # Version patterns and their identifiers
    VERSION_PATTERNS = {
        # v4.x application formats
        "v4.0": r"v4\.?0",
        "v4.1": r"v4\.?1",
        "v4.2": r"v4\.?2",
        "v4.3": r"v4\.?3",
        "v4.4": r"v4\.?4",
        "v4.5": r"v4\.?5",
        "v4.6": r"v4\.?6",
        # PAP (Patent Application Publication) formats
        "pap-v14": r"pap.*v1\.?4",
        "pap-v15": r"pap.*v1\.?5",
        "pap-v16": r"pap.*v1\.?6",
    }

    @staticmethod
    def detect_version(xml_dict: dict) -> dict:
        """Detect the version and type of a patent application XML document.

        Args:
            xml_dict: Parsed XML as dictionary (from xmltodict)

        Returns:
            Dictionary with version info: {
                'version': str,
                'version_family': str,
                'document_type': str,
                'is_application': bool
            }
        """
        # Check for us-patent-application format (v4.x)
        if "us-patent-application" in xml_dict:
            dtd_version = xml_dict["us-patent-application"].get("@dtd-version", "")
            version = None

            if dtd_version:
                # Extract version from dtd-version attribute
                for version_key, pattern in VersionDetector.VERSION_PATTERNS.items():
                    if re.search(pattern, dtd_version, re.IGNORECASE):
                        version = version_key
                        break

                # Try direct extraction if no match (e.g., "v40 2004-12-02" -> "v4.0")
                if not version:
                    match = re.search(r"v(\d)\.?(\d)", dtd_version, re.IGNORECASE)
                    if match:
                        version = f"v{match.group(1)}.{match.group(2)}"

            # Default to v4.0 if no version found
            if not version:
                version = "v4.0"

            return {
                "version": version,
                "version_family": "v4x",
                "document_type": "us-patent-application",
                "is_application": True,
            }

        # Check for patent-application-publication format (PAP)
        elif "patent-application-publication" in xml_dict:
            # PAP version typically in DOCTYPE, default to v16
            version = "pap-v16"

            return {
                "version": version,
                "version_family": "pap",
                "document_type": "patent-application-publication",
                "is_application": True,
            }

        # Check for sequence listings
        elif "sequence-cwu" in xml_dict:
            return {
                "version": None,
                "version_family": None,
                "document_type": "sequence-listing",
                "is_application": False,
            }

        # Unknown document type
        else:
            return {
                "version": None,
                "version_family": None,
                "document_type": "unknown",
                "is_application": False,
            }

    @staticmethod
    def detect_version_from_string(xml_content: str) -> Optional[str]:
        """Detect the version of a patent application XML document from string.

        Args:
            xml_content: Raw XML content as string

        Returns:
            Version identifier string (e.g., "v4.0", "pap-v16") or None if unknown
        """
        # Check if this is a non-application document (sequence listing, etc.)
        if VersionDetector._is_non_application_document(xml_content):
            return None

        # Try to parse as dict first to check structured attributes
        try:
            data = xmltodict.parse(xml_content)
            result = VersionDetector.detect_version(data)
            return result["version"]

        except Exception:
            # If parsing fails, fall back to regex on raw content
            pass

        # Try to parse as dict first to check structured attributes
        try:
            data = xmltodict.parse(xml_content)

            # Check for us-patent-application format (v4.x)
            if "us-patent-application" in data:
                dtd_version = data["us-patent-application"].get("@dtd-version", "")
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

            # Check for patent-application-publication format (PAP)
            elif "patent-application-publication" in data:
                # PAP format typically doesn't have version in attributes
                # Check DOCTYPE for version
                pass

        except Exception:
            # If parsing fails, fall back to regex on raw content
            pass

        # Fallback: Search raw XML content for version indicators
        # Check for DOCTYPE declarations
        doctype_match = re.search(
            r'<!DOCTYPE\s+\w+\s+SYSTEM\s+"([^"]+)"',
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
            r'<us-patent-application[^>]*dtd-version="([^"]+)"',
            xml_content,
            re.IGNORECASE,
        )
        if root_match:
            dtd_version = root_match.group(1)
            for version_key, pattern in VersionDetector.VERSION_PATTERNS.items():
                if re.search(pattern, dtd_version, re.IGNORECASE):
                    return version_key

        # Check for patent-application-publication root element
        if re.search(r"<patent-application-publication", xml_content, re.IGNORECASE):
            # Try to determine PAP version from DOCTYPE
            if "pap-v16" in xml_content.lower() or "2002-01-01" in xml_content:
                return "pap-v16"
            elif "pap-v15" in xml_content.lower() or "2001-01-31" in xml_content:
                return "pap-v15"
            elif "pap-v14" in xml_content.lower() or "2000-11-01" in xml_content:
                return "pap-v14"
            # Default to v16 if we can't determine
            return "pap-v16"

        # If we found us-patent-application but no specific version, try to infer
        if re.search(r"<us-patent-application", xml_content, re.IGNORECASE):
            # Look for version-specific elements to help identify
            if re.search(r"<classifications-cpc", xml_content):
                # CPC classifications were added in later versions
                return "v4.6"  # Use latest as default
            else:
                return "v4.0"  # Use earliest v4 as default

        return None

    @staticmethod
    def get_parser_family(version: Optional[str]) -> str:
        """Get the parser family for a given version.

        Args:
            version: Version string (e.g., "v4.0", "pap-v16")

        Returns:
            Parser family identifier ("pap" or "v4x")
        """
        if version and version.startswith("pap"):
            return "pap"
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

        # Normalize PAP versions
        if "pap" in version.lower():
            pap_match = re.search(r"v?1[\.:]?([456])", version, re.IGNORECASE)
            if pap_match:
                return f"pap-v1{pap_match.group(1)}"

        return version

    @staticmethod
    def _is_non_application_document(xml_content: str) -> bool:
        """Check if the XML content is a non-application document.

        This includes sequence listings, corrections, or other supplemental documents
        that are not patent applications themselves.

        Args:
            xml_content: Raw XML content as string

        Returns:
            True if this is a non-application document, False otherwise
        """
        # Check for sequence listings (most common non-application document in bulk files)
        if re.search(r"<sequence-cwu", xml_content, re.IGNORECASE):
            return True

        # Check for sequence listing DTD
        if re.search(r"us-sequence-listing", xml_content, re.IGNORECASE):
            return True

        # Check for correction documents
        if re.search(r"<correction", xml_content, re.IGNORECASE):
            return True

        # Check if document is too small to be a valid application (likely a separator/fragment)
        # Valid applications are typically at least 2KB
        if len(xml_content.strip()) < 2000:
            # But check if it has an application root element
            if not re.search(
                r"<(us-patent-application|patent-application-publication)",
                xml_content,
                re.IGNORECASE,
            ):
                return True

        return False
