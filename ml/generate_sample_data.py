#!/usr/bin/env python3
"""
生成模拟临床数据用于开发和测试

生成约 160 例样本（高级别 ~80，低级别 ~80），
临床特征分布符合真实病理分级规律。
"""

import argparse
import csv
import random
from pathlib import Path


def generate_case(index: int, grade: str) -> dict:
    """Generate a synthetic clinical case."""
    case_id = f"PMP-{index:03d}"

    if grade == "high":
        age = random.randint(45, 75)
        ca125 = round(random.lognormvariate(6.5, 0.8), 1)  # skewed high
        ca125 = max(ca125, 50)
        cea = round(random.uniform(3, 25), 1)
        ascites = random.choices([0, 1], weights=[0.3, 0.7])[0]
        tumor_size = round(random.uniform(4, 15), 1)
        ki67 = round(random.uniform(25, 70), 1)
        notes = random.choice([
            "高级别浆液性癌", "高级别子宫内膜样癌",
            "高级别未分化癌", "高级别透明细胞癌",
        ])
    else:
        age = random.randint(30, 60)
        ca125 = round(random.uniform(10, 80), 1)
        cea = round(random.uniform(0.5, 4), 1)
        ascites = random.choices([0, 1], weights=[0.85, 0.15])[0]
        tumor_size = round(random.uniform(1, 6), 1)
        ki67 = round(random.uniform(2, 20), 1)
        notes = random.choice([
            "低级别黏液性", "低级别浆液性", "低级别子宫内膜样",
            "交界性肿瘤", "低级别透明细胞",
        ])

    gender = random.choice(["F", "F", "F", "M"])  # mostly female

    return {
        "case_id": case_id,
        "age": age,
        "gender": gender,
        "grade_label": grade,
        "ca125": ca125,
        "cea": cea,
        "ascites": ascites,
        "tumor_size": tumor_size,
        "ki67": ki67,
        "notes": notes,
    }


def main():
    parser = argparse.ArgumentParser(description="Generate sample clinical data")
    parser.add_argument("--output", type=str, default="data/clinical.csv")
    parser.add_argument("--count", type=int, default=160)
    parser.add_argument("--high-ratio", type=float, default=0.5)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    random.seed(args.seed)

    high_count = int(args.count * args.high_ratio)
    low_count = args.count - high_count

    cases = []
    idx = 1
    for _ in range(high_count):
        cases.append(generate_case(idx, "high"))
        idx += 1
    for _ in range(low_count):
        cases.append(generate_case(idx, "low"))
        idx += 1

    random.shuffle(cases)

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = [
        "case_id", "age", "gender", "grade_label",
        "ca125", "cea", "ascites", "tumor_size", "ki67", "notes",
    ]

    with open(output, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(cases)

    print(f"Generated {len(cases)} cases ({high_count} high, {low_count} low)")
    print(f"Saved to {output}")


if __name__ == "__main__":
    main()
