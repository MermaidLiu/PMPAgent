import shutil
import csv
import io
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db, Case, Prediction, ModelMetrics, GradeLabel, CaseStatus
from app.schemas import (
    CaseCreate, CaseUpdate, CaseResponse,
    PredictionResponse, PredictRequest, BatchPredictRequest,
    TrainRequest, ModelMetricsResponse, DashboardStats,
    AgentAnalysisRequest, AgentAnalysisResponse,
)
from app.config import settings
from app.services.ml_service import grading_model
from app.services.agent_service import generate_agent_report

router = APIRouter(prefix="/api", tags=["cases"])


@router.get("/dashboard/stats", response_model=DashboardStats)
def get_dashboard_stats(db: Session = Depends(get_db)):
    total = db.query(Case).count()
    high = db.query(Case).filter(Case.grade_label == GradeLabel.high).count()
    low = db.query(Case).filter(Case.grade_label == GradeLabel.low).count()
    unknown = db.query(Case).filter(Case.grade_label == GradeLabel.unknown).count()
    preds = db.query(Prediction).count()

    latest_metric = db.query(ModelMetrics).order_by(ModelMetrics.created_at.desc()).first()

    return DashboardStats(
        total_cases=total,
        high_grade_count=high,
        low_grade_count=low,
        unknown_count=unknown,
        predictions_count=preds,
        model_trained=grading_model.is_trained,
        latest_accuracy=latest_metric.accuracy if latest_metric else None,
    )


@router.get("/cases", response_model=List[CaseResponse])
def list_cases(
    grade: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    q = db.query(Case)
    if grade:
        q = q.filter(Case.grade_label == grade)
    return q.order_by(Case.created_at.desc()).offset(skip).limit(limit).all()


@router.post("/cases", response_model=CaseResponse)
def create_case(case: CaseCreate, db: Session = Depends(get_db)):
    existing = db.query(Case).filter(Case.case_id == case.case_id).first()
    if existing:
        raise HTTPException(400, f"Case {case.case_id} already exists")

    db_case = Case(**case.model_dump())
    db.add(db_case)
    db.commit()
    db.refresh(db_case)
    return db_case


@router.get("/cases/{case_id}", response_model=CaseResponse)
def get_case(case_id: str, db: Session = Depends(get_db)):
    case = db.query(Case).filter(Case.case_id == case_id).first()
    if not case:
        raise HTTPException(404, "Case not found")
    return case


@router.put("/cases/{case_id}", response_model=CaseResponse)
def update_case(case_id: str, update: CaseUpdate, db: Session = Depends(get_db)):
    case = db.query(Case).filter(Case.case_id == case_id).first()
    if not case:
        raise HTTPException(404, "Case not found")

    for field, value in update.model_dump(exclude_unset=True).items():
        setattr(case, field, value)
    db.commit()
    db.refresh(case)
    return case


@router.delete("/cases/{case_id}")
def delete_case(case_id: str, db: Session = Depends(get_db)):
    case = db.query(Case).filter(Case.case_id == case_id).first()
    if not case:
        raise HTTPException(404, "Case not found")

    dicom_dir = settings.dicom_dir / case_id
    if dicom_dir.exists():
        shutil.rmtree(dicom_dir)

    db.delete(case)
    db.commit()
    return {"message": f"Case {case_id} deleted"}


@router.post("/cases/{case_id}/dicom")
async def upload_dicom(
    case_id: str,
    files: List[UploadFile] = File(...),
    db: Session = Depends(get_db),
):
    case = db.query(Case).filter(Case.case_id == case_id).first()
    if not case:
        raise HTTPException(404, "Case not found")

    dicom_dir = settings.dicom_dir / case_id
    dicom_dir.mkdir(parents=True, exist_ok=True)

    count = 0
    for f in files:
        dest = dicom_dir / f.filename
        with open(dest, "wb") as out:
            content = await f.read()
            out.write(content)
        count += 1

    case.dicom_path = str(dicom_dir)
    case.dicom_count = count
    case.status = CaseStatus.completed
    db.commit()

    return {"case_id": case_id, "uploaded_files": count, "path": str(dicom_dir)}


@router.post("/cases/import-csv")
async def import_clinical_csv(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    content = await file.read()
    text = content.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))

    imported = 0
    updated = 0
    errors = []

    for row in reader:
        case_id = row.get("case_id", "").strip()
        if not case_id:
            continue

        try:
            data = {
                "case_id": case_id,
                "age": int(row["age"]) if row.get("age") else None,
                "gender": row.get("gender"),
                "grade_label": row.get("grade_label", "unknown"),
                "ca125": float(row["ca125"]) if row.get("ca125") else None,
                "cea": float(row["cea"]) if row.get("cea") else None,
                "ascites": int(row.get("ascites", 0)),
                "tumor_size": float(row["tumor_size"]) if row.get("tumor_size") else None,
                "ki67": float(row["ki67"]) if row.get("ki67") else None,
                "notes": row.get("notes"),
            }

            existing = db.query(Case).filter(Case.case_id == case_id).first()
            if existing:
                for k, v in data.items():
                    if k != "case_id" and v is not None:
                        setattr(existing, k, v)
                updated += 1
            else:
                db.add(Case(**data))
                imported += 1
        except Exception as e:
            errors.append(f"{case_id}: {str(e)}")

    db.commit()
    return {"imported": imported, "updated": updated, "errors": errors}


