from typing import Dict, List
from app.services.ml_service import grading_model
from app.services.dicom_service import summarize_dicom_for_agent
from app.config import settings
from pathlib import Path


def generate_agent_report(
    case_id: str,
    clinical: Dict,
    prediction: Dict,
    include_dicom: bool = True,
) -> Dict:
    """Generate an intelligent pathology grading analysis report."""

    grade = prediction["predicted_grade"]
    confidence = prediction["confidence"]
    high_prob = prediction["high_prob"]
    low_prob = prediction["low_prob"]

    grade_cn = "高级别" if grade == "high" else "低级别"
    confidence_pct = confidence * 100

    # Build report sections
    report_lines = [
        f"## PMP-Agent 病理分级分析报告",
        f"",
        f"**病例 ID**: {case_id}",
        f"**预测分级**: {grade_cn} ({grade})",
        f"**置信度**: {confidence_pct:.1f}%",
        f"",
        f"### 概率分布",
        f"- 高级别概率: {high_prob * 100:.1f}%",
        f"- 低级别概率: {low_prob * 100:.1f}%",
        f"",
    ]

    # Clinical summary
    report_lines.append("### 临床特征摘要")
    if clinical.get("age"):
        report_lines.append(f"- 年龄: {clinical['age']} 岁")
    if clinical.get("gender"):
        report_lines.append(f"- 性别: {clinical['gender']}")
    if clinical.get("ca125") is not None:
        ca125_status = _ca125_status(clinical["ca125"])
        report_lines.append(f"- CA125: {clinical['ca125']:.1f} U/mL ({ca125_status})")
    if clinical.get("ki67") is not None:
        ki67_status = _ki67_status(clinical["ki67"])
        report_lines.append(f"- Ki-67: {clinical['ki67']:.1f}% ({ki67_status})")
    if clinical.get("tumor_size") is not None:
        report_lines.append(f"- 肿瘤大小: {clinical['tumor_size']:.1f} cm")
    if clinical.get("ascites"):
        report_lines.append("- 腹水: 阳性")
    report_lines.append("")

    # DICOM summary
    if include_dicom:
        dicom_dir = settings.dicom_dir / case_id
        if dicom_dir.exists():
            report_lines.append("### 影像特征摘要")
            report_lines.append(summarize_dicom_for_agent(dicom_dir))
            report_lines.append("")

    # Risk factors
    risk_factors = _identify_risk_factors(clinical, grade)
    recommendations = _generate_recommendations(grade, confidence, clinical)

    report_lines.append("### 关键风险因素")
    for rf in risk_factors:
        report_lines.append(f"- {rf}")
    report_lines.append("")

    report_lines.append("### 建议")
    for rec in recommendations:
        report_lines.append(f"- {rec}")

    report = "\n".join(report_lines)

    return {
        "case_id": case_id,
        "predicted_grade": grade,
        "confidence": confidence,
        "report": report,
        "recommendations": recommendations,
        "risk_factors": risk_factors,
    }


def _ca125_status(val: float) -> str:
    if val > 200:
        return "显著升高，提示高级别可能"
    if val > 35:
        return "轻度升高"
    return "正常范围"


def _ki67_status(val: float) -> str:
    if val > 30:
        return "高增殖指数"
    if val > 15:
        return "中等增殖"
    return "低增殖"


def _identify_risk_factors(clinical: Dict, predicted_grade: str) -> List[str]:
    factors = []

    ca125 = clinical.get("ca125") or 0
    if ca125 > 200:
        factors.append(f"CA125 显著升高 ({ca125:.0f} U/mL)，与高级别病理相关")
    elif ca125 > 35:
        factors.append(f"CA125 轻度升高 ({ca125:.0f} U/mL)")

    ki67 = clinical.get("ki67") or 0
    if ki67 > 30:
        factors.append(f"Ki-67 高表达 ({ki67:.0f}%)，提示肿瘤增殖活跃")
    elif ki67 > 15 and predicted_grade == "high":
        factors.append(f"Ki-67 中等表达 ({ki67:.0f}%)")

    if clinical.get("ascites"):
        factors.append("存在腹水，提示可能的腹膜播散")

    tumor_size = clinical.get("tumor_size") or 0
    if tumor_size > 5:
        factors.append(f"肿瘤体积较大 ({tumor_size:.1f} cm)")

    cea = clinical.get("cea") or 0
    if cea > 5:
        factors.append(f"CEA 升高 ({cea:.1f} ng/mL)")

    age = clinical.get("age") or 0
    if age > 55 and predicted_grade == "high":
        factors.append(f"高龄 ({age} 岁) 与高级别相关")

    if not factors:
        factors.append("未发现明显高风险因素")

    return factors


def _generate_recommendations(grade: str, confidence: float, clinical: Dict) -> List[str]:
    recs = []

    if confidence < 0.7:
        recs.append("预测置信度较低，建议结合病理切片进一步确认")
        recs.append("可考虑补充 MRI 或 PET-CT 检查")

    if grade == "high":
        recs.append("建议行全面分期检查（CT/MRI 腹盆腔）")
        recs.append("推荐多学科会诊（MDT）讨论治疗方案")
        recs.append("考虑肿瘤细胞减灭术 + 化疗方案")
        if (clinical.get("ca125") or 0) > 500:
            recs.append("CA125 极高，建议新辅助化疗后评估手术可行性")
    else:
        recs.append("低级别病变，可考虑保守手术策略")
        recs.append("建议定期随访监测（每 3-6 个月）")
        recs.append("保留生育功能手术可能适用")

    recs.append("本报告由 PMP-Agent 智能体生成，仅供临床参考，最终诊断需病理医师确认")

    return recs
