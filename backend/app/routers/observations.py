from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional
from app.database import get_db
from app.models.observation import Observation, ObservationSeverity, ObservationCategory, ObservationStatus
from app.schemas.observation import ObservationResponse, ObservationUpdate, ValidationSummary

router = APIRouter(prefix="/projects/{project_id}/observations", tags=["Observations"])


@router.get("/", response_model=List[ObservationResponse])
def list_observations(
    project_id: str,
    severity: Optional[ObservationSeverity] = Query(None),
    category: Optional[ObservationCategory] = Query(None),
    status: Optional[ObservationStatus] = Query(None),
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    q = db.query(Observation).filter(Observation.project_id == project_id)
    if severity:
        q = q.filter(Observation.severity == severity)
    if category:
        q = q.filter(Observation.category == category)
    if status:
        q = q.filter(Observation.status == status)
    if search:
        term = f"%{search}%"
        q = q.filter(
            Observation.title.ilike(term) | Observation.description.ilike(term)
        )
    return q.order_by(Observation.severity, Observation.created_at).all()


@router.get("/summary", response_model=ValidationSummary)
def get_summary(project_id: str, db: Session = Depends(get_db)):
    obs = db.query(Observation).filter(Observation.project_id == project_id).all()
    by_cat = {}
    for o in obs:
        by_cat[o.category.value] = by_cat.get(o.category.value, 0) + 1
    return ValidationSummary(
        total=len(obs),
        critical=sum(1 for o in obs if o.severity == ObservationSeverity.CRITICAL),
        major=sum(1 for o in obs if o.severity == ObservationSeverity.MAJOR),
        minor=sum(1 for o in obs if o.severity == ObservationSeverity.MINOR),
        advisory=sum(1 for o in obs if o.severity == ObservationSeverity.ADVISORY),
        open=sum(1 for o in obs if o.status == ObservationStatus.OPEN),
        resolved=sum(1 for o in obs if o.status == ObservationStatus.RESOLVED),
        by_category=by_cat,
    )


@router.get("/{obs_id}", response_model=ObservationResponse)
def get_observation(project_id: str, obs_id: str, db: Session = Depends(get_db)):
    obs = _get_or_404(project_id, obs_id, db)
    return obs


@router.patch("/{obs_id}", response_model=ObservationResponse)
def update_observation(
    project_id: str,
    obs_id: str,
    payload: ObservationUpdate,
    db: Session = Depends(get_db),
):
    obs = _get_or_404(project_id, obs_id, db)
    if payload.status is not None:
        obs.status = payload.status
    if payload.reviewer_notes is not None:
        obs.reviewer_notes = payload.reviewer_notes
    if payload.reviewed_by is not None:
        obs.reviewed_by = payload.reviewed_by
        obs.reviewed_at = datetime.utcnow()
    db.commit()
    db.refresh(obs)
    return obs


def _get_or_404(project_id: str, obs_id: str, db: Session) -> Observation:
    obs = db.query(Observation).filter(
        Observation.id == obs_id,
        Observation.project_id == project_id,
    ).first()
    if not obs:
        raise HTTPException(status_code=404, detail="Observation not found")
    return obs
