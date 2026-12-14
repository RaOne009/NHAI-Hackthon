from pydantic import BaseModel
from typing import Optional, List, Any, Dict
from datetime import datetime
from app.models.observation import ObservationSeverity, ObservationCategory, ObservationStatus


class ObservationResponse(BaseModel):
    id: str
    project_id: str
    observation_number: Optional[str]
    category: ObservationCategory
    severity: ObservationSeverity
    title: str
    description: str
    status: ObservationStatus
    source_documents: Optional[List[Dict[str, Any]]]
    extracted_values: Optional[Dict[str, Any]]
    expected_value: Optional[str]
    actual_value: Optional[str]
    discrepancy: Optional[str]
    applicable_clause: Optional[str]
    clause_source: Optional[str]
    clause_text: Optional[str]
    recommended_action: Optional[str]
    confidence: Optional[float]
    is_ai_generated: bool
    expert_review_required: bool
    validation_method: Optional[str]
    reviewer_notes: Optional[str]
    reviewed_by: Optional[str]
    reviewed_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ObservationUpdate(BaseModel):
    status: Optional[ObservationStatus] = None
    reviewer_notes: Optional[str] = None
    reviewed_by: Optional[str] = None


class ObservationFilter(BaseModel):
    category: Optional[ObservationCategory] = None
    severity: Optional[ObservationSeverity] = None
    status: Optional[ObservationStatus] = None
    search: Optional[str] = None


class ValidationSummary(BaseModel):
    total: int
    critical: int
    major: int
    minor: int
    advisory: int
    open: int
    resolved: int
    by_category: Dict[str, int]
