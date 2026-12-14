from sqlalchemy import Column, String, DateTime, Text, Integer, Float, ForeignKey, Enum, JSON, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
import uuid
import enum


class ObservationSeverity(str, enum.Enum):
    CRITICAL = "critical"
    MAJOR = "major"
    MINOR = "minor"
    ADVISORY = "advisory"


class ObservationCategory(str, enum.Enum):
    CROSS_DOCUMENT = "cross_document"
    BOQ_VALIDATION = "boq_validation"
    COMPLETENESS = "completeness"
    TECHNICAL_COMPLIANCE = "technical_compliance"
    GEOMETRY = "geometry"
    STRUCTURE = "structure"
    COST = "cost"
    SURVEY = "survey"
    OTHER = "other"


class ObservationStatus(str, enum.Enum):
    OPEN = "open"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    RESOLVED = "resolved"
    CLARIFICATION_REQUESTED = "clarification_requested"
    INCONCLUSIVE = "inconclusive"


class DocumentPage(Base):
    __tablename__ = "document_pages"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    document_id = Column(String, ForeignKey("documents.id"), nullable=False)
    page_number = Column(Integer, nullable=False)
    text_content = Column(Text, nullable=True)
    tables = Column(JSON, nullable=True)  # list of table dicts
    images_extracted = Column(Boolean, default=False)
    extraction_method = Column(String(50), nullable=True)
    confidence = Column(Float, nullable=True)

    document = relationship("Document", back_populates="pages")


class Observation(Base):
    __tablename__ = "observations"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    project_id = Column(String, ForeignKey("projects.id"), nullable=False)
    observation_number = Column(String(50), nullable=True)  # e.g. OBS-001
    category = Column(Enum(ObservationCategory), nullable=False)
    severity = Column(Enum(ObservationSeverity), nullable=False)
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=False)
    status = Column(Enum(ObservationStatus), default=ObservationStatus.OPEN)

    # Evidence
    source_documents = Column(JSON, nullable=True)   # list of {doc_id, doc_name, page, extract}
    extracted_values = Column(JSON, nullable=True)   # {doc_name: value, ...}
    expected_value = Column(Text, nullable=True)
    actual_value = Column(Text, nullable=True)
    discrepancy = Column(Text, nullable=True)

    # Technical reference
    applicable_clause = Column(String(500), nullable=True)
    clause_source = Column(String(255), nullable=True)
    clause_text = Column(Text, nullable=True)

    # Recommended action
    recommended_action = Column(Text, nullable=True)

    # Metadata
    confidence = Column(Float, nullable=True)
    is_ai_generated = Column(Boolean, default=True)
    expert_review_required = Column(Boolean, default=True)
    validation_method = Column(String(100), nullable=True)  # deterministic / llm / hybrid

    # Review notes
    reviewer_notes = Column(Text, nullable=True)
    reviewed_by = Column(String(255), nullable=True)
    reviewed_at = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    project = relationship("Project", back_populates="observations")
