# -*- coding: utf-8 -*-
"""把红绿混合的判定规则写进标注表说明页。"""
from openpyxl import load_workbook

p = r"D:\deepseek\tomato-thesis-kit\05_测试小集_人工标注表_v3.xlsx"
wb = load_workbook(p)
info = wb["说明与统计"]
new_rule = ("生育期：苗期（定植—现蕾）、开花期（见开放花）、结果期（见青果）、采收期（开始采收红熟果）。\n"
            "红绿混合口径（按串判定）：\n"
            "① 图内任一串的红色/转色果 ≥ 50%（包括一串全红）→ 记“采收期”；\n"
            "② 各串基本全青，只有零星 1—2 个早熟红果 → 记“结果期”。\n"
            "成熟度：红青都有 → “混合”；红果为主 → “红熟”；几乎全青 → “青果”。")
for row in info.iter_rows():
    for c in row:
        if isinstance(c.value, str) and c.value.startswith("生育期："):
            c.value = new_rule
            info.row_dimensions[c.row].height = 78
wb.save(p)
print("rule updated")
