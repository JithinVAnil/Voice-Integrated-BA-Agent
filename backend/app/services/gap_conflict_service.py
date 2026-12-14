"""Automated gap and conflict detection service (neutral, no auto-resolution)."""

import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.core import GapOrConflict, Requirement
from app.services.analysis_service import AnalysisService, ExtractedItem


class GapConflictService:
    """Identifies gaps, ambiguities, and conflicts and persists neutral clarification issues."""

    def detect_and_persist(
        self,
        *,
        db: Session,
        project_id: uuid.UUID,
        items: list[ExtractedItem],
        existing_requirements: list[Requirement] | None = None,
    ) -> list[GapOrConflict]:
        """Run analysis and persist neutral GapOrConflict records in OPEN status."""
        analysis = AnalysisService()
        findings = analysis.analyze_items(items=items, existing_requirements=existing_requirements)
        existing_count = db.query(GapOrConflict).filter(GapOrConflict.project_id == project_id).count()

        issues: list[GapOrConflict] = []
        info_types = {i.info_type for i in items}

        # Map analysis findings to neutral GapOrConflict records
        for idx, finding in enumerate(findings, start=1):
            category_map = {
                "INCOMPLETE": ("MISSING_INFORMATION", "MEDIUM"),
                "AMBIGUOUS": ("AMBIGUOUS_REQUIREMENT", "MEDIUM"),
                "DUPLICATE": ("DUPLICATE_REQUIREMENT", "LOW"),
                "CONTRADICTION": ("CONTRADICTORY_STATEMENTS", "HIGH"),
                "MISSING_AC": ("INCOMPLETE_WORKFLOW", "MEDIUM"),
                "UNANSWERED_QUESTION": ("MISSING_INFORMATION", "MEDIUM"),
            }
            category, severity = category_map.get(
                finding.finding_type, ("MISSING_INFORMATION", "MEDIUM")
            )
            question = (
                "Could the relevant stakeholders or an authorised decision-maker clarify and "
                f"confirm the intended requirement regarding: {finding.message}"
            )
            issue = GapOrConflict(
                project_id=project_id,
                issue_code=f"ISS-{existing_count + len(issues) + 1:03d}",
                category=category,
                description=finding.message,
                affected_requirement_ids=finding.related_req_codes,
                source_references=[
                    {
                        "stakeholder_id": str(i.source_stakeholder_id),
                        "discussion_id": str(i.source_discussion_id),
                    }
                    for i in items
                    if i.req_code in finding.related_req_codes
                ],
                severity=severity,
                clarification_question=question,
                status="OPEN",
            )
            db.add(issue)
            issues.append(issue)

        # Project-level completeness checks
        if "SUCCESS_METRIC" not in info_types:
            issues.append(
                GapOrConflict(
                    project_id=project_id,
                    issue_code=f"ISS-{existing_count + len(issues) + 1:03d}",
                    category="MISSING_SUCCESS_METRICS",
                    description="No measurable success metrics were identified in the Discussion.",
                    affected_requirement_ids=[],
                    source_references=[],
                    severity="MEDIUM",
                    clarification_question="What measurable KPIs or success metrics define project success?",
                    status="OPEN",
                )
            )
            db.add(issues[-1])

        if "NON_FUNCTIONAL_REQ" not in info_types:
            issues.append(
                GapOrConflict(
                    project_id=project_id,
                    issue_code=f"ISS-{existing_count + len(issues) + 1:03d}",
                    category="UNSPECIFIED_NFR",
                    description="No non-functional requirements (performance, security, availability) were specified.",
                    affected_requirement_ids=[],
                    source_references=[],
                    severity="MEDIUM",
                    clarification_question="What performance, security, and availability targets apply?",
                    status="OPEN",
                )
            )
            db.add(issues[-1])

        db.commit()
        for issue in issues:
            db.refresh(issue)
        return issues

    def update_status(
        self,
        *,
        db: Session,
        project_id: uuid.UUID,
        issue_id: uuid.UUID,
        new_status: str,
        resolution_notes: str | None = None,
    ) -> GapOrConflict:
        """Transition issue status (OPEN, IN_PROGRESS, RESOLVED, REJECTED)."""
        if new_status not in {"OPEN", "IN_PROGRESS", "RESOLVED", "REJECTED"}:
            raise ValueError(f"Invalid status: {new_status}")
        issue = (
            db.query(GapOrConflict)
            .filter(GapOrConflict.id == issue_id, GapOrConflict.project_id == project_id)
            .first()
        )
        if issue is None:
            raise ValueError("Issue not found in project.")
        issue.status = new_status
        if resolution_notes is not None:
            issue.resolution_notes = resolution_notes
        if new_status in {"RESOLVED", "REJECTED"}:
            issue.resolved_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(issue)
        return issue
