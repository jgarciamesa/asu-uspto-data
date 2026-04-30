"""ASU Affiliation Filter - Determines if a patent belongs to Arizona State University.

This module provides functionality to check if a patent belongs to ASU by examining
assignees, applicants, and inventors using fuzzy string matching.
"""

from typing import Any, Dict, List, Optional, Union

from rapidfuzz import fuzz


def _extract_name_and_address(item: Union[str, Dict[str, Any]]) -> tuple:
    """Extract name and address from an item that could be a string or dict.

    Args:
        item: Either a string name or dict with 'name' and optional 'address'

    Returns:
        Tuple of (name, address_dict or None)
    """
    if isinstance(item, str):
        return (item, None)
    elif isinstance(item, dict):
        name = item.get("name") or item.get("orgname", "")
        address = item.get("address")
        return (name, address)
    return ("", None)


def _matches_asu(
    name: str,
    address: Optional[Dict[str, Any]],
    threshold: int,
    asu_substrings: List[str],
    regents_patterns: List[str],
    exclude_patterns: List[str],
) -> bool:
    """Check if a name matches ASU patterns.

    Args:
        name: Name to check
        address: Optional address dictionary with 'city', 'state', etc.
        threshold: Fuzzy matching threshold
        asu_substrings: List of ASU substring patterns
        regents_patterns: List of regents patterns
        exclude_patterns: List of exclusion patterns

    Returns:
        True if name matches ASU, False otherwise
    """
    if not name:
        return False

    name_upper = name.upper()

    # Check ASU substrings (fast path)
    for substring in asu_substrings:
        if substring in name_upper:
            # Exclude other Arizona universities
            if not any(excl in name_upper for excl in exclude_patterns):
                return True
            return False

    # Check regents patterns - needs special handling for city disambiguation
    # First try exact/substring match (faster than fuzzy)
    regents_match = False
    for pattern in regents_patterns:
        if pattern in name_upper:
            regents_match = True
            break

    # If no exact match, try fuzzy matching
    if not regents_match:
        for pattern in regents_patterns:
            if fuzz.ratio(pattern, name_upper) >= threshold:
                regents_match = True
                break

    if regents_match:
        # "Arizona Board of Regents" is used by both ASU and U of A
        # Use exclusion approach: reject Tucson (U of A), accept all others (ASU has multiple campuses)
        if address and isinstance(address, dict):
            city = address.get("city", "").upper() if address.get("city") else ""
            if city:
                # Tucson = University of Arizona, not ASU
                if "TUCSON" in city:
                    return False
                # Flagstaff = Northern Arizona University, not ASU
                if "FLAGSTAFF" in city:
                    return False
        # Accept the regents match (ASU has campuses in Tempe, Phoenix, Scottsdale, Mesa, Glendale, etc.)
        return True

    # Try fuzzy matching on ASU substrings as fallback
    for substring in asu_substrings:
        if fuzz.ratio(substring, name_upper) >= threshold:
            # Exclude other Arizona universities
            if not any(excl in name_upper for excl in exclude_patterns):
                return True
            return False

    return False


def belongs_to_asu(
    assignees: Union[List[str], List[Dict[str, Any]]],
    applicants: Union[List[str], List[Dict[str, Any]]],
    inventors: Union[List[str], List[Dict[str, Any]]],
    threshold: int = 85,
) -> bool:
    """Determines if a patent belongs to Arizona State University using fuzzy matching.

    Args:
        assignees: List of assignee names (strings) or dicts with 'name' and optional 'address'
        applicants: List of applicant names (strings) or dicts with 'name' and optional 'address'
        inventors: List of inventor names (strings) or dicts with 'name' and optional 'address'
        threshold: Fuzzy matching threshold (0-100)

    Returns:
        True if the patent belongs to ASU, False otherwise
    """
    asu_substrings = ["ARIZONA STATE", " ASU "]
    regents_patterns = [
        "ARIZONA BOARD OF REGENTS",
        "THE ARIZONA BOARD OF REGENTS",
        "ARIZONA BOARD OF REGENTS, THE",
        "THE ARIZONA BOARD OF REGENTS,",
        "ARIZONA BOARD OF REGENTS FOR AND ON BEHALF OF ARIZONA STATE",
    ]
    exclude_patterns = [
        "UNIVERSITY OF ARIZONA",
        "NORTHERN ARIZONA UNIVERSITY",
        " UA ",
        " NAU ",
    ]

    # Check assignees
    for assignee in assignees:
        name, address = _extract_name_and_address(assignee)
        if _matches_asu(
            name, address, threshold, asu_substrings, regents_patterns, exclude_patterns
        ):
            return True

    # Check applicants
    for applicant in applicants:
        name, address = _extract_name_and_address(applicant)
        if _matches_asu(
            name, address, threshold, asu_substrings, regents_patterns, exclude_patterns
        ):
            return True

    # Check inventors (less common, but included for completeness)
    for inventor in inventors:
        name, address = _extract_name_and_address(inventor)
        if _matches_asu(
            name, address, threshold, asu_substrings, regents_patterns, exclude_patterns
        ):
            return True

    return False


def extract_names_from_list(data: any) -> List[str]:
    """Extract names from a data structure that could be a list or dict.

    Args:
        data: Data that could be a list of dicts, a single dict, or None

    Returns:
        List of extracted names
    """
    names = []

    if data is None:
        return names

    if isinstance(data, list):
        names = [item for item in data if isinstance(item, str)]
    elif isinstance(data, str):
        names = [data]

    return names
