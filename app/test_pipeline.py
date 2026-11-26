# -*- coding: utf-8 -*-
"""无界面联调：初始化 → 演示数据 → 一次完整分析 → 检索/对话冒烟。"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DEMO", "1")

import agent
import db
import demo_data
import rag

db.init_db()
demo_data.seed_demo(db)

img = Path(r"D:\deepseek\tomato-thesis-kit\data\testset\IMG-001.jpg")
result = agent.run_analysis("P01", [str(img)], "这株番茄现在怎么样？未来七天该怎么管？",
                            history=db.get_history("P01", limit=3))
print("reply:", result.get("reply"))
print("diagnosis:", (result.get("diagnosis") or {}).get("summary"))
print("plan tasks:", len((result.get("plan") or {}).get("tasks", [])))
print("safety:", result.get("safety_ok"), result.get("safety_issues"))
print("trace:", [t["node"] for t in result.get("trace", [])])

docs = rag.retrieve("结果期叶片卷曲发黄怎么办", stage="结果期")
print("rag docs:", [(d["title"], d["page"], d["score"]) for d in docs])
docs2 = rag.retrieve("番茄怎么登上月球", stage="")
print("rag off-domain:", docs2)

obs = db.list_observations("P01")
print("observations:", len(obs), "weeks:", [o["week_index"] for o in obs])
print("OK")
