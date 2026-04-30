# Technology JSON Parser

A unified interface for extracting and normalizing information from patent JSON files, supporting both patent grants (PTGR) and patent applications (APP).

## Overview

The `technology_jsonparser` module provides a consistent API for accessing patent data regardless of whether the source is a granted patent or a patent application. It automatically detects the document type and normalizes field names and structures across different USPTO DTD versions.

## Features

- **Automatic Type Detection**: Distinguishes between grant and application files
- **Normalized Output**: Consistent data structures across different document types
- **Version-Aware**: Handles patents from different years and DTD versions
- **Type Safety**: Returns `None` for missing fields instead of raising exceptions
- **Structured Data**: Returns properly typed data (datetime objects for dates, structured dictionaries for complex fields)
- **CPC/IPC Support**: Extracts classification codes with full hierarchical structure

## Installation

The module is part of the USPTO-ASU patent processing pipeline. Ensure you have the parent project installed:

```bash
cd uspto-asu
pip install -e .
```

## Quick Start

```python
from technology_jsonparser import (
    load_json,
    get_type,
    get_title,
    get_abstract,
    get_inventors,
    get_cpc_codes,
    get_publication_date,
)

# Load a patent JSON file
data = load_json("results/ptgr_xmlparser/US-11547997-B2.json")

# Detect document type
doc_type = get_type(data)  # Returns "grant" or "application"

# Extract basic information
title = get_title(data)
abstract = get_abstract(data)

# Get publication date as datetime object
pub_date = get_publication_date(data)
print(f"Published: {pub_date.strftime('%Y-%m-%d')}")

# Extract structured data
inventors = get_inventors(data)
for inv in inventors:
    print(f"{inv['name']} - {inv['address']['city']}, {inv['address']['state']}")

# Get CPC codes (main classifications only)
cpc_codes = get_cpc_codes(data)
if cpc_codes:
    for cpc in cpc_codes:
        print(f"CPC: {cpc['section']}{cpc['class']}{cpc['subclass']} {cpc['main_group']}/{cpc['subgroup']}")
```

## API Reference

### File Loading

#### `load_json(file_path)`
Load a JSON file from the given path.

**Parameters:**
- `file_path` (str or Path): Path to the JSON file

**Returns:**
- Dictionary containing the parsed JSON data

**Raises:**
- `FileNotFoundError`: If the file doesn't exist
- `json.JSONDecodeError`: If the file is not valid JSON

**Example:**
```python
data = load_json("test-ptgr/US-11547997-B2.json")
```

### Document Type Detection

#### `get_type(json_data)`
Detect whether the JSON data is from a grant or application.

**Parameters:**
- `json_data` (dict): Parsed JSON data dictionary

**Returns:**
- `"grant"` or `"application"`

**Example:**
```python
doc_type = get_type(data)
if doc_type == "grant":
    print("This is a granted patent")
```

### Basic Information

#### `get_title(json_data)`
Extract the patent title.

**Returns:** `str` or `None`

#### `get_abstract(json_data)`
Extract the patent abstract.

**Returns:** `str` or `None`

#### `get_description(json_data)`
Extract the full patent description.

**Returns:** `str` or `None`

**Example:**
```python
title = get_title(data)
abstract = get_abstract(data)
description = get_description(data)
```

### People and Organizations

#### `get_inventors(json_data)`
Extract and normalize inventor information.

**Returns:** `List[Dict]` or `None`

**Structure:**
```python
[
    {
        "name": "John Doe",
        "first_name": "John",
        "middle_name": "",
        "last_name": "Doe",
        "address": {
            "city": "Phoenix",
            "state": "AZ",
            "country": "US"
        },
        "sequence": "001"
    },
    ...
]
```

#### `get_assignees(json_data)`
Extract and normalize assignee information.

**Returns:** `List[Dict]` or `None`

**Structure:**
```python
[
    {
        "name": "Arizona State University",
        "type": "organization",
        "address": {
            "city": "Tempe",
            "state": "AZ",
            "country": "US"
        }
    },
    ...
]
```

#### `get_applicants(json_data)`
Extract and normalize applicant information (primarily for applications).

