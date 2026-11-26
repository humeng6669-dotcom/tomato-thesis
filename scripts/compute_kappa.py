# -*- coding: utf-8 -*-
"""双人复标一致性计算：对比 08 复标表（室友A）与 05 标注表（第一标注人）。

约定：复标表留空的单元格视为与第一标注人一致。
"""
from openpyxl import load_workbook

KIT = r"D:\deepseek\tomato-thesis-kit"
GT_WB = KIT + r"\05_测试小集_人工标注表_v3.xlsx"
R2_WB = KIT + r"\08_双人复标表_无图版.xlsx"

gt_ws = load_workbook(GT_WB, read_only=True, data_only=True)["标注表"]
gt = {}
for row in gt_ws.iter_rows(min_row=3, values_only=True):
    if row and row[0]:
        gt[str(row[0])] = {
            "stage": row[2], "level": row[3], "curl": row[4], "lesions": row[5],
            "flower": row[6], "fruit": row[7], "maturity": row[8],
        }

r2_ws = load_workbook(R2_WB, data_only=True)["复标表"]
r2 = {}
for r in range(3, r2_ws.max_row + 1):
    img_id = r2_ws.cell(r, 1).value
    if not img_id:
        continue
    r2[img_id] = {
        "stage": r2_ws.cell(r, 4).value, "level": r2_ws.cell(r, 5).value,
        "curl": r2_ws.cell(r, 6).value, "lesions": r2_ws.cell(r, 7).value,
        "flower": r2_ws.cell(r, 8).value, "fruit": r2_ws.cell(r, 9).value,
        "maturity": r2_ws.cell(r, 10).value,
    }

STAGE_MAP = {"苗": "苗期", "苗期": "苗期", "花": "开花期", "开花期": "开花期", "开花": "开花期",
             "结果": "结果期", "结果期": "结果期", "采收": "采收期", "采收期": "采收期", "采": "采收期"}
MAT_MAP = {"青": "青果", "青果": "青果", "红": "红熟", "红熟": "红熟", "转色": "转色",
           "混合": "混合", "未达": "未达"}


def norm_bool(v):
    if v in (None, ""):
        return None
    if str(v).strip() in ("是", "1"):
        return "是"
    if str(v).strip() in ("否", "0"):
        return "否"
    return "未知"


def norm_fruit(v):
    if v in (None, ""):
        return None
    s = str(v).strip()
    if any(k in s for k in ("大于", "超过", ">", "太多", "数不清")):
        return -1
    digits = "".join(ch for ch in s if ch.isdigit())
    return int(digits) if digits else None


def kappa(gt_list, r2_list, classes):
    n = len(gt_list)
    obs = sum(1 for a, b in zip(gt_list, r2_list) if a == b) / n
    exp = 0.0
    for c in classes:
        pa = sum(1 for a in gt_list if a == c) / n
        pb = sum(1 for b in r2_list if b == c) / n
        exp += pa * pb
    return round((obs - exp) / (1 - exp), 3) if exp < 1 else 0.0, round(obs, 3)


pairs = list(gt.keys() & r2.keys())
print("复标张数:", len(pairs))

s1, s2 = [], []
for i in pairs:
    s1.append(gt[i]["stage"])
    s2.append(STAGE_MAP.get(r2[i]["stage"], r2[i]["stage"]))
k, agr = kappa(s1, s2, ["苗期", "开花期", "结果期", "采收期"])
print(f"生育期：一致率 {agr:.1%}，Cohen's Kappa = {k}")
for a, b, i in zip(s1, s2, pairs):
    if a != b:
        print("  -", i, "第一标注人:", a, "| 室友A:", b)

# 黄化（0-3/-1）
l1, l2 = [], []
for i in pairs:
    v = r2[i]["level"]
    a = gt[i]["level"]
    if v in (None, ""):
        b = a
    else:
        try:
            b = int(v)
        except ValueError:
            b = a
    l1.append(a)
    l2.append(b)
k2, agr2 = kappa([str(x) for x in l1], [str(x) for x in l2],
                 ["0", "1", "2", "3", "-1"])
print(f"叶片黄化：一致率 {agr2:.1%}，Kappa = {k2}")

# 卷曲/病斑
for field, idx in (("卷曲", "curl"), ("病斑", "lesions")):
    b1, b2 = [], []
    for i in pairs:
        a = gt[i][idx]
        b = norm_bool(r2[i][idx]) or a
        b1.append(a)
        b2.append(b)
    k3, agr3 = kappa(b1, b2, ["是", "否", "未知"])
    print(f"{field}：一致率 {agr3:.1%}，Kappa = {k3}")

# 花数（只统计双方都填的）
fd = [(gt[i]["flower"], r2[i]["flower"]) for i in pairs
      if r2[i]["flower"] not in (None, "") and gt[i]["flower"] not in (None, "")]
print("花数复填:", [(i, b) for i in pairs if r2[i]["flower"] not in (None, "")])

# 果数
f1, f2 = [], []
for i in pairs:
    a = gt[i]["fruit"]
    b = norm_fruit(r2[i]["fruit"])
    b = a if b is None else b
    f1.append(a)
    f2.append(b)
exact = sum(1 for a, b in zip(f1, f2) if a == b) / len(f1)
pm1 = sum(1 for a, b in zip(f1, f2) if a >= 0 and b >= 0 and abs(a - b) <= 1) / \
      sum(1 for a, b in zip(f1, f2) if a >= 0 and b >= 0)
mae_vals = [abs(a - b) for a, b in zip(f1, f2) if a >= 0 and b >= 0]
mae = sum(mae_vals) / len(mae_vals) if mae_vals else 0
print(f"果数：完全一致率 {exact:.1%}，±1 内 {pm1:.1%}，标注者间 MAE = {mae:.2f} (n={len(mae_vals)})")

# 成熟度
m1, m2 = [], []
for i in pairs:
    a = gt[i]["maturity"] or "未达"
    b = MAT_MAP.get(r2[i]["maturity"]) or (a if r2[i]["maturity"] in (None, "") else r2[i]["maturity"])
    m1.append(a)
    m2.append(b)
k4, agr4 = kappa(m1, m2, ["青果", "转色", "红熟", "混合", "未达"])
print(f"成熟度：一致率 {agr4:.1%}，Kappa = {k4}")
