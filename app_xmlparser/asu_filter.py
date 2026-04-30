"""ASU Filter - Identifies Arizona State University patent applications.

This module provides filtering functionality to identify patent applications
that belong to Arizona State University based on assignee, applicant, and
inventor information.

Note: This module reuses the ASU filtering logic from the PTGR parser.
"""

from typing import Any, Dict, List

# Import the ASU filter function from ptgr_xmlparser
# Handle both direct execution and module execution paths
try:
    from ptgr_xmlparser.asu_filter import belongs_to_asu
except ModuleNotFoundError:
    # When run as python -m src.app_xmlparser.cli
    from ptgr_xmlparser.asu_filter import belongs_to_asu


class ApplicationASUFilter:
    """Filter for identifying ASU-affiliated patent applications."""

    def __init__(self, threshold: int = 85):
        """
        Initialize the ASU filter.

        Args:
            threshold: Fuzzy matching threshold (0-100)
        """
        self.threshold = threshold

    def has_asu_affiliation(self, parsed_data: Dict[str, Any]) -> bool:
        """
        Check if a parsed application has ASU affiliation.

        Args:
            parsed_data: Parsed application data dictionary

        Returns:
            True if the application has ASU affiliation, False otherwise
        """
        # Extract full assignee details (with addresses for disambiguation)
        assignees = parsed_data.get("assignees", [])
        if not isinstance(assignees, list):
            assignees = []

        # Extract full applicant details (with addresses for disambiguation)
        applicants = parsed_data.get("applicants", [])
        if not isinstance(applicants, list):
            applicants = []

        # Extract full inventor details
        inventors = parsed_data.get("inventors", [])
        if not isinstance(inventors, list):
            inventors = []

        # Use the belongs_to_asu function from ptgr_xmlparser
        # It now accepts dicts with 'name' and 'address' fields
        return belongs_to_asu(
            assignees=assignees,
            applicants=applicants,
            inventors=inventors,
            threshold=self.threshold,
        )


__all__ = ["ApplicationASUFilter"]
