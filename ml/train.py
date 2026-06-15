#!/usr/bin/env python3
"""
PMP-Agent 病理分级模型训练脚本

用法:
    python ml/train.py --clinical data/clinical.csv --dicom-dir data/dicom
    python ml/generate_sample_data.py --output data/clinical.csv --count 160
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from app.services.ml_service import GradingModel
import pandas as pd


def load_clinical_csv(path: Path) -> list:
    df = pd.read_csv(path)
    cases = []
    for _, row in df.iterrows():
        cases.append({
            "case_id": row["case_id"],
            "age": row.get("age"),
            "gender": row.get("gender"),
            "grade_label": row.get("grade_label"),
            "ca125": row.get("ca125"),
            "cea": row.get("cea"),
            "ascites": row.get("ascites", 0),
            "tumor_size": row.get("tumor_size"),
            "ki67": row.get("ki67"),
            "notes": row.get("notes"),
        })
    return cases


def main():
    parser = argparse.ArgumentParser(description="Train PMP-Agent grading model")
    parser.add_argument("--clinical", type=str, default="data/clinical.csv")
    parser.add_argument("--dicom-dir", type=str, default="data/dicom")
    parser.add_argument("--test-size", type=float, default=0.2)
    parser.add_argument("--random-state", type=int, default=42)
    args = parser.parse_args()

    clinical_path = Path(args.clinical)
    dicom_dir = Path(args.dicom_dir)

    if not clinical_path.exists():
        print(f"Clinical CSV not found: {clinical_path}")
        print("Run: python ml/generate_sample_data.py first")
        sys.exit(1)

    cases = load_clinical_csv(clinical_path)
    labeled = [c for c in cases if c["grade_label"] in ("high", "low")]
    high = sum(1 for c in labeled if c["grade_label"] == "high")
    low = sum(1 for c in labeled if c["grade_label"] == "low")

    print(f"Loaded {len(labeled)} labeled cases (high: {high}, low: {low})")

    model = GradingModel()
    metrics = model.train(labeled, dicom_dir, args.test_size, args.random_state)

    print("\n=== Training Results ===")
    print(f"Accuracy:  {metrics['accuracy']:.3f}")
    print(f"Precision: {metrics['precision_high']:.3f}")
    print(f"Recall:    {metrics['recall_high']:.3f}")
    print(f"F1:        {metrics['f1_high']:.3f}")
    print(f"AUC:       {metrics['auc']:.3f}")
    print(f"CV Mean:   {metrics['cv_mean']:.3f} (+/- {metrics['cv_std']:.3f})")
    print(f"Train/Test: {metrics['train_samples']}/{metrics['test_samples']}")
    print(f"\nModel saved to models/grading_model.joblib")


if __name__ == "__main__":
    main()
