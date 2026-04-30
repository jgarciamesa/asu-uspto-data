"""ST32 Patent Parser - Parser for PATDOC format (ST32 v2.4 and v2.5).

This module handles parsing of older USPTO patent grant XML files using the
ST32 standard (PATDOC root element). These files typically date from early 2000s.
"""

from typing import Any, Dict, List, Optional

from .base_parser import BasePatentParser


class ST32Parser(BasePatentParser):
    """Parser for ST32 (PATDOC) format patent XML files."""

    def _detect_version(self) -> str:
        """Detect the specific ST32 version.

        Returns:
            Version string (e.g., "ST32-2.5")
        """
        if "PATDOC" in self.xml_data:
            dtd = self.xml_data["PATDOC"].get("@DTD", "")
            if "2.5" in dtd or "25" in dtd:
                return "ST32-2.5"
            elif "2.4" in dtd or "24" in dtd:
                return "ST32-2.4"
        return "ST32-2.5"  # Default

    def parse(self) -> Dict[str, Any]:
        """Parse the ST32 XML data and return standardized patent information.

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
        patdoc = self.xml_data.get("PATDOC", {})
        sdobi = patdoc.get("SDOBI", {})
        b100 = sdobi.get("B100", {})
        b200 = sdobi.get("B200", {})

        patent_number = self._extract_text(self._safe_get(b100, "B110", "DNUM", "PDAT"))
        kind_code = self._extract_text(self._safe_get(b100, "B130", "PDAT"))
        publication_date = self._format_date(
            self._extract_text(self._safe_get(b100, "B140", "DATE", "PDAT"))
        )
        country = self._extract_text(self._safe_get(b100, "B190", "PDAT"))

        application_number = self._extract_text(
            self._safe_get(b200, "B210", "DNUM", "PDAT")
        )
        application_date = self._format_date(
            self._extract_text(self._safe_get(b200, "B220", "DATE", "PDAT"))
        )

        return {
            "patent_number": patent_number,
            "kind_code": kind_code,
            "publication_date": publication_date,
            "country": country,
            "application_number": application_number,
            "application_date": application_date,
        }

    def extract_title(self) -> Optional[str]:
        """Extract patent title.

        Returns:
            Patent title string or None
        """
        patdoc = self.xml_data.get("PATDOC", {})
        sdobi = patdoc.get("SDOBI", {})
        title = self._extract_text(
            self._safe_get(sdobi, "B500", "B540", "STEXT", "PDAT")
        )
        return self._clean_text(title)

    def extract_abstract(self) -> Optional[str]:
        """Extract patent abstract.

        Returns:
            Abstract text or None
        """
        patdoc = self.xml_data.get("PATDOC", {})
        sdoab = patdoc.get("SDOAB", {})

        # Try different paths for abstract
        abstract_data = sdoab.get("BTEXT", {})
        if abstract_data:
            # Extract text from paragraphs
            paragraphs = self._ensure_list(abstract_data.get("PTEXT", []))
            text_parts = []
            for para in paragraphs:
                para_text = self._extract_paragraph_text(para)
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
        patdoc = self.xml_data.get("PATDOC", {})
        sdode = patdoc.get("SDODE", {})

        text_parts = []

        # Extract from description sections
        if "BTEXT" in sdode:
            btext = sdode["BTEXT"]
            if isinstance(btext, dict):
                paragraphs = self._ensure_list(btext.get("PTEXT", []))
                for para in paragraphs:
                    para_text = self._extract_paragraph_text(para)
                    if para_text:
                        text_parts.append(para_text)

        if text_parts:
            return " ".join(text_parts)

        return None

    def extract_inventors(self) -> List[Dict[str, Any]]:
        """Extract inventor information.

        Returns:
            List of inventor dictionaries with name and address information
        """
        patdoc = self.xml_data.get("PATDOC", {})
        sdobi = patdoc.get("SDOBI", {})
        b700 = sdobi.get("B700", {})
        b720 = b700.get("B720", {})
        b721_data = b721_data = b720.get("B721", [])

        inventors = []
        inventor_entries = self._ensure_list(b721_data)

        for inv_entry in inventor_entries:
            inv_entry = self._ensure_dict(inv_entry)
            inventor_info = self._extract_party_info(
                self._ensure_dict(inv_entry.get("PARTY-US", {}))
            )
            if inventor_info:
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
        patdoc = self.xml_data.get("PATDOC", {})
        sdobi = patdoc.get("SDOBI", {})
        b700 = sdobi.get("B700", {})
        b730_data = b700.get("B730", [])

        assignees = []
        assignee_entries = self._ensure_list(b730_data)

        for assignee_entry in assignee_entries:
            assignee_entry = self._ensure_dict(assignee_entry)
            b731 = self._ensure_dict(assignee_entry.get("B731", {}))
            party_info = self._extract_party_info(
                self._ensure_dict(b731.get("PARTY-US", {}))
            )
            if party_info:
                assignees.append(party_info)

        return assignees

    def extract_applicants(self) -> List[str]:
        """Extract applicant names for ASU filtering.

        Returns:
            List of applicant organization names
        """
        # ST32 format typically doesn't have separate applicant field
        # Use assignees as applicants
        return self.extract_assignees()

    def _extract_applicants_detailed(self) -> List[Dict[str, Any]]:
        """Extract detailed applicant information.

        Returns:
            List of applicant dictionaries
        """
        # ST32 format typically doesn't have separate applicant field
        return []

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
        patdoc = self.xml_data.get("PATDOC", {})
        sdobi = patdoc.get("SDOBI", {})
        b500 = sdobi.get("B500", {})

        classifications = {
            "ipc": [],
            "national": [],
            "cpc": [],  # Not available in ST32 format
        }

        # IPC classifications
        b510 = b500.get("B510", {})
        if b510:
            b511 = self._extract_text(b510.get("B511", {}).get("PDAT"))
            if b511:
                classifications["ipc"].append(b511)

            b512_list = self._ensure_list(b510.get("B512", []))
            for b512 in b512_list:
                ipc_class = self._extract_text(b512.get("PDAT"))
                if ipc_class:
                    classifications["ipc"].append(ipc_class)

        # National classifications
        b520 = b500.get("B520", {})
        if b520:
            b521 = self._extract_text(b520.get("B521", {}).get("PDAT"))
            if b521:
                classifications["national"].append(b521)

            b522_list = self._ensure_list(b520.get("B522", []))
            for b522 in b522_list:
                nat_class = self._extract_text(b522.get("PDAT"))
                if nat_class:
                    classifications["national"].append(nat_class)

        return classifications

    def extract_claims(self) -> List[Dict[str, Any]]:
        """Extract patent claims.

        Returns:
            List of claim dictionaries
        """
        patdoc = self.xml_data.get("PATDOC", {})
        sdocl = patdoc.get("SDOCL", {})

        claims = []
        claim_entries = self._ensure_list(sdocl.get("CL", []))

        for idx, claim_entry in enumerate(claim_entries, 1):
            claim_entry = self._ensure_dict(claim_entry)
            claim_num = claim_entry.get("@NUM", str(idx))
            claim_text = self._extract_claim_text(claim_entry)

            claims.append(
                {
                    "claim_number": claim_num,
                    "claim_text": claim_text,
                    "claim_type": claim_entry.get("@TYPE"),
                }
            )

        return claims

    def extract_citations(self) -> List[Dict[str, Any]]:
        """Extract citations/references.

        Returns:
            List of citation dictionaries
        """
        patdoc = self.xml_data.get("PATDOC", {})
        sdobi = patdoc.get("SDOBI", {})
        b500 = sdobi.get("B500", {})
        b560 = b500.get("B560", {})

        citations = []
        b561_list = self._ensure_list(b560.get("B561", []))

        for citation_entry in b561_list:
            citation_entry = self._ensure_dict(citation_entry)
            if "PCIT" in citation_entry:
                pcit = self._ensure_dict(citation_entry["PCIT"])
                doc = self._ensure_dict(pcit.get("DOC", {}))
                party = self._ensure_dict(pcit.get("PARTY-US", {}))

                citation = {
                    "type": "patent",
                    "patent_number": self._extract_text(
                        doc.get("DNUM", {}).get("PDAT")
                    ),
                    "date": self._format_date(
                        self._extract_text(doc.get("DATE", {}).get("PDAT"))
                    ),
                    "kind": self._extract_text(doc.get("KIND", {}).get("PDAT")),
                    "inventor": self._extract_person_name(party.get("NAM", {})),
                }
                citations.append(citation)

            elif "NCIT" in citation_entry:
                ncit = self._ensure_dict(citation_entry["NCIT"])
                text = self._extract_text(
                    self._ensure_dict(ncit.get("STEXT", {})).get("PDAT")
                )
                citations.append({"type": "non-patent", "text": text})

        return citations

    def extract_related_documents(self) -> Dict[str, Any]:
        """Extract related document information.

        Returns:
            Dictionary with related document information
        """
        patdoc = self.xml_data.get("PATDOC", {})
        sdobi = patdoc.get("SDOBI", {})

        related = {
            "priority_claims": [],
            "related_applications": [],
        }

        # Priority claims - B300 can be a single dict or a list of dicts
        # Each B300 contains B310 (doc number), B320 (date), B330 (country)
        b300_data = sdobi.get("B300", [])
        b300_list = self._ensure_list(b300_data) if b300_data else []

        for b300 in b300_list:
            b300 = self._ensure_dict(b300)

            # Extract B310 (priority application number)
            b310 = self._ensure_dict(b300.get("B310", {}))
            doc_number = self._extract_text(
                self._ensure_dict(b310.get("DNUM", {})).get("PDAT")
            )

            # Extract B320 (filing date)
            b320 = self._ensure_dict(b300.get("B320", {}))
            date = self._format_date(
                self._extract_text(self._ensure_dict(b320.get("DATE", {})).get("PDAT"))
            )

            # Extract B330 (country)
            b330 = self._ensure_dict(b300.get("B330", {}))
            country = self._extract_text(
                self._ensure_dict(b330.get("CTRY", {})).get("PDAT")
            )

            priority = {
                "doc_number": doc_number,
                "date": date,
                "country": country,
            }
            related["priority_claims"].append(priority)

        return related

    # Helper methods specific to ST32 format

    def _extract_party_info(self, party_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract party (person/organization) information.

        Args:
            party_data: PARTY-US element data

        Returns:
            Dictionary with name and address information
        """
        if not party_data:
            return {}

        nam = self._ensure_dict(party_data.get("NAM", {}))
        adr = self._ensure_dict(party_data.get("ADR", {}))

        # Extract name
        name = None
        orgname = None

        # Try organization name first
        onm = self._ensure_dict(nam.get("ONM", {}))
        if onm:
            orgname = self._extract_text(
                self._ensure_dict(onm.get("STEXT", {})).get("PDAT")
            )

        # Try person name
        if not orgname:
            name = self._extract_person_name(nam)

        # Extract address
        address = self._extract_address(adr)

        result = {
            "name": name,
            "orgname": orgname,
            "address": address,
        }

        return result

    def _extract_person_name(self, nam_data: Dict[str, Any]) -> Optional[str]:
        """Extract person name from NAM element.

        Args:
            nam_data: NAM element data

        Returns:
            Full name string or None
        """
        if not nam_data:
            return None

        first_name = self._extract_text(
            self._ensure_dict(nam_data.get("FNM", {})).get("PDAT")
        )
        last_name = self._extract_text(
            self._ensure_dict(
                self._ensure_dict(nam_data.get("SNM", {})).get("STEXT", {})
            ).get("PDAT")
        )

        if first_name and last_name:
            return f"{first_name} {last_name}"
        elif last_name:
            return last_name
        elif first_name:
            return first_name

        return None

    def _extract_address(self, adr_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract address information.

        Args:
            adr_data: ADR element data

        Returns:
            Dictionary with address components
        """
        if not adr_data:
            return {}

        address = {
            "street": self._extract_text(
                self._ensure_dict(adr_data.get("STR", {})).get("PDAT")
            ),
            "city": self._extract_text(
                self._ensure_dict(adr_data.get("CITY", {})).get("PDAT")
            ),
            "state": self._extract_text(
                self._ensure_dict(adr_data.get("STATE", {})).get("PDAT")
            ),
            "country": self._extract_text(
                self._ensure_dict(adr_data.get("CTRY", {})).get("PDAT")
            ),
            "postcode": self._extract_text(
                self._ensure_dict(adr_data.get("PCODE", {})).get("PDAT")
            ),
        }

        return {k: v for k, v in address.items() if v}

    def _extract_paragraph_text(self, para_data: Any) -> Optional[str]:
        """Extract text from a paragraph element.

        Args:
            para_data: Paragraph data

        Returns:
            Paragraph text or None
        """
        if isinstance(para_data, str):
            return para_data

        if isinstance(para_data, dict):
            if "PDAT" in para_data:
                return self._extract_text(para_data["PDAT"])
            if "#text" in para_data:
                return self._extract_text(para_data["#text"])

        return self._extract_text(para_data)

    def _extract_claim_text(self, claim_data: Dict[str, Any]) -> Optional[str]:
        """Extract text from a claim element.

        Args:
            claim_data: Claim element data

        Returns:
            Claim text or None
        """
        if not claim_data:
            return None

        # Try different possible structures
        if "CLTEXT" in claim_data:
            cltext = claim_data["CLTEXT"]
            if isinstance(cltext, dict):
                return self._extract_text(cltext.get("PDAT"))
            return self._extract_text(cltext)

        if "PTEXT" in claim_data:
            ptext_list = self._ensure_list(claim_data["PTEXT"])
            text_parts = []
            for ptext in ptext_list:
                text = self._extract_paragraph_text(ptext)
                if text:
                    text_parts.append(text)
            if text_parts:
                return " ".join(text_parts)

        return None
