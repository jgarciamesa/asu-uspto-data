"""
Parser for Patent Application Publication (PAP) XML format.

Handles patent-application-publication documents (PAP v1.4-v1.6).
"""

import logging
from typing import Any, Dict, List, Optional

from .base_parser import BaseApplicationParser

logger = logging.getLogger(__name__)


class PAPParser(BaseApplicationParser):
    """Parser for Patent Application Publication (PAP) format documents."""

    def parse(self, xml_dict: Dict[str, Any]) -> Dict[str, Any]:
        """
        Parse a patent application publication XML document.

        Args:
            xml_dict: Dictionary representation of the XML document

        Returns:
            Dictionary containing parsed application data
        """
        try:
            root = xml_dict.get("patent-application-publication", {})
            if not root:
                raise ValueError("Invalid PAP document: missing root element")

            result = {
                "format": "patent-application-publication",
                "application_info": self._extract_application_info(root),
                "publication_info": self._extract_publication_info(root),
                "title": self._extract_title(root),
                "abstract": self._extract_abstract(root),
                "description": self._extract_description(root),
                "inventors": self._extract_inventors(root),
                "applicants": self._extract_applicants(root),
                "assignees": self._extract_assignees(root),
                "correspondence": self._extract_correspondence(root),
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
            logger.error(f"Error parsing PAP document: {e}", exc_info=True)
            raise

    def _extract_application_info(self, root: Dict[str, Any]) -> Dict[str, Any]:
        """Extract application filing information."""
        biblio = self._ensure_dict(root.get("subdoc-bibliographic-information", {}))
        filing_data = self._ensure_dict(biblio.get("domestic-filing-data", {}))

        app_number = self._ensure_dict(filing_data.get("application-number", {}))

        return {
            "application_number": self._extract_text(app_number.get("doc-number")),
            "series_code": self._extract_text(
                filing_data.get("application-number-series-code")
            ),
            "filing_date": self._format_date(
                self._extract_text(filing_data.get("filing-date"))
            ),
            "filing_type": self._extract_text(biblio.get("publication-filing-type")),
        }

    def _extract_publication_info(self, root: Dict[str, Any]) -> Dict[str, Any]:
        """Extract publication information."""
        biblio = self._ensure_dict(root.get("subdoc-bibliographic-information", {}))
        doc_id = self._ensure_dict(biblio.get("document-id", {}))

        return {
            "publication_number": self._extract_text(doc_id.get("doc-number")),
            "kind_code": self._extract_text(doc_id.get("kind-code")),
            "publication_date": self._format_date(
                self._extract_text(doc_id.get("document-date"))
            ),
            "country": self._extract_text(doc_id.get("country", "US")),
        }

    def _extract_title(self, root: Dict[str, Any]) -> str:
        """Extract title of invention."""
        biblio = self._ensure_dict(root.get("subdoc-bibliographic-information", {}))
        tech_info = self._ensure_dict(biblio.get("technical-information", {}))
        return self._extract_text(tech_info.get("title-of-invention", ""))

    def _extract_abstract(self, root: Dict[str, Any]) -> str:
        """Extract abstract text."""
        abstract = self._ensure_dict(root.get("subdoc-abstract", {}))
        paragraphs = self._ensure_list(abstract.get("paragraph", []))

        text_parts = []
        for para in paragraphs:
            para_dict = self._ensure_dict(para)
            text = self._extract_text(para_dict.get("#text", para_dict))
            if text:
                text_parts.append(text)

        return " ".join(text_parts)

    def _extract_description(self, root: Dict[str, Any]) -> str:
        """Extract description text."""
        description = self._ensure_dict(root.get("subdoc-description", {}))

        # Extract from various sections
        text_parts = []

        # Summary of invention
        summary = self._ensure_dict(description.get("summary-of-invention", {}))
        sections = self._ensure_list(summary.get("section", []))
        for section in sections:
            section_dict = self._ensure_dict(section)
            paragraphs = self._ensure_list(section_dict.get("paragraph", []))
            for para in paragraphs:
                para_dict = self._ensure_dict(para)
                text = self._extract_text(para_dict.get("#text", para_dict))
                if text:
                    text_parts.append(text)

        # Brief description of drawings
        brief_desc = self._ensure_dict(
            description.get("brief-description-of-drawings", {})
        )
        sections = self._ensure_list(brief_desc.get("section", []))
        for section in sections:
            section_dict = self._ensure_dict(section)
            paragraphs = self._ensure_list(section_dict.get("paragraph", []))
            for para in paragraphs:
                para_dict = self._ensure_dict(para)
                text = self._extract_text(para_dict.get("#text", para_dict))
                if text:
                    text_parts.append(text)

        # Detailed description
        detailed_desc = self._ensure_dict(description.get("detailed-description", {}))
        sections = self._ensure_list(detailed_desc.get("section", []))
        for section in sections:
            section_dict = self._ensure_dict(section)
            paragraphs = self._ensure_list(section_dict.get("paragraph", []))
            for para in paragraphs:
                para_dict = self._ensure_dict(para)
                text = self._extract_text(para_dict.get("#text", para_dict))
                if text:
                    text_parts.append(text)

        return " ".join(text_parts)

    def _extract_inventors(self, root: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract inventor information."""
        biblio = self._ensure_dict(root.get("subdoc-bibliographic-information", {}))
        inventors_section = self._ensure_dict(biblio.get("inventors", {}))

        inventors = []

        # First named inventor
        first_inventor = inventors_section.get("first-named-inventor")
        if first_inventor:
            first_inv_dict = self._ensure_dict(first_inventor)
            inv_data = self._extract_pap_inventor(first_inv_dict, is_first=True)
            if inv_data:
                inventors.append(inv_data)

        # Other inventors
        other_inventors = self._ensure_list(inventors_section.get("inventor", []))
        for inventor in other_inventors:
            inv_dict = self._ensure_dict(inventor)
            inv_data = self._extract_pap_inventor(inv_dict, is_first=False)
            if inv_data:
                inventors.append(inv_data)

        return inventors

    def _extract_pap_inventor(
        self, inventor: Dict[str, Any], is_first: bool = False
    ) -> Optional[Dict[str, Any]]:
        """Extract a single PAP inventor's information."""
        name_dict = self._ensure_dict(inventor.get("name", {}))
        residence = self._ensure_dict(inventor.get("residence", {}))

        name = self._extract_pap_name(name_dict)
        if not name:
            return None

        result = {
            "name": name,
            "first_named": is_first,
            "residence": self._extract_pap_residence(residence),
        }

        return result

    def _extract_pap_name(self, name_dict: Dict[str, Any]) -> str:
        """Extract formatted name from PAP name structure."""
        given = self._extract_text(name_dict.get("given-name", ""))
        middle = self._extract_text(name_dict.get("middle-name", ""))
        family = self._extract_text(name_dict.get("family-name", ""))

        parts = [given, middle, family]
        return " ".join(p for p in parts if p)

    def _extract_pap_residence(self, residence: Dict[str, Any]) -> Dict[str, Any]:
        """Extract residence information from PAP format."""
        us_residence = self._ensure_dict(residence.get("residence-us", {}))
        non_us_residence = self._ensure_dict(residence.get("residence-non-us", {}))

        if us_residence:
            return {
                "city": self._extract_text(us_residence.get("city", "")),
                "state": self._extract_text(us_residence.get("state", "")),
                "country": self._extract_text(us_residence.get("country-code", "US")),
            }
        elif non_us_residence:
            return {
                "city": self._extract_text(non_us_residence.get("city", "")),
                "state": self._extract_text(non_us_residence.get("state", "")),
                "country": self._extract_text(non_us_residence.get("country-code", "")),
            }

        return {}

    def _extract_applicants(self, root: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract applicant information (PAP format doesn't typically have separate applicants)."""
        # In PAP format, inventors are typically the applicants
        return []

    def _extract_assignees(self, root: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract assignee information."""
        biblio = self._ensure_dict(root.get("subdoc-bibliographic-information", {}))
        assignee_section = self._ensure_list(biblio.get("assignee", []))

        assignees = []
        for assignee in assignee_section:
            asg_dict = self._ensure_dict(assignee)
            asg_data = self._extract_pap_assignee(asg_dict)
            if asg_data:
                assignees.append(asg_data)

        return assignees

    def _extract_pap_assignee(
        self, assignee: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Extract a single PAP assignee's information."""
        # Organization assignee
        org_name = self._extract_text(assignee.get("organization-name", ""))
        if org_name:
            address_dict = self._ensure_dict(assignee.get("address", {}))
            return {
                "name": org_name,
                "type": "organization",
                "address": self._extract_pap_address(address_dict),
            }

        # Individual assignee
        name_dict = self._ensure_dict(assignee.get("name", {}))
        name = self._extract_pap_name(name_dict)
        if name:
            address_dict = self._ensure_dict(assignee.get("address", {}))
            return {
                "name": name,
                "type": "individual",
                "address": self._extract_pap_address(address_dict),
            }

        return None

    def _extract_pap_address(self, address: Dict[str, Any]) -> Dict[str, Any]:
        """Extract address from PAP format."""
        return {
            "street": self._extract_text(address.get("address-1", "")),
            "city": self._extract_text(address.get("city", "")),
            "state": self._extract_text(address.get("state", "")),
            "postcode": self._extract_text(address.get("postalcode", "")),
            "country": self._extract_text(address.get("country-code", "")),
        }

    def _extract_correspondence(self, root: Dict[str, Any]) -> Dict[str, Any]:
        """Extract correspondence address information."""
        biblio = self._ensure_dict(root.get("subdoc-bibliographic-information", {}))
        corresp = self._ensure_dict(biblio.get("correspondence-address", {}))

        if not corresp:
            return {}

        address_dict = self._ensure_dict(corresp.get("address", {}))

        return {
            "name": self._extract_text(corresp.get("name-1", "")),
            "name_2": self._extract_text(corresp.get("name-2", "")),
            "address": self._extract_pap_address(address_dict),
        }

    def _extract_classifications(self, root: Dict[str, Any]) -> Dict[str, Any]:
        """Extract classification information."""
        biblio = self._ensure_dict(root.get("subdoc-bibliographic-information", {}))
        tech_info = self._ensure_dict(biblio.get("technical-information", {}))

        result = {"ipc": [], "cpc": [], "national": []}

        # IPC classifications
        ipc_section = self._ensure_dict(tech_info.get("classification-ipc", {}))

        # Primary IPC
        primary_ipc = ipc_section.get("classification-ipc-primary")
        if primary_ipc:
            primary_dict = self._ensure_dict(primary_ipc)
            ipc_text = self._extract_text(primary_dict.get("ipc", ""))
            if ipc_text:
                result["ipc"].append({"code": ipc_text, "type": "primary"})

        # Secondary IPC
        secondary_ipc = self._ensure_list(
            ipc_section.get("classification-ipc-secondary", [])
        )
        for ipc in secondary_ipc:
            ipc_dict = self._ensure_dict(ipc)
            ipc_text = self._extract_text(ipc_dict.get("ipc", ""))
            if ipc_text:
                result["ipc"].append({"code": ipc_text, "type": "secondary"})

        # US classifications
        us_section = self._ensure_dict(tech_info.get("classification-us", {}))

        # Primary US
        primary_us = us_section.get("classification-us-primary")
        if primary_us:
            primary_dict = self._ensure_dict(primary_us)
            uspc = self._ensure_dict(primary_dict.get("uspc", {}))
            class_code = self._extract_text(uspc.get("class", ""))
            subclass_code = self._extract_text(uspc.get("subclass", ""))
            if class_code:
                result["national"].append(
                    {
                        "country": "US",
                        "class": class_code,
                        "subclass": subclass_code,
                        "type": "primary",
                    }
                )

        # Secondary US
        secondary_us = self._ensure_list(
            us_section.get("classification-us-secondary", [])
        )
        for us_class in secondary_us:
            us_dict = self._ensure_dict(us_class)
            uspc = self._ensure_dict(us_dict.get("uspc", {}))
            class_code = self._extract_text(uspc.get("class", ""))
            subclass_code = self._extract_text(uspc.get("subclass", ""))
            if class_code:
                result["national"].append(
                    {
                        "country": "US",
                        "class": class_code,
                        "subclass": subclass_code,
                        "type": "secondary",
                    }
                )

        return result

    def _extract_claims(self, root: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract patent claims."""
        claims_section = self._ensure_dict(root.get("subdoc-claims", {}))
        claims_list = self._ensure_list(claims_section.get("claim", []))

        claims = []
        for claim in claims_list:
            claim_dict = self._ensure_dict(claim)
            claim_id = claim_dict.get("@id", "")

            # Extract claim text
            claim_text_elem = self._ensure_dict(claim_dict.get("claim-text", {}))
            claim_text = self._extract_text(claim_text_elem)

            if claim_text:
                claims.append(
                    {
                        "id": claim_id,
                        "text": claim_text,
                        "number": self._extract_claim_number(claim_text),
                    }
                )

        return claims

    def _extract_claim_number(self, claim_text: str) -> Optional[int]:
        """Extract claim number from claim text."""
        import re

        match = re.match(r"^(\d+)\.", claim_text.strip())
        if match:
            try:
                return int(match.group(1))
            except ValueError:
                pass
        return None

    def _extract_citations(self, root: Dict[str, Any]) -> Dict[str, Any]:
        """Extract citations (references cited)."""
        biblio = self._ensure_dict(root.get("subdoc-bibliographic-information", {}))
        refs_cited = self._ensure_dict(biblio.get("references-cited", {}))

        result = {"patent_citations": [], "non_patent_citations": []}

        # Patent citations
        patent_citations = self._ensure_list(refs_cited.get("citation", []))
        for citation in patent_citations:
            cite_dict = self._ensure_dict(citation)
            patent_cite = cite_dict.get("patcit")
            if patent_cite:
                patent_dict = self._ensure_dict(patent_cite)
                doc_id = self._ensure_dict(patent_dict.get("document-id", {}))

                result["patent_citations"].append(
                    {
                        "country": self._extract_text(doc_id.get("country", "")),
                        "doc_number": self._extract_text(doc_id.get("doc-number", "")),
                        "kind": self._extract_text(doc_id.get("kind", "")),
                        "date": self._format_date(
                            self._extract_text(doc_id.get("date", ""))
                        ),
                    }
                )

            # Non-patent citations
            npl_cite = cite_dict.get("nplcit")
            if npl_cite:
                npl_dict = self._ensure_dict(npl_cite)
                othercit = self._extract_text(npl_dict.get("othercit", ""))
                if othercit:
                    result["non_patent_citations"].append({"text": othercit})

        return result

    def _extract_related_documents(self, root: Dict[str, Any]) -> Dict[str, Any]:
        """Extract related document information."""
        biblio = self._ensure_dict(root.get("subdoc-bibliographic-information", {}))

        result = {
            "priority_claims": [],
            "related_applications": [],
            "related_publications": [],
        }

        # Priority claims
        foreign_priority = self._ensure_list(biblio.get("foreign-priority-data", []))
        for priority in foreign_priority:
            priority_dict = self._ensure_dict(priority)
            result["priority_claims"].append(
                {
                    "country": self._extract_text(
                        priority_dict.get("country-code", "")
                    ),
                    "doc_number": self._extract_text(
                        priority_dict.get("priority-application-number", "")
                    ),
                    "date": self._format_date(
                        self._extract_text(priority_dict.get("filing-date", ""))
                    ),
                }
            )

        # Related publication info
        related_pub = self._ensure_dict(biblio.get("related-publication", {}))
        if related_pub:
            doc_id = self._ensure_dict(related_pub.get("document-id", {}))
            pub_number = self._extract_text(doc_id.get("doc-number", ""))
            if pub_number:
                result["related_publications"].append(
                    {
                        "doc_number": pub_number,
                        "kind": self._extract_text(doc_id.get("kind-code", "")),
                        "date": self._format_date(
                            self._extract_text(doc_id.get("date", ""))
                        ),
                    }
                )

        # Continuity data
        continuity = self._ensure_dict(biblio.get("continuity-data", {}))
        if continuity:
            # Continuation-in-part
            cip = self._ensure_list(continuity.get("continuation-in-part", []))
            for rel_app in cip:
                rel_dict = self._ensure_dict(rel_app)
                relation_dict = self._ensure_dict(rel_dict.get("relation", {}))
                parent_doc = self._ensure_dict(relation_dict.get("parent-doc", {}))
                doc_id = self._ensure_dict(parent_doc.get("document-id", {}))

                result["related_applications"].append(
                    {
                        "type": "continuation-in-part",
                        "doc_number": self._extract_text(doc_id.get("doc-number", "")),
                        "date": self._format_date(
                            self._extract_text(doc_id.get("date", ""))
                        ),
                    }
                )

            # Continuation
            cont = self._ensure_list(continuity.get("continuation", []))
            for rel_app in cont:
                rel_dict = self._ensure_dict(rel_app)
                relation_dict = self._ensure_dict(rel_dict.get("relation", {}))
                parent_doc = self._ensure_dict(relation_dict.get("parent-doc", {}))
                doc_id = self._ensure_dict(parent_doc.get("document-id", {}))

                result["related_applications"].append(
                    {
                        "type": "continuation",
                        "doc_number": self._extract_text(doc_id.get("doc-number", "")),
                        "date": self._format_date(
                            self._extract_text(doc_id.get("date", ""))
                        ),
                    }
                )

            # Division
            div = self._ensure_list(continuity.get("division", []))
            for rel_app in div:
                rel_dict = self._ensure_dict(rel_app)
                relation_dict = self._ensure_dict(rel_dict.get("relation", {}))
                parent_doc = self._ensure_dict(relation_dict.get("parent-doc", {}))
                doc_id = self._ensure_dict(parent_doc.get("document-id", {}))

                result["related_applications"].append(
                    {
                        "type": "division",
                        "doc_number": self._extract_text(doc_id.get("doc-number", "")),
                        "date": self._format_date(
                            self._extract_text(doc_id.get("date", ""))
                        ),
                    }
                )

        return result
