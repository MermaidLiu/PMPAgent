import pydicom
import numpy as np
from pathlib import Path
from typing import List, Dict, Optional
import logging

logger = logging.getLogger(__name__)


def read_dicom_series(dicom_dir: Path) -> List[pydicom.Dataset]:
    """Read all DICOM files from a directory."""
    datasets = []
    if not dicom_dir.exists():
        return datasets

    for fpath in sorted(dicom_dir.rglob("*")):
        if fpath.is_file():
            try:
                ds = pydicom.dcmread(str(fpath), force=True)
                if hasattr(ds, "pixel_array"):
                    datasets.append(ds)
            except Exception as e:
                logger.warning(f"Failed to read {fpath}: {e}")
    return datasets


def extract_dicom_metadata(datasets: List[pydicom.Dataset]) -> Dict:
    """Extract metadata summary from DICOM series."""
    if not datasets:
        return {"slice_count": 0, "modality": None, "body_part": None}

    first = datasets[0]
    return {
        "slice_count": len(datasets),
        "modality": getattr(first, "Modality", None),
        "body_part": getattr(first, "BodyPartExamined", None),
        "study_description": getattr(first, "StudyDescription", None),
        "series_description": getattr(first, "SeriesDescription", None),
        "patient_id": getattr(first, "PatientID", None),
        "slice_thickness": _safe_float(getattr(first, "SliceThickness", None)),
        "pixel_spacing": _safe_list(getattr(first, "PixelSpacing", None)),
    }


def extract_radiomics_features(datasets: List[pydicom.Dataset]) -> Dict[str, float]:
    """Extract basic radiomics-like features from DICOM pixel data."""
    if not datasets:
        return _default_radiomics()

    arrays = []
    for ds in datasets:
        try:
            arr = ds.pixel_array.astype(np.float64)
            arrays.append(arr)
        except Exception:
            continue

    if not arrays:
        return _default_radiomics()

    combined = np.stack(arrays)
    features = {
        "dicom_mean_intensity": float(np.mean(combined)),
        "dicom_std_intensity": float(np.std(combined)),
        "dicom_min_intensity": float(np.min(combined)),
        "dicom_max_intensity": float(np.max(combined)),
        "dicom_median_intensity": float(np.median(combined)),
        "dicom_skewness": float(_skewness(combined)),
        "dicom_kurtosis": float(_kurtosis(combined)),
        "dicom_entropy": float(_entropy(combined)),
        "dicom_slice_count": float(len(arrays)),
        "dicom_volume_voxels": float(combined.size),
    }

    # Per-slice statistics
    slice_means = [float(np.mean(a)) for a in arrays]
    features["dicom_slice_mean_std"] = float(np.std(slice_means))
    features["dicom_slice_mean_range"] = float(max(slice_means) - min(slice_means))

    return features


def _default_radiomics() -> Dict[str, float]:
    return {k: 0.0 for k in [
        "dicom_mean_intensity", "dicom_std_intensity", "dicom_min_intensity",
        "dicom_max_intensity", "dicom_median_intensity", "dicom_skewness",
        "dicom_kurtosis", "dicom_entropy", "dicom_slice_count",
        "dicom_volume_voxels", "dicom_slice_mean_std", "dicom_slice_mean_range",
    ]}


def _safe_float(val) -> Optional[float]:
    try:
        return float(val) if val is not None else None
    except (TypeError, ValueError):
        return None


def _safe_list(val) -> Optional[List]:
    try:
        return [float(v) for v in val] if val is not None else None
    except (TypeError, ValueError):
        return None


def _skewness(arr: np.ndarray) -> float:
    flat = arr.flatten()
    m = np.mean(flat)
    s = np.std(flat)
    if s == 0:
        return 0.0
    return float(np.mean(((flat - m) / s) ** 3))


def _kurtosis(arr: np.ndarray) -> float:
    flat = arr.flatten()
    m = np.mean(flat)
    s = np.std(flat)
    if s == 0:
        return 0.0
    return float(np.mean(((flat - m) / s) ** 4) - 3)


def _entropy(arr: np.ndarray) -> float:
    flat = arr.flatten().astype(np.int64)
    flat = flat - flat.min()
    hist, _ = np.histogram(flat, bins=256, range=(0, 256))
    hist = hist / hist.sum()
    hist = hist[hist > 0]
    return float(-np.sum(hist * np.log2(hist)))


def summarize_dicom_for_agent(dicom_dir: Path) -> str:
    """Generate a text summary of DICOM data for the agent."""
    datasets = read_dicom_series(dicom_dir)
    meta = extract_dicom_metadata(datasets)
    features = extract_radiomics_features(datasets)

    lines = [
        f"影像序列: {meta['slice_count']} 层",
        f"模态: {meta['modality'] or '未知'}",
        f"检查部位: {meta['body_part'] or '未知'}",
        f"层厚: {meta['slice_thickness'] or '未知'} mm",
        f"平均灰度: {features['dicom_mean_intensity']:.1f}",
        f"灰度标准差: {features['dicom_std_intensity']:.1f}",
        f"灰度熵: {features['dicom_entropy']:.2f}",
    ]
    return "\n".join(lines)
