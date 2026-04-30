"""
Technology JSON Parser - Unified interface for patent JSON data extraction.

This module provides functions to extract and normalize information from both
patent grant (PTGR) and patent application (APP) JSON files.
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Union


def load_json(file_path: Union[str, Path]) -> Dict[str, Any]:
    """
    Load a JSON file from the given path.

    Args:
        file_path: Path to the JSON file (grant or application)

    Returns:
        Dictionary containing the parsed JSON data

    Raises:
        FileNotFoundError: If the file doesn't exist
        json.JSONDecodeError: If the file is not valid JSON
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def get_type(json_data: Dict[str, Any]) -> str:
    """
    Detect whether the JSON data is from a grant or application.

    Detection is based on the presence of specific root keys:
    - Grant files have 'patent_info' key
    - Application files have 'application_info' and 'format' keys

    Args:
        json_data: Parsed JSON data dictionary

    Returns:
        Either "ptgr" or "app"
    """
    if "patent_info" in json_data:
        return "grant"
    elif (
        "application_info" in json_data
        or json_data.get("format") == "us-patent-application"
    ):
        return "application"
    else:
        # Fallback: try to infer from publication date and structure
        if "publication_info" in json_data:
            return "application"
        return "grant"


def get_title(json_data: Dict[str, Any]) -> Optional[str]:
    """
    Extract the title from patent data.

    Args:
        json_data: Parsed JSON data dictionary

    Returns:
        Title string or None if not found
    """
    return json_data.get("title")


def get_abstract(json_data: Dict[str, Any]) -> Optional[str]:
    """
    Extract the abstract from patent data.

    Args:
        json_data: Parsed JSON data dictionary

    Returns:
        Abstract string or None if not found
    """
    return json_data.get("abstract")


def get_description(json_data: Dict[str, Any]) -> Optional[str]:
    """
    Extract the description from patent data.

    Args:
        json_data: Parsed JSON data dictionary

    Returns:
        Description string or None if not found
    """
    return json_data.get("description")


def get_inventors(json_data: Dict[str, Any]) -> Optional[List[Dict[str, Any]]]:
    """
    Extract and normalize inventor information.

    Args:
        json_data: Parsed JSON data dictionary

    Returns:
        List of inventor dictionaries with normalized keys, or None if not found
        Each dictionary contains: name, first_name, last_name, address, sequence
    """
    inventors = json_data.get("inventors")
    if not inventors:
        return None

    normalized = []
    for inv in inventors:
        if isinstance(inv, dict):
            normalized.append(
                {
                    "name": inv.get("name"),
                    "first_name": inv.get("first_name"),
                    "middle_name": inv.get("middle_name", ""),
                    "last_name": inv.get("last_name"),
                    "address": inv.get("address", {}),
                    "sequence": inv.get("sequence"),
                }
            )
        elif isinstance(inv, str):
            normalized.append(
                {
                    "name": inv,
                    "first_name": None,
                    "middle_name": "",
                    "last_name": None,
                    "address": {},
                    "sequence": None,
                }
            )

    return normalized


def get_assignees(json_data: Dict[str, Any]) -> Optional[List[Dict[str, Any]]]:
    """
    Extract and normalize assignee information.

    For grants: use 'assignees_detailed' field
    For applications: use 'assignees' or 'applicants' fields

    Args:
        json_data: Parsed JSON data dictionary

    Returns:
        List of assignee dictionaries with normalized keys, or None if not found
        Each dictionary may contain: name, orgname, address, type
    """
    # Try assignees_detailed first (grants)
    assignees = json_data.get("assignees_detailed")

    # Fall back to assignees
    if not assignees:
        assignees = json_data.get("assignees")

    # Fall back to applicants for applications
    if not assignees:
        assignees = json_data.get("applicants")

    if not assignees:
        return None

    normalized = []
    for assignee in assignees:
        normalized_assignee = {}

        # Handle both organization and individual assignees
        if "orgname" in assignee:
            normalized_assignee["name"] = assignee.get("orgname")
            normalized_assignee["type"] = "organization"
        elif "name" in assignee:
            normalized_assignee["name"] = assignee.get("name")
            normalized_assignee["type"] = assignee.get("type", "individual")

        # Add other fields
        if "first_name" in assignee:
            normalized_assignee["first_name"] = assignee.get("first_name")
        if "last_name" in assignee:
            normalized_assignee["last_name"] = assignee.get("last_name")

        normalized_assignee["address"] = assignee.get("address", {})

        if "sequence" in assignee:
            normalized_assignee["sequence"] = assignee.get("sequence")

        normalized.append(normalized_assignee)

    return normalized


