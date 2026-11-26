# -*- coding: utf-8 -*-
"""复核收尾：归一化果数写法（约17→17，超过30→-1），N 列补复核人，O 列改已复核。"""
import collections
import re
from openpyxl import load_workbook

p = r"D:\deepseek\tomato-thesis-kit\05_测试小集_人工标注表_v3.xlsx"
wb = load_workbook(p)
ws = wb["标注表"]

print("修改前 H 列:", dict(collections.Counter(ws.cell(r, 8).value for r in range(3, 49))))

converted, to_minus1, filled, flower_blank = [], [], [], []

for r in range(3, 49):
    stage = ws.cell(r, 3).value
    h = ws.cell(r, 8).value
    if stage in ("结果期", "采收期"):
        if isinstance(h, str):
            s = h.strip()
            if any(k in s for k in ("超过", "太多", "数不清", "过多")):
                ws.cell(r, 8, -1)
                to_minus1.append((ws.cell(r, 1).value, s))
            else:
                digits = "".join(ch for ch in s if ch.isdigit())
                v = int(digits) if digits else -1
                ws.cell(r, 8, v)
                converted.append((ws.cell(r, 1).value, s, v))
        h = ws.cell(r, 8).value
    note = ws.cell(r, 12).value or ""
    if stage in ("结果期", "采收期") and h is not None and int(h) >= 0:
        note = note.replace("果数待人工复核；", "")
        filled.append(ws.cell(r, 1).value)
    if stage == "开花期":
        if ws.cell(r, 7).value in (None, ""):
            flower_blank.append(ws.cell(r, 1).value)
        else:
            note = note.replace("花数待人工复核；", "")
    ws.cell(r, 12, note)
    if ws.cell(r, 14).value in (None, ""):
        ws.cell(r, 14, "胡可宁")
    ws.cell(r, 15, "已复核")

wb.save(p)
print("文本转数字:", converted)
print("“超过30”转 -1:", to_minus1)
print("已填入果数的行数:", len(filled))
print("开花期花数仍留白的行:", flower_blank)
print("N 列已全部填 胡可宁；O 列已全部改 已复核")
