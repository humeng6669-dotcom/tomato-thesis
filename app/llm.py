# -*- coding: utf-8 -*-
"""模型服务适配层：图像解析、计划生成、文本问答、向量化。

- 默认走阿里云百炼（DashScope）OpenAI 兼容接口，主模型 qwen3.7-plus；
- 也支持智谱（provider=zhipu）做对比；
- DEMO=1 时不调用网络，返回演示数据。
"""
from __future__ import annotations

import base64
import json
import os
from pathlib import Path
from typing import Any

import urllib.request

ROOT = Path(__file__).resolve().parents[1]
SECRETS = ROOT / "secrets"

DEFAULT_MODEL = os.getenv("VLM_MODEL", "qwen3.7-plus")
BASE_URLS = {
    "dashscope": "https://dashscope.aliyuncs.com/compatible-mode/v1",
    "zhipu": "https://open.bigmodel.cn/api/paas/v4",
}


def demo_mode() -> bool:
    return os.getenv("DEMO", "0") == "1"


def get_api_key(provider: str = "dashscope") -> str:
    env_name = "ZHIPU_API_KEY" if provider == "zhipu" else "DASHSCOPE_API_KEY"
    key = os.getenv(env_name, "")
    if key:
        return key
    f = SECRETS / ("zhipu.txt" if provider == "zhipu" else "dashscope.txt")
    if f.exists():
        return f.read_text(encoding="utf-8").strip()
    return ""


def _post(payload: dict, model: str, provider: str, timeout: int = 120) -> dict:
    key = get_api_key(provider)
    if not key:
        raise RuntimeError("未找到 API Key：请把 Key 放入 secrets/ 目录或设置环境变量")
    req = urllib.request.Request(
        BASE_URLS[provider] + "/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def extract_json(text: str) -> str:
    s = (text or "").strip()
    if s.startswith("```"):
        s = s.split("\n", 1)[-1]
        if s.rstrip().endswith("```"):
            s = s.rstrip()[:-3]
    a, b = s.find("{"), s.rfind("}")
    return s[a:b + 1] if a != -1 and b != -1 and b > a else s


def _data_url(path: str) -> str:
    p = Path(path)
    mime = "image/jpeg" if p.suffix.lower() in (".jpg", ".jpeg") else "image/png"
    return f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()


def analyze_images(image_paths: list[str], history_text: str = "",
                   prompt_version: str = "P3") -> str:
    """返回模型原始输出文本。"""
    from prompts import HISTORY_CONTEXT, PROMPT_V2, PROMPT_V3

    prompt = PROMPT_V3 if prompt_version == "P3" else PROMPT_V2
    if history_text:
        prompt += "\n\n" + HISTORY_CONTEXT.format(history=history_text)
    content: list[dict[str, Any]] = [
        {"type": "image_url", "image_url": {"url": _data_url(p)}} for p in image_paths[:3]
    ]
    content.append({"type": "text", "text": prompt})
    resp = _post({
        "model": DEFAULT_MODEL,
        "messages": [{"role": "user", "content": content}],
        "temperature": 0.1,
    }, DEFAULT_MODEL, "dashscope")
    return resp["choices"][0]["message"]["content"] or ""


def generate_plan(context: dict[str, Any]) -> dict[str, Any]:
    from prompts import PLAN_SYSTEM_PROMPT

    user_prompt = (
        f"【表型】{json.dumps(context.get('phenotype'), ensure_ascii=False)}\n"
        f"【历史对比】{json.dumps(context.get('trend'), ensure_ascii=False)}\n"
        f"【知识库片段】{json.dumps(context.get('retrieved'), ensure_ascii=False)}\n"
        f"【用户问题】{context.get('user_question', '')}"
    )
    resp = _post({
        "model": os.getenv("PLAN_MODEL", "qwen-plus"),
        "messages": [
            {"role": "system", "content": PLAN_SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.2,
    }, os.getenv("PLAN_MODEL", "qwen-plus"), "dashscope")
    return json.loads(extract_json(resp["choices"][0]["message"]["content"] or "{}"))


def qa(question: str, docs: list[dict[str, Any]]) -> str:
    from prompts import PROMPT_QA

    kb_text = "\n".join(f"《{d.get('title')}》第{d.get('page')}页：{d.get('text')}" for d in docs)
    resp = _post({
        "model": os.getenv("PLAN_MODEL", "qwen-plus"),
        "messages": [
            {"role": "system", "content": PROMPT_QA},
            {"role": "user", "content": f"【知识库片段】\n{kb_text}\n【问题】{question}"},
        ],
        "temperature": 0.3,
    }, os.getenv("PLAN_MODEL", "qwen-plus"), "dashscope")
    return resp["choices"][0]["message"]["content"] or ""


def embed(texts: list[str]) -> list[list[float]]:
    """DashScope 文本向量化接口（OpenAI 兼容 /embeddings），单批最多 10 条。"""
    key = get_api_key("dashscope")
    out: list[list[float]] = []
    for i in range(0, len(texts), 10):
        batch = texts[i:i + 10]
        req = urllib.request.Request(
            BASE_URLS["dashscope"] + "/embeddings",
            data=json.dumps({"model": os.getenv("EMBED_MODEL", "text-embedding-v4"),
                             "input": batch}).encode("utf-8"),
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        out.extend(item["embedding"] for item in sorted(data["data"], key=lambda x: x["index"]))
    return out
