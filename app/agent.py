# -*- coding: utf-8 -*-
"""Agent 工作流：解析 → 历史对比 → 知识检索 → 诊断 → 计划 → 安全校验 → 落库。

优先用 LangGraph 组装（论文第 5.5 节所述状态图）；未安装时退化为线性执行，
节点与条件分支逻辑完全一致。
"""
from __future__ import annotations

import json
import operator
import re
import warnings
from datetime import datetime
from typing import Annotated, Any, TypedDict

warnings.filterwarnings("ignore")

import db
import demo_data
import llm
import rag
from schemas import DayPlan, Diagnosis, Phenotype, Trend

BANNED = ("甲胺磷", "对硫磷", "甲基对硫磷", "久效磷", "磷胺")


class AgentState(TypedDict, total=False):
    plant_id: str
    image_paths: list[str]
    user_question: str
    history: list[dict]
    phenotype: dict | None
    phenotype_raw: str
    confidence: float
    vision_attempts: int
    vision_error: str
    trend: dict | None
    retrieved: list[dict]
    retrieval_empty: bool
    diagnosis: dict | None
    plan: dict | None
    safety_ok: bool
    safety_issues: list[str]
    needs_review: bool
    reply: str
    obs_id: int
    retake: bool
    model: str
    prompt_version: str
    latency_ms: float
    trace: Annotated[list[dict], operator.add]
    errors: Annotated[list[str], operator.add]


def _trace(node: str, detail: str, status: str = "ok") -> dict:
    return {"node": node, "status": status, "detail": detail,
            "ts": datetime.now().isoformat(timespec="seconds")}


# ---------------- 节点 ----------------
def load_context(state: dict) -> dict:
    h = state.get("history") or []
    return {"trace": [_trace("load_context", f"植株 {state.get('plant_id')}，历史 {len(h)} 条，图片 {len(state.get('image_paths') or [])} 张")]}


def vision_analyze(state: dict) -> dict:
    attempts = state.get("vision_attempts", 0) + 1
    try:
        if llm.demo_mode():
            raw, _ = demo_data.analyze_demo(state.get("image_paths") or [], state.get("history") or [])
        else:
            raw = llm.analyze_images(state.get("image_paths") or [],
                                     history_text=_history_text(state.get("history") or []))
        ph = Phenotype.model_validate_json(llm.extract_json(raw))
    except Exception as exc:
        return {"phenotype": None, "vision_attempts": attempts,
                "vision_error": str(exc)[:300],
                "errors": [f"vision_analyze 第 {attempts} 次失败：{exc}"],
                "trace": [_trace("vision_analyze", f"解析失败（第 {attempts} 次）：{str(exc)[:80]}", "error")]}
    return {
        "phenotype": ph.model_dump(mode="json"),
        "phenotype_raw": raw,
        "confidence": ph.stage_confidence,
        "vision_attempts": attempts,
        "trace": [_trace("vision_analyze",
                         f"{ph.growth_stage.value}，置信度 {ph.stage_confidence:.2f}，"
                         f"果数 {ph.fruit.count_est}，黄化 {ph.leaf.yellowing}")],
    }


def _history_text(history: list[dict]) -> str:
    lines = []
    for item in history[:3]:
        ph = item.get("phenotype", {})
        leaf = ph.get("leaf", {})
        fruit = ph.get("fruit", {})
        lines.append(
            f"- 第{item.get('week_index', '?')}周：{ph.get('growth_stage', '未知')}，"
            f"叶片{leaf.get('yellowing', '未知')}，果数 {fruit.get('count_est', '未知')}，"
            f"成熟度 {fruit.get('ripening_ratio', 0) if isinstance(fruit.get('ripening_ratio'), (int, float)) else 0:.0%}")
    return "\n".join(lines) if lines else "（无历史记录）"