@router.post("/predict", response_model=PredictionResponse)
def predict_single(req: PredictRequest, db: Session = Depends(get_db)):
    case = db.query(Case).filter(Case.case_id == req.case_id).first()
    if not case:
        raise HTTPException(404, "Case not found")

    clinical = _case_to_dict(case)
    dicom_dir = settings.dicom_dir / case.case_id

    result = grading_model.predict(clinical, dicom_dir)
    agent = generate_agent_report(case.case_id, clinical, result)

    pred = Prediction(
        case_id=case.case_id,
        predicted_grade=result["predicted_grade"],
        confidence=result["confidence"],
        high_prob=result["high_prob"],
        low_prob=result["low_prob"],
        feature_importance=result.get("feature_importance"),
        agent_report=agent["report"],
        model_version=result.get("model_version", "v0.1"),
    )
    db.add(pred)
    db.commit()
    db.refresh(pred)
    return pred


@router.post("/predict/batch", response_model=List[PredictionResponse])
def predict_batch(req: BatchPredictRequest, db: Session = Depends(get_db)):
    results = []
    for case_id in req.case_ids:
        case = db.query(Case).filter(Case.case_id == case_id).first()
        if not case:
            continue

        clinical = _case_to_dict(case)
        dicom_dir = settings.dicom_dir / case.case_id
        result = grading_model.predict(clinical, dicom_dir)
        agent = generate_agent_report(case.case_id, clinical, result)

        pred = Prediction(
            case_id=case.case_id,
            predicted_grade=result["predicted_grade"],
            confidence=result["confidence"],
            high_prob=result["high_prob"],
            low_prob=result["low_prob"],
            feature_importance=result.get("feature_importance"),
            agent_report=agent["report"],
            model_version=result.get("model_version", "v0.1"),
        )
        db.add(pred)
        results.append(pred)

    db.commit()
    for r in results:
        db.refresh(r)
    return results


@router.get("/predictions", response_model=List[PredictionResponse])
def list_predictions(
    case_id: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
):
    q = db.query(Prediction)
    if case_id:
        q = q.filter(Prediction.case_id == case_id)
    return q.order_by(Prediction.created_at.desc()).offset(skip).limit(limit).all()


@router.post("/agent/analyze", response_model=AgentAnalysisResponse)
def agent_analyze(req: AgentAnalysisRequest, db: Session = Depends(get_db)):
    case = db.query(Case).filter(Case.case_id == req.case_id).first()
    if not case:
        raise HTTPException(404, "Case not found")

    clinical = _case_to_dict(case)
    dicom_dir = settings.dicom_dir / case.case_id
    result = grading_model.predict(clinical, dicom_dir)

    return generate_agent_report(
        case.case_id, clinical, result, include_dicom=req.include_dicom_summary
    )


@router.post("/model/train", response_model=ModelMetricsResponse)
def train_model(req: TrainRequest, db: Session = Depends(get_db)):
    cases = db.query(Case).filter(
        Case.grade_label.in_([GradeLabel.high, GradeLabel.low])
    ).all()

    if len(cases) < 10:
        raise HTTPException(400, f"Need at least 10 labeled cases, have {len(cases)}")

    case_dicts = [_case_to_dict(c) for c in cases]
    case_dicts = [{**d, "grade_label": c.grade_label.value} for d, c in zip(case_dicts, cases)]

    try:
        metrics = grading_model.train(
            case_dicts,
            settings.dicom_dir,
            test_size=req.test_size,
            random_state=req.random_state,
        )
    except ValueError as e:
        raise HTTPException(400, str(e))

    db_metrics = ModelMetrics(**{k: v for k, v in metrics.items() if k != "cv_mean" and k != "cv_std"})
    db.add(db_metrics)
    db.commit()
    db.refresh(db_metrics)
    return db_metrics


@router.get("/model/metrics", response_model=List[ModelMetricsResponse])
def get_model_metrics(db: Session = Depends(get_db)):
    return db.query(ModelMetrics).order_by(ModelMetrics.created_at.desc()).all()


@router.get("/model/status")
def model_status():
    return {
        "trained": grading_model.is_trained,
        "version": grading_model.version if grading_model.is_trained else None,
        "feature_count": len(grading_model.feature_names) if grading_model.is_trained else 0,
    }


def _case_to_dict(case: Case) -> dict:
    return {
        "case_id": case.case_id,
        "age": case.age,
        "gender": case.gender,
        "ca125": case.ca125,
        "cea": case.cea,
        "ascites": case.ascites,
        "tumor_size": case.tumor_size,
        "ki67": case.ki67,
        "notes": case.notes,
    }
