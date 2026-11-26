# -*- coding: utf-8 -*-
"""批量跑测试小集（46 张），输出逐图结果与汇总指标。仅依赖标准库。

用法：
    python scripts/batch_analyze.py --limit 5            # mock 模式验证链路
    set USE_MOCK=0
    set DASHSCOPE_API_KEY=sk-xxx
    python scripts/batch_analyze.py --model qwen-vl-max --prompt P2
"""
from __future__ import annotations

import argparse
import base64
import csv
import json
import os
import re
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LABELS = ROOT / "data" / "testset" / "labels.csv"
GT_XLSX = ROOT / "05_测试小集_人工标注表_v3.xlsx"
KEY_FILE = ROOT / "secrets" / "dashscope.txt"


def get_api_key(provider: str = "dashscope") -> str:
    env_name = "ZHIPU_API_KEY" if provider == "zhipu" else "DASHSCOPE_API_KEY"
    key = os.getenv(env_name, "")
    if key:
        return key
    f = KEY_FILE.parent / ("zhipu.txt" if provider == "zhipu" else "dashscope.txt")
    if f.exists():
        return f.read_text(encoding="utf-8").strip()
    return ""

PROMPT_V0 = "请看看这张图，告诉我这株番茄长得怎么样？"
PROMPT_V1 = """你是一位资深农艺师。请按以下步骤思考：1. 观察植株的生长点、叶片和花序；2. 统计可见的花朵与果实数量；3. 判断当前处于哪个生育期；4. 输出 JSON，字段包括 growth_stage、leaf、flower_count、fruit。只输出 JSON。"""
PROMPT_V2 = """你是一位有 20 年经验的设施番茄农艺师。请只根据用户提供的照片输出一个 JSON 对象，不要输出解释或 Markdown 代码块。
硬性规则：
1. 只描述照片中可见的内容；看不清的字段数值填 -1、字符串填 null，并在 unknowns 中说明原因，严禁猜测。
2. growth_stage 只能是："苗期"、"开花期"、"结果期"、"采收期" 之一。
3. 果实只统计清晰可见、横径不小于 2 cm 的果实；幼果与遮挡果不计数。
4. stage_confidence 表示生育期判断把握，0—1。
5. 不得给出农药、肥料的具体用量。
输出结构（字段名必须一致）：
{"growth_stage":"苗期|开花期|结果期|采收期","stage_confidence":0.0,
 "leaf":{"yellowing":"无|轻度|中度|重度","curl":true,"lesions":false,"severity":0},
 "flower_count":0,"fruit":{"count_est":0,"ripening_ratio":0.0},"evidence":["..."],"unknowns":["..."]}"""
PROMPT_V3 = PROMPT_V2 + """

生育期判定补充（红绿混合口径）：
6. 仅当画面中至少存在一整串果实、且该串中“红色或转色”果实占比 ≥ 50%（一串全红也算）时，才记 growth_stage 为“采收期”。
7. 若红果只是零星早熟的 1—2 个、或整串以青果为主（红/转色不足一半），仍记“结果期”。
8. 只有明显红色的果实才算红果；青黄/橙黄为“转色”，不要因为果串发黄就判为采收期。"""
PROMPTS = {"P0": PROMPT_V0, "P1": PROMPT_V1, "P2": PROMPT_V2, "P3": PROMPT_V3}

LEVEL = {"无": 0, "轻度": 1, "中度": 2, "重度": 3}
STAGES = ("苗期", "开花期", "结果期", "采收期")


def data_url(path: str) -> str:
    p = Path(path)
    mime = "image/jpeg" if p.suffix.lower() in (".jpg", ".jpeg") else "image/png"
    return f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()


def extract_json(text: str) -> str:
    s = (text or "").strip()
    if s.startswith("```"):
        s = s.split("\n", 1)[-1]
        if s.rstrip().endswith("```"):
            s = s.rstrip()[:-3]
    a, b = s.find("{"), s.rfind("}")
    return s[a:b + 1] if a != -1 and b != -1 and b > a else s


def call_vlm(image_paths, prompt, model, api_key, base_url) -> tuple[str, int, int]:
    if os.getenv("USE_MOCK", "1") != "0":
        return (json.dumps({"growth_stage": "结果期", "stage_confidence": 0.8,
                            "leaf": {"yellowing": "轻度", "curl": False, "lesions": False, "severity": 1},
                            "flower_count": 2, "fruit": {"count_est": 8, "ripening_ratio": 0.25},
                            "evidence": [], "unknowns": []}, ensure_ascii=False), 0, 0)
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": [
            {"type": "image_url", "image_url": {"url": data_url(p)}} for p in image_paths[:3]
        ] + [{"type": "text", "text": prompt}]}],
        "temperature": 0.1,
    }
    req = urllib.request.Request(
        base_url + "/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    usage = data.get("usage") or {}
    return data["choices"][0]["message"]["content"] or "", usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0)


def parse_phenotype(obj) -> dict:
    def _int(v, default=-1):
        if isinstance(v, bool):
            return default
        if isinstance(v, (int, float)):
            return int(v)
        if isinstance(v, str):
            digits = "".join(ch for ch in v if ch.isdigit())
            return int(digits) if digits else default
        return default

    stage = str(obj.get("growth_stage", "")).strip()
    stage = next((s for s in STAGES if s in stage or stage in s), "") or stage
    leaf = obj.get("leaf") or {}
    yellow = str(leaf.get("yellowing", "")).strip()
    if "轻" in yellow:
        yellow = "轻度"
    elif "重" in yellow:
        yellow = "重度"
    elif "中" in yellow:
        yellow = "中度"
    elif "无" not in yellow and "正常" not in yellow:
        yellow = "无"
    else:
        yellow = "无"
    return {"growth_stage": stage, "yellowing": yellow, "count_est": _int((obj.get("fruit") or {}).get("count_est", -1))}


