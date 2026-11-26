# -*- coding: utf-8 -*-
"""从桌面测试小集的 重命名与来源.csv 重建：标注表 v3、data/testset 与 labels.csv。"""
from __future__ import annotations

import csv
import re
import shutil
from pathlib import Path

from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation
from PIL import Image, ImageOps

KIT = Path(r"D:\deepseek\tomato-thesis-kit")
SRC = Path(r"D:\桌面\毕设\测试小集")
DST = KIT / "data" / "testset"
OUT_XLSX = KIT / "05_测试小集_人工标注表_v3.xlsx"

GREEN = "2F6B3A"
LIGHT = "EAF2EC"
GREY = "F2F2F2"
FONT = "微软雅黑"
thin = Side(style="thin", color="D0D7D1")
border = Border(left=thin, right=thin, top=thin, bottom=thin)
header_font = Font(name=FONT, size=10, bold=True, color="FFFFFF")
header_fill = PatternFill("solid", fgColor=GREEN)
body_font = Font(name=FONT, size=10, color="1F1F1F")

LEVEL = {"正常": 0, "无": 0, "轻微黄化": 1, "中度黄化": 2, "严重黄化": 3, "重度黄化": 3, "未标注": -1}

rows = list(csv.DictReader(open(SRC / "重命名与来源.csv", encoding="utf-8-sig")))
assert len(rows) == 46, len(rows)

records = []
for r in rows:
    note = r["备注"]
    level = LEVEL.get(r["叶片黄化"], -1)
    fruit = int(r["可见果数"])
    if "病斑" in note:
        lesions = "是"
    elif level == -1:
        lesions = "未知"
    else:
        lesions = "否"
    if level == -1:
        curl = "未知"
    elif "卷曲" in note:
        curl = "是"
    else:
        curl = "否"
    m = re.search(r"目测\s*(\d+)\s*朵", note)
    if m:
        flowers = int(m.group(1))
    elif "单朵开放花" in note:
        flowers = 1
    else:
        flowers = 0 if r["生育期"] in ("苗期", "结果期", "采收期") else 1
    if "混合" in note:
        maturity = "混合"
    elif "红果" in note or "红熟" in note:
        maturity = "红熟"
    elif "青果" in note:
        maturity = "青果"
    elif "未达" in note:
        maturity = "未达"
    elif "转色" in note:
        maturity = "转色"
    else:
        maturity = {"苗期": "未达", "开花期": "未达", "结果期": "青果", "采收期": "混合"}[r["生育期"]]
    src_field = r["来源"]
    is_pexels = src_field.startswith("Pexels")
    platform = "Pexels" if is_pexels else "Kaggle"
    dataset = ""
    url = ""
    if is_pexels:
        pid = r["原文件名"].replace("pexels-", "")
        url = f"https://www.pexels.com/photo/{pid}/"
    else:
        dataset = src_field.replace("Kaggle: ", "")
        url = f"https://www.kaggle.com/datasets/{dataset}"
    records.append({
        "image_id": r["新文件名"][:-4],
        "file": r["新文件名"],
        "stage": r["生育期"],
        "level": level,
        "curl": curl,
        "lesions": lesions,
        "flowers": flowers,
        "fruit": fruit,
        "maturity": maturity,
        "platform": platform,
        "license": r["作者/许可"],
        "dataset": dataset,
        "orig": r["原文件名"],
        "note": note,
        "url": url,
    })

# ---- 拷贝并缩放进 data/testset ----
DST.mkdir(parents=True, exist_ok=True)
labels = []
for rec in records:
    with Image.open(SRC / rec["file"]) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        im.thumbnail((1280, 1280), Image.LANCZOS)
        im.save(DST / rec["file"], "JPEG", quality=88, optimize=True)
        w, h = im.size
    labels.append({
        "image_id": rec["image_id"], "file": rec["file"], "original": rec["orig"],
        "path": str(DST / rec["file"]), "stage": rec["stage"],
        "yellowing": {0: "正常", 1: "轻微黄化", 2: "中度黄化", 3: "严重黄化", -1: "未标注"}[rec["level"]],
        "level": rec["level"], "fruit_count": rec["fruit"],
        "width": w, "height": h, "source": rec["platform"] + (f": {rec['dataset']}" if rec["dataset"] else ""),
        "author": rec["license"],
    })
