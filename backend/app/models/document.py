from sqlalchemy import Column, String, DateTime, Text, Integer, Float, ForeignKey, Enum, JSON, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
import uuid
import enum


class DocumentType(str, enum.Enum):
    DPR = "dpr"
    TECHNICAL_SCHEDULE = "technical_schedule"
    BOQ = "boq"
    COST_ESTIMATE = "cost_estimate"
    GAD = "gad"
    DRAWING = "drawing"
    SURVEY_REPORT = "survey_report"
    IRC_CODE = "irc_code"
    MORTH_SPEC = "morth_spec"
    NHAI_CIRCULAR = "nhai_circular"
    SUPPORTING = "supporting"
    OTHER = "other"


class DocumentStatus(str, enum.Enum):
    UPLOADED = "uploaded"
    EXTRACTING = "extracting"
    EXTRACTED = "extracted"
    ANALYZING = "analyzing"
    ANALYZED = "analyzed"
    FAILED = "failed"


class ExtractionMethod(str, enum.Enum):
    AZURE_DI = "azure_di"
    PYMUPDF = "pymupdf"
    PDFPLUMBER = "pdfplumber"
    PYTHON_DOCX = "python_docx"
    OPENPYXL = "openpyxl"
    OCR = "ocr"
    COMBINED = "combined"


class Document(Base):
    __tablename__ = "documents"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    project_id = Column(String, ForeignKey("projects.id"), nullable=False)
    filename = Column(String(500), nullable=False)
    original_filename = Column(String(500), nullable=False)
    file_path = Column(String(1000), nullable=False)
    file_size = Column(Integer, nullable=True)
    mime_type = Column(String(100), nullable=True)
    document_type = Column(Enum(DocumentType), default=DocumentType.OTHER)
    status = Column(Enum(DocumentStatus), default=DocumentStatus.UPLOADED)
    extraction_method = Column(Enum(ExtractionMethod), nullable=True)
    page_count = Column(Integer, nullable=True)
    extraction_confidence = Column(Float, nullable=True)
    extracted_text_path = Column(String(1000), nullable=True)  # path to JSON file
    structured_data_path = Column(String(1000), nullable=True)  # path to JSON file
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    project = relationship("Project", back_populates="documents")
    pages = relationship("DocumentPage", back_populates="document", cascade="all, delete-orphan")
