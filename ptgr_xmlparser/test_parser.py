"""Test script for PTGR XML Parser.

This script tests the parser with sample data from the test-data directory.
"""

import json
import logging
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from ptgr_xmlparser.asu_filter import belongs_to_asu
from ptgr_xmlparser.parser import PatentParser
from ptgr_xmlparser.version_detector import VersionDetector

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def test_version_detector():
    """Test the version detector with sample XML."""
    logger.info("Testing version detector...")

    # Test v4.x format detection
    v4_xml = """<?xml version="1.0" encoding="UTF-8"?>
    <us-patent-grant lang="EN" dtd-version="v4.0 2004-12-02" file="test.xml">
        <us-bibliographic-data-grant>
            <publication-reference>
                <document-id>
                    <country>US</country>
                    <doc-number>06846652</doc-number>
                    <kind>B2</kind>
                </document-id>
            </publication-reference>
        </us-bibliographic-data-grant>
    </us-patent-grant>"""

    detector = VersionDetector()
    version = detector.detect_version(v4_xml)
    logger.info(f"Detected version for v4.x sample: {version}")
    assert version is not None, "Failed to detect v4.x version"

    # Test ST32 format detection
    st32_xml = """<?xml version="1.0" encoding="UTF-8"?>
    <PATDOC DTD="2.5" STATUS="Build 20031001">
        <SDOBI>
            <B100>
                <B110>
                    <DNUM><PDAT>06737286</PDAT></DNUM>
                </B110>
            </B100>
        </SDOBI>
    </PATDOC>"""

    version = detector.detect_version(st32_xml)
    logger.info(f"Detected version for ST32 sample: {version}")
    assert version is not None, "Failed to detect ST32 version"

    logger.info("✓ Version detector tests passed")


def test_asu_filter():
    """Test ASU affiliation filtering."""
    logger.info("Testing ASU filter...")

    # Test positive cases
    assert belongs_to_asu(
        ["Arizona Board of Regents"], [], []
    ), "Should match ASU assignee"

    assert belongs_to_asu(
        ["THE ARIZONA BOARD OF REGENTS"], [], []
    ), "Should match ASU with 'THE'"

    assert belongs_to_asu(
        ["Arizona State University"], [], []
    ), "Should match Arizona State University"

    assert belongs_to_asu(
        [], ["Arizona Board of Regents"], []
    ), "Should match ASU applicant"

    # Test negative cases
    assert not belongs_to_asu(
        ["University of Arizona"], [], []
    ), "Should not match University of Arizona"

    assert not belongs_to_asu(
        ["Northern Arizona University"], [], []
    ), "Should not match NAU"

    assert not belongs_to_asu(
        ["Some Other University"], [], []
    ), "Should not match other universities"

    assert not belongs_to_asu([], [], []), "Should not match empty lists"

    logger.info("✓ ASU filter tests passed")


def test_parse_json_files():
    """Test parsing with pre-parsed JSON files from test-data."""
    logger.info("Testing with JSON files from test-data...")

    test_data_dir = Path(__file__).parent.parent.parent / "test-data"

    if not test_data_dir.exists():
        logger.warning(f"test-data directory not found: {test_data_dir}")
        return

    json_files = list(test_data_dir.glob("*.json"))
    if not json_files:
        logger.warning("No JSON files found in test-data")
        return

    logger.info(f"Found {len(json_files)} JSON files")

    for json_file in json_files:
        logger.info(f"Checking: {json_file.name}")

        with open(json_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        # Check if it's ST32 or v4.x format
        if "PATDOC" in data:
            logger.info(f"  - Format: ST32 (PATDOC)")
            # Extract patent number
            patent_num = (
                data.get("PATDOC", {})
                .get("SDOBI", {})
                .get("B100", {})
                .get("B110", {})
                .get("DNUM", {})
                .get("PDAT")
            )
            logger.info(f"  - Patent number: {patent_num}")

        elif "us-patent-grant" in data:
            logger.info(f"  - Format: v4.x (us-patent-grant)")
            dtd_version = data["us-patent-grant"].get("@dtd-version", "unknown")
            logger.info(f"  - DTD version: {dtd_version}")

            # Extract patent number
            patent_num = (
                data.get("us-patent-grant", {})
                .get("us-bibliographic-data-grant", {})
                .get("publication-reference", {})
                .get("document-id", {})
                .get("doc-number")
            )
            logger.info(f"  - Patent number: {patent_num}")

        else:
            logger.warning(f"  - Unknown format")

    logger.info("✓ JSON file inspection complete")


def test_full_parser():
    """Test the full parser workflow (if XML files are available)."""
    logger.info("Testing full parser workflow...")

    # This would require actual XML files
    # For now, just test initialization
    parser = PatentParser(output_dir="test_output")
    logger.info("✓ Parser initialization successful")

    stats = parser.get_statistics()
    logger.info(f"Initial stats: {stats}")


def main():
    """Run all tests."""
    logger.info("=" * 70)
    logger.info("PTGR XML Parser Test Suite")
    logger.info("=" * 70)

    try:
        test_version_detector()
        print()

        test_asu_filter()
        print()

        test_parse_json_files()
        print()

        test_full_parser()
        print()

        logger.info("=" * 70)
        logger.info("✓ All tests passed!")
        logger.info("=" * 70)

    except AssertionError as e:
        logger.error(f"✗ Test failed: {e}")
        sys.exit(1)
    except Exception as e:
        logger.error(f"✗ Unexpected error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
