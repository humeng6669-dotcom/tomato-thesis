# -*- coding: utf-8 -*-
"""知识库检索：元数据过滤 + 向量/关键词打分 + 低置信度拒答。

向量化走 DashScope /embeddings，向量缓存在 kb/vectors.json；
无 Key 或网络不可用时退化为关键词打分，保证演示可用。
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

KB_PATH = Path(__file__).resolve().parent / "kb" / "tomato_kb.json"
VEC_PATH = Path(__file__).resolve().parent / "kb" / "vectors.json"

THRESHOLD = 0.35

_keywords = {
    "苗期": ["苗", "幼苗", "定植", "徒长"],
    "开花期": ["开花", "花", "授粉", "落花"],
    "结果期": ["结果", "膨大", "青果", "坐果", "脐腐"],
    "采收期": ["采收", "红熟", "转色", "成熟"],
    "温度": ["温度", "温", "℃"],
    "水分": ["水", "灌溉", "滴灌", "含水量"],
    "水肥": ["肥", "钾", "尿素", "追施", "冲施"],
    "植保": ["病", "虫", "农药", "湿度"],
    "整枝": ["整枝", "打杈", "摘叶", "老叶"],
    "光照": ["光照", "光", "补光", "透光"],
}

STOP_CHARS = set("番茄怎么如何什么多少为啥为吗呢的了在是应该要可以做有和与及怎么办请问问题？? ，。！!、")


def load_chunks() -> list[dict[str, Any]]:
    return json.load(open(KB_PATH, encoding="utf-8"))["chunks"]


def _keyword_score(text: str, query: str, stage: str) -> float:
    """关键词降级打分：查询字重合 + 阶段关键词命中；无实质重合直接低分拒答。"""
    q_chars = [ch for ch in query if ch not in STOP_CHARS and ch.strip()]
    char_overlap = sum(1 for ch in q_chars if ch in text) / len(q_chars) if q_chars else 0.0
    q2 = [query[i:i + 2] for i in range(len(query) - 1)]
    q2 = [b for b in q2 if not any(ch in STOP_CHARS for ch in b)]
    bigram_hit = any(b in text for b in q2)
    stage_hits = sum(1 for k in _keywords.get(stage, []) if k in text) if stage else 0
    if (char_overlap >= 0.4 and bigram_hit) or stage_hits >= 1 or (not q_chars and stage):
        return min(0.3 + 0.5 * char_overlap + 0.1 * min(stage_hits, 2), 0.95)
    return 0.05


def _vectors() -> dict[str, list[float]]:
    if VEC_PATH.exists():
        return json.load(open(VEC_PATH, encoding="utf-8"))
    return {}


def _ensure_vectors(chunks: list[dict[str, Any]]) -> dict[str, list[float]]:
    vecs = _vectors()
    missing = [c["id"] for c in chunks if c["id"] not in vecs]
    if missing:
        try:
            from llm import embed

            texts = [next(c["text"] for c in chunks if c["id"] == mid) for mid in missing]
            for mid, vec in zip(missing, embed(texts)):
                vecs[mid] = vec
            VEC_PATH.write_text(json.dumps(vecs), encoding="utf-8")
        except Exception as exc:
            print(f"[rag] 向量化不可用，退化为关键词检索：{exc}")
    return vecs


def _cos(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


def retrieve(query: str, stage: str = "", top_k: int = 4) -> list[dict[str, Any]]:
    chunks = load_chunks()
    candidates = [c for c in chunks if c["growth_stage"] in (stage, "通用")] if stage else chunks
    vecs = _ensure_vectors(chunks)
    use_vec = all(c["id"] in vecs for c in candidates)

    scored = []
    for c in candidates:
        if use_vec:
            score = _cos(vecs[c["id"]], vecs.get(f"q:{query}", _query_vec(query, vecs)))
        else:
            score = _keyword_score(c["text"], query, stage)
        scored.append((score, c))
    scored.sort(key=lambda x: -x[0])
    top = scored[:top_k]
    if not top:
        return []
    # 拒答：向量模式下对短文本余弦做基线修正，无实质相关即返回空
    if use_vec:
        if top[0][0] - 0.45 < 0.12:
            return []
    elif top[0][0] < THRESHOLD:
        return []
    return [{
        "doc_id": c["id"], "title": c["title"], "page": c["page"], "section": c["section"],
        "text": c["text"], "score": round(s, 4), "growth_stage": c["growth_stage"],
    } for s, c in top]


def _query_vec(query: str, vecs: dict[str, list[float]]) -> list[float]:
    try:
        from llm import embed

        v = embed([query])[0]
        vecs[f"q:{query}"] = v
        VEC_PATH.write_text(json.dumps(vecs), encoding="utf-8")
        return v
    except Exception:
        return [0.0] * 1024
