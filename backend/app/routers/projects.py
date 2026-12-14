from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List
from app.database import get_db
from app.models.project import Project, ProjectStatus
from app.models.document import Document
from app.models.observation import Observation, ObservationSeverity
from app.schemas.project import ProjectCreate, ProjectUpdate, ProjectResponse, ProjectSummary
from app.services.analysis_service import run_project_analysis

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.post("/", response_model=ProjectResponse)
def create_project(payload: ProjectCreate, db: Session = Depends(get_db)):
    project = Project(**payload.model_dump())
    db.add(project)
    db.commit()
    db.refresh(project)
    return _enrich(project, db)


@router.get("/", response_model=List[ProjectResponse])
def list_projects(db: Session = Depends(get_db)):
    projects = db.query(Project).order_by(Project.created_at.desc()).all()
    return [_enrich(p, db) for p in projects]


@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(project_id: str, db: Session = Depends(get_db)):
    project = _get_or_404(project_id, db)
    return _enrich(project, db)


@router.put("/{project_id}", response_model=ProjectResponse)
def update_project(project_id: str, payload: ProjectUpdate, db: Session = Depends(get_db)):
    project = _get_or_404(project_id, db)
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(project, field, value)
    db.commit()
    db.refresh(project)
    return _enrich(project, db)


@router.delete("/{project_id}")
def delete_project(project_id: str, db: Session = Depends(get_db)):
    project = _get_or_404(project_id, db)
    db.delete(project)
    db.commit()
    return {"message": "Project deleted"}


@router.post("/{project_id}/analyze")
async def trigger_analysis(
    project_id: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    project = _get_or_404(project_id, db)
    if project.status == ProjectStatus.PROCESSING:
        raise HTTPException(status_code=409, detail="Analysis already in progress")

    project.status = ProjectStatus.PROCESSING
    db.commit()

    async def run():
        from app.database import SessionLocal
        async_db = SessionLocal()
        try:
            await run_project_analysis(project_id, async_db)
        except Exception as e:
            p = async_db.query(Project).filter(Project.id == project_id).first()
            if p:
                p.status = ProjectStatus.FAILED
                async_db.commit()
        finally:
            async_db.close()

    background_tasks.add_task(run)
    return {"message": "Analysis started", "project_id": project_id}


@router.get("/{project_id}/analysis-status")
def get_analysis_status(project_id: str, db: Session = Depends(get_db)):
    project = _get_or_404(project_id, db)
    obs_count = db.query(func.count(Observation.id)).filter(Observation.project_id == project_id).scalar()
    critical = db.query(func.count(Observation.id)).filter(
        Observation.project_id == project_id,
        Observation.severity == ObservationSeverity.CRITICAL,
    ).scalar()
    return {
        "status": project.status.value,
        "observation_count": obs_count,
        "critical_count": critical,
    }


def _get_or_404(project_id: str, db: Session) -> Project:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


def _enrich(project: Project, db: Session) -> dict:
    doc_count = db.query(func.count(Document.id)).filter(Document.project_id == project.id).scalar()
    obs_count = db.query(func.count(Observation.id)).filter(Observation.project_id == project.id).scalar()
    data = {
        "id": project.id,
        "name": project.name,
        "description": project.description,
        "highway_number": project.highway_number,
        "chainage_start": project.chainage_start,
        "chainage_end": project.chainage_end,
        "state": project.state,
        "status": project.status,
        "created_at": project.created_at,
        "updated_at": project.updated_at,
        "document_count": doc_count,
        "observation_count": obs_count,
    }
    return data
