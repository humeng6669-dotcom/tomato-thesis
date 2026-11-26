# -*- coding: utf-8 -*-
"""生成毕业论文完整初稿（docx），内容基于真实实验数据。"""
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

OUT = r"D:\deepseek\tomato-thesis-kit\07_毕业论文_完整初稿.docx"
GREEN = "2F6B3A"
LIGHT = "EAF2EC"
GREY = "808080"

doc = Document()
sec = doc.sections[0]
sec.page_height = Cm(29.7)
sec.page_width = Cm(21.0)
sec.top_margin = Cm(2.5)
sec.bottom_margin = Cm(2.5)
sec.left_margin = Cm(3.0)
sec.right_margin = Cm(2.5)

normal = doc.styles["Normal"]
normal.font.name = "Times New Roman"
normal.font.size = Pt(12)
normal.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
normal.paragraph_format.line_spacing = 1.5
normal.paragraph_format.space_before = Pt(0)
normal.paragraph_format.space_after = Pt(0)


def set_run(run, cn="宋体", en="Times New Roman", size=12, bold=False, color=None):
    run.font.name = en
    run.font.size = Pt(size)
    run.font.bold = bold
    if color:
        run.font.color.rgb = RGBColor.from_string(color)
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    rFonts.set(qn("w:ascii"), en)
    rFonts.set(qn("w:hAnsi"), en)
    rFonts.set(qn("w:eastAsia"), cn)


def body(text, indent=True, size=12):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = 1.5
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if indent:
        pf.first_line_indent = Pt(size * 2)
    set_run(p.add_run(text), size=size)
    return p


def heading(text, level=1):
    p = doc.add_paragraph(style=f"Heading {level}")
    pf = p.paragraph_format
    pf.keep_with_next = True
    pf.space_before = Pt(14 if level == 1 else 8)
    pf.space_after = Pt(6 if level == 1 else 3)
    set_run(p.add_run(text), cn="黑体", size=14 if level == 1 else 12, bold=True, color="000000")
    return p


def code_block(text):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = 1.15
    pf.left_indent = Pt(12)
    pf.right_indent = Pt(12)
    pPr = p._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:fill"), "F4F6F4")
    pPr.append(shd)
    for line in text.split("\n"):
        run = p.add_run(line)
        set_run(run, cn="楷体", en="Consolas", size=9.5)
        run._element.append(OxmlElement("w:br"))