def compare_history(state: dict) -> dict:
    history = state.get("history") or []
    ph = state.get("phenotype") or {}
    if not history:
        trend = Trend(summary="首次记录，暂无历史对比；本次结果将作为下一周期的基线。")
        return {"trend": trend.model_dump(), "trace": [_trace("compare_history", "首次记录")]}
    prev = history[0].get("phenotype", {}) or {}
    prev_stage = prev.get("growth_stage", "未知")
    cur_stage = ph.get("growth_stage", "未知")
    prev_fruit = (prev.get("fruit") or {}).get("count_est", -1)
    cur_fruit = (ph.get("fruit") or {}).get("count_est", -1)
    delta = cur_fruit - prev_fruit if min(prev_fruit, cur_fruit) >= 0 else 0
    order = {"无": 0, "轻度": 1, "中度": 2, "重度": 3}
    prev_y = (prev.get("leaf") or {}).get("yellowing", "无")
    cur_y = (ph.get("leaf") or {}).get("yellowing", "无")
    diff = order.get(cur_y, 0) - order.get(prev_y, 0)
    leaf_trend = "加重" if diff > 0 else "缓解" if diff < 0 else "持平"
    week = history[0].get("week_index", "?")
    trend = Trend(
        stage_progress=f"{prev_stage} → {cur_stage}",
        leaf_trend=f"叶片黄化{leaf_trend}（{prev_y} → {cur_y}）",
        fruit_delta=delta,
        summary=f"距第{week}周：{prev_stage}→{cur_stage}，果数 {prev_fruit}→{cur_fruit}（{delta:+d}），叶片黄化{leaf_trend}。",
    )
    return {"trend": trend.model_dump(), "trace": [_trace("compare_history", trend.summary)]}


def retrieve_kb(state: dict) -> dict:
    ph = state.get("phenotype") or {}
    leaf = ph.get("leaf") or {}
    stage = ph.get("growth_stage", "")
    abnormal = []
    if leaf.get("yellowing") not in (None, "无"):
        abnormal.append(f"叶片{leaf.get('yellowing')}黄化")
    if leaf.get("curl"):
        abnormal.append("叶片卷曲")
    if leaf.get("lesions"):
        abnormal.append("病斑")
    query = f"当前{stage}，" + ("、".join(abnormal) if abnormal else "长势正常") + f"；{state.get('user_question', '')}"
    docs = rag.retrieve(query, stage=stage)
    return {"retrieved": docs, "retrieval_empty": len(docs) == 0,
            "trace": [_trace("retrieve_kb", f"检索到 {len(docs)} 条片段")]}


def diagnose(state: dict) -> dict:
    ph = state.get("phenotype") or {}
    leaf = ph.get("leaf") or {}
    fruit = ph.get("fruit") or {}
    stage = ph.get("growth_stage", "未知")
    issues = []
    if leaf.get("yellowing") in ("中度", "重度"):
        issues.append(f"叶片黄化{leaf.get('yellowing')}，需排查缺素、根系与病害")
    elif leaf.get("yellowing") == "轻度":
        issues.append("叶片轻度黄化，优先检查水肥与下部老叶")
    if leaf.get("curl"):
        issues.append("叶片边缘上卷，优先排查高温、干旱、缺钾")
    if leaf.get("lesions"):
        issues.append("叶片存在病斑，注意通风降湿并隔离病株")
    if fruit.get("count_est", -1) < 0:
        issues.append("果实数量无法确认，建议补拍果实特写")
    if stage == "结果期" and 0 <= fruit.get("count_est", 0) < 5:
        issues.append("结果期可见果数偏少，检查授粉与坐果")
    severity = "预警" if (leaf.get("severity", 0) >= 2 or leaf.get("lesions")) else ("关注" if issues else "正常")
    basis = [f"《{d.get('title')}》第 {d.get('page')} 页" for d in (state.get("retrieved") or [])]
    summary = f"当前处于{stage}；" + ("；".join(issues) if issues else "未见明显异常。")
    d = Diagnosis(summary=summary, issues=issues, severity=severity, basis=basis)
    return {"diagnosis": d.model_dump(),
            "trace": [_trace("diagnose", f"{severity}：{summary[:60]}")]}


