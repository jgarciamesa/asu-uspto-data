#!/usr/bin/env python3
"""Unit tests for ASU filtering with address disambiguation.

Tests the enhanced ASU filter that uses address information (city) to
distinguish between ASU (Tempe) and University of Arizona (Tucson).
"""

# Add parent directory to path for imports
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

try:
    from ptgr_xmlparser.asu_filter import belongs_to_asu
except ModuleNotFoundError:
    # If running from src directory
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))
    from ptgr_xmlparser.asu_filter import belongs_to_asu


class TestASUFilter(unittest.TestCase):
    """Test cases for ASU filtering functionality."""

    def test_asu_tempe_with_address(self):
        """Test that Arizona Board of Regents in Tempe is identified as ASU."""
        assignees = [
            {
                "name": "ARIZONA BOARD OF REGENTS",
                "type": "organization",
                "address": {
                    "city": "Tempe",
                    "state": "AZ",
                    "country": "US",
                },
            }
        ]
        self.assertTrue(
            belongs_to_asu(assignees, [], []),
            "Should match ASU for Arizona Board of Regents in Tempe",
        )

    def test_asu_phoenix_with_address(self):
        """Test that Arizona Board of Regents in Phoenix is identified as ASU."""
        assignees = [
            {
                "name": "ARIZONA BOARD OF REGENTS",
                "type": "organization",
                "address": {
                    "city": "Phoenix",
                    "state": "AZ",
                    "country": "US",
                },
            }
        ]
        self.assertTrue(
            belongs_to_asu(assignees, [], []),
            "Should match ASU for Arizona Board of Regents in Phoenix",
        )

    def test_asu_scottsdale_with_address(self):
        """Test that Arizona Board of Regents in Scottsdale is identified as ASU."""
        assignees = [
            {
                "name": "ARIZONA BOARD OF REGENTS",
                "type": "organization",
                "address": {
                    "city": "Scottsdale",
                    "state": "AZ",
                    "country": "US",
                },
            }
        ]
        self.assertTrue(
            belongs_to_asu(assignees, [], []),
            "Should match ASU for Arizona Board of Regents in Scottsdale",
        )

    def test_asu_mesa_with_address(self):
        """Test that Arizona Board of Regents in Mesa is identified as ASU."""
        assignees = [
            {
                "name": "ARIZONA BOARD OF REGENTS",
                "type": "organization",
                "address": {
                    "city": "Mesa",
                    "state": "AZ",
                    "country": "US",
                },
            }
        ]
        self.assertTrue(
            belongs_to_asu(assignees, [], []),
            "Should match ASU for Arizona Board of Regents in Mesa",
        )

    def test_asu_glendale_with_address(self):
        """Test that Arizona Board of Regents in Glendale is identified as ASU."""
        assignees = [
            {
                "name": "ARIZONA BOARD OF REGENTS",
                "type": "organization",
                "address": {
                    "city": "Glendale",
                    "state": "AZ",
                    "country": "US",
                },
            }
        ]
        self.assertTrue(
            belongs_to_asu(assignees, [], []),
            "Should match ASU for Arizona Board of Regents in Glendale",
        )

    def test_uofa_tucson_with_address(self):
        """Test that Arizona Board of Regents in Tucson is NOT identified as ASU."""
        assignees = [
            {
                "name": "The Arizona Board of Regents",
                "type": "organization",
                "address": {
                    "city": "Tucson",
                    "state": "AZ",
                    "country": "US",
                },
            }
        ]
        self.assertFalse(
            belongs_to_asu(assignees, [], []),
            "Should NOT match ASU for Arizona Board of Regents in Tucson (U of A)",
        )

    def test_arizona_state_university(self):
        """Test explicit Arizona State University name."""
        assignees = [{"name": "Arizona State University", "type": "organization"}]
        self.assertTrue(
            belongs_to_asu(assignees, [], []),
            "Should match explicit Arizona State University",
        )

    def test_asu_with_for_and_on_behalf(self):
        """Test long form ASU assignee name."""
        assignees = [
            {
                "name": "ARIZONA BOARD OF REGENTS FOR AND ON BEHALF OF ARIZONA STATE",
                "type": "organization",
            }
        ]
        self.assertTrue(
            belongs_to_asu(assignees, [], []),
            "Should match long form ASU name",
        )

    def test_university_of_arizona_exclusion(self):
        """Test that University of Arizona is explicitly excluded."""
        assignees = [{"name": "University of Arizona", "type": "organization"}]
        self.assertFalse(
            belongs_to_asu(assignees, [], []),
            "Should NOT match University of Arizona",
        )

    def test_northern_arizona_university_exclusion(self):
        """Test that Northern Arizona University is excluded."""
        assignees = [{"name": "Northern Arizona University", "type": "organization"}]
        self.assertFalse(
            belongs_to_asu(assignees, [], []),
            "Should NOT match Northern Arizona University",
        )

    def test_nau_flagstaff_with_address(self):
        """Test that Arizona Board of Regents in Flagstaff is NOT identified as ASU (NAU)."""
        assignees = [
            {
                "name": "ARIZONA BOARD OF REGENTS",
                "type": "organization",
                "address": {
                    "city": "Flagstaff",
                    "state": "AZ",
                    "country": "US",
                },
            }
        ]
        self.assertFalse(
            belongs_to_asu(assignees, [], []),
            "Should NOT match ASU for Arizona Board of Regents in Flagstaff (NAU)",
        )

    def test_string_input_backward_compatibility(self):
        """Test that string inputs still work (backward compatibility)."""
        assignees = ["Arizona State University"]
        self.assertTrue(
            belongs_to_asu(assignees, [], []),
            "Should work with string inputs for backward compatibility",
        )

    def test_regents_without_address_accepts_match(self):
        """Test that regents match without address info (assumes ASU unless excluded city)."""
        assignees = [{"name": "ARIZONA BOARD OF REGENTS", "type": "organization"}]
        # Without address, we accept the match (assumes ASU since it's most common)
        self.assertTrue(
            belongs_to_asu(assignees, [], []),
            "Should accept regents match when no address info available",
        )

    def test_applicant_matching(self):
        """Test that applicants are checked for ASU affiliation."""
        applicants = [
            {
                "name": "ARIZONA BOARD OF REGENTS",
                "type": "organization",
                "address": {"city": "Tempe", "state": "AZ"},
            }
        ]
        self.assertTrue(
            belongs_to_asu([], applicants, []),
            "Should match ASU through applicant field",
        )

    def test_mixed_assignees_with_asu(self):
        """Test multiple assignees where one is ASU."""
        assignees = [
            {"name": "Some Other Company", "type": "organization"},
            {
                "name": "ARIZONA BOARD OF REGENTS",
                "type": "organization",
                "address": {"city": "Tempe", "state": "AZ"},
            },
            {"name": "Another Company", "type": "organization"},
        ]
        self.assertTrue(
            belongs_to_asu(assignees, [], []),
            "Should match when one of multiple assignees is ASU",
        )

    def test_empty_inputs(self):
        """Test that empty inputs return False."""
        self.assertFalse(
            belongs_to_asu([], [], []), "Should return False for empty inputs"
        )

    def test_case_insensitive_city_matching(self):
        """Test that city matching is case-insensitive."""
        assignees = [
            {
                "name": "ARIZONA BOARD OF REGENTS",
                "type": "organization",
                "address": {
                    "city": "tempe",  # lowercase
                    "state": "AZ",
                },
            }
        ]
        self.assertTrue(
            belongs_to_asu(assignees, [], []),
            "Should match ASU with lowercase city name",
        )

    def test_fuzzy_matching_threshold(self):
        """Test fuzzy matching with slight variations in name."""
        # "ARIZONA STATE UNIVERSITY" should match even with minor variations
        assignees = [{"name": "ARIZONA STATE UNIV", "type": "organization"}]
        self.assertTrue(
            belongs_to_asu(assignees, [], [], threshold=80),
            "Should match with fuzzy matching",
        )

    def test_asu_substring_in_applicant(self):
        """Test that ASU substring in applicant name is matched."""
        applicants = [
            {
                "name": "John Doe, Arizona State University",
                "type": "individual",
            }
        ]
        self.assertTrue(
            belongs_to_asu([], applicants, []),
            "Should match ASU substring in applicant name",
        )

    def test_orgname_field_support(self):
        """Test that orgname field is supported in addition to name field."""
        assignees = [
            {
                "orgname": "ARIZONA BOARD OF REGENTS",
                "type": "organization",
                "address": {"city": "Tempe", "state": "AZ"},
            }
        ]
        self.assertTrue(
            belongs_to_asu(assignees, [], []),
            "Should extract name from orgname field",
        )