**Returns:** `List[Dict]` or `None`

**Example:**
```python
inventors = get_inventors(data)
print(f"Number of inventors: {len(inventors)}")

assignees = get_assignees(data)
if assignees:
    print(f"Assigned to: {assignees[0]['name']}")
```

### Classification Codes

#### `get_cpc_codes(json_data)`
Extract CPC (Cooperative Patent Classification) codes.

**Returns:** `List[Dict]` or `None` (only main classifications)

**Structure:**
```python
[
    {
        "section": "B",
        "class": "01",
        "subclass": "L",
        "main_group": "3",
        "subgroup": "502715"
    },
    ...
]
```

#### `get_ipc_codes(json_data)`
Extract IPC (International Patent Classification) codes.

**Returns:** `List[Dict]` or `None`

**Structure:**
```python
[
    {
        "section": "C",
        "class": "12",
        "subclass": "N",
        "main_group": "15",
        "subgroup": "85",
        "version": "20060101"
    },
    ...
]
```

#### `get_national_codes(json_data)`
Extract national classification codes (e.g., US classification).

**Returns:** `List[Dict]` or `None`

**Example:**
```python
cpc = get_cpc_codes(data)
if cpc:
    print(f"Main CPC: {cpc[0]['section']}{cpc[0]['class']}{cpc[0]['subclass']}")

ipc = get_ipc_codes(data)
if ipc:
    print(f"IPC codes: {len(ipc)}")
```

### Dates and Numbers

#### `get_publication_date(json_data)`
Extract the publication date as a datetime object.

**Returns:** `datetime` or `None`

#### `get_filing_date(json_data)`
Extract the filing/application date as a datetime object.

**Returns:** `datetime` or `None`

#### `get_publication_number(json_data)`
Extract the publication number.

**Returns:** `str` or `None`

#### `get_application_number(json_data)`
Extract the application number.

**Returns:** `str` or `None`

**Example:**
```python
from datetime import datetime

pub_date = get_publication_date(data)
filing_date = get_filing_date(data)

if pub_date and filing_date:
    days_to_publish = (pub_date - filing_date).days
    print(f"Time to publication: {days_to_publish} days")

pub_num = get_publication_number(data)
app_num = get_application_number(data)
print(f"Patent {pub_num}, Application {app_num}")
```

### Claims and Citations

#### `get_claims(json_data)`
Extract and structure claim information.

**Returns:** `List[Dict]` or `None`

**Structure:**
```python
[
    {
        "number": "00001",
        "text": "1. A diagnostic device for detecting...",
        "dependent_on": None
    },
    {
        "number": "00002",
        "text": "2. The device of claim 1, wherein...",
        "dependent_on": "00001"
    },
    ...
]
```

#### `get_citations(json_data)`
Extract citation/reference information.

**Returns:** `Dict[str, List]` or `None`

**Structure:**
```python
{
    "patent_citations": [
        {...},
        ...
    ],
    "non_patent_citations": [
        {...},
        ...
    ]
}
```

**Example:**
```python
claims = get_claims(data)
if claims:
    independent_claims = [c for c in claims if c['dependent_on'] is None]
    dependent_claims = [c for c in claims if c['dependent_on'] is not None]
    print(f"Independent claims: {len(independent_claims)}")
    print(f"Dependent claims: {len(dependent_claims)}")

citations = get_citations(data)
if citations:
    print(f"Patent citations: {len(citations['patent_citations'])}")
    print(f"Non-patent citations: {len(citations['non_patent_citations'])}")
```

## Complete Example