def make_plan(state: dict) -> dict:
    context = {
        "phenotype": state.get("phenotype"),
        "trend": state.get("trend"),
        "diagnosis": state.get("diagnosis"),
        "retrieved": state.get("retrieved"),
        "user_question": state.get("user_question"),
    }
    try:
        raw = demo_data.plan_demo(context) if llm.demo_mode() else llm.generate_plan(context)
        plan = DayPlan.model_validate(raw)
    except Exception as exc:
        return {"plan": None, "safety_ok": False, "needs_review": True,
                "errors": [f"make_plan 失败：{exc}"],
                "trace": [_trace("make_plan", f"计划生成失败：{str(exc)[:80]}", "error")]}
    return {"plan": plan.model_dump(mode="json"),
            "trace": [_trace("make_plan", f"生成 {len(plan.tasks)} 条任务")]}


def safety_check(state: dict) -> dict:
    plan_data = state.get("plan")
    if not plan_data:
        return {"safety_ok": False, "safety_issues": ["计划为空，无法校验"],
                "needs_review": True,
                "trace": [_trace("safety_check", "计划为空", "error")]}
    plan = DayPlan.model_validate(plan_data)
    issues = []
    for task in plan.tasks:
        if task.dose and not task.citation:
            issues.append(f"第 {task.day} 天「{task.action}」给出了用量，但缺少知识库出处")
        if task.material and any(name in task.material for name in BANNED):
            issues.append(f"第 {task.day} 天使用了禁用农药：{task.material}")
        kg = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", task.dose or "") if float(x) > 0]
        if kg and "kg" in (task.dose or "").lower() and max(kg) > 50:
            issues.append(f"第 {task.day} 天用量 {task.dose} 超出常规范围，请人工复核")
    ok = not issues
    return {"safety_ok": ok, "safety_issues": issues, "needs_review": not ok,
            "trace": [_trace("safety_check", "通过" if ok else f"{len(issues)} 项待人工确认", "ok" if ok else "warn")]}


def persist(state: dict) -> dict:
    plant_id = state.get("plant_id")
    obs_id = db.add_observation(
        plant_id, state.get("image_paths") or [], state.get("phenotype") or {},
        state.get("model", "qwen3.7-plus"), state.get("prompt_version", "P3"),
        state.get("latency_ms", 0.0), trend=state.get("trend"))
    plan = state.get("plan") or {}
    if plan:
        db.add_plan(obs_id, plan)
    tasks = plan.get("tasks", [])
    cited = sum(1 for t in tasks if t.get("citation"))
    reply = (f"已生成 7 天管家计划：共 {len(tasks)} 条任务，其中 {cited} 条有知识库依据。\n"
             f"诊断：{(state.get('diagnosis') or {}).get('summary', '')}")
    return {"reply": reply, "obs_id": obs_id,
            "trace": [_trace("persist", f"已落库 observation #{obs_id}")]}


def ask_retake(state: dict) -> dict:
    conf = state.get("confidence", 0.0)
    return {"reply": (f"当前照片信息不足，生育期判断置信度仅 {conf:.2f}。"
                      "请补拍：① 植株全景；② 发病叶片正反面特写；③ 果实特写。"
                      "尽量在自然光下拍摄、避免逆光。"),
            "retake": True,
            "trace": [_trace("ask_retake", f"置信度 {conf:.2f}，要求补拍", "warn")]}


def human_review(state: dict) -> dict:
    issues = state.get("safety_issues") or []
    return {"reply": "计划已生成，但以下事项需人工确认，暂不自动落库：\n" + "\n".join(f"- {x}" for x in issues),
            "trace": [_trace("human_review", f"{len(issues)} 项待确认", "warn")]}


