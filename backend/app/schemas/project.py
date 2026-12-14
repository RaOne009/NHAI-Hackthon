from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from app.models.project import ProjectStatus


class ProjectCreate(BaseModel):
    name: str
    description: Optional[str] = None
    highway_number: Optional[str] = None
    chainage_start: Optional[str] = None
    chainage_end: Optional[str] = None
    state: Optional[str] = None


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    highway_number: Optional[str] = None
    chainage_start: Optional[str] = None
    chainage_end: Optional[str] = None
    state: Optional[str] = None


class ProjectResponse(BaseModel):
    id: str
    name: str
    description: Optional[str]
    highway_number: Optional[str]
    chainage_start: Optional[str]
    chainage_end: Optional[str]
    state: Optional[str]
    status: ProjectStatus
    created_at: datetime
    updated_at: datetime
    document_count: Optional[int] = 0
    observation_count: Optional[int] = 0

    class Config:
        from_attributes = True


class ProjectSummary(BaseModel):
    id: str
    name: str
    status: ProjectStatus
    document_count: int
    observation_count: int
    critical_count: int
    major_count: int
    created_at: datetime

    class Config:
        from_attributes = True
