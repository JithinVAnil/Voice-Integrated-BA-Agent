"""Autonomous requirement extraction and analysis service (no fabrication)."""

import re
import uuid
from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from app.models.core import Requirement

SUPPORTED_INFO_TYPES = {
    "FUNCTIONAL_REQ",
    "NON_FUNCTIONAL_REQ",
    "BUSINESS_RULE",
    "BUSINESS_OBJECTIVE",
    "CURRENT_STATE_PROCESS",
    "FUTURE_STATE_EXPECTATION",
    "CONSTRAINT",
    "ASSUMPTION",
    "DEPENDENCY",
    "RISK",
    "SUCCESS_METRIC",
    "OPEN_QUESTION",
}

AMBIGUOUS_TERMS = ("fast", "quick", "user-friendly", "easy", "soon", "adequate", "scalable", "etc.")


@dataclass
class ExtractedItem:
    """Structured item extracted by AI analysis (always UNCONFIRMED initially)."""

    req_code: str
    info_type: str
    title: str
    description: str
    source_stakeholder_id: uuid.UUID
    source_discussion_id: uuid.UUID
    business_justification: str | None = None
    acceptance_criteria: list[str] = field(default_factory=list)
    related_dependencies: list[str] = field(default_factory=list)
    epistemic_status: str = "UNCONFIRMED"


@dataclass
class AnalysisFinding:
    """Detected gap, ambiguity, duplicate, contradiction, or missing detail."""

    finding_type: str  # INCOMPLETE | AMBIGUOUS | DUPLICATE | CONTRADICTION | MISSING_AC | MISSING_RULE | UNANSWERED_QUESTION
    message: str
    related_req_codes: list[str] = field(default_factory=list)


class AnalysisService:
    """Performs autonomous requirement extraction and quality/consistency analysis."""

    def persist_extracted_items(
        self,
        *,
        db: Session,
        project_id: uuid.UUID,
        items: list[ExtractedItem],
    ) -> list[Requirement]:
        """Persist AI-extracted items as UNCONFIRMED (separate from confirmation/approval)."""
        created: list[Requirement] = []
        for item in items:
            if item.info_type not in SUPPORTED_INFO_TYPES:
                raise ValueError(f"Unsupported requirement type: {item.info_type}")
            req = Requirement(
                project_id=project_id,
                req_code=item.req_code,
                info_type=item.info_type,
                epistemic_status="UNCONFIRMED",
                title=item.title.strip(),
                description=item.description.strip(),
                priority=None,  # Priority is set only when confirmed
            )
            db.add(req)
            created.append(req)
        db.commit()
        for req in created:
            db.refresh(req)
        return created

    def analyze_items(
        self,
        *,
        items: list[ExtractedItem],
        existing_requirements: list[Requirement] | None = None,
    ) -> list[AnalysisFinding]:
        """Detect incomplete reqs, ambiguities, duplicates, contradictions, and missing details."""
        findings: list[AnalysisFinding] = []
        existing = existing_requirements or []
        seen_titles: dict[str, str] = {r.title.strip().lower(): r.req_code for r in existing}

        for item in items:
            title_key = item.title.strip().lower()
            desc_lower = item.description.lower()

            # 1. Duplicate detection
            if title_key in seen_titles:
                findings.append(
                    AnalysisFinding(
                        finding_type="DUPLICATE",
                        message=f"'{item.title}' duplicates existing item {seen_titles[title_key]}.",
                        related_req_codes=[item.req_code, seen_titles[title_key]],
                    )
                )
            else:
                seen_titles[title_key] = item.req_code

            # 2. Incomplete requirement (missing business justification)
            if item.info_type in {"FUNCTIONAL_REQ", "NON_FUNCTIONAL_REQ"} and not item.business_justification:
                findings.append(
                    AnalysisFinding(
                        finding_type="INCOMPLETE",
                        message=f"{item.req_code} is missing business justification.",
                        related_req_codes=[item.req_code],
                    )
                )

            # 3. Missing acceptance criteria
            if item.info_type == "FUNCTIONAL_REQ" and not item.acceptance_criteria:
                findings.append(
                    AnalysisFinding(
                        finding_type="MISSING_AC",
                        message=f"{item.req_code} has no acceptance criteria.",
                        related_req_codes=[item.req_code],
                    )
                )

            # 4. Ambiguous statements
            matched_ambig = [t for t in AMBIGUOUS_TERMS if re.search(rf"\b{re.escape(t)}\b", desc_lower)]
            if matched_ambig:
                findings.append(
                    AnalysisFinding(
                        finding_type="AMBIGUOUS",
                        message=f"{item.req_code} contains ambiguous terms: {', '.join(matched_ambig)}.",
                        related_req_codes=[item.req_code],
                    )
                )

            # 5. Unanswered questions
            if item.info_type == "OPEN_QUESTION":
                findings.append(
                    AnalysisFinding(
                        finding_type="UNANSWERED_QUESTION",
                        message=f"Open question {item.req_code}: {item.title}",
                        related_req_codes=[item.req_code],
                    )
                )

        # 6. Contradiction detection (e.g., conflicting SLA/hour numbers on same topic)
        all_texts = [(r.req_code, r.title.lower(), r.description.lower()) for r in existing] + [
            (i.req_code, i.title.lower(), i.description.lower()) for i in items
        ]
        for idx, (c1, t1, d1) in enumerate(all_texts):
            nums1 = set(re.findall(r"\b\d+\s*(?:hours?|hrs?|days?)\b", d1))
            if not nums1:
                continue
            for c2, t2, d2 in all_texts[idx + 1 :]:
                if t1 == t2 or (set(t1.split()) & set(t2.split())):
                    nums2 = set(re.findall(r"\b\d+\s*(?:hours?|hrs?|days?)\b", d2))
                    if nums2 and nums1 != nums2:
                        findings.append(
                            AnalysisFinding(
                                finding_type="CONTRADICTION",
                                message=f"Conflicting timeframes between {c1} ({nums1}) and {c2} ({nums2}).",
                                related_req_codes=[c1, c2],
                            )
                        )

        return findings
