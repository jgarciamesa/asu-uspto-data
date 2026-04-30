"""Base Application Parser - Provides utilities for version-specific application parsers.

This module provides a base class with helper methods for parsing patent application XML.
Version-specific parsers inherit from this class to access common parsing utilities.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional


class BaseApplicationParser(ABC):
    """Base class for patent application XML parsers.

    Provides common helper methods for extracting and formatting data from XML.
    Subclasses must implement the parse() method.
    """

    def __init__(self):
        """Initialize the parser."""
        pass

    @abstractmethod
    def parse(self, xml_dict: Dict[str, Any]) -> Dict[str, Any]:
        """Parse the XML data and return standardized application information.

        Args:
            xml_dict: Dictionary representation of parsed XML (from xmltodict)

        Returns:
            Dictionary containing standardized application data
        """
        pass

    # Helper methods for parsing

    def _ensure_dict(self, data: Any) -> Dict[str, Any]:
        """Ensure data is a dictionary.

        Args:
            data: Input data

        Returns:
            Dictionary (empty dict if data is None or not a dict)
        """
        if data is None:
            return {}
        if isinstance(data, dict):
            return data
        return {}

    def _ensure_list(self, data: Any) -> List[Any]:
        """Ensure data is a list.

        Args:
            data: Input data

        Returns:
            List (empty list if None, single-item list if not already a list)
        """
        if data is None:
            return []
        if isinstance(data, list):
            return data
        return [data]

    def _extract_text(self, data: Any) -> str:
        """Extract text from various data types.

        Args:
            data: Input data (can be string, dict, or other)

        Returns:
            Extracted text string
        """
        if data is None:
            return ""
        if isinstance(data, str):
            return data.strip()
        if isinstance(data, dict):
            # Try common text keys
            for key in ["#text", "text", "$"]:
                if key in data:
                    return str(data[key]).strip()
            # If dict has only one value, return it
            if len(data) == 1:
                return str(list(data.values())[0]).strip()
        return str(data).strip()

    def _format_date(self, date_str: str) -> str:
        """Format date string to YYYY-MM-DD format.

        Args:
            date_str: Date string (typically YYYYMMDD)

        Returns:
            Formatted date string (YYYY-MM-DD) or original if parsing fails
        """
        if not date_str:
            return ""

        date_str = date_str.strip()

        # Handle YYYYMMDD format
        if len(date_str) == 8 and date_str.isdigit():
            return f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:8]}"

        # Return as-is if already formatted or unrecognized
        return date_str

    def _safe_get_nested(
        self, data: Dict[str, Any], *keys: str, default: Any = None
    ) -> Any:
        """Safely get nested dictionary values.

        Args:
            data: Dictionary to search
            *keys: Sequence of keys to traverse
            default: Default value if key path doesn't exist

        Returns:
            Value at the key path or default
        """
        current = data
        for key in keys:
            if isinstance(current, dict):
                current = current.get(key)
                if current is None:
                    return default
            else:
                return default
        return current

    def _extract_name_from_dict(self, name_dict: Dict[str, Any]) -> str:
        """Extract formatted name from name dictionary.

        Handles various name formats (given-name, family-name, etc.)

        Args:
            name_dict: Dictionary containing name fields

        Returns:
            Formatted name string
        """
        if not name_dict:
            return ""

        # Try common name field combinations
        given = self._extract_text(name_dict.get("given-name", ""))
        middle = self._extract_text(name_dict.get("middle-name", ""))
        family = self._extract_text(name_dict.get("family-name", ""))

        parts = []
        if given:
            parts.append(given)
        if middle:
            parts.append(middle)
        if family:
            parts.append(family)

        if parts:
            return " ".join(parts)

        # Try alternative formats
        first = self._extract_text(name_dict.get("first-name", ""))
        last = self._extract_text(name_dict.get("last-name", ""))

        if first or last:
            return " ".join(p for p in [first, last] if p)

        # Try full name field
        full_name = self._extract_text(name_dict.get("name", ""))
        if full_name:
            return full_name

        return ""

    def _extract_address_from_dict(
        self, address_dict: Dict[str, Any]
    ) -> Dict[str, str]:
        """Extract address information from address dictionary.

        Args:
            address_dict: Dictionary containing address fields

        Returns:
            Dictionary with standardized address fields
        """
        if not address_dict:
            return {}

        return {
            "street": self._extract_text(address_dict.get("address-1", "")),
            "street2": self._extract_text(address_dict.get("address-2", "")),
            "city": self._extract_text(address_dict.get("city", "")),
            "state": self._extract_text(address_dict.get("state", "")),
            "postcode": self._extract_text(
                address_dict.get("postcode", address_dict.get("postalcode", ""))
            ),
            "country": self._extract_text(
                address_dict.get("country", address_dict.get("country-code", ""))
            ),
        }
