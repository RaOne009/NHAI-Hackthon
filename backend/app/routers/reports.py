import os
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.project import Project
from app.models.observation import Observation
from app.services.report_service import generate_json_report, generate_excel_report, generate_pdf_report

router = APIRouter(prefix="/projects/{project_id}/reports", tags=["Reports"])


@router.get("/json")
def download_json_report(project_id: str, db: Session = Depends(get_db)):
    project, observations = _load(project_id, db)
    path = generate_json_report(project, observations)
    return FileResponse(path, media_type="application/json",
                        filename=os.path.basename(path))


@router.get("/excel")
def download_excel_report(project_id: str, db: Session = Depends(get_db)):
    project, observations = _load(project_id, db)
    path = generate_excel_report(project, observations)
    return FileResponse(
        path,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename=os.path.basename(path),
    )


@router.get("/pdf")
def download_pdf_report(project_id: str, db: Session = Depends(get_db)):
    project, observations = _load(project_id, db)
    path = generate_pdf_report(project, observations)
    return FileResponse(path, media_type="application/pdf", filename=os.path.basename(path))


def _load(project_id: str, db: Session):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    observations = (
        db.query(Observation)
        .filter(Observation.project_id == project_id)
        .order_by(Observation.severity, Observation.observation_number)
        .all()
    )
    if not observations:
        raise HTTPException(status_code=404, detail="No observations found. Run analysis first.")
    return project, observations
