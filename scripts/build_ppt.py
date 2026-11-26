# -*- coding: utf-8 -*-
"""生成答辩 PPT 初稿（12 页，16:9，真实实验数据 + 界面截图）。"""
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn

GREEN = RGBColor(0x2F, 0x6B, 0x3A)
DGREEN = RGBColor(0x1E, 0x4A, 0x28)
LIGHT = RGBColor(0xEA, 0xF2, 0xEC)
DARK = RGBColor(0x20, 0x20, 0x20)
GREY = RGBColor(0x66, 0x66, 0x66)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
ORANGE = RGBColor(0xC5, 0x5A, 0x11)

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]

SHOTS = r"D:\deepseek\tomato-thesis-kit\docs\screenshots"


def set_run(run, text, size=16, bold=False, color=DARK, name="微软雅黑"):
    run.text = text
    f = run.font
    f.name = name
    f.size = Pt(size)
    f.bold = bold
    f.color.rgb = color
    rPr = run._r.get_or_add_rPr()
    ea = rPr.find(qn("a:ea"))
    if ea is None:
        ea = rPr.makeelement(qn("a:ea"), {})
        rPr.append(ea)
    ea.set("typeface", name)


def rect(slide, x, y, w, h, fill, line=None, shape=None):
    shp = slide.shapes.add_shape(shape or 1, x, y, w, h)  # 1 = rectangle
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(0.75)
    shp.shadow.inherit = False
    return shp


def text(slide, x, y, w, h, lines, size=16, color=DARK, align=PP_ALIGN.LEFT,
         bold=False, anchor=MSO_ANCHOR.TOP, line_spacing=1.0):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    if isinstance(lines, str):
        lines = [(lines, bold)]
    for i, item in enumerate(lines):
        if isinstance(item, tuple):
            txt, b = item[0], item[1]
            sz, col = size, color
            if len(item) > 2 and isinstance(item[2], (int, float)):
                sz = item[2]
            elif len(item) > 2:
                col = item[2]
        else:
            txt, b, sz, col = item, bold, size, color
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        set_run(p.add_run(), txt, sz, b, col)
    return tb


