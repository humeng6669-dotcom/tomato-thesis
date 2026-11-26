# -*- coding: utf-8 -*-
"""五组实验对比总表：JSON 合规率、生育期准确率（严格/宽松）、MAE、延迟。"""
import csv
import statistics
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(r"D:\deepseek\tomato-thesis-kit")
XLSX = ROOT / "05_测试小集_人工标注表_v3.xlsx"
TAGS = ["qwen3.8-flash_P0", "qwen3.8-flash_P1", "qwen3.8-flash_P2", "qwen3.8-flash_P3",
        "qwen3.7-plus_P2", "glm-4v_P2", "glm-4v_P3"]
OUT = ROOT / "data" / "testset" / "对比总表.md"

ws = load_workbook(XLSX, read_only=True, data_only=True)["标注表"]
gt = {}
for row in ws.iter_rows(min_row=3, values_only=True):
    if not row or not row[0]:
        continue
    gt[str(row[0])] = {"stage": row[2], "level": int(row[3]) if row[3] is not None else -1,
                       "fruit": int(row[7]) if row[7] is not None else -1}


def heuristic_stage(text: str) -> str:
    if not text:
        return ""
    rules = [
        ("苗期", ("苗期", "幼苗")),
        ("开花期", ("开花期", "开花", "花期")),
        ("采收期", ("采收", "红熟", "收获", "成熟")),
        ("结果期", ("结果期", "青果", "坐果", "膨大")),
    ]
    for s, kws in rules:
        if any(k in text for k in kws):
            return s
    return ""


rows_out = []
for tag in TAGS:
    csv_path = ROOT / "data" / "testset" / f"results_{tag}.csv"
    if not csv_path.exists():
        continue
    preds = {r["image_id"]: r for r in csv.DictReader(open(csv_path, encoding="utf-8-sig"))}
    n = len(preds)
    json_ok = sum(r["json_ok"] in ("1", 1) for r in preds.values())
    strict_correct, relaxed_correct, fruit_errs, level_errs = 0, 0, [], []
    for img_id, p in preds.items():
        g = gt.get(img_id)
        if not g:
            continue
        if p["json_ok"] in ("1", 1):
            ps = p["pred_stage"]
            if ps == g["stage"]:
                strict_correct += 1
                relaxed_correct += 1
        else:
            raw_file = ROOT / "data" / "testset" / "raw" / tag / f"{img_id}.txt"
            raw = raw_file.read_text(encoding="utf-8") if raw_file.exists() else ""
            hs = heuristic_stage(raw)
            if hs == g["stage"]:
                relaxed_correct += 1
        pf = int(p["pred_fruit"]) if p["pred_fruit"] != "" else -1
        if g["fruit"] >= 0 and pf >= 0:
            fruit_errs.append(abs(pf - g["fruit"]))
        pl = int(p["pred_level"]) if p["pred_level"] != "" else -1
        if g["level"] >= 0 and pl >= 0:
            level_errs.append(abs(pl - g["level"]))
    lat = [float(r["latency_ms"]) for r in preds.values()]
    rows_out.append({
        "tag": tag,
        "n": n,
        "json": json_ok / n if n else 0,
        "strict": strict_correct / n if n else 0,
        "relaxed": relaxed_correct / n if n else 0,
        "fruit_mae": statistics.mean(fruit_errs) if fruit_errs else None,
        "level_mae": statistics.mean(level_errs) if level_errs else None,
        "lat": statistics.mean(lat) if lat else 0,
    })

lines = ["# 五组实验对比总表\n"]
lines.append("| 模型 / 提示词 | JSON 合规率 | 生育期准确率（严格） | 生育期准确率（宽松） | 果数 MAE | 黄化 MAE | 平均延迟 |")
lines.append("|---|---|---|---|---|---|---|")
for r in rows_out:
    fm = lambda v: f"{v:.2f}" if v is not None else "—"
    lines.append(f"| {r['tag']} | {r['json']:.1%} | {r['strict']:.1%} | {r['relaxed']:.1%} | "
                 f"{fm(r['fruit_mae'])} | {fm(r['level_mae'])} | {r['lat']/1000:.1f} s |")
lines.append("")
lines.append("说明：\n- 严格口径 = 只统计能解析出合法 JSON 的样本（P0/P1 大多解析失败）；\n"
             "- 宽松口径 = 解析失败的样本改从原始输出文本中按关键词提取生育期；\n"
             "- 果数/黄化 MAE 仅统计可解析 JSON 且真值与预测均有效（≥0）的样本；\n"
             "- 真值为复核后的标注表 v3。")
OUT.write_text("\n".join(lines), encoding="utf-8")
print("\n".join(lines))