def get_applicants(json_data: Dict[str, Any]) -> Optional[List[Dict[str, Any]]]:
    """
    Extract and normalize applicant information (primarily for applications).

    Args:
        json_data: Parsed JSON data dictionary

    Returns:
        List of applicant dictionaries with normalized keys, or None if not found
    """
    applicants = json_data.get("applicants_detailed")

    if not applicants:
        applicants = json_data.get("applicants")

    if not applicants:
        return None

    normalized = []
    for applicant in applicants:
        normalized_applicant = {}

        # Handle both organization and individual applicants
        if "orgname" in applicant:
            normalized_applicant["name"] = applicant.get("orgname")
            normalized_applicant["type"] = "organization"
        elif "name" in applicant:
            normalized_applicant["name"] = applicant.get("name")
            normalized_applicant["type"] = applicant.get("type", "individual")

        # Add other fields
        if "first_name" in applicant:
            normalized_applicant["first_name"] = applicant.get("first_name")
        if "last_name" in applicant:
            normalized_applicant["last_name"] = applicant.get("last_name")

        normalized_applicant["address"] = applicant.get("address", {})

        if "sequence" in applicant:
            normalized_applicant["sequence"] = applicant.get("sequence")
        if "applicant_type" in applicant:
            normalized_applicant["applicant_type"] = applicant.get("applicant_type")

        normalized.append(normalized_applicant)

    return normalized


def get_cpc_codes(json_data: Dict[str, Any]) -> Optional[List[Dict[str, str]]]:
    """
    Extract CPC (Cooperative Patent Classification) codes.

    Only returns main classifications with full structured data.

    Args:
        json_data: Parsed JSON data dictionary

    Returns:
        List of CPC code dictionaries with section, class, subclass, main_group, subgroup
        or None if not found. Only includes 'main' type classifications.
    """
    classifications = json_data.get("classifications", {})
    cpc_list = classifications.get("cpc", [])

    if not cpc_list:
        return None

    # Filter for main/primary classifications only
    # Grants use "main", applications use "primary"
    main_cpc = [cpc for cpc in cpc_list if cpc.get("type") in ["main", "primary"]]

    if not main_cpc:
        return None

    normalized = []
    for cpc in main_cpc:
        normalized_cpc = {
            "section": cpc.get("section"),
            "class": cpc.get("class"),
            "subclass": cpc.get("subclass"),
            "main_group": cpc.get("main_group"),
            "subgroup": cpc.get("subgroup"),
        }
        normalized.append(normalized_cpc)

    return normalized


def get_ipc_codes(json_data: Dict[str, Any]) -> Optional[List[Dict[str, str]]]:
    """
    Extract IPC (International Patent Classification) codes.

    Args:
        json_data: Parsed JSON data dictionary

    Returns:
        List of IPC code dictionaries or None if not found
    """
    classifications = json_data.get("classifications", {})

    # Try different IPC field names
    ipc_list = classifications.get("ipc", [])
    if not ipc_list:
        ipc_list = classifications.get("ipcr", [])

    if not ipc_list:
        return None

    normalized = []
    for ipc in ipc_list:
        normalized_ipc = {
            "section": ipc.get("section"),
            "class": ipc.get("class"),
            "subclass": ipc.get("subclass"),
            "main_group": ipc.get("main_group"),
            "subgroup": ipc.get("subgroup"),
        }
        if "version" in ipc:
            normalized_ipc["version"] = ipc.get("version")
        normalized.append(normalized_ipc)

    return normalized