def load_ground_truth(path: str) -> list[dict]:
    """优先直接读标注表（单一事实源），失败则退回 labels.csv。"""
    p = Path(path)
    if p.suffix.lower() == ".xlsx" and p.exists():
        try:
            from openpyxl import load_workbook

            ws = load_workbook(p, read_only=True, data_only=True)["标注表"]
            items = []
            for row in ws.iter_rows(min_row=3, values_only=True):
                if not row or not row[0]:
                    continue
                image_id, filename = str(row[0]), str(row[1])
                stage, level, fruit = row[2], row[3], row[7]
                items.append({
                    "image_id": image_id,
                    "original": image_id,
                    "path": str(ROOT / "data" / "testset" / filename),
                    "stage": stage,
                    "level": int(level),
                    "fruit_count": int(fruit),
                })
            print(f"已从标注表读取 {len(items)} 条真值：{path}")
            return items
        except Exception as exc:
            print(f"读取标注表失败（{exc}），退回 labels.csv")
    items = list(csv.DictReader(open(path, encoding="utf-8-sig")))
    return items


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", default=str(GT_XLSX), help="真值来源：标注表 xlsx（默认）或 labels.csv")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--model", default=os.getenv("VLM_MODEL", "qwen3.8-flash"))
    ap.add_argument("--prompt", default="P2", choices=["P0", "P1", "P2", "P3"])
    ap.add_argument("--provider", choices=["dashscope", "zhipu"], default="dashscope")
    ap.add_argument("--base-url", default="", help="留空则按 provider 使用默认地址")
    args = ap.parse_args()

    base_url = args.base_url or ("https://open.bigmodel.cn/api/paas/v4" if args.provider == "zhipu"
                                 else "https://dashscope.aliyuncs.com/compatible-mode/v1")

    labels = load_ground_truth(args.gt)
    if args.limit:
        labels = labels[: args.limit]
    mock = os.getenv("USE_MOCK", "1") != "0"
    if mock:
        print("!! USE_MOCK=1：所有图片返回同一份假结果，只能验证链路，不能当实验结果。")

    tag = args.model.replace("/", "_") + "_" + args.prompt
    raw_dir = ROOT / "data" / "testset" / "raw" / tag
    raw_dir.mkdir(parents=True, exist_ok=True)

    rows = []
    for idx, item in enumerate(labels, 1):
        t0 = time.perf_counter()
        raw, tin, tout = call_vlm([item["path"]], PROMPTS[args.prompt], args.model,
                                  get_api_key(args.provider), base_url)
        (raw_dir / f"{item['image_id']}.txt").write_text(raw or "", encoding="utf-8")
        latency = round((time.perf_counter() - t0) * 1000, 1)
        ok, pred, err = False, None, ""
        try:
            pred = parse_phenotype(json.loads(extract_json(raw)))
            ok = True
        except Exception as exc:
            err = str(exc)[:200]
        gt_stage, gt_level, gt_fruit = item["stage"], int(item["level"]), int(item["fruit_count"])
        rows.append({
            "image_id": item["image_id"], "original": item["original"],
            "gt_stage": gt_stage, "pred_stage": pred["growth_stage"] if pred else "",
            "stage_correct": int(bool(pred) and pred["growth_stage"] == gt_stage),
            "gt_level": gt_level, "pred_level": LEVEL.get(pred["yellowing"], "") if pred else "",
            "level_abs_err": abs(LEVEL.get(pred["yellowing"], gt_level) - gt_level) if pred and gt_level >= 0 else "",
            "gt_fruit": gt_fruit, "pred_fruit": pred["count_est"] if pred else "",
            "fruit_abs_err": abs(pred["count_est"] - gt_fruit) if pred and pred["count_est"] >= 0 and gt_fruit >= 0 else "",
            "json_ok": int(ok), "latency_ms": latency,
            "in_tokens": tin, "out_tokens": tout, "error": err,
        })
        print(f"[{idx:02d}/{len(labels)}] {item['image_id']}  GT={gt_stage}/{gt_level}/{gt_fruit}  "
              f"Pred={rows[-1]['pred_stage'] or 'FAIL'}/{rows[-1]['pred_level']}/{rows[-1]['pred_fruit']}  {latency} ms")

    out_dir = ROOT / "data" / "testset"
    out_csv = out_dir / f"results_{tag}.csv"
    with out_csv.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    n = len(rows)
    fruit_errs = [r["fruit_abs_err"] for r in rows if r["fruit_abs_err"] != ""]
    level_errs = [r["level_abs_err"] for r in rows if r["level_abs_err"] != ""]
    stage_ok = {s: [r for r in rows if r["gt_stage"] == s] for s in STAGES}
    summary = {
        "model": args.model, "prompt": args.prompt, "mock": mock, "n": n,
        "json_ok_rate": round(sum(r["json_ok"] for r in rows) / n, 4),
        "stage_accuracy": round(sum(r["stage_correct"] for r in rows) / n, 4),
        "fruit_mae": round(sum(fruit_errs) / len(fruit_errs), 3) if fruit_errs else None,
        "level_mae": round(sum(level_errs) / len(level_errs), 3) if level_errs else None,
        "avg_latency_ms": round(sum(r["latency_ms"] for r in rows) / n, 1),
        "per_stage_accuracy": {s: round(sum(r["stage_correct"] for r in rs) / len(rs), 4) if rs else None
                               for s, rs in stage_ok.items()},
    }
    out_json = out_dir / f"summary_{tag}.json"
    out_json.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n" + json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"\n逐图结果：{out_csv}\n汇总：{out_json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
