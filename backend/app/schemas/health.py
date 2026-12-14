"""Pydantic schemas for health check and system status."""

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Standard health-check response."""

    status: str = Field(..., examples=["ok"])
    environment: str = Field(..., examples=["development"])
    database: str = Field(..., examples=["connected", "unavailable"])
