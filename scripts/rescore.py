# -*- coding: utf-8 -*-
"""用复核后的真值（标注表）对已保存的预测离线重算指标。用法：python rescore.py <tag>"""
import csv
import statistics
import sys
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(r"D:\deepseek\tomato-thesis-kit")
XLSX = ROOT / "05_测试小集_人工标注表_v3.xlsx"
TAG = sys.argv[1] if len(sys.argv) > 1 else "qwen3.8-flash_P2"
CSV = ROOT / "data" / "testset" / f"results_{TAG}.csv"
OUT = ROOT / "data" / "testset" / f"实验报告_{TAG}_复核后.md"
STAGES = ("苗期", "开花期", "结果期", "采收期")

# 真值
ws = load_workbook(XLSX, read_only=True, data_only=True)["标注表"]
gt = {}
for row in ws.iter_rows(min_row=3, values_only=True):
    if not row or not row[0]:
        continue
    gt[str(row[0])] = {"stage": row[2], "level": int(row[3]) if row[3] is not None else -1,
                       "fruit": int(row[7]) if row[7] is not None else -1}

preds = {r["image_id"]: r for r in csv.DictReader(open(CSV, encoding="utf-8-sig"))}

matrix = {g: {p: 0 for p in STAGES + ("FAIL",)} for g in STAGES}
fruit_errs, level_errs = [], []
for img_id, p in preds.items():
    g = gt.get(img_id)
    if not g:
        continue
    ps = p["pred_stage"] if p["pred_stage"] in STAGES else "FAIL"
    matrix[g["stage"]][ps] += 1
    pf = int(p["pred_fruit"]) if p["pred_fruit"] != "" else -1
    if g["fruit"] >= 0 and pf >= 0:
        fruit_errs.append(abs(pf - g["fruit"]))
    pl = int(p["pred_level"]) if p["pred_level"] != "" else -1
    if g["level"] >= 0 and pl >= 0:
        level_errs.append(abs(pl - g["level"]))

n = len(preds)
correct = sum(matrix[s][s] for s in STAGES)
acc = correct / n
prf = {}
for s in STAGES:
    tp = matrix[s][s]
    fn = sum(matrix[s].values()) - tp
    fp = sum(matrix[g][s] for g in STAGES if g != s)
    pre = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * pre * rec / (pre + rec) if pre + rec else 0.0
    prf[s] = (pre, rec, f1)

mis = [(i, g, p) for i in sorted(gt) if (g := gt[i]["stage"]) and
       (p := preds[i]["pred_stage"] if preds[i]["pred_stage"] in STAGES else "FAIL") and p != g]

lines = [f"# 实验报告：{TAG}（复核后真值重算）\n"]
lines.append(f"- 样本数：{n}")
lines.append(f"- 生育期总体准确率：**{acc:.1%}**；宏平均 F1：{sum(prf[s][2] for s in STAGES) / 4:.3f}")
lines.append(f"- 果数 MAE：{statistics.mean(fruit_errs):.2f}（n={len(fruit_errs)}）")
lines.append(f"- 黄化等级 MAE：{statistics.mean(level_errs):.3f}（n={len(level_errs)}）")
lines.append("\n## 混淆矩阵（行=GT，列=预测）\n")
lines.append("| GT \\ 预测 | " + " | ".join(STAGES) + " |")
lines.append("|" + "---|" * (len(STAGES) + 1))
for s in STAGES:
    lines.append(f"| {s} | " + " | ".join(str(matrix[s][p]) for p in STAGES) + " |")
lines.append("\n## 每类指标\n")
lines.append("| 类别 | 精确率 | 召回率 | F1 |")
lines.append("|---|---|---|---|")
for s in STAGES:
    p_, r_, f_ = prf[s]
    lines.append(f"| {s} | {p_:.1%} | {r_:.1%} | {f_:.3f} |")
lines.append(f"\n## 误分类明细（{len(mis)} 张）\n")
for i, g, p in mis:
    lines.append(f"- `{i}`：GT **{g}** → 预测 **{p}**")
OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
print(f"\n报告已写入：{OUT}")