# ---------------- 路由 ----------------
def route_after_vision(state: dict) -> str:
    if state.get("phenotype") is None:
        return "retry" if state.get("vision_attempts", 0) < 2 else "retake"
    if state.get("confidence", 0.0) < 0.55:
        return "retake"
    return "continue"


def route_after_safety(state: dict) -> str:
    return "pass" if state.get("safety_ok") else "review"


# ---------------- 执行入口 ----------------
def initial_state(plant_id: str, image_paths: list[str], user_question: str,
                  history: list[dict] | None = None, prompt_version: str = "P3",
                  model: str = "qwen3.7-plus") -> dict:
    return {
        "plant_id": plant_id, "image_paths": image_paths, "user_question": user_question,
        "history": history or [], "phenotype": None, "confidence": 0.0,
        "vision_attempts": 0, "trend": None, "retrieved": [], "retrieval_empty": False,
        "diagnosis": None, "plan": None, "safety_ok": True, "safety_issues": [],
        "needs_review": False, "reply": "", "model": model, "prompt_version": prompt_version,
        "latency_ms": 0.0, "trace": [], "errors": [],
    }


def _run_linear(state: dict) -> dict:
    def merge(state, patch):
        for k, v in patch.items():
            if k in ("trace", "errors"):
                state.setdefault(k, []).extend(v)
            else:
                state[k] = v
        return state

    merge(state, load_context(state))
    merge(state, vision_analyze(state))
    if state["phenotype"] is None:
        if state["vision_attempts"] < 2:
            merge(state, vision_analyze(state))
        else:
            merge(state, ask_retake(state))
            state["retake"] = True
            return state
    if state["confidence"] < 0.55:
        merge(state, ask_retake(state))
        state["retake"] = True
        return state
    merge(state, compare_history(state))
    merge(state, retrieve_kb(state))
    merge(state, diagnose(state))
    merge(state, make_plan(state))
    merge(state, safety_check(state))
    if state["safety_ok"]:
        merge(state, persist(state))
    else:
        merge(state, human_review(state))
        state["needs_review"] = True
    return state


def run_analysis(plant_id: str, image_paths: list[str], user_question: str,
                 history: list[dict] | None = None, prompt_version: str = "P3",
                 model: str = "qwen3.7-plus") -> dict:
    if llm.demo_mode():
        model = "demo"
    state = initial_state(plant_id, image_paths, user_question, history, prompt_version, model)
    try:
        from langgraph.graph import END, StateGraph

        import warnings as _w

        _w.simplefilter("ignore")  # 压制 langchain 的弃用提示

        g = StateGraph(AgentState)
        for name, fn in [("load_context", load_context), ("vision_analyze", vision_analyze),
                         ("compare_history", compare_history), ("retrieve_kb", retrieve_kb),
                         ("diagnose", diagnose), ("make_plan", make_plan),
                         ("safety_check", safety_check), ("persist", persist),
                         ("ask_retake", ask_retake), ("human_review", human_review)]:
            g.add_node(name, fn)
        g.set_entry_point("load_context")
        g.add_edge("load_context", "vision_analyze")
        g.add_conditional_edges("vision_analyze", route_after_vision,
                                {"retry": "vision_analyze", "retake": "ask_retake", "continue": "compare_history"})
        g.add_edge("compare_history", "retrieve_kb")
        g.add_edge("retrieve_kb", "diagnose")
        g.add_edge("diagnose", "make_plan")
        g.add_edge("make_plan", "safety_check")
        g.add_conditional_edges("safety_check", route_after_safety, {"pass": "persist", "review": "human_review"})
        g.add_edge("persist", END)
        g.add_edge("ask_retake", END)
        g.add_edge("human_review", END)
        result = g.compile().invoke(state)
    except Exception:
        result = _run_linear(state)
    if not result.get("retake"):
        result.setdefault("retake", False)
    return result
