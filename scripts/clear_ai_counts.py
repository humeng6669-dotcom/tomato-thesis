# -*- coding: utf-8 -*-
"""把 AI 初标的果数/花数清空，避免错误数字被当成真值混进实验。"""
import re
from openpyxl import load_workbook

p = r"D:\deepseek\tomato-thesis-kit\05_测试小集_人工标注表_v3.xlsx"
wb = load_workbook(p)
ws = wb["标注表"]

changed = 0
for r in range(3, ws.max_row + 1):
    stage = ws.cell(r, 3).value
    note = ws.cell(r, 12).value or ""
    if stage in ("结果期", "采收期"):
        ws.cell(r, 8, -1)  # 可见果数 → -1（待人工复核）
        note = re.sub(r"目测\s*\d+\s*个", "AI 原估果数已清空", note)
        if "果数待人工复核" not in note:
            note = "果数待人工复核；" + note
        ws.cell(r, 12, note)
        changed += 1
    elif stage == "开花期":
        ws.cell(r, 7, None)  # 花数留白
        note = re.sub(r"目测\s*\d+\s*朵", "AI 原估花数已清空", note)
        if "花数待人工复核" not in note:
            note = "花数待人工复核；" + note
        ws.cell(r, 12, note)
        changed += 1

info = wb["说明与统计"]
for row in info.iter_rows():
    for c in row:
        if isinstance(c.value, str) and c.value.startswith("• 果数为目测"):
            c.value = ("• AI 初标的果数/花数已全部清空（果期图填 -1、开花期留白），"
                       "以人工复核数为准；数不清的保持 -1，不参与 MAE。")
wb.save(p)
print("cleared rows:", changed)