def get_national_codes(json_data: Dict[str, Any]) -> Optional[List[Dict[str, str]]]:
    """
    Extract national classification codes (e.g., US classification).

    Args:
        json_data: Parsed JSON data dictionary

    Returns:
        List of national classification dictionaries or None if not found
    """
    classifications = json_data.get("classifications", {})
    national = classifications.get("national", [])

    if not national:
        return None

    return national


def get_publication_date(json_data: Dict[str, Any]) -> Optional[datetime]:
    """
    Extract the publication date as a datetime object.

    Args:
        json_data: Parsed JSON data dictionary

    Returns:
        datetime object or None if not found or invalid format
    """
    doc_type = get_type(json_data)

    date_str = None
    if doc_type == "grant":
        patent_info = json_data.get("patent_info", {})
        date_str = patent_info.get("publication_date")
    else:  # application
        pub_info = json_data.get("publication_info", {})
        date_str = pub_info.get("publication_date")

    if not date_str:
        return None

    try:
        return datetime.strptime(date_str, "%Y-%m-%d")
    except (ValueError, TypeError):
        return None


def get_filing_date(json_data: Dict[str, Any]) -> Optional[datetime]:
    """
    Extract the filing/application date as a datetime object.

    Args:
        json_data: Parsed JSON data dictionary

    Returns:
        datetime object or None if not found or invalid format
    """
    doc_type = get_type(json_data)

    date_str = None
    if doc_type == "grant":
        patent_info = json_data.get("patent_info", {})
        date_str = patent_info.get("application_date")
    else:  # application
        app_info = json_data.get("application_info", {})
        date_str = app_info.get("filing_date")

    if not date_str:
        return None

    try:
        return datetime.strptime(date_str, "%Y-%m-%d")
    except (ValueError, TypeError):
        return None


def get_publication_number(json_data: Dict[str, Any]) -> Optional[str]:
    """
    Extract the publication number.

    Args:
        json_data: Parsed JSON data dictionary

    Returns:
        Publication number string or None if not found
    """
    doc_type = get_type(json_data)

    if doc_type == "grant":
        patent_info = json_data.get("patent_info", {})
        country = patent_info.get("country")
        number = patent_info.get("patent_number")
        kind = patent_info.get("kind_code")
    else:  # application
        pub_info = json_data.get("publication_info", {})
        country = pub_info.get("country")
        number = pub_info.get("publication_number")
        kind = pub_info.get("kind_code")

    if country is None and number is None and kind is None:
        return None
    return f"{country}-{number}-{kind}"


def get_application_number(json_data: Dict[str, Any]) -> Optional[str]:
    """
    Extract the application number.

    Args:
        json_data: Parsed JSON data dictionary

    Returns:
        Application number string or None if not found
    """
    doc_type = get_type(json_data)

    if doc_type == "grant":
        patent_info = json_data.get("patent_info", {})
        return patent_info.get("application_number")
    else:  # application
        app_info = json_data.get("application_info", {})
        return app_info.get("application_number")


def _detect_dependency(claim_text: str) -> Optional[str]:
    """Detect claim dependency reference from claim text (e.g. 'claim 1' → '1')."""
    import re

    m = re.search(r"\bclaim\s+(\d+)\b", claim_text, re.IGNORECASE)
    return m.group(1) if m else None


