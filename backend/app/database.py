from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Text, Enum as SAEnum
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime
import enum

from app.config import settings

engine = create_engine(settings.database_url, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class GradeLabel(str, enum.Enum):
    high = "high"
    low = "low"
    unknown = "unknown"


class CaseStatus(str, enum.Enum):
    pending = "pending"
    processing = "processing"
    completed = "completed"
    failed = "failed"


class Case(Base):
    __tablename__ = "cases"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(String(64), unique=True, index=True, nullable=False)
    age = Column(Integer, nullable=True)
    gender = Column(String(8), nullable=True)
    grade_label = Column(SAEnum(GradeLabel), default=GradeLabel.unknown)
    ca125 = Column(Float, nullable=True)
    cea = Column(Float, nullable=True)
    ascites = Column(Integer, default=0)
    tumor_size = Column(Float, nullable=True)
    ki67 = Column(Float, nullable=True)
    notes = Column(Text, nullable=True)
    dicom_path = Column(String(512), nullable=True)
    dicom_count = Column(Integer, default=0)
    status = Column(SAEnum(CaseStatus), default=CaseStatus.pending)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Prediction(Base):
    __tablename__ = "predictions"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(String(64), index=True, nullable=False)
    predicted_grade = Column(SAEnum(GradeLabel), nullable=False)
    confidence = Column(Float, nullable=False)
    high_prob = Column(Float, nullable=False)
    low_prob = Column(Float, nullable=False)
    feature_importance = Column(Text, nullable=True)
    agent_report = Column(Text, nullable=True)
    model_version = Column(String(32), default="v0.1")
    created_at = Column(DateTime, default=datetime.utcnow)


class ModelMetrics(Base):
    __tablename__ = "model_metrics"

    id = Column(Integer, primary_key=True, index=True)
    accuracy = Column(Float)
    precision_high = Column(Float)
    recall_high = Column(Float)
    f1_high = Column(Float)
    auc = Column(Float)
    train_samples = Column(Integer)
    test_samples = Column(Integer)
    model_version = Column(String(32))
    created_at = Column(DateTime, default=datetime.utcnow)


def init_db():
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
