"""Utility Functions for PTGR XML Parser.

This module provides helper functions used across the parser modules.
"""

import re
from typing import Any, Optional


def safe_filename(text: str, max_length: int = 255) -> str:
    """Convert text to a safe filename.

    Args:
        text: Text to convert
        max_length: Maximum filename length

    Returns:
        Safe filename string
    """
    if not text:
        return "unnamed"

    # Remove or replace invalid characters
    safe = re.sub(r'[<>:"/\\|?*]', "", text)
    safe = safe.strip()

    # Replace spaces and multiple underscores
    safe = re.sub(r"\s+", "_", safe)
    safe = re.sub(r"_+", "_", safe)

    # Truncate if too long
    if len(safe) > max_length:
        safe = safe[:max_length]

    return safe if safe else "unnamed"


def format_date(date_str: Optional[str]) -> Optional[str]:
    """Format date string to ISO format (YYYY-MM-DD).

    Args:
        date_str: Date string in various formats

    Returns:
        Formatted date string or original if format unknown
    """
    if not date_str:
        return None

    date_str = str(date_str).strip()

    # Try to parse YYYYMMDD format (most common in USPTO data)
    if len(date_str) == 8 and date_str.isdigit():
        return f"{date_str[0:4]}-{date_str[4:6]}-{date_str[6:8]}"

    # Try to parse YYYY-MM-DD format (already formatted)
    if re.match(r"^\d{4}-\d{2}-\d{2}$", date_str):
        return date_str

    # Try to parse YYYY/MM/DD format
    if re.match(r"^\d{4}/\d{2}/\d{2}$", date_str):
        return date_str.replace("/", "-")

    # Return original if format unknown
    return date_str


def extract_text_recursive(
    data: Any, depth: int = 0, max_depth: int = 10
) -> Optional[str]:
    """Recursively extract text from nested data structures.

    Args:
        data: Data structure to extract text from
        depth: Current recursion depth
        max_depth: Maximum recursion depth

    Returns:
        Extracted text or None
    """
    if depth > max_depth:
        return None

    if data is None:
        return None

    if isinstance(data, str):
        return data.strip() if data.strip() else None

    if isinstance(data, (int, float)):
        return str(data)

    if isinstance(data, dict):
        # Try common text fields first
        for key in ["#text", "PDAT", "$", "text", "value"]:
            if key in data:
                return extract_text_recursive(data[key], depth + 1, max_depth)

        # Try extracting from first value
        for value in data.values():
            text = extract_text_recursive(value, depth + 1, max_depth)
            if text:
                return text

    if isinstance(data, list) and len(data) > 0:
        # Try first element
        return extract_text_recursive(data[0], depth + 1, max_depth)

    return None


def clean_whitespace(text: Optional[str]) -> Optional[str]:
    """Clean excessive whitespace from text.

    Args:
        text: Text to clean

    Returns:
        Cleaned text or None
    """
    if not text:
        return None

    # Replace multiple spaces with single space
    text = re.sub(r"\s+", " ", text)

    # Remove leading/trailing whitespace
    text = text.strip()

    return text if text else None


def merge_text_elements(elements: list) -> Optional[str]:
    """Merge multiple text elements into a single string.

    Args:
        elements: List of text elements (strings, dicts, etc.)

    Returns:
        Merged text or None
    """
    if not elements:
        return None

    text_parts = []

    for element in elements:
        text = extract_text_recursive(element)
        if text:
            text_parts.append(text)

    if text_parts:
        merged = " ".join(text_parts)
        return clean_whitespace(merged)

    return None


def normalize_patent_number(patent_num: Optional[str]) -> Optional[str]:
    """Normalize patent number format.

    Args:
        patent_num: Raw patent number

    Returns:
        Normalized patent number
    """
    if not patent_num:
        return None

    # Remove common prefixes
    patent_num = str(patent_num).strip()
    patent_num = re.sub(r"^(US|us)", "", patent_num)

    # Remove non-alphanumeric except hyphens
    patent_num = re.sub(r"[^A-Za-z0-9-]", "", patent_num)

    return patent_num if patent_num else None


def parse_name(name_dict: dict) -> Optional[str]:
    """Parse name from various dictionary structures.

    Args:
        name_dict: Dictionary containing name information

    Returns:
        Full name string or None
    """
    if not name_dict:
        return None

    # Try structured name
    first_name = extract_text_recursive(
        name_dict.get("first-name")
    ) or extract_text_recursive(name_dict.get("FNM"))
    last_name = extract_text_recursive(
        name_dict.get("last-name")
    ) or extract_text_recursive(name_dict.get("SNM"))

    if first_name and last_name:
        return f"{first_name} {last_name}"
    elif last_name:
        return last_name
    elif first_name:
        return first_name

    # Try full name field
    full_name = extract_text_recursive(name_dict.get("name")) or extract_text_recursive(
        name_dict.get("NAM")
    )

    return full_name


def ensure_list(data: Any) -> list:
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


def truncate_text(text: Optional[str], max_length: int = 1000) -> Optional[str]:
    """Truncate text to maximum length.

    Args:
        text: Text to truncate
        max_length: Maximum length

    Returns:
        Truncated text or None
    """
    if not text:
        return None

    text = str(text).strip()

    if len(text) <= max_length:
        return text

    return text[:max_length] + "..."
