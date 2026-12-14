"""
Document upload, storage, and processing orchestration.
"""
import logging
import os
import json
import uuid
from pathlib import Path
from typing import Optional
from sqlalchemy.orm import Session
from fastapi import UploadFile
from app.config import settings
from app.models.document import Document, DocumentStatus, ExtractionMethod
from app.models.observation import DocumentPage
from app.services.azure_di_service import extract_document
from app.services.extraction_service import extract_all

logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {
    ".pdf", ".docx", ".doc", ".xlsx", ".xls", ".csv",
    ".txt", ".png", ".jpg", ".jpeg", ".tiff",
}

MIME_TO_EXT = {
    "application/pdf": ".pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
    "application/msword": ".doc",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": ".xlsx",
    "application/vnd.ms-excel": ".xls",
    "text/csv": ".csv",
    "text/plain": ".txt",
}


def get_project_upload_dir(project_id: str) -> str:
    path = os.path.join(settings.upload_dir, project_id)
    os.makedirs(path, exist_ok=True)
    return path


async def save_uploaded_file(
    upload_file: UploadFile,
    project_id: str,
) -> str:
    """Save uploaded file and return the file path."""
    ext = Path(upload_file.filename or "file").suffix.lower()
    if not ext:
        content_type = upload_file.content_type or ""
        ext = MIME_TO_EXT.get(content_type, ".bin")

    safe_name = f"{uuid.uuid4()}{ext}"
    upload_dir = get_project_upload_dir(project_id)
    file_path = os.path.join(upload_dir, safe_name)

    content = await upload_file.read()
    with open(file_path, "wb") as f:
        f.write(content)

    return file_path


async def process_document(doc_id: str, db: Session) -> bool:
    """
    Full processing pipeline for a document:
    1. Extract text/tables (Azure DI with fallback)
    2. Save pages to DB
    3. Run structured extraction (LLM)
    4. Save structured data to disk
    """
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        logger.error(f"Document {doc_id} not found")
        return False

    try:
        doc.status = DocumentStatus.EXTRACTING
        db.commit()

        # Step 1: Extract content
        extraction = await extract_document(doc.file_path)

        # Step 2: Save pages to DB
        db.query(DocumentPage).filter(DocumentPage.document_id == doc_id).delete()
        for page_data in extraction.get("pages", []):
            page = DocumentPage(
                document_id=doc_id,
                page_number=page_data["page_number"],
                text_content=page_data.get("text", ""),
                tables=page_data.get("tables", []),
                extraction_method=page_data.get("extraction_method", ""),
                confidence=page_data.get("confidence"),
            )
            db.add(page)

        # Step 3: Determine extraction method
        method_str = extraction.get("extraction_method", "pymupdf")
        method_map = {
            "azure_di": ExtractionMethod.AZURE_DI,
            "pymupdf": ExtractionMethod.PYMUPDF,
            "pdfplumber": ExtractionMethod.PDFPLUMBER,
            "python_docx": ExtractionMethod.PYTHON_DOCX,
            "openpyxl": ExtractionMethod.OPENPYXL,
            "pandas_csv": ExtractionMethod.OPENPYXL,
            "ocr_tesseract": ExtractionMethod.OCR,
        }
        doc.extraction_method = method_map.get(method_str, ExtractionMethod.PYMUPDF)
        doc.page_count = extraction.get("page_count", 0)
        doc.extraction_confidence = extraction.get("confidence")

        # Step 4: Save extracted text to disk
        project_dir = get_project_upload_dir(doc.project_id)
        text_path = os.path.join(project_dir, f"{doc_id}_extracted.json")
        with open(text_path, "w", encoding="utf-8") as f:
            json.dump(extraction, f, ensure_ascii=False, indent=2)
        doc.extracted_text_path = text_path

        doc.status = DocumentStatus.EXTRACTED
        db.commit()

        # Step 5: Structured extraction via LLM
        doc.status = DocumentStatus.ANALYZING
        db.commit()

        structured = await extract_all(
            extraction_result=extraction,
            doc_name=doc.original_filename,
            document_type=doc.document_type.value,
        )
        structured["document_id"] = doc_id
        structured["document_type"] = doc.document_type.value

        structured_path = os.path.join(project_dir, f"{doc_id}_structured.json")
        with open(structured_path, "w", encoding="utf-8") as f:
            json.dump(structured, f, ensure_ascii=False, indent=2)
        doc.structured_data_path = structured_path

        doc.status = DocumentStatus.ANALYZED
        db.commit()

        logger.info(f"Document {doc.original_filename} processed successfully")
        return True

    except Exception as e:
        logger.error(f"Document processing failed for {doc_id}: {e}", exc_info=True)
        doc.status = DocumentStatus.FAILED
        doc.error_message = str(e)
        db.commit()
        return False


def load_structured_data(doc: Document) -> Optional[dict]:
    """Load structured extraction JSON from disk."""
    if doc.structured_data_path and os.path.exists(doc.structured_data_path):
        with open(doc.structured_data_path, encoding="utf-8") as f:
            return json.load(f)
    return None


def load_extraction_data(doc: Document) -> Optional[dict]:
    """Load raw extraction JSON from disk."""
    if doc.extracted_text_path and os.path.exists(doc.extracted_text_path):
        with open(doc.extracted_text_path, encoding="utf-8") as f:
            return json.load(f)
    return None
