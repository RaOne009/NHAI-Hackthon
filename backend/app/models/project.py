from sqlalchemy import Column, String, DateTime, Text, Integer, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
import uuid
import enum


class ProjectStatus(str, enum.Enum):
    CREATED = "created"
    PROCESSING = "processing"
    ANALYZED = "analyzed"
    FAILED = "failed"


class Project(Base):
    __tablename__ = "projects"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    highway_number = Column(String(100), nullable=True)
    chainage_start = Column(String(50), nullable=True)
    chainage_end = Column(String(50), nullable=True)
    state = Column(String(100), nullable=True)
    status = Column(Enum(ProjectStatus), default=ProjectStatus.CREATED)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    documents = relationship("Document", back_populates="project", cascade="all, delete-orphan")
    observations = relationship("Observation", back_populates="project", cascade="all, delete-orphan")