with (DST / "labels.csv").open("w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=list(labels[0].keys()))
    writer.writeheader()
    writer.writerows(labels)

# ---- 工作簿 ----
wb = Workbook()
ws = wb.active
ws.title = "标注表"
ws.sheet_view.showGridLines = False
headers = ["图片ID", "文件名", "生育期", "叶片黄化(0-3)", "叶片卷曲", "病斑", "花数",
           "可见果数", "成熟度", "来源", "作者/许可", "备注", "标注人", "复核人", "状态"]
widths = [10, 14, 10, 12, 10, 8, 8, 10, 10, 10, 22, 42, 10, 10, 14]
for i, w in enumerate(widths, 1):
    ws.column_dimensions[chr(64 + i)].width = w
ws.merge_cells("A1:O1")
c = ws["A1"]
c.value = "番茄测试小集 · 人工标注表 v3（46 张，全部有来源）"
c.font = Font(name=FONT, size=15, bold=True, color="FFFFFF")
c.fill = PatternFill("solid", fgColor=GREEN)
c.alignment = Alignment(horizontal="left", vertical="center", indent=1)
ws.row_dimensions[1].height = 36
for i, h in enumerate(headers, 1):
    cell = ws.cell(2, i, h)
    cell.font = header_font
    cell.fill = header_fill
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    cell.border = border
ws.row_dimensions[2].height = 40

for idx, rec in enumerate(records, start=3):
    values = [rec["image_id"], rec["file"], rec["stage"], rec["level"], rec["curl"],
              rec["lesions"], rec["flowers"], rec["fruit"], rec["maturity"],
              rec["platform"], rec["license"], rec["note"], "AI初标", "", "AI初标待复核"]
    for col, val in enumerate(values, 1):
        cell = ws.cell(idx, col, val)
        cell.font = body_font
        cell.border = border
        cell.alignment = Alignment(horizontal="center" if col not in (11, 12) else "left",
                                   vertical="center", wrap_text=col in (11, 12))
    ws.row_dimensions[idx].height = 30

last = 2 + len(records)
dv_stage = DataValidation(type="list", formula1='"苗期,开花期,结果期,采收期"', allow_blank=False)
dv_level = DataValidation(type="whole", operator="between", formula1="-1", formula2="3", allow_blank=True)
dv_yn = DataValidation(type="list", formula1='"是,否,未知"', allow_blank=True)
dv_ripe = DataValidation(type="list", formula1='"青果,转色,红熟,混合,未达"', allow_blank=True)
dv_state = DataValidation(type="list", formula1='"待复核,AI初标待复核,已复核,建议替换"', allow_blank=True)
for dv in (dv_stage, dv_level, dv_yn, dv_ripe, dv_state):
    ws.add_data_validation(dv)
dv_stage.add(f"C3:C{last}")
dv_level.add(f"D3:D{last}")
dv_yn.add(f"E3:F{last}")
dv_ripe.add(f"I3:I{last}")
dv_state.add(f"O3:O{last}")
for stage, color in (("苗期", "E8F1E9"), ("开花期", "FFF2CC"), ("结果期", "DDEBF7"), ("采收期", "FCE4D6")):
    ws.conditional_formatting.add(f"C3:C{last}", FormulaRule(formula=[f'$C3="{stage}"'],
                                                             fill=PatternFill("solid", fgColor=color)))
ws.freeze_panes = "C3"
ws.auto_filter.ref = f"A2:O{last}"
ws.page_setup.orientation = "landscape"
ws.page_setup.fitToWidth = 1
ws.sheet_properties.pageSetUpPr.fitToPage = True
ws.print_title_rows = "1:2"

# ---- 说明与统计 ----
info = wb.create_sheet("说明与统计")
info.sheet_view.showGridLines = False
for col, w in zip("ABCDEF", (20, 12, 12, 46, 18, 18)):
    info.column_dimensions[col].width = w
info.merge_cells("A1:F1")
c = info["A1"]
c.value = "测试小集 v3 · 说明、分布与已知问题"
c.font = Font(name=FONT, size=15, bold=True, color="FFFFFF")
c.fill = PatternFill("solid", fgColor=GREEN)
c.alignment = Alignment(horizontal="left", vertical="center", indent=1)
info.row_dimensions[1].height = 36
r = 3
info.cell(r, 1, "一、分布统计（自动）").font = Font(name=FONT, size=12, bold=True, color=GREEN)
r += 1
for i, h in enumerate(["生育期", "数量", "占比", "备注"], 1):
    cell = info.cell(r, i, h)
    cell.font = header_font
    cell.fill = header_fill
    cell.alignment = Alignment(horizontal="center", vertical="center")
    cell.border = border
r += 1
for stage, note in (("苗期", "基本够用"), ("开花期", "基本够用"), ("结果期", "偏多"), ("采收期", "基本够用")):
    info.cell(r, 1, stage).font = body_font
    info.cell(r, 2, f"=COUNTIF('标注表'!$C$3:$C${last},A{r})").font = body_font
    info.cell(r, 3, f"=IFERROR(B{r}/COUNTA('标注表'!$A$3:$A${last}),0)").number_format = "0.0%"
    info.cell(r, 4, note).font = body_font
    for col in range(1, 5):
        info.cell(r, col).border = border
        info.cell(r, col).alignment = Alignment(horizontal="center", vertical="center")
    r += 1
info.cell(r, 1, "合计").font = Font(name=FONT, size=10, bold=True)
info.cell(r, 2, f"=COUNTA('标注表'!$A$3:$A${last})").font = Font(name=FONT, size=10, bold=True)
info.cell(r, 3, "=IFERROR(B9/B9,0)").number_format = "0.0%"
info.cell(r, 1).border = border
info.cell(r, 2).border = border
info.cell(r, 3).border = border

r += 2
info.cell(r, 1, "二、标注口径").font = Font(name=FONT, size=12, bold=True, color=GREEN)
r += 1
rules = [
    "生育期：苗期（定植—现蕾）、开花期（见开放花）、结果期（见青果）、采收期（开始采收红熟果）。",
    "叶片黄化：0 正常；1 轻微；2 中度；3 重度。-1 表示叶片不可见，不参与均值。",
    "卷曲/病斑：是/否/未知；只拍果实的照片填“未知”。",
    "可见果数：只数清晰可见、横径≥2 cm 的果实；无法精确计数填 -1，不参与 MAE。",
    "成熟度：青果/转色/红熟/混合/未达（苗期、开花期）。",
]
for text in rules:
    info.merge_cells(start_row=r, start_column=1, end_row=r, end_column=6)
    c = info.cell(r, 1, "• " + text)
    c.font = body_font
    c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True, indent=1)
    info.row_dimensions[r].height = 30
    r += 1

