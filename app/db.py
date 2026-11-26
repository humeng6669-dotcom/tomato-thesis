# -*- coding: utf-8 -*-
"""SQLite 数据层：地块、植株、观测、计划、对话。"""
from __future__ import annotations

import json
import sqlite3
import time
from datetime import datetime
from pathlib import Path
from typing import Any

DB_PATH = Path(__file__).resolve().parent / "data" / "tomato.db"

_SCHEMA = """
CREATE TABLE IF NOT EXISTS plots (
    plot_id TEXT PRIMARY KEY,
    name TEXT,
    location TEXT,
    variety TEXT,
    planted_at TEXT
);
CREATE TABLE IF NOT EXISTS plants (
    plant_id TEXT PRIMARY KEY,
    plot_id TEXT,
    tag TEXT
);
CREATE TABLE IF NOT EXISTS observations (
    obs_id INTEGER PRIMARY KEY AUTOINCREMENT,
    plant_id TEXT,
    observed_at TEXT,
    week_index INTEGER,
    image_paths TEXT,
    phenotype_json TEXT,
    model TEXT,
    prompt_version TEXT,
    latency_ms REAL,
    cost REAL,
    trend_json TEXT
);
CREATE TABLE IF NOT EXISTS plans (
    plan_id INTEGER PRIMARY KEY AUTOINCREMENT,
    obs_id INTEGER,
    plan_json TEXT,
    reviewed INTEGER DEFAULT 0,
    created_at TEXT
);
CREATE TABLE IF NOT EXISTS messages (
    msg_id INTEGER PRIMARY KEY AUTOINCREMENT,
    thread_id TEXT,
    role TEXT,
    content TEXT,
    created_at TEXT
);
"""


def _conn() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with _conn() as c:
        c.executescript(_SCHEMA)
        c.execute(
            "INSERT OR IGNORE INTO plots(plot_id, name, location, variety, planted_at) "
            "VALUES ('A1', '一号棚', '校内试验田', '粉果番茄', '2026-09-01')")
        c.execute("INSERT OR IGNORE INTO plants(plant_id, plot_id, tag) VALUES ('P01', 'A1', '1号株')")


def ensure_demo_plant() -> list[str]:
    with _conn() as c:
        rows = c.execute("SELECT plant_id FROM plants").fetchall()
    return [r["plant_id"] for r in rows]


def add_observation(plant_id: str, image_paths: list[str], phenotype: dict,
                    model: str, prompt_version: str, latency_ms: float,
                    week_index: int | None = None, trend: dict | None = None) -> int:
    if week_index is None:
        with _conn() as c:
            row = c.execute(
                "SELECT COALESCE(MAX(week_index), 0) + 1 AS w FROM observations WHERE plant_id=?",
                (plant_id,)).fetchone()
            week_index = row["w"]
    with _conn() as c:
        cur = c.execute(
            "INSERT INTO observations(plant_id, observed_at, week_index, image_paths, "
            "phenotype_json, model, prompt_version, latency_ms, cost, trend_json) "
            "VALUES (?,?,?,?,?,?,?,?,?,?)",
            (plant_id, datetime.now().isoformat(timespec="seconds"), week_index,
             json.dumps(image_paths, ensure_ascii=False),
             json.dumps(phenotype, ensure_ascii=False),
             model, prompt_version, latency_ms, 0.0,
             json.dumps(trend, ensure_ascii=False) if trend else None))
        return cur.lastrowid


def get_history(plant_id: str, limit: int = 3) -> list[dict[str, Any]]:
    with _conn() as c:
        rows = c.execute(
            "SELECT * FROM observations WHERE plant_id=? ORDER BY observed_at DESC LIMIT ?",
            (plant_id, limit)).fetchall()
    out = []
    for r in rows:
        try:
            ph = json.loads(r["phenotype_json"])
        except Exception:
            ph = {}
        out.append({
            "obs_id": r["obs_id"],
            "observed_at": r["observed_at"],
            "week_index": r["week_index"],
            "days_ago": max(0, round((time.time() - datetime.fromisoformat(r["observed_at"]).timestamp()) / 86400)),
            "phenotype": ph,
        })
    return out


def add_plan(obs_id: int, plan: dict) -> int:
    with _conn() as c:
        cur = c.execute(
            "INSERT INTO plans(obs_id, plan_json, reviewed, created_at) VALUES (?,?,0,?)",
            (obs_id, json.dumps(plan, ensure_ascii=False), datetime.now().isoformat(timespec="seconds")))
        return cur.lastrowid


def list_observations(plant_id: str) -> list[dict[str, Any]]:
    with _conn() as c:
        rows = c.execute(
            "SELECT * FROM observations WHERE plant_id=? ORDER BY week_index ASC",
            (plant_id,)).fetchall()
    out = []
    for r in rows:
        try:
            ph = json.loads(r["phenotype_json"])
        except Exception:
            ph = {}
        out.append({
            "obs_id": r["obs_id"],
            "observed_at": r["observed_at"],
            "week_index": r["week_index"],
            "image_paths": json.loads(r["image_paths"]),
            "phenotype": ph,
            "trend": json.loads(r["trend_json"]) if r["trend_json"] else None,
        })
    return out


def latest_plan(obs_id: int) -> dict | None:
    with _conn() as c:
        row = c.execute(
            "SELECT plan_json FROM plans WHERE obs_id=? ORDER BY plan_id DESC LIMIT 1",
            (obs_id,)).fetchone()
    return json.loads(row["plan_json"]) if row else None


def clear_plant(plant_id: str) -> None:
    """删除某植株的全部观测与计划（供演示数据重置）。"""
    with _conn() as c:
        c.execute("DELETE FROM plans WHERE obs_id IN (SELECT obs_id FROM observations WHERE plant_id=?)",
                  (plant_id,))
        c.execute("DELETE FROM observations WHERE plant_id=?", (plant_id,))


def add_message(thread_id: str, role: str, content: str) -> None:
    with _conn() as c:
        c.execute("INSERT INTO messages(thread_id, role, content, created_at) VALUES (?,?,?,?)",
                  (thread_id, role, content, datetime.now().isoformat(timespec="seconds")))


def get_messages(thread_id: str) -> list[dict[str, str]]:
    with _conn() as c:
        rows = c.execute(
            "SELECT role, content FROM messages WHERE thread_id=? ORDER BY msg_id ASC",
            (thread_id,)).fetchall()
    return [{"role": r["role"], "content": r["content"]} for r in rows]
