# PTGR XML Parser

A comprehensive tool for parsing USPTO patent grant XML files, filtering for ASU-affiliated patents, and saving them in a standardized JSON format.

## Overview

This parser handles multiple versions of USPTO patent grant XML formats, including:
- **ST32 format** (PATDOC): versions 2.4 and 2.5 (early 2000s)
- **v4.x format** (us-patent-grant): versions 4.0 through 4.7 (2004-present)

The tool automatically detects the XML version, extracts comprehensive patent information, filters for Arizona State University affiliations, and outputs individual JSON files for each ASU patent.

## Features

- **Automatic Version Detection**: Identifies XML format version from document attributes and structure
- **Modular Parser Architecture**: Version-specific parsers with a common interface for easy maintenance and extension
- **ASU Affiliation Filtering**: Uses fuzzy string matching to identify ASU patents through assignees, applicants, and inventors
- **Standardized Output**: Normalizes data across all versions into a consistent JSON structure
- **Comprehensive Data Extraction**: Captures patent info, title, abstract, description, inventors, assignees, classifications, claims, citations, and related documents
- **Bulk Processing**: Handles large XML files containing multiple patent documents
- **Error Handling**: Logs parsing errors without stopping the entire process
- **Command-Line Interface**: Simple CLI following the existing project conventions

## Installation

The parser requires the following Python packages:
```bash
pip install xmltodict rapidfuzz
```

## Usage

### Command-Line Interface

Basic usage:
```bash
python -m src.ptgr-xmlparser.cli input.xml output/
```

With error logging:
```bash
python -m src.ptgr-xmlparser.cli input.xml output/ --error-log errors.log
```

Verbose output:
```bash
python -m src.ptgr-xmlparser.cli input.xml output/ -v
```

### Command-Line Arguments

- `input`: Path to the input XML file (required)
- `output`: Directory where JSON files will be saved (required)
- `--error-log, -e`: Path to error log file (optional)
- `--verbose, -v`: Enable verbose output (optional)
- `--version`: Show version information

### Programmatic Usage

```python
from src.ptgr_xmlparser import PatentParser

# Initialize parser
parser = PatentParser(output_dir="output/")

# Parse a bulk XML file
stats = parser.parse_bulk_file("input.xml", error_log_file="errors.log")

# Print statistics
print(f"ASU patents found: {stats['asu_patents']}")
print(f"Total processed: {stats['total_processed']}")
```

## Output Format

Each ASU patent is saved as an individual JSON file named `{PATENT_NUMBER}.json` with the following structure:

```json
{
  "patent_info": {
    "patent_number": "06737286",
    "kind_code": "B2",
    "publication_date": "2004-05-18",
    "country": "US",
    "application_number": "10305708",
    "application_date": "2002-11-27"
  },
  "title": "Patent title here",
  "abstract": "Abstract text...",
  "description": "Full description...",
  "inventors": [
    {
      "name": "John Doe",
      "first_name": "John",
      "last_name": "Doe",
      "address": {
        "city": "Tempe",
        "state": "AZ",
        "country": "US"
      }
    }
  ],
  "assignees_detailed": [
    {
      "orgname": "Arizona Board of Regents",
      "address": {...}
    }
  ],
  "applicants_detailed": [...],
  "classifications": {
    "ipc": [...],
    "ipcr": [...],
    "cpc": [...],
    "national": [...]
  },
  "claims": [
    {
      "claim_number": "1",
      "claim_text": "Claim text...",
      "claim_type": "independent"
    }
  ],
  "citations": [...],
  "related_documents": {
    "priority_claims": [...],
    "related_applications": [...],
    "pct_data": {...}
  },
  "xml_version": "v4.0",
  "raw_data": {...}
}
```

## Architecture

### Module Structure

```
src/ptgr-xmlparser/
├── __init__.py              # Package initialization
├── cli.py                   # Command-line interface
├── parser.py                # Main parser orchestrator
├── version_detector.py      # XML version detection
├── asu_filter.py           # ASU affiliation checking
├── parsers/                # Version-specific parsers
│   ├── __init__.py
│   ├── base_parser.py      # Abstract base class
│   ├── st32_parser.py      # ST32 (PATDOC) format
│   └── v4x_parser.py       # v4.x (us-patent-grant) format
└── README.md               # This file
```

### Key Components

#### 1. Version Detector (`version_detector.py`)
- Analyzes XML attributes and structure
- Returns version identifier (e.g., "v4.0", "ST32-2.5")
- Determines appropriate parser family

#### 2. Base Parser (`parsers/base_parser.py`)
- Abstract base class defining the parser interface
- Provides common helper methods for all parsers
- Ensures consistent data extraction across versions

