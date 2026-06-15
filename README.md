# PMP-Agent

病理分级智能体平台 — 基于 DICOM 影像与临床数据的肿瘤病理分级辅助诊断系统。

## 功能概览

- **数据管理**：批量导入 DICOM 序列，关联临床字段（年龄、性别、症状、实验室指标等）
- **病理分级**：高级别 / 低级别二分类，支持约 160 例样本规模（各 80 例左右）
- **智能体分析**：结合影像特征与临床信息，输出分级预测、置信度与可解释报告
- **模型训练**：Radiomics + 临床特征融合模型，支持在线重训练

## 项目结构

```
PMPAgent/
├── backend/          # FastAPI 后端 API
├── frontend/         # Next.js 前端平台
├── ml/               # 机器学习流水线
├── data/             # 数据目录（DICOM、临床 CSV）
└── docker-compose.yml
```

## 快速开始

### 1. 环境准备

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
pip install -r ml/requirements.txt
```

### 2. 准备数据

将 DICOM 文件放入 `data/dicom/{case_id}/`，临床数据按 `data/clinical_template.csv` 格式填写。

### 3. 启动后端

```bash
cd backend && uvicorn app.main:app --reload --port 8000
```

### 4. 启动前端

```bash
cd frontend && npm install && npm run dev
```

访问 http://localhost:3000

### 5. 训练模型

```bash
python ml/train.py --clinical data/clinical.csv --dicom-dir data/dicom
```

## API 文档

启动后端后访问 http://localhost:8000/docs

## 临床数据字段

| 字段 | 类型 | 说明 |
|------|------|------|
| case_id | string | 病例唯一 ID |
| age | int | 年龄 |
| gender | M/F | 性别 |
| grade_label | high/low | 病理分级标签 |
| ca125 | float | CA125 (U/mL) |
| cea | float | CEA (ng/mL) |
| ascites | 0/1 | 腹水 |
| tumor_size | float | 肿瘤最大径 (cm) |
| ki67 | float | Ki-67 (%) |
| notes | string | 备注 |

## 技术栈

- 后端：FastAPI, SQLAlchemy, pydicom
- 前端：Next.js 14, Tailwind CSS, shadcn/ui
- ML：scikit-learn, PyRadiomics, SimpleITK

## 许可证

MIT