def get_claims(json_data: Dict[str, Any]) -> Optional[List[Dict[str, Any]]]:
    """
    Extract and structure claim information.

    Returns a list of claim dictionaries with ``number``, ``text``, and
    ``dependent_on`` keys.  ``dependent_on`` is either None (independent
    claim) or the claim number string it references.

    Args:
        json_data: Parsed JSON data dictionary

    Returns:
        List of claim dicts or None if not found
    """
    # First try to get claims from raw_data for complete text reconstruction
    raw_data = json_data.get("raw_data", {})

    # Try patent grant path first
    us_patent = raw_data.get("us-patent-grant", {})
    claims_section = us_patent.get("claims", {})
    raw_claims = claims_section.get("claim", [])

    # If not found, try patent application path
    if not raw_claims:
        us_patent_app = raw_data.get("us-patent-application", {})
        claims_section = us_patent_app.get("claims", {})
        raw_claims = claims_section.get("claim", [])

    # If still not found, try direct path in raw_data
    if not raw_claims:
        claims_section = raw_data.get("claims", {})
        raw_claims = claims_section.get("claim", [])

    if not raw_claims:
        # Fallback to simplified claims if raw_data not available
        claims = json_data.get("claims")
        if not claims:
            return None

        normalized = []
        for claim in claims:
            text = claim.get("claim_text", "")
            normalized.append(
                {
                    "number": claim.get("claim_number", ""),
                    "text": text,
                    "dependent_on": _detect_dependency(text),
                }
            )

        return normalized

    def extract_text_recursive(claim_text_obj):
        """Recursively extract and concatenate all text from claim-text structure."""
        if isinstance(claim_text_obj, str):
            return claim_text_obj

        if isinstance(claim_text_obj, list):
            # Handle lists by recursing on each element and joining
            result_parts = []
            for item in claim_text_obj:
                result_parts.append(extract_text_recursive(item))
            return " ".join(result_parts)

        if not isinstance(claim_text_obj, dict):
            return ""

        parts = []

        # Handle chemistry images - convert to ##STR##### format
        if "chemistry" in claim_text_obj:
            chem = claim_text_obj["chemistry"]
            if isinstance(chem, dict):
                chem_num = chem.get("@num", "")
                if chem_num:
                    parts.append(f"##STR{chem_num}## ")

        # Handle bold text (claim numbers) - prepend to main text
        bold_text = claim_text_obj.get("b", "")
        if bold_text:
            # Bold text can be a string or a list
            if isinstance(bold_text, list):
                bold_text = " ".join(str(b) for b in bold_text)
            parts.append(bold_text)

        # Get the main text
        main_text = claim_text_obj.get("#text", "")
        if main_text:
            # Replace claim-ref placeholder with actual reference
            if "claim-ref" in claim_text_obj:
                claim_ref = claim_text_obj["claim-ref"]
                if isinstance(claim_ref, dict):
                    ref_text = claim_ref.get("#text", "")
                    # Replace the placeholder with the actual reference
                    # Keep the comma if it exists in the original
                    main_text = main_text.replace(" of ,", f" of {ref_text},")
                    main_text = main_text.replace(" of  ", f" of {ref_text} ")

            # Handle superscripts - inject .sup.N after capital letters in sequence
            if "sup" in claim_text_obj:
                import re

                sup_values = claim_text_obj["sup"]
                if not isinstance(sup_values, list):
                    sup_values = [sup_values]

                # Find all variable letters and add superscripts
                # Variables can be: single capital (X, M, N, etc.) or specific two-letter combos (Cy, As, Bi, etc.)
                result = []
                sup_index = 0
                i = 0
                while i < len(main_text):
                    if i < len(main_text) and main_text[i].isupper():
                        next_char = main_text[i + 1] if i + 1 < len(main_text) else ""

                        # Check for two-letter variables (Cy, As, Bi, Ge, Si, Se, etc.)
                        if next_char == "y" or next_char in ["s", "i", "e"] and i > 0:
                            # Check what comes after
                            after = main_text[i + 2] if i + 2 < len(main_text) else ""
                            if (
                                after in [",", " ", ";", ".", ")"]
                                or after.isupper()
                                or after == ""
                                or after.islower()
                            ):
                                # This is a two-letter variable
                                letter = main_text[i : i + 2]
                                if sup_index < len(sup_values):
                                    result.append(
                                        f"{letter}.sup.{sup_values[sup_index]}"
                                    )
                                    sup_index += 1
                                    # If directly followed by lowercase word, add space
                                    if after.islower():
                                        result.append(" ")
                                else:
                                    result.append(letter)
                                i += 2
                                continue

                        # Single capital letter variable
                        if sup_index < len(sup_values):
                            result.append(f"{main_text[i]}.sup.{sup_values[sup_index]}")
                            sup_index += 1
                            # If directly followed by lowercase letter (forming a word), add space
                            if next_char.islower():
                                result.append(" ")
                        else:
                            result.append(main_text[i])
                        i += 1
                    else:
                        result.append(main_text[i])
                        i += 1
                main_text = "".join(result)

            # Handle subscripts - inject .sub.N after capital letters in sequence
            if "sub" in claim_text_obj:
                import re

                sub_values = claim_text_obj["sub"]
                if not isinstance(sub_values, list):
                    sub_values = [sub_values]

                # Find all numeric patterns and replace them with subscripted versions
                result = []
                sub_index = 0
                i = 0
                while i < len(main_text):
                    # Look for capital letters that should get subscripts
                    if i < len(main_text) and main_text[i].isupper():
                        letter = main_text[i]
                        if i + 1 < len(main_text) and main_text[i + 1].islower():
                            letter += main_text[i + 1]
                            i += 1

                        # Check if this letter should get a subscript
                        # (Only if not already has .sup. and there are sub values left)
                        if ".sup." not in letter and sub_index < len(sub_values):
                            # Check the next character - if it's a digit or specific pattern, add subscript
                            if i + 1 < len(main_text) and (
                                main_text[i + 1].isdigit()
                                or main_text[i + 1] in [",", " ", ";", "."]
                            ):
                                result.append(f"{letter}.sub.{sub_values[sub_index]}")
                                sub_index += 1
                                i += 1
                                continue
                        result.append(letter)
                        i += 1
                    else:
                        result.append(main_text[i])
                        i += 1
                main_text = "".join(result)

            parts.append(main_text)

        # Get nested claim-text elements
        nested = claim_text_obj.get("claim-text", [])
        if isinstance(nested, str):
            parts.append(nested)
        elif isinstance(nested, list):
            for item in nested:
                result = extract_text_recursive(item)
                parts.append(result)
        elif isinstance(nested, dict):
            result = extract_text_recursive(nested)
            parts.append(result)

        # Ensure all parts are strings before joining
        str_parts = []
        for part in parts:
            if isinstance(part, str):
                str_parts.append(part)
            elif isinstance(part, list):
                # Flatten lists
                for item in part:
                    if isinstance(item, str):
                        str_parts.append(item)
            elif part is not None:
                str_parts.append(str(part))

        # Join parts with space if main text exists and has nested elements
        if main_text and nested:
            # If we have bold text, include it at the start
            if bold_text:
                return bold_text + main_text + " " + "".join(str_parts[2:])
            return main_text + " " + "".join(str_parts[1:])
        return "".join(str_parts)

    normalized = []

    for claim in raw_claims:
        # Handle case where claim is a string instead of dict
        if isinstance(claim, str):
            normalized.append(
                {
                    "number": "",
                    "text": claim,
                    "dependent_on": _detect_dependency(claim),
                }
            )
            continue

        if not isinstance(claim, dict):
            continue

        claim_num = claim.get("@num", "")
        claim_text_obj = claim.get("claim-text")

        if not claim_text_obj:
            continue

        # Handle both dict and list formats for claim-text
        if isinstance(claim_text_obj, list):
            # Multiple claim-text elements at top level
            full_text = ""
            for ct in claim_text_obj:
                full_text += extract_text_recursive(ct)
        else:
            # Single claim-text object
            full_text = extract_text_recursive(claim_text_obj)

        normalized.append(
            {
                "number": claim_num,
                "text": full_text,
                "dependent_on": _detect_dependency(full_text),
            }
        )

    return normalized


