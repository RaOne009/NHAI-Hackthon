import os
import json
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, BackgroundTasks, Form
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import List, Optional
from app.database import get_db
from app.models.document import Document, DocumentType, DocumentStatus
from app.models.observation import DocumentPage
from app.models.project import Project
from app.schemas.document import DocumentResponse, DocumentTypeUpdate, PageResponse
from app.services.document_service import save_uploaded_file, process_document, load_extraction_data

router = APIRouter(prefix="/projects/{project_id}/documents", tags=["Documents"])


@router.post("/", response_model=List[DocumentResponse])
async def upload_documents(
    project_id: str,
    background_tasks: BackgroundTasks,
    files: List[UploadFile] = File(...),
    document_types: Optional[str] = Form(None),  # comma-separated types
    db: Session = Depends(get_db),
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    type_list = document_types.split(",") if document_types else []
    created = []

    for i, upload_file in enumerate(files):
        # Validate extension
        allowed = {".pdf", ".docx", ".doc", ".xlsx", ".xls", ".csv", ".txt"}
        ext = os.path.splitext(upload_file.filename or "")[1].lower()
        if ext not in allowed:
            raise HTTPException(
                status_code=400,
                detail=f"File type {ext} not allowed for {upload_file.filename}",
            )

        file_path = await save_uploaded_file(upload_file, project_id)
        file_size = os.path.getsize(file_path)

        # Determine document type
        doc_type_str = type_list[i] if i < len(type_list) else "other"
        try:
            doc_type = DocumentType(doc_type_str)
        except ValueError:
            doc_type = DocumentType.OTHER

        doc = Document(
            project_id=project_id,
            filename=os.path.basename(file_path),
            original_filename=upload_file.filename or "unknown",
            file_path=file_path,
            file_size=file_size,
            mime_type=upload_file.content_type,
            document_type=doc_type,
            status=DocumentStatus.UPLOADED,
        )
        db.add(doc)
        db.commit()
        db.refresh(doc)
        created.append(doc)

        # Process in background
        doc_id = doc.id
        background_tasks.add_task(_process_doc_bg, doc_id)

    return created


async def _process_doc_bg(doc_id: str):
    from app.database import SessionLocal
    db = SessionLocal()
    try:
        await process_document(doc_id, db)
    finally:
        db.close()


@router.get("/", response_model=List[DocumentResponse])
def list_documents(project_id: str, db: Session = Depends(get_db)):
    return db.query(Document).filter(Document.project_id == project_id).all()


@router.get("/{doc_id}", response_model=DocumentResponse)
def get_document(project_id: str, doc_id: str, db: Session = Depends(get_db)):
    doc = _get_doc_or_404(project_id, doc_id, db)
    return doc


@router.put("/{doc_id}/type", response_model=DocumentResponse)
def update_document_type(
    project_id: str,
    doc_id: str,
    payload: DocumentTypeUpdate,
    db: Session = Depends(get_db),
):
    doc = _get_doc_or_404(project_id, doc_id, db)
    doc.document_type = payload.document_type
    db.commit()
    db.refresh(doc)
    return doc


@router.post("/{doc_id}/reprocess")
async def reprocess_document(
    project_id: str,
    doc_id: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    doc = _get_doc_or_404(project_id, doc_id, db)
    doc.status = DocumentStatus.UPLOADED
    doc.error_message = None
    db.commit()
    background_tasks.add_task(_process_doc_bg, doc_id)
    return {"message": "Reprocessing started", "document_id": doc_id}


@router.delete("/{doc_id}")
def delete_document(project_id: str, doc_id: str, db: Session = Depends(get_db)):
    doc = _get_doc_or_404(project_id, doc_id, db)
    # Clean up files
    for path in [doc.file_path, doc.extracted_text_path, doc.structured_data_path]:
        if path and os.path.exists(path):
            os.remove(path)
    db.delete(doc)
    db.commit()
    return {"message": "Document deleted"}


@router.get("/{doc_id}/pages", response_model=List[PageResponse])
def get_pages(project_id: str, doc_id: str, db: Session = Depends(get_db)):
    _get_doc_or_404(project_id, doc_id, db)
    return db.query(DocumentPage).filter(DocumentPage.document_id == doc_id).order_by(DocumentPage.page_number).all()


@router.get("/{doc_id}/extracted-text")
def get_extracted_text(project_id: str, doc_id: str, db: Session = Depends(get_db)):
    doc = _get_doc_or_404(project_id, doc_id, db)
    data = load_extraction_data(doc)
    if not data:
        raise HTTPException(status_code=404, detail="Extracted data not available yet")
    return data


@router.get("/{doc_id}/structured-data")
def get_structured_data(project_id: str, doc_id: str, db: Session = Depends(get_db)):
    doc = _get_doc_or_404(project_id, doc_id, db)
    if not doc.structured_data_path or not os.path.exists(doc.structured_data_path):
        raise HTTPException(status_code=404, detail="Structured data not available yet")
    with open(doc.structured_data_path, encoding="utf-8") as f:
        return json.load(f)


@router.get("/{doc_id}/download")
def download_document(project_id: str, doc_id: str, db: Session = Depends(get_db)):
    doc = _get_doc_or_404(project_id, doc_id, db)
    if not os.path.exists(doc.file_path):
        raise HTTPException(status_code=404, detail="File not found on disk")
    return FileResponse(doc.file_path, filename=doc.original_filename)


def _get_doc_or_404(project_id: str, doc_id: str, db: Session) -> Document:
    doc = db.query(Document).filter(
        Document.id == doc_id,
        Document.project_id == project_id,
    ).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc
