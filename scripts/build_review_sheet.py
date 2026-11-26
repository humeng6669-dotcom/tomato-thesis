# -*- coding: utf-8 -*-
"""生成双人复标表：20 张带缩略图、空白答案、下拉选项；不含任何已标注答案。

用法：python build_review_sheet.py [nopic] —— 传 nopic 生成无缩略图版（彻底避免图片错位）。
"""
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation
from PIL import Image

KIT = Path(r"D:\deepseek\tomato-thesis-kit")
TEST = KIT / "data" / "testset"
THUMB = KIT / "data" / "review_thumbs"
NO_PIC = len(sys.argv) > 1 and sys.argv[1] == "nopic"
OUT = KIT / ("08_双人复标表_无图版.xlsx" if NO_PIC else "08_双人复标表.xlsx")

GREEN = "2F6B3A"
LIGHT = "EAF2EC"
FONT = "微软雅黑"
thin = Side(style="thin", color="D0D7D1")
border = Border(left=thin, right=thin, top=thin, bottom=thin)
header_font = Font(name=FONT, size=10, bold=True, color="FFFFFF")
header_fill = PatternFill("solid", fgColor=GREEN)
body_font = Font(name=FONT, size=10, color="1F1F1F")

# 20 张抽样：苗 3 / 开花 3 / 结果 10 / 采收 4，含 7 张红绿边界争议图
PICKS = {
    "苗期": ["IMG-020", "IMG-021", "IMG-023"],
    "开花期": ["IMG-024", "IMG-025", "IMG-027"],
    "结果期": ["IMG-001", "IMG-003", "IMG-006", "IMG-009", "IMG-013",
              "IMG-016", "IMG-028", "IMG-033", "IMG-042", "IMG-046"],
    "采收期": ["IMG-008", "IMG-030", "IMG-043", "IMG-045"],
}
ORDER = []
for stage, ids in PICKS.items():
    for i in ids:
        ORDER.append((i, stage))

THUMB.mkdir(parents=True, exist_ok=True)
for img_id, _ in ORDER:
    src = TEST / f"{img_id}.jpg"
    dst = THUMB / f"{img_id}.jpg"
    with Image.open(src) as im:
        im.thumbnail((220, 220), Image.LANCZOS)
        im.save(dst, "JPEG", quality=85)

wb = Workbook()
ws = wb.active
ws.title = "复标表"
ws.sheet_view.showGridLines = False

headers = ["图片ID", "缩略图", "复标人", "生育期", "叶片黄化(0-3)", "叶片卷曲", "病斑",
           "花数", "可见果数", "成熟度", "备注"]
widths = [10, 34, 10, 10, 12, 10, 8, 8, 10, 10, 30]
for i, w in enumerate(widths, 1):
    ws.column_dimensions[chr(64 + i)].width = w

ws.merge_cells("A1:K1")
c = ws["A1"]
c.value = "番茄测试集 · 双人独立复标表（20 张，请勿参考任何已标注文件）"
c.font = Font(name=FONT, size=14, bold=True, color="FFFFFF")
c.fill = PatternFill("solid", fgColor=GREEN)
c.alignment = Alignment(horizontal="left", vertical="center", indent=1)
ws.row_dimensions[1].height = 30

for i, h in enumerate(headers, 1):
    cell = ws.cell(2, i, h)
    cell.font = header_font
    cell.fill = header_fill
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    cell.border = border
ws.row_dimensions[2].height = 24

from openpyxl.drawing.spreadsheet_drawing import AnchorMarker, OneCellAnchor

for idx, (img_id, stage) in enumerate(ORDER, start=3):
    ws.cell(idx, 1, img_id).font = body_font
    for col in range(3, 12):
        ws.cell(idx, col).font = body_font
    if NO_PIC:
        ws.cell(idx, 2, f"图片见文件夹：IMG-{img_id}.jpg").font = body_font
        ws.cell(idx, 2).alignment = Alignment(horizontal="left", vertical="center")
        ws.row_dimensions[idx].height = 24
    else:
        img = XLImage(THUMB / f"{img_id}.jpg")
        img.width = 190
        img.height = 105
        ws.add_image(img, f"B{idx}")
        ws.row_dimensions[idx].height = 108
    for col in range(1, 12):
        cell = ws.cell(idx, col)
        cell.border = border
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=col == 11)

last = 2 + len(ORDER)
dv_stage = DataValidation(type="list", formula1='"苗期,开花期,结果期,采收期"', allow_blank=True)
dv_yn = DataValidation(type="list", formula1='"是,否,未知"', allow_blank=True)
dv_ripe = DataValidation(type="list", formula1='"青果,转色,红熟,混合,未达"', allow_blank=True)
dv_level = DataValidation(type="whole", operator="between", formula1="-1", formula2="3", allow_blank=True)
dv_num = DataValidation(type="whole", operator="between", formula1="-1", formula2="200", allow_blank=True)
for dv in (dv_stage, dv_yn, dv_ripe, dv_level, dv_num):
    ws.add_data_validation(dv)
dv_stage.add(f"D3:D{last}")
dv_level.add(f"E3:E{last}")
dv_yn.add(f"F3:G{last}")
dv_num.add(f"H3:I{last}")
dv_ripe.add(f"J3:J{last}")

ws.sheet_view.zoomScale = 90

info = wb.create_sheet("复标说明")
info.sheet_view.showGridLines = False
for col, w in zip("ABCDEF", (16, 60, 60, 60, 30, 30)):
    info.column_dimensions[col].width = w
info.merge_cells("A1:F1")
c = info["A1"]
c.value = "复标说明（给第二位标注人的）"
c.font = Font(name=FONT, size=14, bold=True, color="FFFFFF")
c.fill = PatternFill("solid", fgColor=GREEN)
c.alignment = Alignment(horizontal="left", vertical="center", indent=1)
info.row_dimensions[1].height = 30
rules = [
    "1. 只填 D—K 列（生育期、黄化、卷曲、病斑、花数、果数、成熟度、备注），C 列写你的姓名。",
    "2. 请独立完成：不要打开或参考任何已标注的文件，也不要和其他人讨论答案。",
    "3. 生育期：苗期（定植—现蕾）/ 开花期（见开放花）/ 结果期（见青果）/ 采收期（开始采收红熟果）。",
    "4. 红绿混合口径：图内任一串红色/转色果实占比 ≥50%（一串全红也算）→ 采收期；只有零星 1—2 个早熟红果、各串基本全青 → 结果期。",
    "5. 叶片黄化：0 正常；1 轻微（<10%）；2 中度（10%—30%）；3 重度（>30% 或枯死）；叶片看不见填 -1。",
    "6. 卷曲/病斑：是 / 否 / 未知（只拍果实的照片填“未知”）。",
    "7. 可见果数：只数清晰可见、横径 ≥2 cm 的果实；数不清（超过 30 个或大面积遮挡）填 -1。",
    "8. 成熟度：青果 / 转色 / 红熟 / 混合 / 未达（苗期、开花期填未达）。",
    "9. 完成后把文件发回，系统会自动计算你与第一标注人的一致率与 Cohen's Kappa。",
]
for i, t in enumerate(rules, start=3):
    info.merge_cells(start_row=i, start_column=1, end_row=i, end_column=6)
    c = info.cell(i, 1, t)
    c.font = Font(name=FONT, size=11)
    c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True, indent=1)
    info.row_dimensions[i].height = 34

wb.properties.title = "番茄测试集双人复标表"
wb.save(OUT)
print("saved:", OUT, "rows:", len(ORDER))