```python
from pathlib import Path
from technology_jsonparser import (
    load_json,
    get_type,
    get_title,
    get_abstract,
    get_inventors,
    get_assignees,
    get_cpc_codes,
    get_publication_date,
    get_filing_date,
    get_claims,
)

def analyze_patent(file_path):
    """Analyze a patent file and print key information."""
    # Load the file
    data = load_json(file_path)
    
    # Basic information
    doc_type = get_type(data)
    title = get_title(data)
    abstract = get_abstract(data)
    
    print(f"Document Type: {doc_type.upper()}")
    print(f"Title: {title}")
    print(f"\nAbstract: {abstract[:200]}...")
    
    # Dates
    pub_date = get_publication_date(data)
    filing_date = get_filing_date(data)
    print(f"\nFiled: {filing_date.strftime('%Y-%m-%d')}")
    print(f"Published: {pub_date.strftime('%Y-%m-%d')}")
    
    # People
    inventors = get_inventors(data)
    if inventors:
        print(f"\nInventors ({len(inventors)}):")
        for inv in inventors[:3]:  # Show first 3
            print(f"  - {inv['name']}")
    
    assignees = get_assignees(data)
    if assignees:
        print(f"\nAssignees:")
        for assignee in assignees:
            print(f"  - {assignee['name']} ({assignee['type']})")
    
    # Classifications
    cpc_codes = get_cpc_codes(data)
    if cpc_codes:
        print(f"\nMain CPC Classifications ({len(cpc_codes)}):")
        for cpc in cpc_codes[:5]:  # Show first 5
            cpc_str = f"{cpc['section']}{cpc['class']}{cpc['subclass']} {cpc['main_group']}/{cpc['subgroup']}"
            print(f"  - {cpc_str}")
    
    # Claims
    claims = get_claims(data)
    if claims:
        independent = [c for c in claims if c['dependent_on'] is None]
        dependent = [c for c in claims if c['dependent_on'] is not None]
        print(f"\nClaims: {len(claims)} total ({len(independent)} independent, {len(dependent)} dependent)")
        
        # Show first independent claim
        if independent:
            print(f"\nFirst Independent Claim:")
            print(f"  {independent[0]['text'][:150]}...")

# Process multiple files
for file_path in Path("test-ptgr").glob("*.json"):
    print("=" * 80)
    analyze_patent(file_path)
    print()
```

## Handling Missing Data

All getter functions return `None` when data is not available:

```python
cpc_codes = get_cpc_codes(data)
if cpc_codes is None:
    print("No CPC codes available (pre-2013 patent)")
else:
    print(f"Found {len(cpc_codes)} CPC codes")

# Safe chaining
inventors = get_inventors(data) or []
print(f"Number of inventors: {len(inventors)}")
```

## Working with Different Document Types

```python
def process_patent(file_path):
    data = load_json(file_path)
    doc_type = get_type(data)
    
    if doc_type == "grant":
        # Grants have patent numbers
        patent_num = get_publication_number(data)
        print(f"Patent Number: {patent_num}")
    else:
        # Applications have publication numbers
        pub_num = get_publication_number(data)
        print(f"Publication Number: {pub_num}")
    
    # These work for both types
    title = get_title(data)
    inventors = get_inventors(data)
    filing_date = get_filing_date(data)
```

## Testing

Run the test suite:

```bash
pytest tests/test_technology_jsonparser.py -v
```

## Design Philosophy

1. **Fail Gracefully**: Returns `None` instead of raising exceptions for missing data
2. **Type Consistency**: Always returns the same type for a given function
3. **Normalization**: Provides consistent field names across grants and applications
4. **No Side Effects**: All functions are pure and don't modify input data
5. **Explicit is Better**: Separate functions for each field rather than one large extractor

## Version Compatibility

The module handles patents from different eras:
- **Pre-2013**: Before CPC classification was introduced
- **2013+**: With CPC codes
- **DTD v4.0-v4.2**: Older XML structure
- **DTD v4.3+**: Updated XML structure (e.g., `us-parties` vs `parties`)

All differences are handled automatically by the underlying parsers.

## Contributing

When adding new extraction functions:

1. Follow the naming convention: `get_<field_name>(json_data)`
2. Return `None` for missing data
3. Return consistent types (datetime for dates, lists for collections)
4. Add comprehensive tests covering grants, applications, and edge cases
5. Update the `__init__.py` exports
6. Document the return structure in the docstring

## Related Modules

- `app_xmlparser`: Parses application XML files to JSON
- `ptgr_xmlparser`: Parses grant XML files to JSON
- `filter_json`: Filters JSON files based on criteria

## License

Part of the USPTO-ASU patent analysis project.