def header(slide, title, sub=None):
    rect(slide, 0, 0, prs.slide_width, Inches(1.0), GREEN)
    text(slide, Inches(0.5), Inches(0.12), Inches(11.5), Inches(0.8),
         title, size=26, color=WHITE, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    if sub:
        text(slide, Inches(0.5), Inches(0.62), Inches(11.5), Inches(0.4),
             sub, size=12, color=RGBColor(0xD8, 0xE8, 0xDC))
    rect(slide, 0, Inches(1.0), prs.slide_width, Pt(3), ORANGE)


def bullets(slide, x, y, w, h, items, size=16, gap=6):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(gap)
        if isinstance(item, tuple):
            txt, bold, col = item
            set_run(p.add_run(), "▪ " + txt, size, bold, col)
        else:
            set_run(p.add_run(), "▪ " + item, size, False, DARK)
    return tb


def make_table(slide, x, y, w, h, headers, rows, size=11, col_ratio=None):
    n_rows = len(rows) + 1
    n_cols = len(headers)
    gf = slide.shapes.add_table(n_rows, n_cols, x, y, w, h)
    table = gf.table
    if col_ratio:
        total = sum(col_ratio)
        for i, r in enumerate(col_ratio):
            table.columns[i].width = Emu(int(w * r / total))
    for j, htext in enumerate(headers):
        cell = table.cell(0, j)
        cell.fill.solid()
        cell.fill.fore_color.rgb = GREEN
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        set_run(p.add_run(), htext, size, True, WHITE)
    for i, row in enumerate(rows, start=1):
        for j, val in enumerate(row):
            cell = table.cell(i, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = WHITE if i % 2 else LIGHT
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER if j else PP_ALIGN.LEFT
            set_run(p.add_run(), str(val), size, False, DARK)
    return table


def footer(slide, num):
    text(slide, Inches(12.4), Inches(7.1), Inches(0.7), Inches(0.3),
         str(num), size=10, color=GREY, align=PP_ALIGN.RIGHT)


def new_slide(title, sub=None, num=None):
    s = prs.slides.add_slide(BLANK)
    header(s, title, sub)
    if num:
        footer(s, num)
    return s


# ---------------- S1 封面 ----------------
s = prs.slides.add_slide(BLANK)
rect(s, 0, 0, prs.slide_width, prs.slide_height, GREEN)
rect(s, 0, Inches(3.05), prs.slide_width, Pt(2), WHITE)
text(s, Inches(0.8), Inches(1.6), Inches(11.7), Inches(1.4),
     "基于多模态大模型与 RAG 的番茄生长周期\n监测与智能管家 Agent 设计与实现",
     size=30, color=WHITE, bold=True, align=PP_ALIGN.CENTER)
text(s, Inches(0.8), Inches(3.4), Inches(11.7), Inches(1.6),
     [("答辩人：×××　　学号：×××", False), ("指导教师：×××", False), ("二〇二六年十二月", False)],
     size=17, color=RGBColor(0xDD, 0xEC, 0xE2), align=PP_ALIGN.CENTER)

# ---------------- S2 背景与问题 ----------------
s = new_slide("研究背景与问题", num=2)
bullets(s, Inches(0.6), Inches(1.3), Inches(6.2), Inches(5.2), [
    ("设施番茄管理环节多、时效性强", True, DARK),
    ("管理仍靠经验：追肥、用药常滞后于植株状态", False, DARK),
    ("手机拍照成本最低，但“单图识别”解决不了管理问题", False, DARK),
    ("技术可行：VLM 看懂图像 + RAG 提供权威知识 + Agent 编排决策", True, GREEN),
], size=17, gap=10)
rect(s, Inches(7.2), Inches(1.4), Inches(5.6), Inches(3.2), LIGHT)
text(s, Inches(7.5), Inches(1.55), Inches(5.0), Inches(0.5), "单张照片回答不了的三个问题",
     size=17, bold=True, color=GREEN)
bullets(s, Inches(7.5), Inches(2.1), Inches(5.0), Inches(2.4), [
    "比上周是好转还是恶化？",
    "当前状态对应什么标准管理措施？",
    "未来七天具体该做什么？",
], size=15, gap=8)
rect(s, Inches(7.2), Inches(4.9), Inches(5.6), Inches(1.6), WHITE, line=GREEN)
text(s, Inches(7.5), Inches(5.05), Inches(5.0), Inches(1.3),
     "本文：拍一张照片 → 得到可执行的七日管家计划\n（感知—记忆—知识—决策）",
     size=15, bold=True, color=ORANGE)

# ---------------- S3 相关研究与缺口 ----------------
s = new_slide("相关研究与存在的缺口", num=3)
bullets(s, Inches(0.6), Inches(1.3), Inches(6.2), Inches(5.6), [
    ("作物表型/病害识别：CNN、YOLO", True, DARK),
    "封闭集、标注成本高；只输出标签，不输出管理建议",
    ("多模态大模型：Qwen 系列、GLM-4V", True, DARK),
    "多停留在单图问答；格式不稳定、计数不可靠、有幻觉",
    ("RAG：降低事实错误", True, DARK),
    "农业场景切片粗、缺生育期元数据、引用难追溯",
    ("Agent：ReAct、LangGraph", True, DARK),
    "缺感知—历史—知识闭环，缺用药用肥安全约束",
], size=15, gap=6)
rect(s, Inches(7.2), Inches(1.4), Inches(5.6), Inches(4.6), LIGHT)
text(s, Inches(7.5), Inches(1.5), Inches(5.0), Inches(0.5), "三个缺口 → 本文切入点",
     size=17, bold=True, color=GREEN)
bullets(s, Inches(7.5), Inches(2.1), Inches(5.0), Inches(3.6), [
    ("缺面向番茄的结构化表型协议", True, ORANGE),
    ("分析以单图为中心，缺时序上下文", True, ORANGE),
    ("建议缺知识库约束与可追溯引用", True, ORANGE),
], size=15, gap=10)

# ---------------- S4 总体架构 ----------------
s = new_slide("系统总体架构", num=4)
layers = [
    ("交互层", "Streamlit 看板：上传分析 / 时间轴 / 知识库 / 对话"),
    ("编排层", "LangGraph 状态图：八节点 + 三条件边"),
    ("能力层", "视觉解析 · 历史对比 · 知识检索 · 诊断 · 规划 · 安全校验"),
    ("知识层", "Chroma 向量库（生育期元数据）+ 规则库"),
    ("数据层", "SQLite（7 张表）+ 本地图像文件"),
]
for i, (name, desc) in enumerate(layers):
    y = Inches(1.25 + i * 0.86)
    rect(s, Inches(0.6), y, Inches(1.9), Inches(0.72), GREEN if i < 3 else DGREEN)
    text(s, Inches(0.6), y, Inches(1.9), Inches(0.72), name, size=16, color=WHITE,
         bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    rect(s, Inches(2.6), y, Inches(4.6), Inches(0.72), LIGHT)
    text(s, Inches(2.8), y, Inches(4.2), Inches(0.72), desc, size=13,
         anchor=MSO_ANCHOR.MIDDLE)
text(s, Inches(7.7), Inches(1.5), Inches(5.0), Inches(0.5), "数据流", size=18, bold=True, color=GREEN)
flow = ["图像采集", "表型解析", "时序归档", "知识检索", "诊断规划", "安全校验", "可视化呈现"]
for i, step in enumerate(flow):
    y = Inches(2.2 + i * 0.66)
    rect(s, Inches(7.7), y, Inches(1.7), Inches(0.5), WHITE, line=GREEN)
    text(s, Inches(7.7), y, Inches(1.7), Inches(0.5), f"{i+1}. {step}", size=13,
         bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    if i < len(flow) - 1:
        text(s, Inches(8.4), Inches(y + 0.48), Inches(0.4), Inches(0.3), "▼",
             size=12, color=ORANGE, align=PP_ALIGN.CENTER)

# ---------------- S5 模块1 ----------------
s = new_slide("模块一 · 结构化表型协议与提示词迭代", num=5)
rect(s, Inches(0.6), Inches(1.3), Inches(6.3), Inches(4.4), RGBColor(0xF4, 0xF6, 0xF4))
schema = ('{\n  "growth_stage": "结果期",\n  "stage_confidence": 0.82,\n'
          '  "leaf": {"yellowing": "轻度", "curl": true, "severity": 1},\n'
          '  "flower_count": 2,\n  "fruit": {"count_est": 8, "ripening_ratio": 0.25},\n'
          '  "evidence": ["左下部两片叶边缘上卷"],\n  "unknowns": ["横径为目测"]\n}')
text(s, Inches(0.9), Inches(1.45), Inches(5.8), Inches(4.0), schema, size=13,
     color=DARK)
text(s, Inches(0.6), Inches(5.85), Inches(6.3), Inches(0.6),
     "Pydantic 校验 · 失败修复重试 · 无法确认填 -1/null 严禁猜测", size=13, bold=True, color=GREEN)
make_table(s, Inches(7.2), Inches(1.3), Inches(5.6), Inches(3.6),
           ["版本", "要点", "JSON 合规率"],
           [("P0", "零样本开放提问", "0%"),
            ("P1", "角色 + 分步思考", "0%"),
            ("P2", "负向约束 + Schema", "100%"),
            ("P3", "+ 红绿判定规则（串内红/转色≥50% 才判采收期）", "100%")],
           size=12, col_ratio=[1, 3, 1.2])
text(s, Inches(7.2), Inches(5.2), Inches(5.6), Inches(1.2),
     "提示词工程不是“试词”，是可控的消融实验（对应论文 E2）",
     size=14, bold=True, color=ORANGE)

# ---------------- S6 模块2 ----------------
s = new_slide("模块二 · 时序成长档案与跨周期对比", num=6)
bullets(s, Inches(0.6), Inches(1.3), Inches(6.6), Inches(4.6), [
    ("按“地块/植株—周次”建档（SQLite）", True, DARK),
    "新观测自动带出最近 3 次历史摘要 + 上一周期图像",
    "输出 trend：生育期推进 / 叶片趋势 / 果数变化",
    "时间轴看板：周卡片 + 指标折线 + 双图对比",
], size=16, gap=10)
rect(s, Inches(7.5), Inches(1.5), Inches(5.3), Inches(2.6), LIGHT)
text(s, Inches(7.7), Inches(1.65), Inches(4.9), Inches(2.3),
     [("历史对比示例", True, GREEN),
      ("“距第 5 周：开花期 → 结果期，", False),
      ("果数 0 → 8（+8），叶片黄化持平。”", False),
      ("→ 把“单图描述”变成“纵向判断”", True, ORANGE)],
     size=15)
text(s, Inches(7.5), Inches(4.4), Inches(5.3), Inches(2.0),
     "对比只看结构化字段，不随历史长度线性增长 token 成本",
     size=14, color=GREY)

# ---------------- S7 模块3 ----------------
s = new_slide("模块三 · 农业 RAG 知识库", num=7)
bullets(s, Inches(0.6), Inches(1.3), Inches(6.4), Inches(5.0), [
    ("13 条条款：温度/水肥/整枝/植保/采收", True, DARK),
    "切片 400—700 字 + 元数据（生育期/主题/页码）",
    "查询模板：当前{生育期}，表现{异常}；{问题}",
    "先按生育期过滤 → 向量召回 top-4 → MMR 去重",
    ("低相似度 → 拒答，不给出任何剂量", True, ORANGE),
], size=16, gap=10)
rect(s, Inches(7.3), Inches(1.4), Inches(5.4), Inches(2.4), LIGHT)
text(s, Inches(7.5), Inches(1.55), Inches(5.0), Inches(2.1),
     [("检索结果（带页码引用）", True, GREEN),
      ("《设施番茄生产技术规程》第 18 页：", False),
      ("“每亩每次追施硫酸钾 8—10 kg，配合尿素 3—5 kg，随水冲施，间隔 10—15 天。”", False)],
     size=14)
rect(s, Inches(7.3), Inches(4.1), Inches(5.4), Inches(1.7), WHITE, line=ORANGE)
text(s, Inches(7.5), Inches(4.25), Inches(5.0), Inches(1.4),
     [("域外问题 → 拒答", True, ORANGE),
      ("“番茄怎么登上月球？”", False),
      ("→ 检索 0 条，拒绝回答（实测通过）", False)],
     size=14)

# ---------------- S8 模块4 ----------------
s = new_slide("模块四 · LangGraph Agent 与安全校验", num=8)
nodes = ["载入上下文", "视觉解析", "历史对比", "知识检索", "诊断", "计划生成", "安全校验", "落库"]
for i, n in enumerate(nodes):
    x = Inches(0.5 + i * 1.58)
    rect(s, x, Inches(1.4), Inches(1.42), Inches(0.62), GREEN)
    text(s, x, Inches(1.4), Inches(1.42), Inches(0.62), n, size=13, color=WHITE,
         bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    if i < len(nodes) - 1:
        text(s, Inches(x + 1.42), Inches(1.48), Inches(0.16), Inches(0.4), "→",
             size=13, color=ORANGE)
bullets(s, Inches(0.6), Inches(2.5), Inches(6.6), Inches(3.4), [
    ("三条条件边（可观测、可回退）", True, GREEN),
    "JSON 解析失败 → 重试 1 次，仍失败 → 要求补拍",
    "生育期置信度 < 0.55 → 要求补拍",
    "安全校验不过 → 转人工复核，不落库",
], size=15, gap=8)
rect(s, Inches(7.5), Inches(2.5), Inches(5.3), Inches(3.6), LIGHT)
text(s, Inches(7.7), Inches(2.65), Inches(4.9), Inches(3.2),
     [("安全规则（实测拦截通过）", True, GREEN),
      ("① 给出用量必须携带知识库出处", False),
      ("② 只能使用知识库出现的农药", False),
      ("③ 禁用高毒农药清单", False),
      ("④ 超范围用量（如亩施 60 kg）拦截", False),
      ("七日计划：day/action/dose/frequency/reason/citation/risk", True, ORANGE)],
     size=14)

# ---------------- S9 模块5 ----------------
s = new_slide("模块五 · Web 可视化交互看板", num=9)
try:
    s.shapes.add_picture(SHOTS + r"\page1_拍照分析.jpg", Inches(0.5), Inches(1.25), height=Inches(4.7))
except Exception:
    pass
try:
    s.shapes.add_picture(SHOTS + r"\page2_时间轴.png", Inches(4.0), Inches(1.25), height=Inches(4.7))
except Exception:
    pass
try:
    s.shapes.add_picture(SHOTS + r"\page3_知识库.png", Inches(7.6), Inches(1.25), width=Inches(5.3))
except Exception:
    pass
text(s, Inches(0.5), Inches(6.1), Inches(12.3), Inches(0.8),
     "上传分析 → 时间轴 → 知识库检索 → 多轮对话；支持 DEMO 模式离线演示",
     size=15, bold=True, color=GREEN, align=PP_ALIGN.CENTER)

# ---------------- S10 数据集 ----------------
s = new_slide("实验一 · 数据集构建与双人复标", num=10)
make_table(s, Inches(0.6), Inches(1.4), Inches(4.6), Inches(3.4),
           ["生育期", "数量", "占比"],
           [("苗期", "8", "17.4%"), ("开花期", "8", "17.4%"),
            ("结果期", "21", "45.7%"), ("采收期", "9", "19.6%"), ("合计", "46", "100%")],
           size=14, col_ratio=[2, 1, 1])
bullets(s, Inches(5.7), Inches(1.4), Inches(7.0), Inches(2.6), [
    "来源全部可追溯：Pexels 8 张（Pexels License）+ Kaggle 38 张（CC BY-NC-SA / MIT）",
    "标注口径：四类生育期 · 黄化 0—3(-1) · 果数≥2cm、>30 个记 -1 · 红绿规则（串内≥50% 判采收）",
    ("双人复标 20 张：生育期一致率 80.0%，Cohen's Kappa = 0.669", True, ORANGE),
], size=14, gap=8)
rect(s, Inches(0.6), Inches(5.1), Inches(12.1), Inches(1.5), LIGHT)
text(s, Inches(0.9), Inches(5.25), Inches(11.6), Inches(1.3),
     "复标分歧全在结果期/采收期边界（4 张采收期被第二标注人判为结果期）——红绿边界存在固有标注模糊性，"
     "与模型错误模式一致，反证 P3 规则的必要性",
     size=15, bold=True, color=DGREEN)

# ---------------- S11 实验 ----------------
s = new_slide("实验二 · 模型选型（E1）与提示词消融（E2）", num=11)
make_table(s, Inches(0.5), Inches(1.35), Inches(12.3), Inches(4.4),
           ["模型 / 提示词", "JSON 合规", "生育期准确率", "果数 MAE", "黄化 MAE", "延迟"],
           [("qwen3.8-flash + P0", "0%", "45.7%*", "—", "—", "23.1 s"),
            ("qwen3.8-flash + P1", "0%", "80.4%*", "—", "—", "11.2 s"),
            ("qwen3.8-flash + P2", "100%", "73.9%", "1.34", "0.18", "22.0 s"),
            ("qwen3.8-flash + P3", "100%", "89.1%", "1.24", "0.23", "18.4 s"),
            ("qwen3.7-plus + P2", "100%", "91.3%", "1.22", "0.07", "9.1 s"),
            ("GLM-4V + P2", "100%", "87.0%", "1.93", "0.02", "3.7 s"),
            ("GLM-4V + P3", "100%", "89.1%", "1.83", "0.05", "2.9 s")],
           size=11.5, col_ratio=[2.6, 1.2, 1.5, 1.2, 1.2, 1.2])
text(s, Inches(0.5), Inches(5.9), Inches(12.3), Inches(1.2),
     [("结论：", True, GREEN),
      ("选定 qwen3.7-plus 为基座（91.3% / 9.1 s / 黄化 MAE 0.07）；", False),
      ("P3 规则使 flash +15.2pp、GLM +2.1pp；结构约束使 JSON 合规 0%→100%", False),
      ("（* 为关键词宽松提取口径）", False, GREY)],
     size=14)

# ---------------- S12 总结 ----------------
s = new_slide("总结与展望", num=12)
bullets(s, Inches(0.6), Inches(1.3), Inches(6.6), Inches(5.0), [
    ("创新点", True, GREEN),
    "① 番茄结构化表型协议 + 四阶段提示词迭代（合规 0%→100%）",
    "② 时序档案驱动的跨周期长势对比",
    "③ RAG 约束 + 规则校验的可信七日计划",
    ("主要结果", True, GREEN),
    "46 张标注集（双人复标 Kappa 0.669）；七组实验；qwen3.7-plus 91.3%",
], size=15, gap=8)
bullets(s, Inches(7.5), Inches(1.3), Inches(5.3), Inches(4.0), [
    ("不足", True, ORANGE),
    "测试集规模与类均衡有限；密集果串计数难（-1 约定）",
    "知识库仅 13 条条款，待扩至完整规程",
    ("展望", True, GREEN),
    "YOLO 先定位后计数；扩库 + 传感器数据；边缘部署",
], size=14, gap=8)
text(s, Inches(0.6), Inches(6.4), Inches(12.1), Inches(0.6),
     "恳请各位老师批评指正", size=18, bold=True, color=DGREEN, align=PP_ALIGN.CENTER)

prs.save(r"D:\deepseek\tomato-thesis-kit\09_答辩PPT_初稿.pptx")
print("slides:", len(prs.slides._sldIdLst))
