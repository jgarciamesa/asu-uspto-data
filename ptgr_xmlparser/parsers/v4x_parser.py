"""V4x Patent Parser - Parser for us-patent-grant format (v4.0 through v4.7).

This module handles parsing of USPTO patent grant XML files using the
us-patent-grant root element. These files cover versions 4.0 through 4.7
spanning from 2004 to present.
"""

from typing import Any, Dict, List, Optional

from .base_parser import BasePatentParser


class V4xParser(BasePatentParser):
    """Parser for v4.x (us-patent-grant) format patent XML files."""

    def _detect_version(self) -> str:
        """Detect the specific v4.x version.

        Returns:
            Version string (e.g., "v4.0", "v4.7")
        """
        if "us-patent-grant" in self.xml_data:
            dtd_version = self.xml_data["us-patent-grant"].get("@dtd-version", "")
            if dtd_version:
                # Extract version number
                import re

                match = re.search(r"v(\d)\.?(\d)", dtd_version, re.IGNORECASE)
                if match:
                    return f"v{match.group(1)}.{match.group(2)}"
        return "v4.0"  # Default

    def parse(self) -> Dict[str, Any]:
        """Parse the v4.x XML data and return standardized patent information.

        Returns:
            Dictionary containing standardized patent data
        """
        return {
            "patent_info": self.extract_patent_info(),
            "title": self.extract_title(),
            "abstract": self.extract_abstract(),
            "description": self.extract_description(),
            "inventors": self.extract_inventors(),
            "assignees_detailed": self._extract_assignees_detailed(),
            "applicants_detailed": self._extract_applicants_detailed(),
            "classifications": self.extract_classifications(),
            "claims": self.extract_claims(),
            "citations": self.extract_citations(),
            "related_documents": self.extract_related_documents(),
            "xml_version": self.version,
            "raw_data": self.xml_data,
        }

    def extract_patent_info(self) -> Dict[str, Any]:
        """Extract basic patent information.

        Returns:
            Dictionary with patent_number, kind_code, publication_date, etc.
        """
        root = self.xml_data.get("us-patent-grant", {})
        biblio = root.get("us-bibliographic-data-grant", {})

        # Publication reference
        pub_ref = biblio.get("publication-reference", {})
        pub_doc_id = self._ensure_dict(pub_ref.get("document-id", {}))

        patent_number = self._extract_text(pub_doc_id.get("doc-number"))
        kind_code = self._extract_text(pub_doc_id.get("kind"))
        publication_date = self._format_date(self._extract_text(pub_doc_id.get("date")))
        country = self._extract_text(pub_doc_id.get("country"))

        # Application reference
        app_ref = biblio.get("application-reference", {})
        app_doc_id = self._ensure_dict(app_ref.get("document-id", {}))

        application_number = self._extract_text(app_doc_id.get("doc-number"))
        application_date = self._format_date(self._extract_text(app_doc_id.get("date")))

        # Additional info from root attributes
        if not country:
            country = self._extract_text(root.get("@country"))

        date_produced = self._format_date(
            self._extract_text(root.get("@date-produced"))
        )
        date_publ = self._format_date(self._extract_text(root.get("@date-publ")))

        return {
            "patent_number": patent_number,
            "kind_code": kind_code,
            "publication_date": publication_date or date_publ,
            "country": country,
            "application_number": application_number,
            "application_date": application_date,
            "date_produced": date_produced,
        }

    def extract_title(self) -> Optional[str]:
        """Extract patent title.

        Returns:
            Patent title string or None
        """
        root = self.xml_data.get("us-patent-grant", {})
        biblio = root.get("us-bibliographic-data-grant", {})

        title_data = biblio.get("invention-title", {})
        title = self._extract_text(title_data)

        return self._clean_text(title)

    def extract_abstract(self) -> Optional[str]:
        """Extract patent abstract.

        Returns:
            Abstract text or None
        """
        root = self.xml_data.get("us-patent-grant", {})
        abstract_data = root.get("abstract", {})

        if not abstract_data:
            return None

        # Extract text from paragraphs
        text_parts = []
        paragraphs = self._ensure_list(abstract_data.get("p", []))

        for para in paragraphs:
            para_text = self._extract_text(para)
            if para_text:
                text_parts.append(para_text)

        if text_parts:
            return " ".join(text_parts)

        return None

    def extract_description(self) -> Optional[str]:
        """Extract patent description/specification.

        Returns:
            Description text or None
        """
        root = self.xml_data.get("us-patent-grant", {})
        description = root.get("description", {})

        if not description:
            return None

        text_parts = []

        # Extract from paragraphs
        paragraphs = self._ensure_list(description.get("p", []))
        for para in paragraphs:
            para_text = self._extract_text(para)
            if para_text:
                text_parts.append(para_text)

        # Extract from headings and their content
        # Description may have nested structure
        if "heading" in description:
            headings = self._ensure_list(description.get("heading", []))
            for heading in headings:
                heading_text = self._extract_text(heading)
                if heading_text:
                    text_parts.append(heading_text)

        if text_parts:
            return " ".join(text_parts)

        return None

    def extract_inventors(self) -> List[Dict[str, Any]]:
        """Extract inventor information.

        Returns:
            List of inventor dictionaries with name and address information
        """
        root = self.xml_data.get("us-patent-grant", {})
        biblio = root.get("us-bibliographic-data-grant", {})

        inventors = []

        # Try us-parties structure (newer versions)
        us_parties = biblio.get("us-parties", {})
        if us_parties:
            inventors_data = us_parties.get("inventors", {})
            inventor_list = self._ensure_list(inventors_data.get("inventor", []))
        else:
            # Try parties structure (some versions)
            parties = biblio.get("parties", {})
            inventors_data = parties.get("inventors", {})
            inventor_list = self._ensure_list(inventors_data.get("inventor", []))

        for inventor_entry in inventor_list:
            inventor_entry = self._ensure_dict(inventor_entry)
            inventor_info = self._extract_addressbook_info(
                self._ensure_dict(inventor_entry.get("addressbook", {}))
            )
            if inventor_info:
                # Add sequence if available
                sequence = inventor_entry.get("@sequence")
                if sequence:
                    inventor_info["sequence"] = sequence
                inventors.append(inventor_info)

        return inventors

    def extract_assignees(self) -> List[Dict[str, Any]]:
        """Extract assignee information for ASU filtering.

        Returns:
            List of assignee dictionaries with name and address information
        """
        return self._extract_assignees_detailed()

    def _extract_assignees_detailed(self) -> List[Dict[str, Any]]:
        """Extract detailed assignee information.

        Returns:
            List of assignee dictionaries
        """
        root = self.xml_data.get("us-patent-grant", {})
        biblio = root.get("us-bibliographic-data-grant", {})
        assignees_data = biblio.get("assignees", {})

        assignees = []
        assignee_list = self._ensure_list(assignees_data.get("assignee", []))

        for assignee_entry in assignee_list:
            assignee_entry = self._ensure_dict(assignee_entry)
            assignee_info = self._extract_addressbook_info(
                self._ensure_dict(assignee_entry.get("addressbook", {}))
            )
            if assignee_info:
                assignees.append(assignee_info)

        return assignees

    def extract_applicants(self) -> List[Dict[str, Any]]:
        """Extract applicant information for ASU filtering.

        Returns:
            List of applicant dictionaries with name and address information
        """
        return self._extract_applicants_detailed()

    def _extract_applicants_detailed(self) -> List[Dict[str, Any]]:
        """Extract detailed applicant information.

        Returns:
            List of applicant dictionaries
        """
        root = self.xml_data.get("us-patent-grant", {})
        biblio = root.get("us-bibliographic-data-grant", {})

        applicants = []

        # Try us-parties structure (newer versions)
        us_parties = biblio.get("us-parties", {})
        if us_parties:
            us_applicants_data = us_parties.get("us-applicants", {})
            applicant_list = self._ensure_list(
                us_applicants_data.get("us-applicant", [])
            )
        else:
            # Try parties structure (some versions)
            parties = biblio.get("parties", {})
            applicants_data = parties.get("applicants", {})
            applicant_list = self._ensure_list(applicants_data.get("applicant", []))

        for applicant_entry in applicant_list:
            applicant_entry = self._ensure_dict(applicant_entry)
            applicant_info = self._extract_addressbook_info(
                self._ensure_dict(applicant_entry.get("addressbook", {}))
            )
            if applicant_info:
                # Add applicant-specific attributes
                app_type = applicant_entry.get("@app-type")
                if app_type:
                    applicant_info["applicant_type"] = app_type
                applicants.append(applicant_info)

        return applicants

    def extract_inventor_names(self) -> List[str]:
        """Extract inventor names for ASU filtering.

        Returns:
            List of inventor full names
        """
        inventors = self.extract_inventors()
        names = []
        for inventor in inventors:
            if "name" in inventor and inventor["name"]:
                names.append(inventor["name"])
        return names

    def extract_classifications(self) -> Dict[str, List[Any]]:
        """Extract patent classifications.

        Returns:
            Dictionary with classification types as keys
        """
        root = self.xml_data.get("us-patent-grant", {})
        biblio = root.get("us-bibliographic-data-grant", {})

        classifications = {
            "ipc": [],
            "ipcr": [],
            "cpc": [],
            "national": [],
        }

        # IPC classifications
        ipc_data = biblio.get("classification-ipc", {})
        if ipc_data:
            main_class = self._extract_text(ipc_data.get("main-classification"))
            if main_class:
                classifications["ipc"].append(
                    {"classification": main_class, "type": "main"}
                )

            further_class_list = self._ensure_list(
                ipc_data.get("further-classification", [])
            )
            for further_class in further_class_list:
                class_text = self._extract_text(further_class)
                if class_text:
                    classifications["ipc"].append(
                        {"classification": class_text, "type": "further"}
                    )

        # IPCR classifications (reformed IPC)
        ipcr_data = biblio.get("classifications-ipcr", {})
        if ipcr_data:
            ipcr_list = self._ensure_list(ipcr_data.get("classification-ipcr", []))
            for ipcr_entry in ipcr_list:
                ipcr_info = {
                    "section": self._extract_text(ipcr_entry.get("section")),
                    "class": self._extract_text(ipcr_entry.get("class")),
                    "subclass": self._extract_text(ipcr_entry.get("subclass")),
                    "main_group": self._extract_text(ipcr_entry.get("main-group")),
                    "subgroup": self._extract_text(ipcr_entry.get("subgroup")),
                    "version": self._extract_text(
                        ipcr_entry.get("ipc-version-indicator", {}).get("date")
                    ),
                }
                classifications["ipcr"].append(ipcr_info)

        # CPC classifications (available in v4.3+)
        cpc_data = biblio.get("classifications-cpc", {})
        if cpc_data:
            # Main CPC
            main_cpc = self._ensure_dict(cpc_data.get("main-cpc", {}))
            if main_cpc:
                cpc_class = self._extract_cpc_classification(
                    self._ensure_dict(main_cpc.get("classification-cpc", {}))
                )
                if cpc_class:
                    cpc_class["type"] = "main"
                    classifications["cpc"].append(cpc_class)

            # Further CPC
            further_cpc = cpc_data.get("further-cpc", {})
            if further_cpc:
                further_cpc_list = self._ensure_list(
                    further_cpc.get("classification-cpc", [])
                )
                for cpc_entry in further_cpc_list:
                    cpc_class = self._extract_cpc_classification(cpc_entry)
                    if cpc_class:
                        cpc_class["type"] = "further"
                        classifications["cpc"].append(cpc_class)

        # National classifications
        national_data = biblio.get("classification-national", {})
        if national_data:
            country = self._extract_text(national_data.get("country"))
            main_class = self._extract_text(national_data.get("main-classification"))
            if main_class:
                classifications["national"].append(
                    {"country": country, "classification": main_class, "type": "main"}
                )

            further_class_list = self._ensure_list(
                national_data.get("further-classification", [])
            )
            for further_class in further_class_list:
                class_text = self._extract_text(further_class)
                if class_text:
                    classifications["national"].append(
                        {
                            "country": country,
                            "classification": class_text,
                            "type": "further",
                        }
                    )

        return classifications

    def extract_claims(self) -> List[Dict[str, Any]]:
        """Extract patent claims.

        Returns:
            List of claim dictionaries
        """
        root = self.xml_data.get("us-patent-grant", {})
        claims_data = root.get("claims", {})

        claims = []
        claim_list = self._ensure_list(claims_data.get("claim", []))

        for claim_entry in claim_list:
            claim_num = claim_entry.get("@num", claim_entry.get("@id", ""))
            claim_text = self._extract_claim_text(claim_entry)

            claim_info = {
                "claim_number": claim_num,
                "claim_text": claim_text,
            }

            # Add claim type if available
            claim_type = claim_entry.get("@claim-type")
            if claim_type:
                claim_info["claim_type"] = claim_type

            claims.append(claim_info)

        return claims

    def extract_citations(self) -> List[Dict[str, Any]]:
        """Extract citations/references.

        Returns:
            List of citation dictionaries
        """
        root = self.xml_data.get("us-patent-grant", {})
        biblio = root.get("us-bibliographic-data-grant", {})

        citations = []

        # Try us-references-cited (newer structure)
        refs_cited = biblio.get("us-references-cited", {})
        if not refs_cited:
            # Try references-cited (older structure)
            refs_cited = biblio.get("references-cited", {})

        if refs_cited:
            citation_list = self._ensure_list(refs_cited.get("citation", []))

            # Also try us-citation for newer versions
            if not citation_list:
                citation_list = self._ensure_list(refs_cited.get("us-citation", []))

            for citation_entry in citation_list:
                citation_entry = self._ensure_dict(citation_entry)
                citation = self._extract_citation(citation_entry)
                if citation:
                    citations.append(citation)

        return citations

    def extract_related_documents(self) -> Dict[str, Any]:
        """Extract related document information.

        Returns:
            Dictionary with related document information
        """
        root = self.xml_data.get("us-patent-grant", {})
        biblio = root.get("us-bibliographic-data-grant", {})

        related = {
            "priority_claims": [],
            "related_applications": [],
            "pct_data": {},
        }

        # Priority claims
        priority_claims_data = biblio.get("priority-claims", {})
        if priority_claims_data:
            priority_list = self._ensure_list(
                priority_claims_data.get("priority-claim", [])
            )
            for priority_entry in priority_list:
                priority_entry = self._ensure_dict(priority_entry)
                doc_id = self._ensure_dict(priority_entry.get("document-id", {}))
                priority = {
                    "country": self._extract_text(doc_id.get("country")),
                    "doc_number": self._extract_text(doc_id.get("doc-number")),
                    "date": self._format_date(self._extract_text(doc_id.get("date"))),
                    "kind": self._extract_text(doc_id.get("kind")),
                }
                related["priority_claims"].append(priority)

        # Related applications
        related_docs = biblio.get("us-related-documents", {})
        if related_docs:
            # Continuations
            continuation_data = self._ensure_dict(related_docs.get("continuation", {}))
            if continuation_data:
                relations = self._ensure_list(continuation_data.get("relation", []))
                for rel in relations:
                    rel = self._ensure_dict(rel)
                    related["related_applications"].append(
                        self._extract_relation(rel, "continuation")
                    )

            # Continuation-in-part
            cip_data = self._ensure_dict(related_docs.get("continuation-in-part", {}))
            if cip_data:
                relations = self._ensure_list(cip_data.get("relation", []))
                for rel in relations:
                    rel = self._ensure_dict(rel)
                    related["related_applications"].append(
                        self._extract_relation(rel, "continuation-in-part")
                    )

            # Division
            division_data = self._ensure_dict(related_docs.get("division", {}))
            if division_data:
                relations = self._ensure_list(division_data.get("relation", []))
                for rel in relations:
                    rel = self._ensure_dict(rel)
                    related["related_applications"].append(
                        self._extract_relation(rel, "division")
                    )

            # Provisional applications
            provisional_data = related_docs.get("us-provisional-application", {})
            if provisional_data:
                provisionals = self._ensure_list(provisional_data)
                for prov in provisionals:
                    prov = self._ensure_dict(prov)
                    doc_id = self._ensure_dict(prov.get("document-id", {}))
                    related["related_applications"].append(
                        {
                            "type": "provisional",
                            "country": self._extract_text(doc_id.get("country")),
                            "doc_number": self._extract_text(doc_id.get("doc-number")),
                            "date": self._format_date(
                                self._extract_text(doc_id.get("date"))
                            ),
                        }
                    )

        # PCT data
        pct_data = self._ensure_dict(biblio.get("pct-or-regional-filing-data", {}))
        if pct_data:
            doc_id = self._ensure_dict(pct_data.get("document-id", {}))
            related["pct_data"] = {
                "country": self._extract_text(doc_id.get("country")),
                "doc_number": self._extract_text(doc_id.get("doc-number")),
                "date": self._format_date(self._extract_text(doc_id.get("date"))),
                "kind": self._extract_text(doc_id.get("kind")),
            }

        return related

    # Helper methods specific to v4.x format

    def _extract_addressbook_info(self, addressbook: Dict[str, Any]) -> Dict[str, Any]:
        """Extract information from addressbook element.

        Args:
            addressbook: addressbook element data

        Returns:
            Dictionary with name and address information
        """
        if not addressbook:
            return {}

        info = {}

        # Extract organization name
        orgname = self._extract_text(addressbook.get("orgname"))
        if orgname:
            info["orgname"] = orgname

        # Extract person name
        first_name = self._extract_text(addressbook.get("first-name"))
        last_name = self._extract_text(addressbook.get("last-name"))

        if first_name and last_name:
            info["name"] = f"{first_name} {last_name}"
            info["first_name"] = first_name
            info["last_name"] = last_name
        elif last_name:
            info["name"] = last_name
            info["last_name"] = last_name
        elif first_name:
            info["name"] = first_name
            info["first_name"] = first_name

        # Extract address
        address_data = self._ensure_dict(addressbook.get("address", {}))
        if address_data:
            address = {}

            # Try different address formats
            city = self._extract_text(address_data.get("city"))
            if city:
                address["city"] = city

            state = self._extract_text(address_data.get("state"))
            if state:
                address["state"] = state

            country = self._extract_text(address_data.get("country"))
            if country:
                address["country"] = country

            postcode = self._extract_text(address_data.get("postcode"))
            if postcode:
                address["postcode"] = postcode

            # Address lines
            address_lines = self._ensure_list(address_data.get("address-1", []))
            if not address_lines:
                address_lines = self._ensure_list(address_data.get("street", []))

            if address_lines:
                address["street"] = [
                    self._extract_text(line)
                    for line in address_lines
                    if self._extract_text(line)
                ]

            if address:
                info["address"] = address

        return info

    def _extract_cpc_classification(
        self, cpc_entry: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Extract CPC classification information.

        Args:
            cpc_entry: CPC classification entry

        Returns:
            Dictionary with CPC classification info
        """
        if not cpc_entry:
            return None

        cpc_info = {
            "section": self._extract_text(cpc_entry.get("section")),
            "class": self._extract_text(cpc_entry.get("class")),
            "subclass": self._extract_text(cpc_entry.get("subclass")),
            "main_group": self._extract_text(cpc_entry.get("main-group")),
            "subgroup": self._extract_text(cpc_entry.get("subgroup")),
            "symbol_position": self._extract_text(cpc_entry.get("symbol-position")),
            "classification_value": self._extract_text(
                cpc_entry.get("classification-value")
            ),
        }

        return cpc_info if any(cpc_info.values()) else None

    def _extract_claim_text(self, claim_data: Dict[str, Any]) -> Optional[str]:
        """Extract text from a claim element.

        Args:
            claim_data: Claim element data

        Returns:
            Claim text or None
        """
        if not claim_data:
            return None

        text_parts = []

        # Extract from claim-text elements
        claim_text_list = self._ensure_list(claim_data.get("claim-text", []))
        for claim_text in claim_text_list:
            text = self._extract_text(claim_text)
            if text:
                text_parts.append(text)

        if text_parts:
            return " ".join(text_parts)

        return None

    def _extract_citation(
        self, citation_entry: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Extract citation information.

        Args:
            citation_entry: Citation entry data

        Returns:
            Dictionary with citation info
        """
        citation = {}

        # Patent citation
        if "patcit" in citation_entry:
            patcit = self._ensure_dict(citation_entry["patcit"])
            doc_id = self._ensure_dict(patcit.get("document-id", {}))

            citation = {
                "type": "patent",
                "num": patcit.get("@num"),
                "country": self._extract_text(doc_id.get("country")),
                "doc_number": self._extract_text(doc_id.get("doc-number")),
                "kind": self._extract_text(doc_id.get("kind")),
                "name": self._extract_text(doc_id.get("name")),
                "date": self._format_date(self._extract_text(doc_id.get("date"))),
            }

        # Non-patent literature citation
        elif "nplcit" in citation_entry:
            nplcit = self._ensure_dict(citation_entry["nplcit"])
            citation = {
                "type": "non-patent",
                "num": nplcit.get("@num"),
                "text": self._extract_text(nplcit.get("othercit")),
            }

        # Add category if available
        category = self._extract_text(citation_entry.get("category"))
        if category:
            citation["category"] = category

        return citation if citation else None

    def _extract_relation(
        self, relation_data: Dict[str, Any], rel_type: str
    ) -> Dict[str, Any]:
        """Extract related application information.

        Args:
            relation_data: Relation element data
            rel_type: Type of relation

        Returns:
            Dictionary with relation info
        """
        parent_doc = self._ensure_dict(relation_data.get("parent-doc", {}))
        child_doc = self._ensure_dict(relation_data.get("child-doc", {}))

        relation = {
            "type": rel_type,
        }

        if parent_doc:
            parent_id = self._ensure_dict(parent_doc.get("document-id", {}))
            relation["parent"] = {
                "country": self._extract_text(parent_id.get("country")),
                "doc_number": self._extract_text(parent_id.get("doc-number")),
                "date": self._format_date(self._extract_text(parent_id.get("date"))),
                "kind": self._extract_text(parent_id.get("kind")),
            }

        if child_doc:
            child_id = self._ensure_dict(child_doc.get("document-id", {}))
            relation["child"] = {
                "country": self._extract_text(child_id.get("country")),
                "doc_number": self._extract_text(child_id.get("doc-number")),
                "date": self._format_date(self._extract_text(child_id.get("date"))),
                "kind": self._extract_text(child_id.get("kind")),
            }

        return relation
