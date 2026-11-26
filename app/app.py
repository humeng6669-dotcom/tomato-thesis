# -*- coding: utf-8 -*-
"""番茄智能管家 Streamlit 应用：拍照分析 / 成长时间轴 / 知识库 / 管家对话。"""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import streamlit as st  # noqa: E402
import pandas as pd  # noqa: E402

import agent  # noqa: E402
import db  # noqa: E402
import demo_data  # noqa: E402
import llm  # noqa: E402
import rag  # noqa: E402

st.set_page_config(page_title="番茄智能管家", page_icon="🍅", layout="wide")
db.init_db()

with st.sidebar:
    st.title("🍅 番茄智能管家")
    has_key = bool(llm.get_api_key("dashscope"))
    mode = st.radio("运行模式", ["DEMO 演示", "真实调用"], index=1 if has_key else 0)
    os.environ["DEMO"] = "1" if mode == "DEMO 演示" else "0"
    if llm.demo_mode():
        st.warning("DEMO 模式：不调用模型，走演示数据")
    else:
        st.success(f"基座模型：{llm.DEFAULT_MODEL}")
    page_map = {"📷 拍照分析": "analyze", "📅 成长时间轴": "timeline", "📚 知识库": "kb", "💬 管家对话": "chat"}
    q = st.query_params.get("page", "")
    page_index = next((i for i, k in enumerate(page_map.values()) if k == q), 0)
    page = st.radio("功能", list(page_map), index=page_index)
    plants = db.ensure_demo_plant()
    plant = st.selectbox("植株", plants)
    if st.button("载入演示数据（重置为 3 周档案）"):
        demo_data.seed_demo(db)
        st.rerun()
    st.caption("数据存于本地 SQLite；知识库 13 条条款，引用带页码。")

STAGE_ICON = {"苗期": "🌱", "开花期": "🌼", "结果期": "🍅", "采收期": "🧺"}

# ---------------- 拍照分析 ----------------
if page == "📷 拍照分析":
    st.header("📷 拍照分析")
    files = st.file_uploader("上传番茄照片（1—3 张，全景/叶片/果实特写）",
                             type=["jpg", "jpeg", "png"], accept_multiple_files=True)
    c1, c2 = st.columns(2)
    question = c1.text_input("补充说明（可选）", value="这株番茄现在怎么样？未来七天该怎么管？")
    prompt_version = c2.selectbox("提示词版本", ["P3（红绿规则增强）", "P2（结构化约束）"], index=0)

    if st.button("开始分析", type="primary", disabled=not files):
        img_dir = ROOT / "data" / "images" / plant
        img_dir.mkdir(parents=True, exist_ok=True)
        saved = []
        for f in files:
            p = img_dir / f"{int(time.time())}_{f.name}"
            p.write_bytes(f.getbuffer())
            saved.append(str(p))
        history = db.get_history(plant, limit=3)
        with st.spinner("解析中（真实模式约 10—30 秒）…"):
            t0 = time.perf_counter()
            result = agent.run_analysis(
                plant, saved, question, history,
                prompt_version=prompt_version.split("（")[0].strip() or "P3")
            elapsed = round((time.perf_counter() - t0) * 1000)

        if result.get("retake"):
            st.warning(result["reply"])
        else:
            if llm.demo_mode():
                st.warning("⚠️ 演示模式：以下结果是固定演示数据，与上传的照片无关。"
                           "要真实识别，请把左侧「运行模式」切到「真实调用」后重新分析。")
            ph = result.get("phenotype") or {}
            leaf = ph.get("leaf") or {}
            fruit = ph.get("fruit") or {}
            m1, m2, m3, m4, m5 = st.columns(5)
            m1.metric("生育期", f"{STAGE_ICON.get(ph.get('growth_stage', ''), '')} {ph.get('growth_stage', '-')}")
            m2.metric("置信度", f"{ph.get('stage_confidence', 0):.0%}")
            m3.metric("叶片黄化", leaf.get("yellowing", "-"))
            m4.metric("可见果数", fruit.get("count_est", "-"))
            m5.metric("花数", ph.get("flower_count", "-"))

            diag = result.get("diagnosis") or {}
            st.info(f"诊断（{diag.get('severity', '-')}）：{diag.get('summary', '')}")

            trend = result.get("trend") or {}
            if trend.get("summary"):
                st.caption(f"📈 历史对比：{trend['summary']}")

            plan = result.get("plan") or {}
            st.subheader(f"📋 七日管家计划 · {plan.get('summary', '')}")
            for t in plan.get("tasks", []):
                with st.container(border=True):
                    st.markdown(f"**第 {t['day']} 天｜{t['action']}**")
                    if t.get("material") or t.get("dose"):
                        st.markdown(f"物料：{t.get('material') or '—'}｜用量：{t.get('dose') or '—'}｜频次：{t.get('frequency') or '—'}")
                    if t.get("reason"):
                        st.caption(f"理由：{t['reason']}")
                    cite = t.get("citation") or "（无出处）"
                    if t.get("citation"):
                        st.markdown(f"📄 依据：{cite}")
                    else:
                        st.markdown("⚠️ 依据：（无出处）")

            if result.get("safety_issues"):
                st.error("安全校验未通过（已转人工复核，未落库）：\n" + "\n".join(f"- {x}" for x in result["safety_issues"]))
            st.caption(plan.get("disclaimer", ""))

            with st.expander(f"运行轨迹（{len(result.get('trace', []))} 步，耗时 {elapsed} ms）"):
                for i, t in enumerate(result.get("trace", []), 1):
                    st.text(f"{i:02d}. [{t['node']}] {t['detail']}")

            with st.expander("结构化表型 JSON"):
                st.json(ph)

