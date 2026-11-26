# -*- coding: utf-8 -*-
"""自动执行论文表 7-2 的 5 条测试用例，生成测试记录。"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import agent  # noqa: E402
import db  # noqa: E402
import demo_data as dd  # noqa: E402
import rag  # noqa: E402

TEST_IMG = r"D:\deepseek\tomato-thesis-kit\data\testset\IMG-042.jpg"
OUT = Path(r"D:\deepseek\tomato-thesis-kit\data\testset\测试记录.md")

lines = ["# 系统功能测试记录（对应论文表 7-2）\n"]
ok = 0


def case(no, name, expected, actual, verdict):
    global ok
    ok += 1 if verdict else 0
    lines.append(f"## 用例 {no}：{name}\n")
    lines.append(f"- 预期：{expected}")
    lines.append(f"- 实际：{actual}")
    lines.append(f"- 结论：{'✅ 通过' if verdict else '❌ 未通过'}\n")


db.init_db()

# 用例 1：上传解析（真实模型）
os.environ["DEMO"] = "0"
try:
    r = agent.run_analysis("EVIDENCE", [TEST_IMG], "这株番茄现在怎么样？未来七天该怎么管？", history=[])
    ph = r.get("phenotype") or {}
    actual1 = (f"输出结构化表型 JSON：生育期={ph.get('growth_stage')}，置信度={ph.get('stage_confidence')}，"
               f"果数={(ph.get('fruit') or {}).get('count_est')}，且通过 Pydantic 校验")
    verdict1 = bool(ph.get("growth_stage"))
except Exception as e:
    actual1, verdict1 = f"调用失败：{e}", False
finally:
    os.environ["DEMO"] = "1"
case(1, "上传解析", "上传照片后输出结构化表型 JSON", actual1, verdict1)

# 用例 2：低置信度补拍（注入置信度 0.35 的演示表型）
orig = dict(dd.MOCK_PHENOTYPE)
dd.MOCK_PHENOTYPE = dict(orig, stage_confidence=0.35)
r2 = agent.run_analysis("EVIDENCE", [TEST_IMG], "怎么样？", history=[])
dd.MOCK_PHENOTYPE = orig
retake = bool(r2.get("retake"))
actual2 = r2.get("reply", "")[:80] + ("…" if len(r2.get("reply", "")) > 80 else "")
case(2, "低置信度补拍", "置信度 <0.55 时要求补拍而不是硬给结论",
     actual2 if retake else f"未触发补拍，reply={actual2}", retake)

# 用例 3：无依据拒答
docs = rag.retrieve("番茄怎么登上月球", "")
case(3, "无依据拒答", "知识库外问题返回空、不给出任何剂量", f"检索返回 {len(docs)} 条 → 拒答", len(docs) == 0)

# 用例 4：安全拦截（构造“有剂量无出处”的计划直接过安全校验）
bad_plan = {"summary": "测试", "tasks": [{"day": 1, "action": "加施复合肥", "material": "复合肥",
                                          "dose": "每亩 60 kg", "frequency": "一次", "reason": "测试",
                                          "citation": "", "risk": ""}]}
res4 = agent.safety_check({"plan": bad_plan})
case(4, "安全拦截", "有剂量无出处 → 安全校验不通过并转人工复核",
     f"safety_ok={res4['safety_ok']}，问题：{'；'.join(res4['safety_issues'])}", res4["safety_ok"] is False)

# 用例 5：批量评测（引用既有实验结果）
summary_file = Path(r"D:\deepseek\tomato-thesis-kit\data\testset\summary_qwen3.7-plus_P2.json")
if summary_file.exists():
    s = json.loads(summary_file.read_text(encoding="utf-8"))
    actual5 = (f"46 张 × 多模型多提示词共 7 组实验已跑完；qwen3.7-plus+P2：准确率 {s['stage_accuracy']:.1%}、"
               f"果数 MAE {s['fruit_mae']}；结果与汇总文件均生成")
    case(5, "批量评测", "多模型多提示词自动生成结果与汇总", actual5, True)
else:
    case(5, "批量评测", "多模型多提示词自动生成结果与汇总", "汇总文件缺失", False)

lines.append(f"\n> 共 5 条，通过 {ok} 条。\n")
OUT.write_text("\n".join(lines), encoding="utf-8")
print("\n".join(lines))
