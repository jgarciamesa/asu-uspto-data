"""V4x Application Parser - Parser for us-patent-application XML format (v4.0-v4.6).

This module handles parsing of patent application XML files using the
us-patent-application DTD format (versions 4.0 through 4.6).

DTD Version Changes:
- v4.0-v4.2: Uses 'parties' → 'applicants' → 'applicant'
- v4.3+: Uses 'us-parties' → 'us-applicants' → 'us-applicant'
"""

import logging
from typing import Any, Dict, List, Optional

from .base_parser import BaseApplicationParser

logger = logging.getLogger(__name__)


class V4xApplicationParser(BaseApplicationParser):
    """Parser for us-patent-application format (v4.0-v4.6).

    This parser is DTD-version-aware and uses different element paths
    based on the detected version to handle structural changes in the schema.
    """

    def parse(self, xml_dict: Dict[str, Any]) -> Dict[str, Any]:
        """
        Parse a us-patent-application XML document.

        Args:
            xml_dict: Dictionary representation of the XML document

        Returns:
            Dictionary containing parsed application data
        """
        try:
            root = xml_dict.get("us-patent-application", {})
            if not root:
                raise ValueError("Invalid v4.x document: missing root element")

            # Detect DTD version for version-aware parsing
            dtd_version = self._detect_dtd_version(root)
            logger.debug(f"Detected DTD version: {dtd_version}")

            result = {
                "format": "us-patent-application",
                "application_info": self._extract_application_info(root),
                "publication_info": self._extract_publication_info(root),
                "title": self._extract_title(root),
                "abstract": self._extract_abstract(root),
                "description": self._extract_description(root),
                "inventors": self._extract_inventors(root, dtd_version),
                "applicants": self._extract_applicants(root, dtd_version),
                "assignees": self._extract_assignees(root, dtd_version),
                "correspondence": self._extract_correspondence(root, dtd_version),
                "classifications": self._extract_classifications(root),
                "claims": self._extract_claims(root),
                "citations": self._extract_citations(root),
                "related_documents": self._extract_related_documents(root),
                "inventor_names": [],
                "applicant_names": [],
                "assignee_names": [],
                "raw_data": root,
            }

            # Extract name lists for easy access
            result["inventor_names"] = [
                inv.get("name", "") for inv in result["inventors"] if inv.get("name")
            ]
            result["applicant_names"] = [
                app.get("name", "") for app in result["applicants"] if app.get("name")
            ]
            result["assignee_names"] = [
                asg.get("name", "") for asg in result["assignees"] if asg.get("name")
            ]

            return result

        except Exception as e:
            logger.error(f"Error parsing v4.x document: {e}", exc_info=True)
            raise

    def _detect_dtd_version(self, root: Dict[str, Any]) -> str:
        """Detect the DTD version from the root element.

        Args:
            root: The root us-patent-application element

        Returns:
            Version string (e.g., "v4.0", "v4.3", etc.)
        """
        dtd_version_attr = root.get("@dtd-version", "")

        # Parse version from attribute like "v40 2004-12-02" or "v4.3"
        import re

        match = re.search(r"v(\d)\.?(\d)", dtd_version_attr, re.IGNORECASE)
        if match:
            major = match.group(1)
            minor = match.group(2)
            return f"v{major}.{minor}"

        # If no version found, try to infer from document structure
        biblio = self._ensure_dict(root.get("us-bibliographic-data-application", {}))
        if "us-parties" in biblio:
            # v4.3+ uses us-parties
            return "v4.3"
        elif "parties" in biblio:
            # v4.0-4.2 uses parties
            return "v4.0"

        # Default to v4.0 as fallback
        logger.warning("Could not detect DTD version, defaulting to v4.0")
        return "v4.0"

    def _is_v43_or_later(self, version: str) -> bool:
        """Check if the version is 4.3 or later.

        Args:
            version: Version string (e.g., "v4.0", "v4.3")

        Returns:
            True if version is 4.3 or later, False otherwise
        """
        import re

        match = re.search(r"v(\d)\.(\d)", version)
        if match:
            major = int(match.group(1))
            minor = int(match.group(2))
            return major > 4 or (major == 4 and minor >= 3)
        return False

    def _extract_application_info(self, root: Dict[str, Any]) -> Dict[str, Any]:
        """Extract application filing information."""
        biblio = self._ensure_dict(root.get("us-bibliographic-data-application", {}))
        app_ref = self._ensure_dict(biblio.get("application-reference", {}))
        doc_id = self._ensure_dict(app_ref.get("document-id", {}))

        return {
            "application_number": self._extract_text(doc_id.get("doc-number")),
            "country": self._extract_text(doc_id.get("country", "US")),
            "filing_date": self._format_date(self._extract_text(doc_id.get("date"))),
            "series_code": self._extract_text(biblio.get("us-application-series-code")),
            "application_type": app_ref.get("@appl-type", ""),
        }

    def _extract_publication_info(self, root: Dict[str, Any]) -> Dict[str, Any]:
        """Extract publication information."""
        biblio = self._ensure_dict(root.get("us-bibliographic-data-application", {}))
        pub_ref = self._ensure_dict(biblio.get("publication-reference", {}))
        doc_id = self._ensure_dict(pub_ref.get("document-id", {}))

        return {
            "publication_number": self._extract_text(doc_id.get("doc-number")),
            "kind_code": self._extract_text(doc_id.get("kind")),
            "publication_date": self._format_date(
                self._extract_text(doc_id.get("date"))
            ),
            "country": self._extract_text(doc_id.get("country", "US")),
        }

    def _extract_title(self, root: Dict[str, Any]) -> str:
        """Extract title of invention."""
        biblio = self._ensure_dict(root.get("us-bibliographic-data-application", {}))
        return self._extract_text(biblio.get("invention-title", ""))

    def _extract_abstract(self, root: Dict[str, Any]) -> str:
        """Extract abstract text."""
        abstract = self._ensure_dict(root.get("abstract", {}))
        paragraphs = self._ensure_list(abstract.get("p", []))

        text_parts = []
        for para in paragraphs:
            para_dict = self._ensure_dict(para)
            text = self._extract_text(para_dict.get("#text", para_dict))
            if text:
                text_parts.append(text)

        return " ".join(text_parts)

    def _extract_description(self, root: Dict[str, Any]) -> str:
        """Extract description text."""
        description = self._ensure_dict(root.get("description", {}))

        text_parts = []

        # Extract from all paragraph elements
        paragraphs = self._ensure_list(description.get("p", []))
        for para in paragraphs:
            para_dict = self._ensure_dict(para)
            text = self._extract_text(para_dict.get("#text", para_dict))
            if text:
                text_parts.append(text)

        # Also check for description-of-drawings and other sections
        for section_key in [
            "description-of-drawings",
            "detailed-description",
            "summary-of-invention",
            "technical-field",
            "background-art",
        ]:
            section = self._ensure_dict(description.get(section_key, {}))
            section_paras = self._ensure_list(section.get("p", []))
            for para in section_paras:
                para_dict = self._ensure_dict(para)
                text = self._extract_text(para_dict.get("#text", para_dict))
                if text:
                    text_parts.append(text)

        return " ".join(text_parts)

    def _extract_inventors(
        self, root: Dict[str, Any], dtd_version: str
    ) -> List[Dict[str, Any]]:
        """Extract inventor information from applicants.

        Args:
            root: The root us-patent-application element
            dtd_version: Detected DTD version string

        Returns:
            List of inventor dictionaries
        """
        biblio = self._ensure_dict(root.get("us-bibliographic-data-application", {}))
        is_v43_plus = self._is_v43_or_later(dtd_version)

        # Get parties section based on version
        if is_v43_plus:
            parties = self._ensure_dict(biblio.get("us-parties", {}))
            applicants_section = self._ensure_dict(parties.get("us-applicants", {}))
            applicants_list = self._ensure_list(
                applicants_section.get("us-applicant", [])
            )
        else:
            parties = self._ensure_dict(biblio.get("parties", {}))
            applicants_section = self._ensure_dict(parties.get("applicants", {}))
            applicants_list = self._ensure_list(applicants_section.get("applicant", []))

        # Check inventors section directly (common to all versions)
        inventors_section = self._ensure_dict(parties.get("inventors", {}))
        inventors_list = self._ensure_list(inventors_section.get("inventor", []))

        inventors = []

        # Extract from applicants with inventor app-type (v4.0-4.2 only)
        if not is_v43_plus:
            for applicant in applicants_list:
                app_dict = self._ensure_dict(applicant)
                app_type = app_dict.get("@app-type", "")

                # Extract inventors (those with app-type containing "inventor")
                if "inventor" in app_type.lower():
                    inv_data = self._extract_v4x_party(app_dict)
                    if inv_data:
                        inv_data["sequence"] = app_dict.get("@sequence", "")
                        inventors.append(inv_data)

        # Also extract from inventors section (all versions)
        for inventor in inventors_list:
            inv_dict = self._ensure_dict(inventor)
            inv_data = self._extract_v4x_party(inv_dict)
            if inv_data:
                inv_data["sequence"] = inv_dict.get("@sequence", "")
                inventors.append(inv_data)

        return inventors

    def _extract_applicants(
        self, root: Dict[str, Any], dtd_version: str
    ) -> List[Dict[str, Any]]:
        """Extract applicant information.

        Args:
            root: The root us-patent-application element
            dtd_version: Detected DTD version string

        Returns:
            List of applicant dictionaries
        """
        biblio = self._ensure_dict(root.get("us-bibliographic-data-application", {}))
        is_v43_plus = self._is_v43_or_later(dtd_version)

        # Get applicants based on version
        if is_v43_plus:
            parties = self._ensure_dict(biblio.get("us-parties", {}))
            applicants_section = self._ensure_dict(parties.get("us-applicants", {}))
            applicants_list = self._ensure_list(
                applicants_section.get("us-applicant", [])
            )
        else:
            parties = self._ensure_dict(biblio.get("parties", {}))
            applicants_section = self._ensure_dict(parties.get("applicants", {}))
            applicants_list = self._ensure_list(applicants_section.get("applicant", []))

        applicants = []
        for applicant in applicants_list:
            app_dict = self._ensure_dict(applicant)
            app_data = self._extract_v4x_party(app_dict)
            if app_data:
                app_data["app_type"] = app_dict.get("@app-type", "")
                app_data["designation"] = app_dict.get("@designation", "")
                app_data["applicant_authority_category"] = app_dict.get(
                    "@applicant-authority-category", ""
                )
                app_data["sequence"] = app_dict.get("@sequence", "")
                applicants.append(app_data)

        return applicants

    def _extract_assignees(
        self, root: Dict[str, Any], dtd_version: str
    ) -> List[Dict[str, Any]]:
        """Extract assignee information.

        Args:
            root: The root us-patent-application element
            dtd_version: Detected DTD version string

        Returns:
            List of assignee dictionaries
        """
        biblio = self._ensure_dict(root.get("us-bibliographic-data-application", {}))
        # Note: assignees is a sibling of parties/us-parties, not a child
        # This structure is consistent across all versions
        assignees_section = self._ensure_dict(biblio.get("assignees", {}))
        assignees_list = self._ensure_list(assignees_section.get("assignee", []))

        assignees = []
        for assignee in assignees_list:
            asg_dict = self._ensure_dict(assignee)
            asg_data = self._extract_v4x_party(asg_dict)
            if asg_data:
                assignees.append(asg_data)

        return assignees

    def _extract_v4x_party(self, party: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Extract party (inventor/applicant/assignee) information from v4.x format."""
        addressbook = self._ensure_dict(party.get("addressbook", {}))

        # Check for organization name
        orgname = self._extract_text(addressbook.get("orgname", ""))
        if orgname:
            return {
                "name": orgname,
                "type": "organization",
                "address": self._extract_v4x_address(
                    self._ensure_dict(addressbook.get("address", {}))
                ),
            }

        # Extract individual name
        last_name = self._extract_text(addressbook.get("last-name", ""))
        first_name = self._extract_text(addressbook.get("first-name", ""))
        middle_name = self._extract_text(addressbook.get("middle-name", ""))

        if last_name or first_name:
            name_parts = [first_name, middle_name, last_name]
            full_name = " ".join(p for p in name_parts if p)

            return {
                "name": full_name,
                "type": "individual",
                "first_name": first_name,
                "middle_name": middle_name,
                "last_name": last_name,
                "address": self._extract_v4x_address(
                    self._ensure_dict(addressbook.get("address", {}))
                ),
            }

        return None

    def _extract_v4x_address(self, address: Dict[str, Any]) -> Dict[str, Any]:
        """Extract address from v4.x format."""
        return {
            "street": self._extract_text(address.get("address-1", "")),
            "street2": self._extract_text(address.get("address-2", "")),
            "city": self._extract_text(address.get("city", "")),
            "state": self._extract_text(address.get("state", "")),
            "postcode": self._extract_text(address.get("postcode", "")),
            "country": self._extract_text(address.get("country", "")),
        }

    def _extract_correspondence(
        self, root: Dict[str, Any], dtd_version: str
    ) -> Dict[str, Any]:
        """Extract correspondence address information.

        Args:
            root: The root us-patent-application element
            dtd_version: Detected DTD version string

        Returns:
            Dictionary containing correspondence address
        """
        biblio = self._ensure_dict(root.get("us-bibliographic-data-application", {}))
        is_v43_plus = self._is_v43_or_later(dtd_version)

        # Get parties section based on version
        if is_v43_plus:
            # v4.3+ doesn't have correspondence-address in us-parties
            # Check if it exists elsewhere or if structure changed
            parties = self._ensure_dict(biblio.get("us-parties", {}))
        else:
            # v4.0-4.2 has correspondence-address in parties
            parties = self._ensure_dict(biblio.get("parties", {}))

        corresp = self._ensure_dict(parties.get("correspondence-address", {}))
        addressbook = self._ensure_dict(corresp.get("addressbook", {}))

        # Extract organization name or individual name
        orgname = self._extract_text(addressbook.get("orgname", ""))
        if orgname:
            name = orgname
        else:
            # Try individual name
            last_name = self._extract_text(addressbook.get("last-name", ""))
            first_name = self._extract_text(addressbook.get("first-name", ""))
            name_parts = [first_name, last_name]
            name = " ".join(p for p in name_parts if p)

        return {
            "name": name,
            "address": self._extract_v4x_address(
                self._ensure_dict(addressbook.get("address", {}))
            ),
        }

    def _extract_classifications(self, root: Dict[str, Any]) -> Dict[str, Any]:
        """Extract classification information."""
        biblio = self._ensure_dict(root.get("us-bibliographic-data-application", {}))

        result = {"ipc": [], "cpc": [], "national": []}

        # IPC classifications
        ipc_section = self._ensure_dict(biblio.get("classification-ipc", {}))
        main_class = self._extract_text(ipc_section.get("main-classification", ""))
        if main_class:
            result["ipc"].append({"code": main_class, "type": "primary"})

        further_classes = self._ensure_list(
            ipc_section.get("further-classification", [])
        )
        for ipc_class in further_classes:
            ipc_code = self._extract_text(ipc_class)
            if ipc_code:
                result["ipc"].append({"code": ipc_code, "type": "secondary"})

        # US National classifications
        national_section = self._ensure_dict(biblio.get("classification-national", {}))
        main_national = self._ensure_dict(
            national_section.get("main-classification", {})
        )
        main_code = self._extract_text(main_national)
        if main_code:
            result["national"].append(
                {"country": "US", "code": main_code, "type": "primary"}
            )

        further_national = self._ensure_list(
            national_section.get("further-classification", [])
        )
        for nat_class in further_national:
            nat_code = self._extract_text(nat_class)
            if nat_code:
                result["national"].append(
                    {"country": "US", "code": nat_code, "type": "secondary"}
                )

        # CPC classifications (in later v4.x versions)
        cpc_section = self._ensure_dict(biblio.get("classifications-cpc", {}))
        main_cpc_section = self._ensure_dict(cpc_section.get("main-cpc", {}))
        main_cpc_items = self._ensure_list(
            main_cpc_section.get("classification-cpc", [])
        )
        for cpc_item in main_cpc_items:
            cpc_dict = self._ensure_dict(cpc_item)
            section = self._extract_text(cpc_dict.get("section", ""))
            cpc_class = self._extract_text(cpc_dict.get("class", ""))
            subclass = self._extract_text(cpc_dict.get("subclass", ""))
            main_group = self._extract_text(cpc_dict.get("main-group", ""))
            subgroup = self._extract_text(cpc_dict.get("subgroup", ""))

            if section:
                code = f"{section}{cpc_class}{subclass}{main_group}/{subgroup}"
                result["cpc"].append({"code": code, "type": "primary"})

        further_cpc_section = self._ensure_dict(cpc_section.get("further-cpc", {}))
        further_cpc_items = self._ensure_list(
            further_cpc_section.get("classification-cpc", [])
        )
        for cpc_item in further_cpc_items:
            cpc_dict = self._ensure_dict(cpc_item)
            section = self._extract_text(cpc_dict.get("section", ""))
            cpc_class = self._extract_text(cpc_dict.get("class", ""))
            subclass = self._extract_text(cpc_dict.get("subclass", ""))
            main_group = self._extract_text(cpc_dict.get("main-group", ""))
            subgroup = self._extract_text(cpc_dict.get("subgroup", ""))

            if section:
                code = f"{section}{cpc_class}{subclass}{main_group}/{subgroup}"
                result["cpc"].append({"code": code, "type": "secondary"})

        return result

    def _extract_claims(self, root: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract patent claims."""
        claims_section = self._ensure_dict(root.get("claims", {}))
        claims_list = self._ensure_list(claims_section.get("claim", []))

        claims = []
        for claim in claims_list:
            claim_dict = self._ensure_dict(claim)
            claim_id = claim_dict.get("@id", "")
            claim_num = claim_dict.get("@num", "")

            # Extract claim text
            claim_text_parts = []
            claim_text_elem = self._ensure_list(claim_dict.get("claim-text", []))
            for text_elem in claim_text_elem:
                text_dict = self._ensure_dict(text_elem)
                text = self._extract_text(text_dict.get("#text", text_dict))
                if text:
                    claim_text_parts.append(text)

            claim_text = " ".join(claim_text_parts)

            if claim_text:
                claims.append(
                    {
                        "id": claim_id,
                        "number": claim_num,
                        "text": claim_text,
                    }
                )

        return claims

    def _extract_citations(self, root: Dict[str, Any]) -> Dict[str, Any]:
        """Extract citations (references cited).

        Note: v4.0-4.2 uses 'references-cited' and 'citation'
              v4.3+ uses 'us-references-cited' and 'us-citation'
        """
        biblio = self._ensure_dict(root.get("us-bibliographic-data-application", {}))

        # Detect version from structure (check for us-parties which indicates v4.3+)
        is_v43_plus = "us-parties" in biblio

        # Get references section based on version
        if is_v43_plus:
            refs_section = self._ensure_dict(biblio.get("us-references-cited", {}))
            citation_key = "us-citation"
        else:
            refs_section = self._ensure_dict(biblio.get("references-cited", {}))
            citation_key = "citation"

        result = {"patent_citations": [], "non_patent_citations": []}

        # Patent citations
        us_citations = self._ensure_list(refs_section.get(citation_key, []))
        for citation in us_citations:
            cite_dict = self._ensure_dict(citation)
            patcit = self._ensure_dict(cite_dict.get("patcit", {}))
            doc_id = self._ensure_dict(patcit.get("document-id", {}))

            doc_number = self._extract_text(doc_id.get("doc-number", ""))
            if doc_number:
                result["patent_citations"].append(
                    {
                        "country": self._extract_text(doc_id.get("country", "US")),
                        "doc_number": doc_number,
                        "kind": self._extract_text(doc_id.get("kind", "")),
                        "date": self._format_date(
                            self._extract_text(doc_id.get("date", ""))
                        ),
                        "name": self._extract_text(doc_id.get("name", "")),
                    }
                )

        # Non-patent literature citations
        npl_citations = self._ensure_list(refs_section.get("nplcit", []))
        for npl in npl_citations:
            npl_dict = self._ensure_dict(npl)
            othercit = self._extract_text(npl_dict.get("othercit", ""))
            if othercit:
                result["non_patent_citations"].append({"text": othercit})

        return result

    def _extract_related_documents(self, root: Dict[str, Any]) -> Dict[str, Any]:
        """Extract related document information."""
        biblio = self._ensure_dict(root.get("us-bibliographic-data-application", {}))
        related_docs = self._ensure_dict(biblio.get("us-related-documents", {}))

        result = {
            "priority_claims": [],
            "related_applications": [],
            "related_publications": [],
        }

        # Priority claims
        priority_section = self._ensure_dict(biblio.get("priority-claims", {}))
        priority_list = self._ensure_list(priority_section.get("priority-claim", []))
        for priority in priority_list:
            priority_dict = self._ensure_dict(priority)
            doc_id = self._ensure_dict(priority_dict.get("document-id", {}))

            result["priority_claims"].append(
                {
                    "country": self._extract_text(doc_id.get("country", "")),
                    "doc_number": self._extract_text(doc_id.get("doc-number", "")),
                    "date": self._format_date(
                        self._extract_text(doc_id.get("date", ""))
                    ),
                    "kind": priority_dict.get("@kind", ""),
                    "sequence": priority_dict.get("@sequence", ""),
                }
            )

        # Continuations
        continuations = self._ensure_list(related_docs.get("continuation", []))
        for cont in continuations:
            cont_dict = self._ensure_dict(cont)
            relation = self._ensure_dict(cont_dict.get("relation", {}))
            parent = self._ensure_dict(relation.get("parent-doc", {}))
            doc_id = self._ensure_dict(parent.get("document-id", {}))

            result["related_applications"].append(
                {
                    "type": "continuation",
                    "doc_number": self._extract_text(doc_id.get("doc-number", "")),
                    "date": self._format_date(
                        self._extract_text(doc_id.get("date", ""))
                    ),
                    "country": self._extract_text(doc_id.get("country", "")),
                }
            )

        # Continuation-in-part
        cip_list = self._ensure_list(related_docs.get("continuation-in-part", []))
        for cip in cip_list:
            cip_dict = self._ensure_dict(cip)
            relation = self._ensure_dict(cip_dict.get("relation", {}))
            parent = self._ensure_dict(relation.get("parent-doc", {}))
            doc_id = self._ensure_dict(parent.get("document-id", {}))

            result["related_applications"].append(
                {
                    "type": "continuation-in-part",
                    "doc_number": self._extract_text(doc_id.get("doc-number", "")),
                    "date": self._format_date(
                        self._extract_text(doc_id.get("date", ""))
                    ),
                    "country": self._extract_text(doc_id.get("country", "")),
                }
            )

        # Division
        divisions = self._ensure_list(related_docs.get("division", []))
        for div in divisions:
            div_dict = self._ensure_dict(div)
            relation = self._ensure_dict(div_dict.get("relation", {}))
            parent = self._ensure_dict(relation.get("parent-doc", {}))
            doc_id = self._ensure_dict(parent.get("document-id", {}))

            result["related_applications"].append(
                {
                    "type": "division",
                    "doc_number": self._extract_text(doc_id.get("doc-number", "")),
                    "date": self._format_date(
                        self._extract_text(doc_id.get("date", ""))
                    ),
                    "country": self._extract_text(doc_id.get("country", "")),
                }
            )

        # Related publications
        related_pubs = self._ensure_list(related_docs.get("related-publication", []))
        for pub in related_pubs:
            pub_dict = self._ensure_dict(pub)
            doc_id = self._ensure_dict(pub_dict.get("document-id", {}))

            result["related_publications"].append(
                {
                    "doc_number": self._extract_text(doc_id.get("doc-number", "")),
                    "kind": self._extract_text(doc_id.get("kind", "")),
                    "date": self._format_date(
                        self._extract_text(doc_id.get("date", ""))
                    ),
                    "country": self._extract_text(doc_id.get("country", "")),
                }
            )

        return result
