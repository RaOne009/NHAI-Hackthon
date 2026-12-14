from pydantic import BaseModel
from typing import Optional, List, Any, Dict
from datetime import datetime
from app.models.document import DocumentType, DocumentStatus, ExtractionMethod


class DocumentResponse(BaseModel):
    id: str
    project_id: str
    filename: str
    original_filename: str
    file_size: Optional[int]
    mime_type: Optional[str]
    document_type: DocumentType
    status: DocumentStatus
    extraction_method: Optional[ExtractionMethod]
    page_count: Optional[int]
    extraction_confidence: Optional[float]
    error_message: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class DocumentTypeUpdate(BaseModel):
    document_type: DocumentType


class PageResponse(BaseModel):
    id: str
    document_id: str
    page_number: int
    text_content: Optional[str]
    tables: Optional[List[Any]]
    extraction_method: Optional[str]
    confidence: Optional[float]

    class Config:
        from_attributes = True


class ExtractedData(BaseModel):
    document_id: str
    document_name: str
    extraction_method: str
    page_count: int
    pages: List[Dict[str, Any]]
    tables: List[Dict[str, Any]]
    confidence: Optional[float]
