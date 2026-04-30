# USPTO Patent Application XML Parser

A Python package for parsing USPTO patent application XML files and filtering for Arizona State University (ASU) affiliated applications.

## Overview

This parser handles bulk USPTO patent application XML files in various formats:
- **v4.x formats**: `us-patent-application` (versions 4.0-4.6)
- **PAP formats**: `patent-application-publication` (versions 1.4-1.6)

The parser automatically detects document versions, extracts comprehensive application data, applies ASU affiliation filtering, and saves results as JSON files.

## Features

- **Automatic version detection**: Identifies v4.x and PAP formats automatically
- **Comprehensive data extraction**: 
  - Application and publication information
  - Inventors, applicants, and assignees
  - Title, abstract, and description
  - Classifications (IPC, CPC, US National)
  - Claims and citations
  - Related documents (continuations, divisions, priority claims)
- **ASU filtering**: Identifies applications affiliated with Arizona State University
- **Robust parsing**: Handles list/dict variability in XML structure
- **Non-application document detection**: Identifies and skips sequence listings and other supplemental documents
- **Error logging**: Detailed error tracking for debugging

## Installation

The parser requires Python 3.8+ and the following dependencies:

```bash
pip install xmltodict rapidfuzz
```

## Usage

### Command Line Interface

Parse a single file and save only ASU applications:

```bash
python -m app_xmlparser input.xml -o output_dir
```

Parse multiple files with error logging:

```bash
python -m app_xmlparser file1.xml file2.xml -o output_dir -e errors.log
```

Save all applications (ASU and non-ASU):

```bash
python -m app_xmlparser input.xml -o output_dir --save-all
```

Verbose output:

```bash
python -m app_xmlparser input.xml -o output_dir -v
```

### CLI Options

- `input_files`: One or more XML files to parse (required)
- `-o, --output-dir`: Output directory for JSON files (required)
- `-e, --error-log`: Error log file path (optional)
- `--save-non-asu`: Save non-ASU applications in addition to ASU applications
- `--save-all`: Save all applications (ASU and non-ASU)
- `-v, --verbose`: Enable verbose logging
- `--version`: Show version information

### Python API

```python
from app_xmlparser import ApplicationParser

# Initialize parser
parser = ApplicationParser(
    error_log_file="errors.log",
    verbose=True
)

# Parse a file
stats = parser.parse_file(
    input_file="applications.xml",
    output_dir="output",
    save_all=True
)

# Print statistics
parser.print_summary()
```

## Output Format

Each parsed application is saved as a JSON file with the following structure:

```json
{
  "format": "us-patent-application",
  "version_info": {
    "version": "v4.0",
    "version_family": "v4x",
    "document_type": "us-patent-application",
    "is_application": true
  },
  "application_info": {
    "application_number": "10909766",
    "country": "US",
    "filing_date": "2004-08-02",
    "series_code": "10",
    "application_type": "utility"
  },
  "publication_info": {
    "publication_number": "20050000001",
    "kind_code": "A1",
    "publication_date": "2005-01-06",
    "country": "US"
  },
  "title": "Novelty jeans",
  "abstract": "Novelty play jeans for children...",
  "description": "Full description text...",
  "inventors": [
    {
      "name": "John Doe",
      "type": "individual",
      "first_name": "John",
      "last_name": "Doe",
      "address": {...}
    }
  ],
  "applicants": [...],
  "assignees": [...],
  "classifications": {
    "ipc": [...],
    "cpc": [...],
    "national": [...]
  },
  "claims": [...],
  "citations": {
    "patent_citations": [...],
    "non_patent_citations": [...]
  },
  "related_documents": {
    "priority_claims": [...],
    "related_applications": [...],
    "related_publications": [...]
  },
  "inventor_names": ["John Doe"],
  "applicant_names": ["John Doe"],
  "assignee_names": [],
  "raw_data": {...}
}
```

## ASU Affiliation Detection

The parser identifies ASU-affiliated applications by checking:

1. **Assignees**: Organization names for "Arizona State University", "ASU", "Arizona Board of Regents"
2. **Applicants**: Organization names (same patterns)
3. **Inventors**: Names and affiliations

The detection uses fuzzy string matching with configurable thresholds and excludes false positives like "University of Arizona" or "Northern Arizona University".

## Architecture

### Version Detection (`version_detector.py`)
- Analyzes XML structure and DTD declarations
- Identifies document type and version
- Distinguishes applications from non-application documents

### Base Parser (`parsers/base_parser.py`)
- Provides common helper methods for all parsers
- Handles XML structure normalization (list/dict variability)
- Text extraction and date formatting utilities

### Version-Specific Parsers
- **V4xApplicationParser** (`parsers/v4x_parser.py`): Handles v4.0-v4.6 formats
- **PAPParser** (`parsers/pap_parser.py`): Handles PAP v1.4-v1.6 formats

### Main Orchestrator (`parser.py`)
- Splits bulk XML files into individual documents
- Routes documents to appropriate version-specific parser
- Applies ASU filtering
- Manages output and error logging

### ASU Filter (`asu_filter.py`)
- Wraps the PTGR parser's ASU filtering logic
- Applies fuzzy matching to assignee/applicant/inventor names

## Statistics

The parser tracks:
- `total_processed`: Total documents encountered
- `asu_applications`: Applications with ASU affiliation
- `non_asu_applications`: Applications without ASU affiliation
- `parse_errors`: Documents that failed to parse
- `version_unknown`: Documents with unrecognized versions
- `non_application_documents`: Sequence listings and other non-application documents

## Error Handling

The parser includes robust error handling:
- Continues processing after individual document errors
- Logs detailed error information with stack traces
- Provides error log file for debugging
- Handles malformed XML and missing elements gracefully

## Comparison with PTGR Parser

The application parser (`app_xmlparser`) mirrors the architecture of the patent grant parser (`ptgr_xmlparser`):

| Feature | PTGR Parser | APP Parser |
|---------|------------|-----------|
| **Document Type** | Patent grants | Patent applications |
| **Formats** | v2.x, v4.x, ST32, ST36 | v4.x, PAP |
| **Root Elements** | `us-patent-grant`, `PATDOC` | `us-patent-application`, `patent-application-publication` |
| **ASU Filtering** | Yes (assignees, inventors) | Yes (assignees, applicants, inventors) |
| **Output** | JSON per patent | JSON per application |

Both parsers share the same ASU filtering logic from `ptgr_xmlparser.asu_filter`.

## Known Limitations

1. **PAP format entity references**: Some PAP format files contain undefined entity references (e.g., `&x26;`) that may cause parsing errors. This is a limitation of the `xmltodict` library.

2. **CPC classifications**: Only available in later v4.x versions (4.3+)

3. **Inventors in v4.x**: Extracted from applicants section when applicant type is "applicant-inventor"

## Version History

- **1.0.0** (2024): Initial release
  - Support for v4.x and PAP formats
  - ASU filtering
  - Comprehensive data extraction
  - CLI and Python API

## License

Copyright (c) 2024. All rights reserved.

## See Also

- [PTGR XML Parser](../ptgr_xmlparser/README.md) - Patent grant parser
- [USPTO XML Resources](https://www.uspto.gov/learning-and-resources/xml-resources)