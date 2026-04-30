"""Technology JSON Parser - Unified interface for extracting information from patent JSON files.

This module provides a unified interface for extracting information from both
patent grant (PTGR) and patent application (APP) JSON files produced by the
ptgr_xmlparser and app_xmlparser modules.

The module automatically detects the document type and normalizes the output
structure, providing consistent access to patent data regardless of source.
"""

from .parser import (
    get_abstract,
    get_applicants,
    get_application_number,
    get_assignees,
    get_citations,
    get_claims,
    get_cpc_codes,
    get_description,
    get_filing_date,
    get_inventors,
    get_ipc_codes,
    get_national_codes,
    get_publication_date,
    get_publication_number,
    get_title,
    get_type,
    load_json,
)

__all__ = [
    "get_type",
    "get_title",
    "get_abstract",
    "get_description",
    "get_inventors",
    "get_assignees",
    "get_applicants",
    "get_cpc_codes",
    "get_ipc_codes",
    "get_national_codes",
    "get_publication_date",
    "get_filing_date",
    "get_publication_number",
    "get_application_number",
    "get_claims",
    "get_citations",
    "load_json",
]

__version__ = "1.0.0"
