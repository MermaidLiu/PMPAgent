import joblib
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score, roc_auc_score
)
from sklearn.pipeline import Pipeline
import json
import logging

from app.config import settings
from app.services.dicom_service import read_dicom_series, extract_radiomics_features

logger = logging.getLogger(__name__)

CLINICAL_FEATURES = ["age", "ca125", "cea", "ascites", "tumor_size", "ki67"]
GENDER_MAP = {"M": 1, "F": 0, "male": 1, "female": 0}
RADIOMICS_PREFIX = "dicom_"


class GradingModel:
    """Pathology grading model combining clinical + radiomics features."""

    def __init__(self):
        self.pipeline: Optional[Pipeline] = None
        self.feature_names: List[str] = []
        self.version = "v0.1"
        self._load()

    def _load(self):
        if settings.grading_model_path.exists():
            try:
                data = joblib.load(settings.grading_model_path)
                self.pipeline = data["pipeline"]
                self.feature_names = data["feature_names"]
                self.version = data.get("version", "v0.1")
                logger.info(f"Loaded model {self.version} with {len(self.feature_names)} features")
            except Exception as e:
                logger.warning(f"Failed to load model: {e}")

    @property
    def is_trained(self) -> bool:
        return self.pipeline is not None

    def build_feature_vector(
        self,
        clinical: Dict,
        dicom_dir: Optional[Path] = None,
    ) -> Dict[str, float]:
        features = {}

        # Clinical features
        features["age"] = float(clinical.get("age") or 50)
        features["ca125"] = float(clinical.get("ca125") or 0)
        features["cea"] = float(clinical.get("cea") or 0)
        features["ascites"] = float(clinical.get("ascites") or 0)
        features["tumor_size"] = float(clinical.get("tumor_size") or 0)
        features["ki67"] = float(clinical.get("ki67") or 0)
        gender = clinical.get("gender", "F")
        features["gender_encoded"] = float(GENDER_MAP.get(str(gender).upper()[:1], 0))

        # Radiomics from DICOM
        if dicom_dir and dicom_dir.exists():
            datasets = read_dicom_series(dicom_dir)
            radiomics = extract_radiomics_features(datasets)
        else:
            radiomics = {k: 0.0 for k in [
                "dicom_mean_intensity", "dicom_std_intensity", "dicom_min_intensity",
                "dicom_max_intensity", "dicom_median_intensity", "dicom_skewness",
                "dicom_kurtosis", "dicom_entropy", "dicom_slice_count",
                "dicom_volume_voxels", "dicom_slice_mean_std", "dicom_slice_mean_range",
            ]}
        features.update(radiomics)

        return features

    def predict(
        self,
        clinical: Dict,
        dicom_dir: Optional[Path] = None,
    ) -> Dict:
        if not self.is_trained:
            return self._rule_based_predict(clinical)

        features = self.build_feature_vector(clinical, dicom_dir)
        X = pd.DataFrame([{k: features.get(k, 0) for k in self.feature_names}])

        proba = self.pipeline.predict_proba(X)[0]
        pred = int(self.pipeline.predict(X)[0])
        grade = "high" if pred == 1 else "low"

        importance = self._get_feature_importance(features)

        return {
            "predicted_grade": grade,
            "confidence": float(max(proba)),
            "high_prob": float(proba[1]),
            "low_prob": float(proba[0]),
            "feature_importance": json.dumps(importance, ensure_ascii=False),
            "model_version": self.version,
        }

    def _rule_based_predict(self, clinical: Dict) -> Dict:
        """Fallback rule-based prediction when model is not trained."""
        score = 0.0
        factors = []

        ca125 = clinical.get("ca125") or 0
        if ca125 > 200:
            score += 0.3
            factors.append(("ca125", ca125, "CA125 显著升高"))
        elif ca125 > 35:
            score += 0.15
            factors.append(("ca125", ca125, "CA125 轻度升高"))

        ki67 = clinical.get("ki67") or 0
        if ki67 > 30:
            score += 0.25
            factors.append(("ki67", ki67, "Ki-67 高表达"))
        elif ki67 > 15:
            score += 0.1

        tumor_size = clinical.get("tumor_size") or 0
        if tumor_size > 5:
            score += 0.15
            factors.append(("tumor_size", tumor_size, "肿瘤体积较大"))

        if clinical.get("ascites"):
            score += 0.15
            factors.append(("ascites", 1, "存在腹水"))

        cea = clinical.get("cea") or 0
        if cea > 5:
            score += 0.1
            factors.append(("cea", cea, "CEA 升高"))

        high_prob = min(score + 0.2, 0.95)
        low_prob = 1 - high_prob
        grade = "high" if high_prob >= 0.5 else "low"

        return {
            "predicted_grade": grade,
            "confidence": max(high_prob, low_prob),
            "high_prob": high_prob,
            "low_prob": low_prob,
            "feature_importance": json.dumps(
                {f[0]: f[2] for f in factors}, ensure_ascii=False
            ),
            "model_version": "rule-based",
        }

    def _get_feature_importance(self, features: Dict) -> Dict[str, float]:
        if not self.is_trained:
            return {}
        try:
            clf = self.pipeline.named_steps["classifier"]
            importances = clf.feature_importances_
            return {
                name: float(imp)
                for name, imp in zip(self.feature_names, importances)
                if imp > 0.01
            }
        except Exception:
            return {}

    def train(
        self,
        cases: List[Dict],
        dicom_base: Path,
        test_size: float = 0.2,
        random_state: int = 42,
    ) -> Dict:
        """Train the grading model on labeled cases."""
        X_rows = []
        y = []

        for case in cases:
            label = case.get("grade_label")
            if label not in ("high", "low"):
                continue

            dicom_dir = dicom_base / case["case_id"]
            features = self.build_feature_vector(case, dicom_dir)
            X_rows.append(features)
            y.append(1 if label == "high" else 0)

        if len(X_rows) < 10:
            raise ValueError(f"Need at least 10 labeled cases, got {len(X_rows)}")

        df = pd.DataFrame(X_rows)
        self.feature_names = list(df.columns)
        y_arr = np.array(y)

        X_train, X_test, y_train, y_test = train_test_split(
            df, y_arr, test_size=test_size, random_state=random_state, stratify=y_arr
        )

        pipeline = Pipeline([
            ("scaler", StandardScaler()),
            ("classifier", GradientBoostingClassifier(
                n_estimators=100,
                max_depth=4,
                learning_rate=0.1,
                random_state=random_state,
            )),
        ])

        pipeline.fit(X_train, y_train)
        self.pipeline = pipeline

        y_pred = pipeline.predict(X_test)
        y_proba = pipeline.predict_proba(X_test)[:, 1]

        metrics = {
            "accuracy": float(accuracy_score(y_test, y_pred)),
            "precision_high": float(precision_score(y_test, y_pred, zero_division=0)),
            "recall_high": float(recall_score(y_test, y_pred, zero_division=0)),
            "f1_high": float(f1_score(y_test, y_pred, zero_division=0)),
            "auc": float(roc_auc_score(y_test, y_proba)) if len(set(y_test)) > 1 else 0.0,
            "train_samples": len(X_train),
            "test_samples": len(X_test),
            "model_version": self.version,
        }

        cv_scores = cross_val_score(pipeline, df, y_arr, cv=min(5, len(y_arr) // 2))
        metrics["cv_mean"] = float(cv_scores.mean())
        metrics["cv_std"] = float(cv_scores.std())

        self._save()
        return metrics

    def _save(self):
        settings.models_dir.mkdir(parents=True, exist_ok=True)
        joblib.dump({
            "pipeline": self.pipeline,
            "feature_names": self.feature_names,
            "version": self.version,
        }, settings.grading_model_path)
        logger.info(f"Model saved to {settings.grading_model_path}")


grading_model = GradingModel()
