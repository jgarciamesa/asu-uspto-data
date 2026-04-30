# PTGR XML Parser - Quick Start Guide

Get started with the PTGR XML Parser in 5 minutes!

## Prerequisites

```bash
# Install required packages
pip install xmltodict rapidfuzz
```

## Basic Usage

### 1. Parse a USPTO XML File

```bash
# Navigate to project root
cd uspto-asu

# Run the parser
python -m src.ptgr_xmlparser.cli input.xml output/
```

This command will:
- ✓ Read the bulk XML file
- ✓ Split it into individual patents
- ✓ Detect each patent's XML version automatically
- ✓ Filter for ASU-affiliated patents
- ✓ Save each ASU patent as a separate JSON file

### 2. Check the Results

```bash
# Count patents found
ls -1 output/*.json | wc -l

# View a sample patent
cat output/US12345678.json | jq '.'

# See processing statistics (shown after completion)
```

## Common Commands

### Parse with Error Logging
```bash
python -m src.ptgr_xmlparser.cli input.xml output/ --error-log errors.log
```

### Parse with Verbose Output
```bash
python -m src.ptgr_xmlparser.cli input.xml output/ -v
```

### Both Options Together
```bash
python -m src.ptgr_xmlparser.cli input.xml output/ -v --error-log errors.log
```

## Understanding the Output

Each patent is saved as `{PATENT_NUMBER}.json` with this structure:

```json
{
  "patent_info": {
    "patent_number": "12345678",
    "kind_code": "B2",
    "publication_date": "2024-01-02",
    "country": "US"
  },
  "title": "Invention title",
  "abstract": "Brief description...",
  "inventors": [...],
  "assignees_detailed": [...],
  "classifications": {...},
  "claims": [...],
  "xml_version": "v4.7",
  "raw_data": {...}
}
```

## Testing with Sample Data

### Run Tests
```bash
python src/ptgr-xmlparser/test_parser.py
```

### Test with Your Data
```bash
# Test with a small file first
python -m src.ptgr-xmlparser.cli small-sample.xml test-output/ -v
```

## Supported XML Formats

The parser automatically handles:
- **ST32 (PATDOC)**: versions 2.4, 2.5 (2001-2004)
- **v4.x (us-patent-grant)**: versions 4.0 through 4.7 (2004-present)

No need to specify the version - it's detected automatically!

## ASU Patent Detection

Patents are identified as ASU-affiliated if they contain:
- ✓ "Arizona Board of Regents" (assignee/applicant)
- ✓ "Arizona State University" (assignee/applicant)
- ✓ "ARIZONA STATE" substring
- ✓ Fuzzy matches with 85% similarity threshold

Excludes:
- ✗ University of Arizona
- ✗ Northern Arizona University

## Troubleshooting

### No patents found?
```bash
# Verify the input file is valid XML
head -n 20 input.xml

# Try verbose mode to see what's happening
python -m src.ptgr_xmlparser.cli input.xml output/ -v
```

### Parse errors?
```bash
# Check the error log
cat errors.log

# Verify XML is well-formed
xmllint --noout input.xml
```

### Permission errors?
```bash
# Make sure output directory is writable
mkdir -p output
chmod 755 output
```

## Performance Tips

- **Large files** (>1GB): Progress shown every 100 patents
- **Memory usage**: Scales with individual patent size, not total file
- **Processing speed**: ~50-100 patents/second on average hardware
- **Storage**: Plan for ~50-200KB per patent JSON file

## Next Steps

- 📖 Read the full [README.md](README.md) for detailed documentation
- 📚 See [USAGE_EXAMPLES.md](USAGE_EXAMPLES.md) for advanced usage
- 🔧 Check DTD reference files in `data/dtd/patent-grant/`
- 💻 Use programmatically: `from src.ptgr_xmlparser import PatentParser`

## Getting Help

1. Check error logs: `--error-log errors.log`
2. Enable verbose output: `-v`
3. Review test data in `test-data/`
4. Compare with original script: `src/filter_ptgrxml.py`

## Example Output

```
======================================================================
PARSING SUMMARY
======================================================================
Total patents processed:              1,234
ASU patents found:                       45
Non-ASU patents (skipped):            1,189
Parse errors:                             0
Unknown version:                          0
======================================================================

ASU patents saved to: output/
```

Success! Your ASU patents are now in standardized JSON format. 🎉

---

**Version:** 1.0.0  
**Contact:** USPTO-ASU Project Team