# ---------------- 成长时间轴 ----------------
elif page == "📅 成长时间轴":
    st.header("📅 成长时间轴")
    obs = db.list_observations(plant)
    if not obs:
        st.info("暂无记录：先做一次拍照分析，或点左侧「载入演示数据」。")
    else:
        cols = st.columns(len(obs))
        for i, o in enumerate(obs):
            ph = o["phenotype"]
            with cols[i]:
                img = o["image_paths"][0]
                st.image(img, caption=f"第 {o['week_index']} 周")
                st.markdown(f"**{ph.get('growth_stage', '-')}**｜果数 {ph.get('fruit', {}).get('count_est', '-')}")
                if o.get("trend"):
                    st.caption(o["trend"].get("summary", ""))

        df = pd.DataFrame([{
            "week": o["week_index"],
            "果数": (o["phenotype"].get("fruit") or {}).get("count_est", 0) if (o["phenotype"].get("fruit") or {}).get("count_est", -1) >= 0 else 0,
            "黄化等级": (o["phenotype"].get("leaf") or {}).get("severity", 0),
            "花数": o["phenotype"].get("flower_count", 0),
        } for o in obs])
        st.subheader("指标趋势")
        if len(obs) < 2:
            st.info("趋势图需要至少 2 次观测（单点画不出折线）。请点击左侧「载入演示数据」注入 3 周记录，或再做一次拍照分析。")
        else:
            st.line_chart(df.set_index("week"))

        st.subheader("双图对比")
        ids = [f"第{o['week_index']}周" for o in obs]
        c1, c2 = st.columns(2)
        a = c1.selectbox("对比图 A", ids, index=0)
        b = c2.selectbox("对比图 B", ids, index=len(ids) - 1)
        oa = obs[ids.index(a)]
        ob = obs[ids.index(b)]
        col1, col2 = st.columns(2)
        col1.image(oa["image_paths"][0], caption=a)
        col2.image(ob["image_paths"][0], caption=b)
        st.caption("如需渐变对比，可用滑块上下拖动查看（v2 实现 PIL 混合）")

# ---------------- 知识库 ----------------
elif page == "📚 知识库":
    st.header("📚 农业知识库检索")
    c1, c2 = st.columns([3, 1])
    query = c1.text_input("问题", value="结果期叶片卷曲发黄怎么办")
    stage = c2.selectbox("当前生育期", ["结果期", "苗期", "开花期", "采收期", "不限定"])
    if st.button("检索", type="primary"):
        docs = rag.retrieve(query, stage if stage != "不限定" else "")
        if not docs:
            st.warning("知识库无依据 → 已拒答（不会给出任何剂量）。")
        else:
            st.success(f"检索到 {len(docs)} 条条款：")
            for d in docs:
                with st.container(border=True):
                    st.markdown(f"📄 **《{d['title']}》第 {d['page']} 页**（{d['section']}）｜相似度 {d['score']}")
                    st.write(d["text"])
    st.caption("知识库当前内置 13 条条款（温度/水肥/整枝/植保/采收），来源为《设施番茄生产技术规程》与《番茄高产栽培与水肥管理手册》节选，可在 kb/tomato_kb.json 增补。")

# ---------------- 管家对话 ----------------
else:
    st.header("💬 管家对话")
    thread = st.text_input("会话 ID", value="default")
    for m in db.get_messages(thread):
        with st.chat_message(m["role"]):
            st.write(m["content"])
    if q := st.chat_input("问问管家，例如：结果期要不要控氮？"):
        with st.chat_message("user"):
            st.write(q)
        db.add_message(thread, "user", q)
        docs = rag.retrieve(q, "")
        with st.spinner("思考中…"):
            ans = demo_data.qa_demo(q, docs) if llm.demo_mode() else llm.qa(q, docs)
        with st.chat_message("assistant"):
            st.write(ans)
        db.add_message(thread, "assistant", ans)
