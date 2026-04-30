# PTGR XML Parser - Usage Examples

This document provides practical examples for using the PTGR XML Parser tool.

## Table of Contents

1. [Basic Usage](#basic-usage)
2. [Working with Test Data](#working-with-test-data)
3. [Processing Large Files](#processing-large-files)
4. [Error Handling](#error-handling)
5. [Programmatic Usage](#programmatic-usage)
6. [Integration Examples](#integration-examples)

---

## Basic Usage

### Example 1: Parse a Single XML File

```bash
python -m src.ptgr-xmlparser.cli input.xml output/
```

This will:
- Read `input.xml` containing multiple patent documents
- Extract ASU-affiliated patents
- Save each ASU patent as a separate JSON file in `output/`

### Example 2: Parse with Verbose Output

```bash
python -m src.ptgr-xmlparser.cli input.xml output/ -v
```

The `-v` flag enables detailed logging showing:
- Each patent being processed
- Version detection results
- ASU matching decisions
- File save confirmations

### Example 3: Parse with Error Logging

```bash
python -m src.ptgr-xmlparser.cli input.xml output/ --error-log errors.log
```

This creates `errors.log` containing:
- Patents that failed to parse
- Version detection failures
- XML structure errors
- Stack traces for debugging

---

## Working with Test Data

### Example 4: Test with Sample Files

The project includes test data in `test-data/` directory:

```bash
# First, convert JSON test files back to XML (if needed)
# Or use actual XML files from USPTO

python -m src.ptgr-xmlparser.cli test-data/sample.xml test-output/ -v
```

### Example 5: Verify ASU Detection

```python
from src.ptgr_xmlparser.asu_filter import belongs_to_asu

# Test various ASU patterns
assignees = ["Arizona Board of Regents"]
applicants = []
inventors = []

is_asu = belongs_to_asu(assignees, applicants, inventors)
print(f"Is ASU patent: {is_asu}")  # True
```

---

## Processing Large Files

### Example 6: Process USPTO Bulk Data

USPTO provides weekly bulk XML files that can be very large (several GB):

```bash
# Download a bulk file from USPTO
# wget https://bulkdata.uspto.gov/data/patent/grant/redbook/fulltext/2024/ipg240102.zip
# unzip ipg240102.zip

# Parse the XML file
python -m src.ptgr-xmlparser.cli ipg240102.xml asu-patents-2024/ \
    --error-log errors-2024.log
```

### Example 7: Monitor Progress

For large files, use verbose mode to see progress:

```bash
python -m src.ptgr-xmlparser.cli large-file.xml output/ -v 2>&1 | tee processing.log
```

This will:
- Show progress every 100 patents
- Display statistics in real-time
- Save all output to `processing.log`

---

## Error Handling

### Example 8: Handle Parse Errors Gracefully

The parser continues processing even when individual patents fail:

```bash
python -m src.ptgr-xmlparser.cli problematic.xml output/ --error-log errors.log

# Check error log after completion
cat errors.log | grep "Error parsing patent" | wc -l
```

### Example 9: Validate Output Files

After parsing, verify the output:

```bash
# Count JSON files created
ls -1 output/*.json | wc -l

# Check file sizes
du -sh output/

# Validate JSON format
for file in output/*.json; do
    python -m json.tool "$file" > /dev/null || echo "Invalid: $file"
done
```

---

## Programmatic Usage

### Example 10: Use Parser in Python Script

```python
#!/usr/bin/env python3
from src.ptgr_xmlparser import PatentParser
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)

# Initialize parser
parser = PatentParser(output_dir="my-output/")

# Parse a bulk file
stats = parser.parse_bulk_file(
    "input.xml",
    error_log_file="errors.log"
)

# Print results
print(f"Total processed: {stats['total_processed']}")
print(f"ASU patents found: {stats['asu_patents']}")
print(f"Parse errors: {stats['parse_errors']}")
```

### Example 11: Parse Individual Patent XML

```python
from src.ptgr_xmlparser.parser import PatentParser
import xmltodict

# Read a single patent XML
with open("single-patent.xml", "r") as f:
    xml_content = f.read()

# Initialize parser
parser = PatentParser(output_dir="output/")

# Parse single patent
success = parser.parse_single_patent(xml_content)

if success:
    print("Patent belongs to ASU and was saved")
else:
    print("Patent does not belong to ASU or failed to parse")
```

### Example 12: Custom ASU Filtering

```python
from src.ptgr_xmlparser.asu_filter import belongs_to_asu

def check_patent_affiliation(patent_data):
    """Check if a patent belongs to ASU."""
    
    # Extract names from patent data
    assignees = []
    for assignee in patent_data.get("assignees_detailed", []):
        if "orgname" in assignee:
            assignees.append(assignee["orgname"])
    
    applicants = []
    for applicant in patent_data.get("applicants_detailed", []):
        if "orgname" in applicant:
            applicants.append(applicant["orgname"])
    
    inventors = []
    for inventor in patent_data.get("inventors", []):
        if "name" in inventor:
            inventors.append(inventor["name"])
    
    return belongs_to_asu(assignees, applicants, inventors)
```

### Example 13: Version Detection

```python
from src.ptgr_xmlparser.version_detector import VersionDetector

# Read XML content
with open("patent.xml", "r") as f:
    xml_content = f.read()

# Detect version
detector = VersionDetector()
version = detector.detect_version(xml_content)
parser_family = detector.get_parser_family(version)

print(f"Detected version: {version}")
print(f"Parser family: {parser_family}")
```

---

## Integration Examples

### Example 14: Batch Processing Multiple Files

```bash
#!/bin/bash
# Process multiple XML files in a directory

INPUT_DIR="/data/uspto-xml"
OUTPUT_DIR="/data/asu-patents"
ERROR_LOG="/data/errors.log"

for xml_file in "$INPUT_DIR"/*.xml; do
    echo "Processing: $xml_file"
    
    # Extract date from filename (e.g., ipg240102.xml -> 240102)
    date=$(basename "$xml_file" .xml | grep -o '[0-9]\+')
    
    # Create dated output directory
    output_subdir="$OUTPUT_DIR/$date"
    mkdir -p "$output_subdir"
    
    # Parse the file
    python -m src.ptgr-xmlparser.cli \
        "$xml_file" \
        "$output_subdir" \
        --error-log "$ERROR_LOG"
    
    echo "Completed: $xml_file"
    echo "---"
done
```

### Example 15: Pipeline Integration

```python
#!/usr/bin/env python3
"""
Example pipeline: Download -> Parse -> Analyze
"""
import os
from pathlib import Path
from src.ptgr_xmlparser import PatentParser

def download_patents(year, week):
    """Download USPTO bulk data (pseudo-code)."""
    filename = f"ipg{year}{week:02d}.xml"
    # Download logic here
    return filename

def parse_patents(input_file, output_dir):
    """Parse patents and return statistics."""
    parser = PatentParser(output_dir=output_dir)
    stats = parser.parse_bulk_file(
        input_file,
        error_log_file=f"{output_dir}/errors.log"
    )
    return stats

def analyze_patents(patent_dir):
    """Analyze parsed patents."""
    import json
    
    patents = []
    for json_file in Path(patent_dir).glob("*.json"):
        with open(json_file) as f:
            patents.append(json.load(f))
    
    # Analysis
    print(f"Total ASU patents: {len(patents)}")
    
    # Count by year
    by_year = {}
    for patent in patents:
        pub_date = patent["patent_info"].get("publication_date", "")
        year = pub_date[:4] if pub_date else "unknown"
        by_year[year] = by_year.get(year, 0) + 1
    
    print("Patents by year:")
    for year, count in sorted(by_year.items()):
        print(f"  {year}: {count}")

# Run pipeline
def main():
    # Download
    xml_file = download_patents(2024, 1)
    
    # Parse
    output_dir = "asu-patents-2024-w01"
    stats = parse_patents(xml_file, output_dir)
    
    print(f"Parsing complete: {stats}")
    
    # Analyze
    analyze_patents(output_dir)

if __name__ == "__main__":
    main()
```

### Example 16: Database Integration

```python
#!/usr/bin/env python3
"""
Example: Parse patents and store in database
"""
import json
import sqlite3
from pathlib import Path
from src.ptgr_xmlparser import PatentParser

def create_database():
    """Create SQLite database for patents."""
    conn = sqlite3.connect("asu_patents.db")
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS patents (
            patent_number TEXT PRIMARY KEY,
            title TEXT,
            publication_date TEXT,
            xml_version TEXT,
            json_data TEXT
        )
    """)
    
    conn.commit()
    return conn

def store_patents(output_dir, db_conn):
    """Store parsed patents in database."""
    cursor = db_conn.cursor()
    
    for json_file in Path(output_dir).glob("*.json"):
        with open(json_file) as f:
            data = json.load(f)
        
        patent_info = data.get("patent_info", {})
        
        cursor.execute("""
            INSERT OR REPLACE INTO patents 
            (patent_number, title, publication_date, xml_version, json_data)
            VALUES (?, ?, ?, ?, ?)
        """, (
            patent_info.get("patent_number"),
            data.get("title"),
            patent_info.get("publication_date"),
            data.get("xml_version"),
            json.dumps(data)
        ))
    
    db_conn.commit()

# Main workflow
def main():
    # Parse patents
    parser = PatentParser(output_dir="output/")
    stats = parser.parse_bulk_file("input.xml")
    
    print(f"Parsed {stats['asu_patents']} ASU patents")
    
    # Store in database
    db = create_database()
    store_patents("output/", db)
    
    print("Patents stored in database")
    db.close()

if __name__ == "__main__":
    main()
```

### Example 17: Export Statistics

```python
#!/usr/bin/env python3
"""
Generate statistics report from parsed patents
"""
import json
from pathlib import Path
from collections import defaultdict

def generate_report(patent_dir):
    """Generate comprehensive statistics report."""
    patents = []
    
    # Load all patents
    for json_file in Path(patent_dir).glob("*.json"):
        with open(json_file) as f:
            patents.append(json.load(f))
    
    # Statistics
    stats = {
        "total_patents": len(patents),
        "by_version": defaultdict(int),
        "by_year": defaultdict(int),
        "by_kind": defaultdict(int),
        "inventors_count": 0,
        "with_cpc": 0,
        "with_claims": 0,
    }
    
    for patent in patents:
        # Version stats
        version = patent.get("xml_version", "unknown")
        stats["by_version"][version] += 1
        
        # Year stats
        pub_date = patent["patent_info"].get("publication_date", "")
        year = pub_date[:4] if pub_date else "unknown"
        stats["by_year"][year] += 1
        
        # Kind code stats
        kind = patent["patent_info"].get("kind_code", "unknown")
        stats["by_kind"][kind] += 1
        
        # Content stats
        stats["inventors_count"] += len(patent.get("inventors", []))
        
        if patent.get("classifications", {}).get("cpc"):
            stats["with_cpc"] += 1
        
        if patent.get("claims"):
            stats["with_claims"] += 1
    
    # Print report
    print("=" * 70)
    print("ASU PATENTS STATISTICS REPORT")
    print("=" * 70)
    print(f"Total patents: {stats['total_patents']}")
    print()
    
    print("By XML Version:")
    for version, count in sorted(stats["by_version"].items()):
        print(f"  {version}: {count}")
    print()
    
    print("By Publication Year:")
    for year, count in sorted(stats["by_year"].items()):
        print(f"  {year}: {count}")
    print()
    
    print("By Kind Code:")
    for kind, count in sorted(stats["by_kind"].items()):
        print(f"  {kind}: {count}")
    print()
    
    print(f"Total inventors: {stats['inventors_count']}")
    print(f"Patents with CPC classifications: {stats['with_cpc']}")
    print(f"Patents with claims: {stats['with_claims']}")
    print("=" * 70)

if __name__ == "__main__":
    generate_report("output/")
```

---

## Tips and Best Practices

### Performance Tips

1. **Use SSD storage** for output directory when processing large files
2. **Monitor memory** with tools like `htop` during processing
3. **Process in batches** if dealing with very large datasets
4. **Use verbose mode** sparingly (only for debugging) as it slows processing

### Quality Assurance

1. **Always use error logging** to track issues
2. **Validate output** JSON files periodically
3. **Compare statistics** with expected numbers
4. **Keep backups** of parsed data

### Troubleshooting

1. **No ASU patents found?**
   - Verify input file contains patent data
   - Check XML format matches expected structure
   - Test ASU filter with known ASU patents

2. **Parse errors?**
   - Check error log for patterns
   - Verify XML is well-formed
   - Report unknown structures as issues

3. **Slow performance?**
   - Check disk I/O (use `iotop`)
   - Reduce verbose logging
   - Process smaller batches

---

## Additional Resources

- Main README: `README.md`
- DTD Reference: `data/dtd/patent-grant/`
- Test Data: `test-data/`
- Original Filter Script: `src/filter_ptgrxml.py`

---

**Version:** 1.0.0  
**Last Updated:** 2024