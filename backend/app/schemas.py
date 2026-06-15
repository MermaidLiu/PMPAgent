from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum


class GradeLabel(str, Enum):
    high = "high"
    low = "low"
    unknown = "unknown"


class CaseStatus(str, Enum):
    pending = "pending"
    processing = "processing"
    completed = "completed"
    failed = "failed"


class CaseCreate(BaseModel):
    case_id: str = Field(..., description="病例唯一 ID")
    age: Optional[int] = None
    gender: Optional[str] = None
    grade_label: Optional[GradeLabel] = GradeLabel.unknown
    ca125: Optional[float] = None
    cea: Optional[float] = None
    ascites: Optional[int] = 0
    tumor_size: Optional[float] = None
    ki67: Optional[float] = None
    notes: Optional[str] = None


class CaseUpdate(BaseModel):
    age: Optional[int] = None
    gender: Optional[str] = None
    grade_label: Optional[GradeLabel] = None
    ca125: Optional[float] = None
    cea: Optional[float] = None
    ascites: Optional[int] = None
    tumor_size: Optional[float] = None
    ki67: Optional[float] = None
    notes: Optional[str] = None


class CaseResponse(BaseModel):
    id: int
    case_id: str
    age: Optional[int]
    gender: Optional[str]
    grade_label: GradeLabel
    ca125: Optional[float]
    cea: Optional[float]
    ascites: int
    tumor_size: Optional[float]
    ki67: Optional[float]
    notes: Optional[str]
    dicom_path: Optional[str]
    dicom_count: int
    status: CaseStatus
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class PredictionResponse(BaseModel):
    id: int
    case_id: str
    predicted_grade: GradeLabel
    confidence: float
    high_prob: float
    low_prob: float
    feature_importance: Optional[str]
    agent_report: Optional[str]
    model_version: str
    created_at: datetime

    class Config:
        from_attributes = True


class PredictRequest(BaseModel):
    case_id: str


class BatchPredictRequest(BaseModel):
    case_ids: List[str]


class TrainRequest(BaseModel):
    test_size: float = 0.2
    random_state: int = 42


class ModelMetricsResponse(BaseModel):
    id: int
    accuracy: float
    precision_high: float
    recall_high: float
    f1_high: float
    auc: float
    train_samples: int
    test_samples: int
    model_version: str
    created_at: datetime

    class Config:
        from_attributes = True


class DashboardStats(BaseModel):
    total_cases: int
    high_grade_count: int
    low_grade_count: int
    unknown_count: int
    predictions_count: int
    model_trained: bool
    latest_accuracy: Optional[float]


class AgentAnalysisRequest(BaseModel):
    case_id: str
    include_dicom_summary: bool = True


class AgentAnalysisResponse(BaseModel):
    case_id: str
    predicted_grade: GradeLabel
    confidence: float
    report: str
    recommendations: List[str]
    risk_factors: List[str]
