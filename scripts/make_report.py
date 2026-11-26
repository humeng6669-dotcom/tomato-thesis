# -*- coding: utf-8 -*-
"""从 results CSV 生成论文可用的实验报告。"""
import csv
import json
import statistics
from pathlib import Path

ROOT = Path(r"D:\deepseek\tomato-thesis-kit")
tag = "qwen3.8-flash_P2"
csv_path = ROOT / "data" / "testset" / f"results_{tag}.csv"
md_path = ROOT / "data" / "testset" / f"实验报告_{tag}.md"

rows = list(csv.DictReader(open(csv_path, encoding="utf-8-sig")))
STAGES = ("苗期", "开花期", "结果期", "采收期")

# 混淆矩阵：GT -> Pred
matrix = {gt: {pr: 0 for pr in STAGES + ("FAIL",)} for gt in STAGES}
for r in rows:
    pred = r["pred_stage"] if r["pred_stage"] in STAGES else "FAIL"
    matrix[r["gt_stage"]][pred] += 1

n = len(rows)
correct = sum(r["stage_correct"] == "1" or r["stage_correct"] == 1 for r in rows)
acc = correct / n

# 每类 P/R/F1
prf = {}
for s in STAGES:
    tp = matrix[s][s]
    fn = sum(matrix[s][x] for x in STAGES + ("FAIL",)) - tp
    fp = sum(matrix[g][s] for g in STAGES if g != s)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    prf[s] = (precision, recall, f1)

fruit_errs = [abs(int(r["pred_fruit"]) - int(r["gt_fruit"])) for r in rows
              if r["gt_fruit"] not in ("", None) and int(r["gt_fruit"]) >= 0
              and r["pred_fruit"] not in ("", None) and int(r["pred_fruit"]) >= 0]
level_errs = [abs(int(r["pred_level"]) - int(r["gt_level"])) for r in rows
              if r["gt_level"] not in ("", None) and int(r["gt_level"]) >= 0
              and r["pred_level"] not in ("", None)]
lat = [float(r["latency_ms"]) for r in rows]
tin = sum(int(r["in_tokens"] or 0) for r in rows)
tout = sum(int(r["out_tokens"] or 0) for r in rows)
cost = tin / 1e6 * 0.8 + tout / 1e6 * 2.7

mis = [(r["image_id"], r["gt_stage"], r["pred_stage"]) for r in rows if r["stage_correct"] in ("0", 0)]

lines = []
lines.append(f"# 实验报告：{tag}\n")
lines.append(f"- 样本数：{n}（苗期 8 / 开花期 8 / 结果期 21 / 采收期 9）")
lines.append(f"- JSON 合规率：**{sum(r['json_ok'] in ('1', 1) for r in rows) / n:.1%}**")
lines.append(f"- 生育期总体准确率：**{acc:.1%}**；宏平均 F1：{sum(prf[s][2] for s in STAGES) / 4:.3f}")
lines.append(f"- 果数 MAE：{statistics.mean(fruit_errs):.2f}（n={len(fruit_errs)}，剔除 GT/Pred=-1 的样本）")
lines.append(f"- 黄化等级 MAE：{statistics.mean(level_errs):.3f}（n={len(level_errs)}，0—3 级）")
lines.append(f"- 平均延迟：{statistics.mean(lat):.0f} ms（中位 {statistics.median(lat):.0f} ms）")
lines.append(f"- tokens：输入 {tin:,}，输出 {tout:,}；按 0.8/2.7 元每百万估算费用约 **{cost:.2f} 元**\n")

lines.append("## 混淆矩阵（行=真值 GT，列=预测）\n")
lines.append("| GT \\ 预测 | " + " | ".join(STAGES) + " |")
lines.append("|" + "---|" * (len(STAGES) + 1))
for s in STAGES:
    row = [f"{matrix[s][p]}" for p in STAGES]
    lines.append(f"| {s} | " + " | ".join(row) + " |")
lines.append("")

lines.append("## 每类指标\n")
lines.append("| 类别 | 精确率 | 召回率 | F1 |")
lines.append("|---|---|---|---|")
for s in STAGES:
    p, r, f = prf[s]
    lines.append(f"| {s} | {p:.1%} | {r:.1%} | {f:.3f} |")
lines.append("")

lines.append(f"## 误分类明细（{len(mis)} 张）\n")
for img_id, gt, pred in mis:
    lines.append(f"- `{img_id}`：GT **{gt}** → 预测 **{pred}**")
lines.append("")

md_path.write_text("\n".join(lines), encoding="utf-8")
print("\n".join(lines))
print(f"\n报告已写入：{md_path}")
