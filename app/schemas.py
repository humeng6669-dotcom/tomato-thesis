# -*- coding: utf-8 -*-
"""数据契约：模型输出、知识片段、计划都先过 Pydantic 校验。"""
from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class GrowthStage(str, Enum):
    SEEDLING = "苗期"
    FLOWERING = "开花期"
    FRUITING = "结果期"
    HARVEST = "采收期"


class Leaf(BaseModel):
    model_config = ConfigDict(extra="ignore")

    yellowing: Literal["无", "轻度", "中度", "重度"] = "无"
    curl: bool = False
    lesions: bool = False
    severity: int = Field(0, ge=0, le=3)

    @field_validator("yellowing", mode="before")
    @classmethod
    def _norm(cls, v):
        if v is None:
            return "无"
        s = str(v).strip()
        mapping = {"正常": "无", "健康": "无", "轻微": "轻度", "轻微黄化": "轻度",
                   "明显": "中度", "中度黄化": "中度", "严重": "重度", "严重黄化": "重度", "枯黄": "重度"}
        return mapping.get(s, s if s in ("无", "轻度", "中度", "重度") else "无")


class Fruit(BaseModel):
    model_config = ConfigDict(extra="ignore")

    count_est: int = Field(-1, ge=-1, description="-1 表示无法确认，禁止猜测")
    ripening_ratio: float = Field(0.0, ge=0.0, le=1.0)
    note: str = ""

    @field_validator("count_est", mode="before")
    @classmethod
    def _count(cls, v):
        if v is None:
            return -1
        if isinstance(v, str):
            s = v.strip()
            if s in ("", "-1", "未知", "无法确认", "null", "None"):
                return -1
            digits = "".join(ch for ch in s if ch.isdigit())
            return int(digits) if digits else -1
        return int(v)


class Phenotype(BaseModel):
    model_config = ConfigDict(extra="ignore")

    growth_stage: GrowthStage
    stage_confidence: float = Field(0.0, ge=0.0, le=1.0)
    leaf: Leaf = Field(default_factory=Leaf)
    flower_count: int = Field(0, ge=0)
    fruit: Fruit = Field(default_factory=Fruit)
    evidence: list[str] = Field(default_factory=list)
    unknowns: list[str] = Field(default_factory=list)

    @field_validator("growth_stage", mode="before")
    @classmethod
    def _stage(cls, v):
        s = str(v).strip()
        mapping = {"幼苗期": "苗期", "苗": "苗期", "开花": "开花期", "花期": "开花期",
                   "结果": "结果期", "坐果期": "结果期", "果实膨大期": "结果期", "结果采收期": "结果期",
                   "成熟期": "采收期", "采收": "采收期", "转色期": "结果期"}
        return mapping.get(s, s)


class Trend(BaseModel):
    stage_progress: str = ""
    leaf_trend: str = ""
    fruit_delta: int = 0
    summary: str = ""


class RetrievedDoc(BaseModel):
    doc_id: str
    title: str
    page: int = 0
    section: str = ""
    text: str
    score: float = 0.0
    growth_stage: str = ""


class Task(BaseModel):
    model_config = ConfigDict(extra="ignore")

    day: int = Field(..., ge=1, le=7)
    action: str
    material: str = ""
    dose: str = ""
    frequency: str = ""
    reason: str = ""
    citation: str = ""
    risk: str = ""


class DayPlan(BaseModel):
    model_config = ConfigDict(extra="ignore")

    summary: str = ""
    tasks: list[Task] = Field(default_factory=list)
    disclaimer: str = "本计划由模型生成，仅供参考；用药用肥请以产品标签和当地农技部门意见为准。"


class Diagnosis(BaseModel):
    summary: str = ""
    issues: list[str] = Field(default_factory=list)
    severity: Literal["正常", "关注", "预警"] = "正常"
    basis: list[str] = Field(default_factory=list)