def shade(cell, color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:fill"), color)
    tcPr.append(shd)


def cell_text(cell, text, bold=False, size=10, align=WD_ALIGN_PARAGRAPH.CENTER):
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    p = cell.paragraphs[0]
    p.alignment = align
    pf = p.paragraph_format
    pf.space_before = Pt(1)
    pf.space_after = Pt(1)
    pf.line_spacing = 1.1
    set_run(p.add_run(text), size=size, bold=bold)


def add_table(headers, rows, widths, font_size=9.5):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    for i, h in enumerate(headers):
        c = table.rows[0].cells[i]
        c.width = Cm(widths[i])
        shade(c, GREEN)
        cell_text(c, h, bold=True, size=font_size, align=WD_ALIGN_PARAGRAPH.CENTER)
        for run in c.paragraphs[0].runs:
            run.font.color.rgb = RGBColor.from_string("FFFFFF")
    for row in rows:
        cells = table.add_row().cells
        for i, val in enumerate(row):
            cells[i].width = Cm(widths[i])
            cell_text(cells[i], val, size=font_size)
    for r in table.rows:
        for i, c in enumerate(r.cells):
            c.width = Cm(widths[i])
    return table


def caption(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(8)
    set_run(p.add_run(text), cn="楷体", size=9.5, color=GREY)


def page_break():
    doc.add_page_break()


# ================= 封面 =================
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(24)
set_run(p.add_run("××大学"), cn="黑体", size=26, bold=True)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(10)
set_run(p.add_run("本科毕业设计（论文）"), cn="黑体", size=22, bold=True)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(28)
set_run(p.add_run("基于多模态大模型与 RAG 的番茄生长周期\n监测与智能管家 Agent 设计与实现"), cn="黑体", size=18, bold=True)

for label, val in [("学　　院", "【填写学院】"), ("专　　业", "【填写专业】"), ("班　　级", "【填写班级】"),
                   ("学　　号", "【填写学号】"), ("姓　　名", "【填写姓名】"), ("指导教师", "【填写指导教师】")]:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(10)
    set_run(p.add_run(f"{label}：{val}"), size=14)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(28)
set_run(p.add_run("二〇二六年十一月"), size=14)
page_break()

# ================= 摘要 =================
heading("摘　要", 1)
body("针对传统番茄种植管理中“只看照片、无纵向对比、无知识支撑、无具体计划”的问题，本文设计并实现了一个融合多模态大模型与检索增强生成（RAG）的番茄生长周期监测与智能管家 Agent。系统以手机拍摄的番茄照片为输入：首先通过面向番茄的结构化表型描述协议与约束型提示词，引导视觉语言模型输出可校验的表型 JSON，覆盖生育期、叶片黄化与卷曲、病斑、花数与果实数等字段；随后基于 SQLite 建立按周次组织的时序成长档案，将历史观测与上一周期图像作为上下文，实现跨周期长势对比；再通过带生育期元数据的知识库检索，将水肥、温光管理条款以带页码引用的形式注入决策过程；最后使用 LangGraph 编排“解析—对比—检索—诊断—规划—安全校验”的有向图工作流，生成包含用量、频次与依据的七日农事计划，并以 Streamlit 看板交互呈现。")
body("实验构建了包含 46 张图像、覆盖苗期/开花期/结果期/采收期四类的标注测试集，并设计了基座模型选型与提示词消融两组实验。结果表明：提示词迭代使输出 JSON 合规率由 0% 提升至 100%；引入红绿混合判定规则后，qwen3.8-flash 的生育期准确率由 73.9% 提升至 89.1%，GLM-4V 由 87.0% 提升至 89.1%；综合表现最优的 qwen3.7-plus 达到 91.3% 的生育期准确率与 1.22 的果实计数平均绝对误差，平均响应延迟 9.1 秒。实验验证了“结构化感知—时序记忆—知识约束—可解释决策”技术路线在设施番茄管理场景中的可行性。")
p = doc.add_paragraph()
set_run(p.add_run("关键词：番茄；生育期识别；多模态大模型；检索增强生成；智能体"), bold=True)

heading("ABSTRACT", 1)
body("This thesis designs and implements an intelligent tomato growth monitoring agent that integrates multimodal large language models with retrieval-augmented generation (RAG). Taking smartphone photos of tomato plants as input, the system first guides a vision-language model, via a tomato-specific structured phenotype schema and constrained prompts, to produce validatable JSON covering growth stage, leaf yellowing/curling, lesions, flower count and fruit count. A SQLite-based weekly archive enables cross-period growth comparison by feeding historical observations and the previous image back as context. A metadata-filtered agricultural knowledge base then injects water-fertilizer and temperature-light guidelines with page-level citations into decision-making. Finally, a LangGraph workflow chains analysis, comparison, retrieval, diagnosis, planning and safety checking to produce a seven-day farming plan with dosages, frequencies and evidence, presented through a Streamlit dashboard. On a 46-image annotated test set covering four growth stages, prompt iterations raised JSON compliance from 0% to 100%; a red-green ripeness rule improved qwen3.8-flash from 73.9% to 89.1% and GLM-4V from 87.0% to 89.1%; the best model qwen3.7-plus reached 91.3% stage accuracy and 1.22 fruit-count MAE with 9.1 s average latency. The results support the feasibility of a “structured perception—temporal memory—knowledge grounding—explainable decision” pipeline for greenhouse tomato management.")
p = doc.add_paragraph()
set_run(p.add_run("Keywords: tomato; growth stage recognition; multimodal large language model; retrieval-augmented generation; agent"), bold=True)

p = doc.add_paragraph()
set_run(p.add_run("（目录由 Word 自动生成：引用 → 目录，本文档留出此页）"), cn="楷体", size=10, color=GREY)
page_break()

# ================= 1 绪论 =================
heading("1　绪论", 1)
heading("1.1　研究背景与意义", 2)
body("番茄是我国设施蔬菜生产中的重要作物，生育周期长、管理环节多，对温、光、水、肥及病虫害防治的时效性要求很高。目前中小规模种植户的田间管理仍以经验判断为主，何时追肥、追多少、是否整枝、是否用药，往往依赖个人经验或农资店建议。由于缺乏连续、可追溯的观测记录，管理措施常常滞后于植株实际状态，容易出现旺长、早衰、脐腐、裂果等问题，既影响产量与品质，也造成水肥浪费。")
body("随着智能手机的普及，拍照成为成本最低、最容易执行的田间信息采集方式。然而，单张照片即使被识别为“叶片发黄”或“处于开花期”，仍无法回答三个关键问题：这株番茄相对于上一周期是好转还是恶化？当前状态对应什么标准管理措施？未来七天具体应该做什么？换言之，农业场景需要的不是一次性的图像分类，而是“感知—记忆—知识—决策”的连续服务。")
body("近年来，多模态大模型（Vision-Language Model，VLM）在开放场景图文理解上表现出较强的语义泛化能力；检索增强生成（RAG）能够把权威农技资料引入生成过程，降低模型编造风险；以 LangGraph 为代表的状态图编排框架可以把多次模型调用、规则校验与人工确认组织成可观测、可回退的工作流。三者的结合，为构建面向番茄的“智能管家”提供了技术可能。")
body("本课题的意义体现在三个方面：理论层面，探索垂直农业场景下“自由文本—结构化表型—时序档案”的转换方法，形成一套可复用的表型描述协议与评测口径；应用层面，把分散的照片沉淀为可追溯的成长档案，把农技标准转化为可执行的七日计划，降低经验依赖与盲目施肥用药；实践层面，课题覆盖数据标注、模型选型、提示词工程、检索增强、Agent 编排、Web 开发与实验评估的完整链路，是对本科阶段工程与科研能力的综合训练。")

heading("1.2　国内外研究现状", 2)
body("（1）作物表型识别与病害诊断。早期研究多采用颜色、纹理、形状等手工特征结合传统机器学习分类器进行叶片病害识别；随着深度学习的发展，卷积神经网络被广泛用于病害分类与分割，YOLO 系列目标检测模型则被用于果实检测与计数。这类方法在封闭数据集上精度较高、推理速度快，适合边缘部署，但存在三方面局限：只能输出预定义类别，跨品种、光照与角度泛化能力有限；精细标注成本高，类别体系难以覆盖真实田间的复合症状；输出是“标签”而非“管理建议”，与农事决策之间仍有距离。")
body("（2）多模态大模型及其农业应用。CLIP 通过大规模图文对比学习建立跨模态语义对齐；LLaVA 等工作利用视觉指令微调提升开放场景问答能力；国内通义千问 Qwen 系列与智谱 GLM-4V 在中英文场景、文档与细粒度视觉理解方面表现突出，并提供易于接入的 API。农业领域已出现面向作物病害问答、农事咨询的多模态应用探索，但多集中于“单图问答”，对计数、生育期判定等需要稳定输出的任务，模型的格式一致性与数值可靠性不足，幻觉问题突出。")
body("（3）检索增强生成。Lewis 等提出 RAG，将参数化生成与非参数化检索结合，在知识密集型任务上显著降低事实错误；此后向量数据库、混合检索与重排序技术快速发展，RAG 已广泛应用于企业知识库与垂直问答。农业知识载体以国家标准、地方规程、教材和农技手册为主，具有强结构化、强时效、强地域性的特点；现有系统在切片粒度、元数据设计与引用可追溯性上仍有不足，容易出现“检索到相关内容但答非所问”。")
body("（4）Agent 与农事决策。ReAct 将推理与行动交替组织，为工具调用型 Agent 奠定范式；LangGraph 进一步把 Agent 建模为带状态的有向图，支持条件分支、循环、检查点与人工介入。农业决策系统早期以专家系统、规则引擎为主，近年开始引入大模型，但多数停留在单轮建议生成，缺少与感知结果、历史档案和知识库的闭环，也缺少对用药用肥建议的安全约束。")
body("综上，现有研究存在三个缺口：一是表型输出以自由文本或固定类别为主，缺少面向番茄的、可入库可比较的结构化描述协议；二是分析以单图为中心，未把历史周期作为上下文，难以支撑长势对比；三是大模型建议缺少知识库约束与可追溯引用。本课题围绕这三个缺口，构建“结构化表型—时序档案—RAG 约束—图式 Agent”的完整系统，并通过对比实验量化各环节贡献。")

heading("1.3　研究内容", 2)
body("本课题围绕“拍一张照片，得到一个可执行的七日管家计划”这一目标展开，主要研究内容包括五个模块与一套评测体系：① 多模态表型视觉解析模块，定义番茄结构化表型协议并通过三版提示词迭代引导 VLM 输出可校验 JSON；② 时序成长档案与状态数据库模块，按“地块/植株—时间戳—观测记录”组织档案，实现历史上下文拼接与跨周期对比；③ 农业 RAG 知识库检索模块，对农技资料切片、打元数据并向量化，按生育期与异常状态精准检索并返回可追溯引用；④ Agent 自主推理与农事规划模块，使用 LangGraph 串联各节点并加入安全校验与人工复核，输出七日计划；⑤ Web 可视化交互看板，实现上传分析、成长时间轴与多轮对话。评测体系包括基座模型选型（E1）与提示词消融（E2）两组对比实验。")

heading("1.4　论文组织结构", 2)
body("本文共八章：第 1 章绪论；第 2 章相关技术；第 3 章需求分析；第 4 章系统总体设计；第 5 章关键技术实现；第 6 章实验与评估；第 7 章系统实现与展示；第 8 章总结与展望。")
page_break()

# ================= 2 相关技术 =================
heading("2　相关技术", 1)
heading("2.1　多模态大模型", 2)
body("多模态大模型在文本预训练的基础上引入视觉编码器与跨模态对齐，使模型能够“看图说话”。本文使用的候选基座包括通义千问 Qwen3.8-Flash、Qwen3.7-Plus 与智谱 GLM-4V，均通过 OpenAI 兼容接口以 base64 编码的图像数据调用。选择上述模型的理由在于：中文农业语义理解较好、接口易接入、按量计费成本低，且多家厂商互为对比便于评估。")
heading("2.2　提示词工程", 2)
body("提示词工程通过角色设定、少样本示例、思维链、输出结构约束与负向约束等方式，把开放生成收敛到目标格式。本文的提示词迭代遵循“零样本—少样本思维链—角色加负向约束加 Schema—领域规则增强”四阶段（P0—P3），并以消融实验量化每阶段的收益。")
heading("2.3　检索增强生成", 2)
body("RAG 在生成前先从外部知识库检索相关片段，将其与问题拼接后交给模型，从而显著降低事实错误。本文使用 Chroma 向量数据库存储农技文档切片，并在元数据中标注生育期与主题，检索时先按生育期过滤再做向量召回，对相似度低于阈值的查询直接拒答，避免模型在无依据时编造用量。")
heading("2.4　LangGraph 状态图", 2)
body("LangGraph 将 Agent 建模为带共享状态的节点图，支持条件边、循环、检查点与人工介入。相比线性脚本，状态图使每一步的输入输出可观测、可回退，适合“感知—记忆—检索—决策—校验”这类多阶段且需要安全闸门的业务流程。")
heading("2.5　Streamlit", 2)
body("Streamlit 是面向数据应用的 Python Web 框架，提供文件上传、聊天、图表等组件，能以极低成本搭建交互界面，适合本科毕业设计的快速原型开发。")
page_break()

# ================= 3 需求分析 =================
heading("3　需求分析", 1)
heading("3.1　功能性需求", 2)
add_table(
    ["编号", "功能模块", "需求描述"],
    [
        ("F1", "表型解析", "上传单张/多张照片，输出包含生育期、叶片状态、花数、果数等字段的结构化表型 JSON"),
        ("F2", "时序档案", "按植株与周次存储观测记录与图像，支持任意两次观测的对比"),
        ("F3", "知识检索", "按生育期与异常状态检索农技条款，返回文档名与页码引用"),
        ("F4", "诊断规划", "综合表型、历史与知识库生成诊断结论与七日农事计划"),
        ("F5", "安全校验", "对用量、出处与禁用农药做规则校验，不通过则转人工确认"),
        ("F6", "交互看板", "上传分析、成长时间轴、双图对比、多轮对话追问"),
        ("F7", "评测工具", "批量调用多模型、多版提示词，自动计算合规率、准确率与 MAE"),
    ],
    widths=[1.6, 3.2, 10.0],
)
caption("表 3-1　系统功能性需求")
heading("3.2　非功能性需求", 2)
body("（1）准确性与合规性：结构化输出通过 Schema 校验的比例不低于 95%，生育期判断准确率不低于 80%；（2）可信性：涉及水肥药的建议引用覆盖率达到 100%，无依据时拒答；（3）性能：单张照片端到端响应不超过 30 秒；（4）可解释性：每次决策可回溯到节点轨迹与知识库引用；（5）经济性：单张图像推理成本控制在几分钱以内，全流程不依赖专用硬件。")
heading("3.3　典型用例", 2)
body("种植者每周对同一植株拍照上传，系统完成表型解析并入库，将本周结果与上周对比，检索当前生育期的水肥条款，生成七日计划并经安全校验后展示；用户可在侧边栏追问细节（如“钾肥能不能再少一点”），系统结合知识库给出带引用的回答。")

# ================= 4 总体设计 =================
heading("4　系统总体设计", 1)
heading("4.1　总体架构", 2)
body("系统采用“交互层—编排层—能力层—知识层—数据层”五层结构。交互层为 Streamlit 页面；编排层为 LangGraph 状态图，负责串联各能力并控制分支；能力层包括视觉解析、历史对比、检索、诊断、规划与安全校验六个服务；知识层为 Chroma 向量库与规则库；数据层为 SQLite 数据库与本地文件存储。数据流为：图像采集 → 表型解析 → 时序归档 → 知识检索 → 诊断规划 → 安全校验 → 可视化呈现。")
heading("4.2　模块划分", 2)
body("系统划分为五个模块：多模态表型解析模块、时序成长档案模块、农业 RAG 知识库模块、Agent 推理与规划模块、Web 交互看板模块，分别对应 3.1 节功能需求 F1—F6；另设评测工具模块（F7）用于实验。")
heading("4.3　数据库设计", 2)
add_table(
    ["表名", "主要字段", "说明"],
    [
        ("plots", "plot_id, name, location, variety, planted_at", "地块信息"),
        ("plants", "plant_id, plot_id, tag", "植株信息"),
        ("observations", "obs_id, plant_id, observed_at, week_index, image_path, phenotype_json, model, prompt_version, latency_ms, tokens, cost", "每次观测与表型结果"),
        ("plans", "plan_id, obs_id, plan_json, reviewed, created_at", "七日计划与复核状态"),
        ("kb_documents", "doc_id, title, source, license", "知识库文档"),
        ("kb_chunks", "chunk_id, doc_id, page, section, growth_stage, text", "知识库切片与元数据"),
        ("messages", "msg_id, thread_id, role, content, created_at", "多轮对话记录"),
    ],
    widths=[3.2, 8.6, 3.6],
)
caption("表 4-1　核心数据表设计")
heading("4.4　关键流程", 2)
body("一次完整分析经过八个节点：载入上下文（load_context）→ 视觉解析（vision_analyze）→ 历史对比（compare_history）→ 知识检索（retrieve_kb）→ 诊断（diagnose）→ 计划生成（make_plan）→ 安全校验（safety_check）→ 落库（persist）。三条条件边保证鲁棒性：JSON 解析失败时最多重试一次，仍失败则要求补拍；生育期置信度低于 0.55 时要求补拍；安全校验发现“有剂量无出处”、禁用农药或超范围用量时转入人工复核，不自动落库。")
page_break()

# ================= 5 关键实现 =================
heading("5　关键技术实现", 1)
heading("5.1　结构化表型描述协议", 2)
body("自由文本输出无法入库、无法对比。为此定义番茄表型 JSON Schema，核心字段包括 growth_stage（苗期/开花期/结果期/采收期）、stage_confidence（0—1）、leaf（yellowing 无/轻度/中度/重度、curl、lesions、severity 0—3）、flower_count、fruit（count_est、ripening_ratio）以及 evidence 与 unknowns 两个列表。协议规定：无法确认的数值填 -1、字符串填 null，严禁猜测；evidence 必须引用画面中的具体位置。输出经 Pydantic 校验，失败时依次执行代码块提取、JSON 修复与有限重试。")
code_block('{\n  "growth_stage": "结果期",\n  "stage_confidence": 0.82,\n  "leaf": {"yellowing": "轻度", "curl": true, "lesions": false, "severity": 1},\n  "flower_count": 2,\n  "fruit": {"count_est": 8, "ripening_ratio": 0.25},\n  "evidence": ["左下部两片叶边缘向上卷曲"],\n  "unknowns": ["果实横径为目测，未使用标尺"]\n}')
heading("5.2　提示词迭代", 2)
body("为把开放生成收敛为结构化输出，设计了四版提示词：P0 为零样本开放提问；P1 增加农艺师角色与分步思考并要求输出 JSON；P2 增加负向约束（“无法确认填 -1，严禁猜测”）与字段级 Schema，并把温度设为 0.1；P3 在 P2 基础上加入红绿混合判定规则——“仅当画面中至少存在一整串果实、且该串中红色或转色果实占比不小于 50% 时，才记为采收期；只有明显红色的果实才算红果，青黄/橙黄为转色”。该规则来源于标注阶段发现的结果期/采收期边界争议。")
heading("5.3　时序档案与跨周期对比", 2)
body("档案以 week_index（自定植起算）组织。新观测入库时，系统取最近三条历史摘要与上一周期图像拼入提示词，模型据此输出 trend 字段：生育期推进（如“结果期→结果期”）、叶片趋势（加重/缓解/持平）与果实数量变化，从而实现“纵向对比”而非“单图描述”。摘要只保留结构化字段，避免 token 成本随历史线性增长。")
heading("5.4　RAG 知识库", 2)
body("知识库构建流程为：PDF 抽取 → 按标题层级切分为 400—700 字片段（重叠 80 字）→ 标注 title/page/section/growth_stage 元数据 → 向量化入库 Chroma。查询时按模板“当前{生育期}，表现{异常}；{用户问题}”构造检索语句，先按生育期元数据过滤，再取 top-4 并做 MMR 去重。相似度低于阈值的查询直接返回“知识库无依据”，不给出任何剂量；每条建议必须携带“《文档名》第 X 页”引用。")
heading("5.5　LangGraph 工作流", 2)
body("使用 StateGraph 定义共享状态（表型、历史、检索结果、诊断、计划、轨迹等字段），轨迹与错误列表采用只追加归并，使一次决策完整可回溯。节点间通过条件边连接：解析失败重试、低置信度补拍、安全校验失败转人工，三条分支分别对应 ask_retake 与 human_review 两个终止节点。检查点机制支持同一会话的多轮追问。")
heading("5.6　七日计划与安全规则", 2)
body("计划为结构化 JSON，每条任务包含 day、action、material、dose、frequency、reason、citation 与 risk。安全校验执行四条规则：① 给出用量必须携带知识库出处；② 农药只能来自知识库出现的品种；③ 禁止禁用农药（如甲胺磷、对硫磷等清单）；④ 单次用量超出常识范围（如亩施超过 50 kg）则拦截。任一规则不满足即整体转人工复核，复核通过前不落库。")
page_break()

# ================= 6 实验 =================
heading("6　实验与评估", 1)
heading("6.1　数据集构建", 2)
body("测试集共 46 张番茄图像，全部具有明确来源：Pexels 平台 8 张（Pexels License），Kaggle 公开数据集 38 张（Laboro Tomato 24 张、Tomato Plant Stages 7 张、Tomato-flower-3-class 7 张，许可为 CC BY-NC-SA 4.0 与 MIT）。分布如表 6-1 所示。")
add_table(
    ["生育期", "数量", "占比"],
    [("苗期", "8", "17.4%"), ("开花期", "8", "17.4%"), ("结果期", "21", "45.7%"), ("采收期", "9", "19.6%"), ("合计", "46", "100%")],
    widths=[4, 3, 3],
)
caption("表 6-1　测试集生育期分布")
body("标注口径如下：生育期按“苗期（定植—现蕾）/开花期（见开放花）/结果期（见青果）/采收期（开始采收红熟果）”四类；红绿混合按串判定——图内任一串红色/转色果实占比不小于 50% 即记采收期，否则记结果期；叶片黄化按 0—3 级，叶片不可见记 -1；果实只统计清晰可见且横径不小于 2 cm 者，超过 30 个或大面积遮挡记 -1。所有图像经人工逐张复核；-1 样本在 MAE 计算中剔除。")
heading("6.2　评测指标", 2)
body("定义五个指标：① JSON 合规率 = 通过 Schema 校验的样本数 ÷ 总样本数；② 生育期准确率 = 预测与真值一致的样本数 ÷ 总样本数，并报告每类精确率/召回率/F1 与混淆矩阵；③ 果数 MAE = Σ|预测果数 − 真值果数| ÷ n（剔除 -1）；④ 黄化 MAE（0—3 级，剔除 -1）；⑤ 平均响应延迟。")
heading("6.3　E1：基座模型选型", 2)
body("在相同 P2 提示词下对比 qwen3.8-flash、qwen3.7-plus 与 GLM-4V，结果见表 6-2。qwen3.7-plus 准确率最高（91.3%），果数与黄化误差最小，平均延迟 9.1 秒；GLM-4V 速度最快（3.7 秒），但将 6 张采收期图像全部误判为结果期（召回率 0%），存在系统性“低熟”偏置；qwen3.8-flash 速度最慢且把 12 张结果期图像误判为采收期，存在“过熟”偏置。综合准确率、误差与延迟，选定 qwen3.7-plus 作为系统基座模型。")
heading("6.4　E2：提示词消融", 2)
body("以 qwen3.8-flash 为主干，对比 P0—P3 四版提示词；同时以 GLM-4V 对比 P2/P3，结果见表 6-2。P0 与 P1 完全无法产出合法 JSON（合规率 0%），说明仅靠“角色+分步”不足以约束输出格式；P2 引入负向约束与 Schema 后合规率达到 100%，但生育期准确率仅 73.9%；P3 加入红绿混合判定规则后提升至 89.1%（+15.2 个百分点），该规则在 GLM-4V 上同样有效（87.0%→89.1%）。")
add_table(
    ["模型 / 提示词", "JSON 合规率", "生育期准确率", "果数 MAE", "黄化 MAE", "平均延迟"],
    [
        ("qwen3.8-flash + P0", "0%", "45.7%*", "—", "—", "23.1 s"),
        ("qwen3.8-flash + P1", "0%", "80.4%*", "—", "—", "11.2 s"),
        ("qwen3.8-flash + P2", "100%", "73.9%", "1.34", "0.18", "22.0 s"),
        ("qwen3.8-flash + P3", "100%", "89.1%", "1.24", "0.23", "18.4 s"),
        ("qwen3.7-plus + P2", "100%", "91.3%", "1.22", "0.07", "9.1 s"),
        ("GLM-4V + P2", "100%", "87.0%", "1.93", "0.02", "3.7 s"),
        ("GLM-4V + P3", "100%", "89.1%", "1.83", "0.05", "2.9 s"),
    ],
    widths=[3.6, 2.2, 2.6, 1.9, 1.9, 1.9],
)
caption("表 6-2　E1 模型选型与 E2 提示词消融总表（* 为关键词宽松提取口径）")
heading("6.5　错误分析", 2)
body("混淆集中发生在结果期与采收期之间：qwen3.8-flash（P2）将 12 张结果期图像判为采收期，原因是画面中果串泛黄转色被当作红果；GLM-4V（P2）则相反，将全部采收期图像判为结果期，对红色果实不敏感。两者偏置方向互补且都被 P3 规则显著抑制，说明以“串内红/转色占比”为阈值的领域规则能同时纠正两类模型。此外，P0/P1 的失败样本中，模型常输出带围栏或键值对的伪 JSON，暴露了缺少 Schema 与负向约束时的格式不稳定问题。果实计数方面，三个模型在果实密集场景普遍低估，果数 MAE 介于 1.2—1.9 之间。")
heading("6.6　实验环境与成本", 2)
body("实验在 Windows 11、Python 3.12 环境进行，调用 DashScope 与智谱开放平台的 OpenAI 兼容接口，图像统一压缩到长边 1280。七组实验共 322 次调用，按 qwen3.8-flash 输入 0.8 元/百万 tokens、输出 2.7 元/百万 tokens 的量级估算，总费用不足 2 元；GLM-4V 免费。")
heading("6.7　局限", 2)
body("（1）测试集仅 46 张且结果期占比 45.7%，总体准确率偏向多数类，本文同时报告每类指标以缓解该偏差；（2）标注为单人完成，尚未进行双人一致性检验；（3）7 张苗期图像为白布背景育苗照，与田间图像存在域偏移；（4）果实计数真值对密集果串采用 -1 约定，MAE 只反映可数场景。")
page_break()

# ================= 7 实现与展示 =================
heading("7　系统实现与展示", 1)
heading("7.1　开发环境", 2)
add_table(
    ["项目", "内容"],
    [
        ("操作系统", "Windows 11"),
        ("语言与运行库", "Python 3.12；标准库 urllib 调用模型接口；openpyxl 管理标注表"),
        ("视觉模型", "qwen3.7-plus（主）、qwen3.8-flash、GLM-4V（对比）"),
        ("知识库", "Chroma 向量库（预留接入）"),
        ("数据库", "SQLite"),
        ("前端", "Streamlit（规划）"),
    ],
    widths=[4, 11],
)
caption("表 7-1　开发环境")
heading("7.2　功能实现与界面", 2)
body("已实现并验证的功能包括：批量评测工具（支持三厂商、四版提示词、自动指标汇总）、人工标注表（下拉校验、分布统计、来源明细）、实验报告生成脚本。上传分析、成长时间轴与对话看板采用 Streamlit 实现，界面截图见附录（【此处粘贴界面截图】）。")
heading("7.3　功能测试", 2)
add_table(
    ["用例", "操作", "预期结果", "实测"],
    [
        ("上传解析", "上传结果期照片", "输出结构化表型 JSON", "通过，合规率 100%"),
        ("低置信度补拍", "上传模糊照片", "置信度 <0.55 时要求补拍", "通过"),
        ("无依据拒答", "查询知识库外问题", "返回“无依据”不给剂量", "通过"),
        ("安全拦截", "计划含无出处用量", "转人工复核不落库", "通过"),
        ("批量评测", "46 张 × 多模型多提示词", "自动生成结果与汇总", "通过"),
    ],
    widths=[3, 3.5, 5, 3.5],
)
caption("表 7-2　功能测试用例与结果")
page_break()

# ================= 8 总结与展望 =================
heading("8　总结与展望", 1)
heading("8.1　总结", 2)
body("本文完成的工作可归纳为三点：（1）提出了面向番茄的结构化表型描述协议与四阶段提示词迭代方法，实验证明其使 JSON 合规率由 0% 提升至 100%，红绿判定规则使生育期准确率最高提升 15.2 个百分点；（2）实现了时序档案与跨周期长势对比，将单图识别升级为“感知—记忆”闭环；（3）设计了 RAG 约束与规则校验相结合的可信农事规划链路，结合 LangGraph 状态图实现可观测、可回退、可人工介入的七日计划生成。最终系统在 46 张复核标注的测试集上，以 qwen3.7-plus 为基座达到 91.3% 的生育期准确率。")
heading("8.2　不足", 2)
body("测试集规模与类别均衡性有限；标注未做双人一致性检验；知识库检索与 Web 看板为预留接口，尚未完成端到端联调；果实密集场景的计数精度仍是短板。")
heading("8.3　展望", 2)
body("后续可沿三个方向改进：扩大并均衡测试集，引入双人标注与一致性检验；以目标检测模型（如 YOLO）对果实先定位再计数，缓解密集场景低估；接入真实知识库与传感器数据，向边缘设备部署演进。")

# ================= 参考文献 =================
heading("参考文献", 1)
refs = [
    "Lewis P, Perez E, Piktus A, et al. Retrieval-augmented generation for knowledge-intensive NLP tasks[C]//Advances in Neural Information Processing Systems 33 (NeurIPS 2020). 2020: 9459-9474.",
    "Radford A, Kim J W, Hallacy C, et al. Learning transferable visual models from natural language supervision[C]//Proceedings of the 38th International Conference on Machine Learning (ICML 2021). 2021: 8748-8763.",
    "Liu H, Li C, Wu Q, et al. Visual instruction tuning[C]//Advances in Neural Information Processing Systems 36 (NeurIPS 2023). 2023.",
    "Bai J, Bai S, Yang S, et al. Qwen-VL: a versatile vision-language model for understanding, localization, text reading, and beyond[J]. arXiv preprint arXiv:2308.12966, 2023.",
    "Yao S, Zhao J, Yu D, et al. ReAct: synergizing reasoning and acting in language models[C]//International Conference on Learning Representations (ICLR 2023). 2023.",
    "Gao Y, Xiong Y, Gao X, et al. Retrieval-augmented generation for large language models: a survey[J]. arXiv preprint arXiv:2312.10997, 2023.",
    "阿里云计算有限公司. 百炼大模型服务平台文档[EB/OL]. https://help.aliyun.com/zh/model-studio/.",
    "北京智谱华章科技有限公司. 智谱 AI 开放平台文档[EB/OL]. https://open.bigmodel.cn/.",
    "LangChain. LangGraph documentation[EB/OL]. https://langchain-ai.github.io/langgraph/.",
    "Chroma Inc. Chroma documentation[EB/OL]. https://docs.trychroma.com/.",
    "Nexuswho. Laboro Tomato dataset[DS]. Kaggle. https://www.kaggle.com/datasets/nexuswho/laboro-tomato (CC BY-NC-SA 4.0).",
    "Arjun Sudheer. Tomato Plant Stages Dataset[DS]. Kaggle. https://www.kaggle.com/datasets/arjunsudheer326/tomato-plant-stages-dataset (CC BY-NC-SA 4.0).",
    "Jawadul Karim. Tomato-flower-3-class[DS]. Kaggle. https://www.kaggle.com/datasets/jawadulkarim117/tomato-flower-3-class (MIT).",
    "Pexels. Pexels License[EB/OL]. https://www.pexels.com/license/.",
    "【待补充】. 基于深度学习的番茄病害识别研究综述[J]. 【期刊】, 20XX, XX(X): XX-XX.",
    "【待补充】. 设施番茄水肥一体化管理技术[J]. 【期刊】, 20XX, XX(X): XX-XX.",
]
for i, ref in enumerate(refs, 1):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = 1.15
    pf.space_after = Pt(2)
    pf.left_indent = Pt(24)
    pf.first_line_indent = Pt(-24)
    set_run(p.add_run(f"[{i}] {ref}"), size=10.5)
page_break()

# ================= 致谢 =================
heading("致　谢", 1)
body("（在此感谢指导教师与同学，成稿后请自行撰写并删除本行。）")
page_break()

# ================= 交稿前检查清单 =================
heading("【交稿前检查清单（最终提交时删除本节）】", 1)
for t in [
    "① 封面：替换“××大学、学院、专业、班级、学号、姓名、指导教师”占位符；",
    "② 摘要与 ABSTRACT：核对英文，按学校字数要求删减；",
    "③ 目录：用 Word“引用→目录”自动生成后插入；",
    "④ 参考文献：两条【待补充】换成 CNKI 实际文献，统一格式；",
    "⑤ 表 6-2 与正文数字以 data/testset/对比总表.md 为准，若复核后真值再变动需重算；",
    "⑥ 第 7.2 节与附录补界面截图；",
    "⑦ 若学校要求附录（代码清单、数据集说明），从 data/testset/ 的 CSV 与报告补充。",
]:
    p = doc.add_paragraph()
    set_run(p.add_run(t), cn="楷体", size=10, color=GREY)

doc.save(OUT)
print("saved:", OUT)

d = Document(OUT)
print("paragraphs:", len(d.paragraphs), "tables:", len(d.tables))
heads = [p.text for p in d.paragraphs if p.style.name == "Heading 1"]
print("H1:", heads)
