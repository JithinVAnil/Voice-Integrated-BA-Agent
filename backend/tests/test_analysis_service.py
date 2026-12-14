"""Automated tests for requirement extraction & analysis using HR Management System examples."""

import uuid

from app.models.core import Requirement
from app.services.analysis_service import AnalysisService, ExtractedItem


def test_hr_management_system_extraction_and_gap_detection() -> None:
    service = AnalysisService()
    sh_id = uuid.uuid4()
    disc_id = uuid.uuid4()

    existing_sla = Requirement(
        project_id=uuid.uuid4(),
        req_code="NFR-001",
        info_type="NON_FUNCTIONAL_REQ",
        epistemic_status="APPROVED",
        title="Leave Approval SLA",
        description="Leave requests must be processed within 24 hours.",
    )

    extracted = [
        ExtractedItem(
            req_code="FR-001",
            info_type="FUNCTIONAL_REQ",
            title="Employee Leave Request",
            description="Employees can submit annual leave requests with a fast UI.",
            source_stakeholder_id=sh_id,
            source_discussion_id=disc_id,
            business_justification=None,  # Incomplete
            acceptance_criteria=[],  # Missing AC
        ),
        ExtractedItem(
            req_code="NFR-002",
            info_type="NON_FUNCTIONAL_REQ",
            title="Leave Approval SLA",
            description="Leave requests must be processed within 4 hours.",
            source_stakeholder_id=sh_id,
            source_discussion_id=disc_id,
            business_justification="Compliance with HR policy.",
        ),
        ExtractedItem(
            req_code="OQ-001",
            info_type="OPEN_QUESTION",
            title="Carry-over leave limit",
            description="How many unused leave days can carry over to next year?",
            source_stakeholder_id=sh_id,
            source_discussion_id=disc_id,
        ),
    ]

    findings = service.analyze_items(items=extracted, existing_requirements=[existing_sla])
    finding_types = {f.finding_type for f in findings}

    assert "INCOMPLETE" in finding_types
    assert "MISSING_AC" in finding_types
    assert "AMBIGUOUS" in finding_types
    assert "DUPLICATE" in finding_types
    assert "CONTRADICTION" in finding_types
    assert "UNANSWERED_QUESTION" in finding_types