def test_get_claims():
    """Test the get_claims function with US-10671735-B2.json"""
    # file tests/data/ptgr/US-10671735-B2.json
    expected = [
        "1. A method for security optimization of a machine-learning based biometric security system (BSS), the method comprising: acquiring a dataset comprising a plurality of raw biometric signals corresponding to one or more subjects;performing pre-processing on the raw biometric signals to generate conditioned biometric signals;performing feature extraction on the conditioned biometric signals using a given feature extraction method to extract a plurality of feature vectors corresponding to the one or more subjects;training a classifier of the given machine-learning based BSS to classify given ones of the plurality of feature vectors into a corresponding subject class, wherein the conditioned biometric signals further include an indication of the correct corresponding subject class for each of the plurality of feature vectors; andcalculating, based at least in part on the trained classifier, a security strength of the given machine-learning based BSS, the calculating comprising determining a guessing entropy of the given machine-learning based BSS against an adversarial attack.",
        "2. The method of claim 1, wherein training the classifier further comprises generating, for each given subject of the one or more subjects, a training data set by dividing the plurality of feature vectors into a training subject class and a training system class, wherein: the training subject class comprises the feature vectors associated with the given subject; andthe training system class comprises the remaining feature vectors not associated with the given subject.",
        "3. The method of claim 1, wherein calculating the security strength comprises: calculating a normal response volume comprising the set of acceptable input feature vectors the trained classifier would classify into the correct corresponding subject class;calculating a suspicion response volume comprising the set of input feature vectors the trained classifier would not classify into the correct corresponding subject class;calculating a system response volume as the combination of the normal response volume and the suspicion response volume; andcalculating the guessing entropy as the base two logarithm of the system response volume divided by the normal response volume.",
        "4. The method of claim 1, wherein calculating the security strength comprises performing a security strength calculation trial of the machine-learning based BSS with respect to a given subject of the one or more subjects by: generating, from an interval between a minimum feature bound of the feature vectors to a maximum feature bound of the feature vectors, one or more random values to form a test feature vector;inputting the test feature vector into a simulated classifier corresponding to the trained classifier;in response to the simulated classifier classifying the test feature vector into a normal response class, calculating the guessing entropy as the number of iterations required for the simulated classifier to classify the test feature vector into the normal response class; andin response to the simulated classifier classifying the test feature vector into a suspicion response class: generating an additional test feature vector;inputting the additional test feature vector into the simulated classifier; andrepeating the steps above.",
        "5. The method of claim 4, further comprising: performing a security strength calculation trial of the machine-learning based BSS with respect to each given subject of the one or more subjects; andcalculating the guessing entropy as the mean of the guessing entropy calculated for each given subject of the one or more subjects.",
        "6. The method of claim 4, further comprising performing a fitness check on the test feature vector in order to detect a replay attack, the fitness check comprising an NRMSD (Normalized Root Mean Square Deviation) between the test feature vector and each one of the extracted plurality of feature vectors.",
        "7. The method of claim 1, wherein the machine-learning based BSS comprises one or more of: a neural network machine learning algorithm;a Naïve Bayes Classifier (NBC); anda Support Vector Machine (SVM).",
        "8. The method of claim 1, wherein the raw biometric signals comprise EEG (electroencephalogram) data and the BSS is an ESS (EEG-based Security System).",
        "9. The method of claim 1, wherein pre-processing comprises applying one or more of: a zero-mean algorithm, a unit-variance algorithm, and a finite element response (FIR) filter algorithm.",
        "10. The method of claim 1, wherein the given feature extraction method comprises one or more of: a Fast Fourier Transform (FFT);a Discrete Wavelet Transform (DFT); andan Auto-Regression (AR) algorithm.",
        "11. The method of claim 1, wherein the adversarial attack is one or more of: a spoofing attack comprising a spoofed feature vector; anda brute-force attack comprising a test feature vector having one or more altered or randomly generated values.",
        "12. The method of claim 3, wherein the adversarial attack is a successful spoofing attack comprising a spoofed feature vector, wherein the spoofed feature vector: lies within the system response volume; anddoes not lie within the volume corresponding to a hypersphere having a pre-defined radius centered about each feature vector.",
        "13. A security optimization apparatus for a machine-learning based biometric security system (BSS), the apparatus comprising: a data acquisition system, the data acquisition system configured to acquire a dataset comprising a plurality of raw biometric signals corresponding to one or more subjects;a data pre-processing system, the data pre-processing system configured to perform pre-processing on the raw biometric signals to generate conditioned biometric signals;a feature extractor, the feature extractor consisting of a given feature extraction method for extracting from the conditioned biometric signals a plurality of feature vectors corresponding to the one or more subjects;a classifier training system, the classifier training system training a classifier of the given machine-learning based BSS to classify given ones of the plurality of feature vectors into a corresponding subject class, wherein the conditioned biometric signals further include an indication of the correct corresponding subject class for each of the plurality of feature vectors; anda security strength analysis system, the security strength analysis system configured to calculate, based at least in part on the trained classifier, a security strength of the given machine-learning based BSS, the calculating comprising determining a guessing entropy of the given machine-learning based BSS against an adversarial attack.",
        "14. The security optimization apparatus of claim 13, wherein the classifier training system generates, for each given subject of the one or more subjects, a training data set by dividing the plurality of feature vectors into a training subject class and a training system class, wherein: the training subject class comprises the feature vectors associated with the given subject; andthe training system class comprises the remaining feature vectors not associated with the given subject.",
        "15. The security optimization apparatus of claim 13, wherein the security strength analysis system is configured to: calculate a normal response volume comprising the set of acceptable input feature vectors the trained classifier would classify into the correct corresponding subject class;calculate a suspicion response volume comprising the set of input feature vectors the trained classifier would not classify into the correct corresponding subject class;calculate a system response volume as the combination of the normal response volume and the suspicion response volume; andcalculate the guessing entropy as the base two logarithm of the system response volume divided by the normal response volume.",
        "16. The security optimization apparatus of claim 13, wherein the security strength analysis system performs a security strength calculation trial of the machine-learning based BSS with respect to a given subject of the one or more subjects by: generating, from an interval between a minimum feature bound of the feature vectors to a maximum feature bound of the feature vectors, one or more random values to form a test feature vector;inputting the test feature vector into a simulated classifier corresponding to the trained classifier;in response to the simulated classifier classifying the test feature vector into a normal response class, calculating the guessing entropy as the number of iterations required for the simulated classifier to classify the test feature vector into the normal response class; andin response to the simulated classifier classifying the test feature vector into a suspicion response class: generating an additional test feature vector;inputting the additional test feature vector into the simulated classifier; andrepeating the steps above.",
        "17. The security optimization apparatus of claim 16, wherein the security strength analysis system performs a security strength calculation trial of the machine-learning based BSS with respect to each given subject of the one or more subjects; andcalculates the guessing entropy as the mean of the guessing entropy calculated for each given subject of the one or more subjects.",
        "18. The security optimization apparatus of claim 16, wherein the security strength analysis system performs a fitness check on the test feature vector in order to detect a replay attack, the fitness check comprising an NRMSD (Normalized Root Mean Square Deviation) between the test feature vector and each one of the extracted plurality of feature vectors.",
        "19. The security optimization apparatus of claim 13, wherein the machine-learning based BSS comprises one or more of: a neural network machine learning algorithm;a Naïve Bayes Classifier (NBC); anda Support Vector Machine (SVM).",
        "20. The security optimization apparatus of claim 13, wherein the feature extractor comprises one or more of: a Fast Fourier Transform (FFT), a Discrete Wavelet Transform (DFT), and an Auto-Regression (AR) algorithm, as the given feature extraction method.",
    ]

    # Load the test file
    json_data = load_json("tests/data/ptgr/US-10671735-B2.json")

    # Get claims
    result = get_claims(json_data)

    # Compare
    assert result is not None, "get_claims returned None"

    assert result == expected


def get_citations(
    json_data: Dict[str, Any],
) -> Optional[Dict[str, List[Dict[str, Any]]]]:
    """
    Extract citation/reference information.

    Args:
        json_data: Parsed JSON data dictionary

    Returns:
        Dictionary with 'patent_citations' and 'non_patent_citations' keys,
        each containing a list of citation dictionaries, or None if not found
    """
    citations = json_data.get("citations")

    if not citations:
        # Try alternative field names
        citations = json_data.get("references_cited")

    if not citations:
        return None

    # Handle both list and dict formats
    if isinstance(citations, dict):
        # Already in the correct format
        return citations
    elif isinstance(citations, list):
        # Convert list format to dict format
        return {"patent_citations": citations, "non_patent_citations": []}

    return None