class TestAddressDisambiguation(unittest.TestCase):
    """Specific tests for address-based disambiguation logic."""

    def test_asu_location_variations(self):
        """Test various ASU campus locations."""
        # ASU has campuses in multiple cities - all should be accepted
        asu_cities = [
            "Tempe",
            "Phoenix",
            "Scottsdale",
            "Mesa",
            "Glendale",
            "TEMPE",
            "tempe",
        ]

        for city in asu_cities:
            with self.subTest(city=city):
                assignees = [
                    {
                        "name": "ARIZONA BOARD OF REGENTS",
                        "address": {"city": city},
                    }
                ]
                self.assertTrue(
                    belongs_to_asu(assignees, [], []),
                    f"Should match ASU for city: {city}",
                )

    def test_excluded_location_variations(self):
        """Test excluded cities (U of A and NAU)."""
        # Tucson = University of Arizona, Flagstaff = Northern Arizona University
        excluded_cities = [
            "Tucson",
            "TUCSON",
            "tucson",
            "Tucson, AZ",
            "Flagstaff",
            "FLAGSTAFF",
        ]

        for city in excluded_cities:
            with self.subTest(city=city):
                assignees = [
                    {
                        "name": "ARIZONA BOARD OF REGENTS",
                        "address": {"city": city},
                    }
                ]
                self.assertFalse(
                    belongs_to_asu(assignees, [], []),
                    f"Should NOT match ASU for excluded city: {city}",
                )

    def test_unknown_arizona_city_accepts_match(self):
        """Test that unknown Arizona cities accept the match (assumes ASU)."""
        # If it's an Arizona city we don't recognize, assume ASU since they have many locations
        unknown_cities = ["Gilbert", "Chandler", "Peoria", "Lake Havasu City"]

        for city in unknown_cities:
            with self.subTest(city=city):
                assignees = [
                    {
                        "name": "ARIZONA BOARD OF REGENTS",
                        "address": {"city": city, "state": "AZ"},
                    }
                ]
                self.assertTrue(
                    belongs_to_asu(assignees, [], []),
                    f"Should match ASU for unknown AZ city: {city} (exclusion approach)",
                )

    def test_missing_address_field(self):
        """Test when address field is missing entirely."""
        assignees = [{"name": "ARIZONA BOARD OF REGENTS", "type": "organization"}]
        # Should accept match when address is missing (assumes ASU)
        self.assertTrue(
            belongs_to_asu(assignees, [], []),
            "Should accept match when address field is missing",
        )

    def test_empty_city_field(self):
        """Test when city field is empty or None."""
        assignees = [
            {
                "name": "ARIZONA BOARD OF REGENTS",
                "address": {"city": "", "state": "AZ"},
            }
        ]
        # Should accept match when city is empty (assumes ASU)
        self.assertTrue(
            belongs_to_asu(assignees, [], []),
            "Should accept match when city field is empty",
        )

        assignees = [
            {
                "name": "ARIZONA BOARD OF REGENTS",
                "address": {"city": None, "state": "AZ"},
            }
        ]
        self.assertTrue(
            belongs_to_asu(assignees, [], []),
            "Should accept match when city field is None",
        )


def run_tests():
    """Run all tests and print results."""
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    # Add all test cases
    suite.addTests(loader.loadTestsFromTestCase(TestASUFilter))
    suite.addTests(loader.loadTestsFromTestCase(TestAddressDisambiguation))

    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    # Return exit code
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(run_tests())
