"""Backend and voice-session boundary enforcement for Discussion consent."""

import uuid

from fastapi import Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.core import ConsentRecord
from app.utils.exceptions import ConsentRequiredException


def require_active_consent(
    project_id: uuid.UUID,
    discussion_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> ConsentRecord:
    """Enforce that explicit, unrevoked consent exists before recording or persisting turns."""
    record = (
        db.query(ConsentRecord)
        .filter(
            ConsentRecord.project_id == project_id,
            ConsentRecord.discussion_id == discussion_id,
        )
        .first()
    )
    if record is None or not record.consent_given or record.revoked_at is not None:
        raise ConsentRequiredException(
            "Explicit, unrevoked consent is required before recording or persisting Discussion data."
        )
    return record
