# -*- coding: utf-8 -*-
"""演示数据与 DEMO 模式：无 Key/断网也能跑完整流程。"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import db

MOCK_PHENOTYPE = {
    "growth_stage": "结果期",
    "stage_confidence": 0.82,
    "leaf": {"yellowing": "轻度", "curl": True, "lesions": False, "severity": 1},
    "flower_count": 2,
    "fruit": {"count_est": 8, "ripening_ratio": 0.25, "note": "其中 2 个开始转色"},
    "evidence": ["画面中部可见 8 个青果，最大果横径约 4 cm", "左下部两片叶边缘向上卷曲"],
    "unknowns": ["果实横径为目测估计，未使用标尺"],
}

MOCK_PLAN = {
    "summary": "结果期，叶片轻度黄化伴边缘上卷：先稳定水分与夜温，再补钾钙，7 天内以调温、水肥和整枝为主。",
    "tasks": [
        {"day": 1, "action": "上午通风、夜间保温", "material": "", "dose": "", "frequency": "每天",
         "reason": "结果期白天 22—28℃、夜间 13—17℃ 为宜", "citation": "《设施番茄生产技术规程》第 12 页", "risk": "夜间低于 13℃ 易裂果"},
        {"day": 2, "action": "检查土壤墒情并滴灌", "material": "滴灌", "dose": "每亩 8—10 立方米", "frequency": "每 5—7 天一次",
         "reason": "保持土壤相对含水量 60%—70%", "citation": "《设施番茄生产技术规程》第 18 页", "risk": "避免大水漫灌"},
        {"day": 3, "action": "随水追施钾肥", "material": "硫酸钾", "dose": "每亩 8—10 kg", "frequency": "本次一次",
         "reason": "果实膨大期需钾量增加", "citation": "《设施番茄生产技术规程》第 18 页", "risk": "不可与碱性肥料混用"},
        {"day": 4, "action": "摘除第一穗果以下老叶、黄叶", "material": "", "dose": "", "frequency": "一次",
         "reason": "改善通风透光，减少病害", "citation": "《设施番茄生产技术规程》第 20 页", "risk": "阴雨天不宜整枝"},
        {"day": 5, "action": "叶面补钙", "material": "0.3% 氯化钙溶液", "dose": "每亩喷施 30—40 kg 溶液", "frequency": "连喷 2 次，间隔 7 天",
         "reason": "预防脐腐病，增强果实硬度", "citation": "《番茄高产栽培与水肥管理手册》第 19 页", "risk": "高温时段避免喷施"},
        {"day": 6, "action": "巡查叶背与生长点", "material": "", "dose": "", "frequency": "一次",
         "reason": "早期发现粉虱、蚜虫与病斑", "citation": "《设施番茄生产技术规程》第 22 页", "risk": "发现病株及时隔离"},
        {"day": 7, "action": "补拍照片并记录果数、黄化变化", "material": "", "dose": "", "frequency": "一次",
         "reason": "形成下一周期的对比基线", "citation": "", "risk": ""},
    ],
    "disclaimer": "本计划由模型生成，仅供参考；用药用肥请以产品标签和当地农技部门意见为准。",
}


def analyze_demo(image_paths: list[str], history: list[dict]) -> tuple[str, float]:
    return json.dumps(MOCK_PHENOTYPE, ensure_ascii=False), 0.12


def plan_demo(context: dict) -> dict:
    return json.loads(json.dumps(MOCK_PLAN, ensure_ascii=False))


def qa_demo(question: str, docs: list[dict]) -> str:
    if not docs:
        return "知识库无依据，无法回答该问题。请换个与本系统覆盖范围（水肥、温光、整枝、植保）相关的问题。"
    cites = "；".join(f"《{d['title']}》第{d['page']}页" for d in docs[:3])
    return f"根据知识库（{cites}）：番茄按生育期管理温光水肥，具体措施以上述条款为准。演示模式下不展开细节，接入模型后可获得完整回答。"


def seed_demo(db) -> None:
    """重置并注入 3 次演示观测（苗期→开花期→结果期）与一份计划。

    每次点击都会先清空 P01 的观测与计划，保证时间轴始终是干净的 3 周演示档案；
    清空前的真实分析结果如需保留，请先截图/导出。
    """
    db.init_db()
    db.clear_plant("P01")
    img_dir = Path(__file__).resolve().parent / "data" / "images" / "P01"
    img_dir.mkdir(parents=True, exist_ok=True)
    testset = Path(r"D:\deepseek\tomato-thesis-kit\data\testset")
    steps = [
        (1, "IMG-020.jpg", {"growth_stage": "苗期", "stage_confidence": 0.9,
                            "leaf": {"yellowing": "无", "curl": False, "lesions": False, "severity": 0},
                            "flower_count": 0, "fruit": {"count_est": 0, "ripening_ratio": 0.0},
                            "evidence": ["叶片浓绿，株型紧凑"], "unknowns": []},
         {"stage_progress": "首次记录", "leaf_trend": "—", "fruit_delta": 0, "summary": "首次记录，建立基线。"}),
        (3, "IMG-024.jpg", {"growth_stage": "开花期", "stage_confidence": 0.88,
                            "leaf": {"yellowing": "无", "curl": False, "lesions": False, "severity": 0},
                            "flower_count": 6, "fruit": {"count_est": 0, "ripening_ratio": 0.0},
                            "evidence": ["可见 6 朵开放花"], "unknowns": []},
         {"stage_progress": "苗期 → 开花期", "leaf_trend": "持平（无 → 无）", "fruit_delta": 0, "summary": "进入开花期，叶片状态良好。"}),
        (5, "IMG-001.jpg", MOCK_PHENOTYPE,
         {"stage_progress": "开花期 → 结果期", "leaf_trend": "叶片黄化持平（无 → 轻度）", "fruit_delta": 8,
          "summary": "进入结果期，可见果 8 个，下部叶片轻度黄化伴卷曲。"}),
    ]
    for week, src, ph, trend in steps:
        dst = img_dir / f"w{week}_{src}"
        if not dst.exists():
            shutil.copy2(testset / src, dst)
        obs_id = db.add_observation("P01", [str(dst)], ph, "demo", "P3", 0.0, week_index=week, trend=trend)
        if week == 5:
            db.add_plan(obs_id, MOCK_PLAN)