#### 3. ST32 Parser (`parsers/st32_parser.py`)
- Handles PATDOC format (ST32 v2.4 and v2.5)
- Extracts data from B-code elements (B100, B200, etc.)
- Used for patents from early 2000s

#### 4. V4x Parser (`parsers/v4x_parser.py`)
- Handles us-patent-grant format (v4.0 through v4.7)
- Extracts data from modern XML structure
- Supports IPC, IPCR, CPC, and national classifications
- Used for patents from 2004-present

#### 5. ASU Filter (`asu_filter.py`)
- Implements fuzzy string matching using RapidFuzz
- Checks assignees, applicants, and inventors
- Excludes other Arizona universities (UA, NAU)

#### 6. Patent Parser (`parser.py`)
- Main orchestrator coordinating all components
- Splits bulk XML files by `<?xml` tags
- Routes to appropriate parser based on version
- Saves individual JSON files for ASU patents

## Adding Support for New Versions

To add support for a new XML version:

1. **Create a new parser class** in `parsers/` that inherits from `BasePatentParser`
2. **Implement all abstract methods** from the base class
3. **Register the parser** in `parser.py` by updating the `_get_parser()` method
4. **Add version pattern** to `version_detector.py` if needed

Example:
```python
# parsers/v48_parser.py
from .base_parser import BasePatentParser

class V48Parser(BasePatentParser):
    def _detect_version(self) -> str:
        return "v4.8"
    
    def parse(self) -> Dict[str, Any]:
        # Implementation
        pass
    
    # ... implement other abstract methods
```

## ASU Affiliation Criteria

A patent is considered ASU-affiliated if any of the following match:
- **Assignee** contains "ARIZONA STATE" or matches "ARIZONA BOARD OF REGENTS"
- **Applicant** contains "ARIZONA STATE" or matches "ARIZONA BOARD OF REGENTS"
- **Inventor** name contains "ARIZONA STATE" (rare but checked)

The matching uses:
- Substring matching for "ARIZONA STATE" and " ASU "
- Fuzzy matching (85% threshold) for full organization names
- Exclusion of University of Arizona and Northern Arizona University

## DTD Reference Files

The `data/dtd/patent-grant/` directory contains DTD files for reference:
- `ST32-US-Grant-024.dtd`
- `ST32-US-Grant-025xml.dtd`
- `us-patent-grant-v40-2004-12-02.dtd`
- `us-patent-grant-v41-2005-08-25.dtd`
- `us-patent-grant-v42-2006-08-23.dtd`
- `us-patent-grant-v43-2012-12-04.dtd`
- `us-patent-grant-v44-2013-05-16.dtd`
- `us-patent-grant-v45-2014-04-03.dtd`
- `us-patent-grant-v46-2021-08-30.dtd`
- `us-patent-grant-v47-2022-02-17.dtd`

These files document the XML structure but are not used for validation.

## Error Handling

The parser handles errors gracefully:
- **Parse errors**: Logged and counted; processing continues
- **Unknown versions**: Logged and skipped
- **Non-ASU patents**: Silently skipped (as intended)
- **File I/O errors**: Reported and execution stops

Use the `--error-log` option to capture detailed error information.

## Performance

- Processes bulk XML files efficiently by streaming
- Memory usage scales with individual patent size, not total file size
- Progress logging every 100 patents during bulk processing
- Typical processing speed: 50-100 patents per second (depends on complexity)

## Comparison with filter_ptgrxml.py

This tool improves upon `src/filter_ptgrxml.py` by:
1. **Version-aware parsing**: Handles all DTD versions explicitly
2. **Modular architecture**: Easy to extend and maintain
3. **Standardized output**: Individual files with consistent structure
4. **Better error handling**: Continues on errors, provides detailed logs
5. **Complete data extraction**: Captures all available information
6. **Future-proof**: Ready for new XML versions

## Testing

Test data is available in `test-data/` directory containing example patents in JSON format (pre-parsed from XML).

To test the parser:
```bash
# Add test XML files to test-data/
python -m src.ptgr-xmlparser.cli test-data/input.xml test-output/ -v
```

## Troubleshooting

### No ASU patents found
- Verify input file contains patent data
- Check that patents have ASU affiliations
- Use `-v` flag to see which patents are being processed

### Parse errors
- Check the error log for details
- Verify XML is well-formed
- Report unknown XML structures as issues

### Out of memory
- Process smaller batches of patents
- Ensure bulk file splitting is working correctly

## License

Part of the USPTO-ASU project.

## Authors

USPTO-ASU Project Team

## Version History

- **1.0.0** (2024): Initial release with support for ST32 and v4.0-v4.7 formats