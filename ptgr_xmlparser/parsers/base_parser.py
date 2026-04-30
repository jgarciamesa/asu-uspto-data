"""Base Patent Parser - Abstract base class for version-specific patent parsers.

This module defines the interface that all version-specific parsers must implement,
ensuring consistent data extraction across different XML formats.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional


class BasePatentParser(ABC):
    """Abstract base class for patent XML parsers.

    All version-specific parsers should inherit from this class and implement
    the required methods to extract patent information in a standardized format.
    """

    def __init__(self, xml_data: Dict[str, Any]):
        """Initialize the parser with parsed XML data.

        Args:
            xml_data: Dictionary representation of parsed XML (from xmltodict)
        """
        self.xml_data = xml_data
        self.version = self._detect_version()

    @abstractmethod
    def _detect_version(self) -> str:
        """Detect the specific version of the XML format.

        Returns:
            Version string (e.g., "v4.0", "ST32-2.5")
        """
        pass

    @abstractmethod
    def parse(self) -> Dict[str, Any]:
        """Parse the XML data and return standardized patent information.

        Returns:
            Dictionary containing standardized patent data
        """
        pass

    @abstractmethod
    def extract_patent_info(self) -> Dict[str, Any]:
        """Extract basic patent information (numbers, dates, country).

        Returns:
            Dictionary with patent_number, kind_code, publication_date, etc.
        """
        pass

    @abstractmethod
    def extract_title(self) -> Optional[str]:
        """Extract patent title.

        Returns:
            Patent title string or None
        """
        pass

    @abstractmethod
    def extract_abstract(self) -> Optional[str]:
        """Extract patent abstract.

        Returns:
            Abstract text or None
        """
        pass

    @abstractmethod
    def extract_description(self) -> Optional[str]:
        """Extract patent description/specification.

        Returns:
            Description text or None
        """
        pass

    @abstractmethod
    def extract_inventors(self) -> List[Dict[str, Any]]:
        """Extract inventor information.

        Returns:
            List of inventor dictionaries with name and address information
        """
        pass

    @abstractmethod
    def extract_assignees(self) -> List[Dict[str, Any]]:
        """Extract assignee information for ASU filtering.

        Returns:
            List of assignee dictionaries with name and address information
        """
        pass

    @abstractmethod
    def extract_applicants(self) -> List[Dict[str, Any]]:
        """Extract applicant information for ASU filtering.

        Returns:
            List of applicant dictionaries with name and address information
        """
        pass

    @abstractmethod
    def extract_inventor_names(self) -> List[str]:
        """Extract inventor names for ASU filtering.

        Returns:
            List of inventor full names
        """
        pass

    @abstractmethod
    def extract_classifications(self) -> Dict[str, List[Any]]:
        """Extract patent classifications (IPC, CPC, National).

        Returns:
            Dictionary with classification types as keys
        """
        pass

    @abstractmethod
    def extract_claims(self) -> List[Dict[str, Any]]:
        """Extract patent claims.

        Returns:
            List of claim dictionaries
        """
        pass

    @abstractmethod
    def extract_citations(self) -> List[Dict[str, Any]]:
        """Extract citations/references.

        Returns:
            List of citation dictionaries
        """
        pass

    @abstractmethod
    def extract_related_documents(self) -> Dict[str, Any]:
        """Extract related document information (continuations, etc.).

        Returns:
            Dictionary with related document information
        """
        pass

    # Helper methods that can be used by subclasses
    def _safe_get(self, data: Any, *keys: str, default: Any = None) -> Any:
        """Safely navigate nested dictionary/list structures.

        Args:
            data: Data structure to navigate
            *keys: Keys to traverse
            default: Default value if key not found

        Returns:
            Value at the specified path or default
        """
        result = data
        for key in keys:
            if isinstance(result, dict):
                result = result.get(key, default)
                if result is default:
                    return default
            else:
                return default
        return result

    def _extract_text(self, data: Any) -> Optional[str]:
        """Extract text content from various data structures.

        Handles both simple strings and complex structures with PDAT, #text, etc.

        Args:
            data: Data that might contain text

        Returns:
            Extracted text or None
        """
        if data is None:
            return None

        if isinstance(data, str):
            return data

        if isinstance(data, dict):
            # Check for common text fields
            if "#text" in data:
                return str(data["#text"])
            if "PDAT" in data:
                return str(data["PDAT"])
            if "$" in data:  # Some XML parsers use $ for text content
                return str(data["$"])

        if isinstance(data, list) and len(data) > 0:
            # Return first element's text
            return self._extract_text(data[0])

        # Try to convert to string as last resort
        try:
            return str(data)
        except:
            return None

    def _ensure_list(self, data: Any) -> List[Any]:
        """Ensure data is a list.

        XML parsers often return a single item as dict instead of a list.

        Args:
            data: Data that should be a list

        Returns:
            List containing the data
        """
        if data is None:
            return []
        if isinstance(data, list):
            return data
        return [data]

    def _ensure_dict(self, data: Any) -> Dict[str, Any]:
        """Ensure data is a dictionary.

        Sometimes XML parsers return a list when we expect a single dict.
        In such cases, return the first element if it's a dict.

        Args:
            data: Data that should be a dict

        Returns:
            Dictionary or empty dict if conversion not possible
        """
        if data is None:
            return {}
        if isinstance(data, dict):
            return data
        if isinstance(data, list):
            # Return first dict in list, or empty dict
            for item in data:
                if isinstance(item, dict):
                    return item
            return {}
        return {}

    def _safe_get_nested(self, data: Any, *keys: str, default: Any = None) -> Any:
        """Safely navigate nested dictionary/list structures with list handling.

        This is similar to _safe_get but handles cases where intermediate
        values might be lists instead of dicts.

        Args:
            data: Data structure to navigate
            *keys: Keys to traverse
            default: Default value if key not found

        Returns:
            Value at the specified path or default
        """
        result = data
        for key in keys:
            if result is None:
                return default

            # If result is a list, try the first dict element
            if isinstance(result, list):
                result = self._ensure_dict(result)

            if isinstance(result, dict):
                result = result.get(key, default)
                if result is default:
                    return default
            else:
                return default
        return result

    def _clean_text(self, text: Optional[str]) -> Optional[str]:
        """Clean and normalize text content.

        Args:
            text: Text to clean

        Returns:
            Cleaned text or None
        """
        if not text:
            return None

        # Remove excessive whitespace
        text = " ".join(text.split())

        return text.strip() if text.strip() else None

    def _format_date(self, date_str: Optional[str]) -> Optional[str]:
        """Format date string to YYYY-MM-DD format.

        Args:
            date_str: Date string (often YYYYMMDD format)

        Returns:
            Formatted date string or original if format unknown
        """
        if not date_str:
            return None

        date_str = str(date_str).strip()

        # Try to parse YYYYMMDD format
        if len(date_str) == 8 and date_str.isdigit():
            return f"{date_str[0:4]}-{date_str[4:6]}-{date_str[6:8]}"

        return date_str

    def get_raw_data(self) -> Dict[str, Any]:
        """Get the raw parsed XML data.

        Returns:
            Raw XML data dictionary
        """
        return self.xml_data