r += 1
info.cell(r, 1, "三、已知问题（写论文时如实说明）").font = Font(name=FONT, size=12, bold=True, color=GREEN)
r += 1
issues = [
    "类别不平衡：结果期 21 张占 45.7%，总体准确率会偏向结果期，需报告每类 P/R/F1 与混淆矩阵。",
    "7 张苗期为白布背景的 Stage1 育苗照，与田间图存在域偏移，需单独讨论。",
    "标签为“数据集目录标签 + AI 初标”，尚未双人复核，未做一致性检验。",
    "果数为目测（±1—2），复核时按原图重数，误差大的改成 -1。",
    "2 张开花图仅 640×640，清晰度偏低；IMG-031/032 叶片不可见，黄化记 -1。",
    "图片来源：Pexels 8 张（Pexels License）、Kaggle 38 张（CC BY-NC-SA 4.0 / MIT），论文中需注明。",
]
for text in issues:
    info.merge_cells(start_row=r, start_column=1, end_row=r, end_column=6)
    c = info.cell(r, 1, "• " + text)
    c.font = body_font
    c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True, indent=1)
    info.row_dimensions[r].height = 32
    r += 1

r += 1
info.cell(r, 1, "四、下一步").font = Font(name=FONT, size=12, bold=True, color=GREEN)
r += 1
todo = [
    "复核 IMG-001—046 全部图片，把状态改为“已复核”；果数误差大的改 -1。",
    "找同学复标 20 张，计算一致率或 Cohen's Kappa。",
    "补叶片卷曲/病斑正负样本各 5 张；有条件时用自拍替换 7 张白布苗期。",
    "跑批量评测：python scripts/batch_analyze.py --model qwen-vl-max --prompt P2（需 USE_MOCK=0 与 DASHSCOPE_API_KEY）。",
]
for text in todo:
    info.merge_cells(start_row=r, start_column=1, end_row=r, end_column=6)
    c = info.cell(r, 1, "• " + text)
    c.font = body_font
    c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True, indent=1)
    info.row_dimensions[r].height = 30
    r += 1

# ---- 来源明细 ----
src = wb.create_sheet("来源明细")
for col, w in zip("ABCDEF", (12, 10, 40, 40, 22, 40)):
    src.column_dimensions[col].width = w
src.merge_cells("A1:F1")
c = src["A1"]
c.value = "46 张图片的来源明细"
c.font = Font(name=FONT, size=14, bold=True, color="FFFFFF")
c.fill = PatternFill("solid", fgColor=GREEN)
c.alignment = Alignment(horizontal="left", vertical="center", indent=1)
src.row_dimensions[1].height = 32
for i, h in enumerate(["图片ID", "平台", "数据集", "原始文件", "许可", "参考链接"], 1):
    cell = src.cell(2, i, h)
    cell.font = header_font
    cell.fill = header_fill
    cell.alignment = Alignment(horizontal="center", vertical="center")
    cell.border = border
for i, rec in enumerate(records, start=3):
    vals = [rec["image_id"], rec["platform"], rec["dataset"] or "—", rec["orig"], rec["license"], rec["url"]]
    for col, val in enumerate(vals, 1):
        cell = src.cell(i, col, val)
        cell.font = body_font
        cell.border = border
        cell.alignment = Alignment(horizontal="center" if col in (1, 2) else "left", vertical="center", wrap_text=True)
    src.row_dimensions[i].height = 24
src.freeze_panes = "A3"
src.auto_filter.ref = f"A2:F{2 + len(records)}"

wb.properties.title = "番茄测试小集人工标注表 v3"
wb.save(OUT_XLSX)
print("workbook:", OUT_XLSX)
print("records:", len(records), "labels:", len(labels))
