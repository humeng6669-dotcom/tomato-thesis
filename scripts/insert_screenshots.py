# -*- coding: utf-8 -*-
"""把 4 张界面截图插入论文 7.2 节并加图注。"""
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from PIL import Image

P = r"D:\deepseek\tomato-thesis-kit\07_毕业论文_完整初稿.docx"
SHOTS = [
    ("page1_拍照分析.jpg", "图 7-1　拍照分析界面（上传—解析—诊断—七日计划）"),
    ("page2_时间轴.png", "图 7-2　成长时间轴界面（周次卡片与指标趋势）"),
    ("page3_知识库.png", "图 7-3　知识库检索界面（带页码引用）"),
    ("page4_对话.png", "图 7-4　管家多轮对话界面"),
]

doc = Document(P)

target = None
for para in doc.paragraphs:
    if "界面截图见附录" in para.text:
        target = para
        break
if target is None:
    raise SystemExit("未找到 7.2 节目标段落")

for run in target.runs:
    if "【此处粘贴界面截图】" in run.text:
        run.text = run.text.replace("（【此处粘贴界面截图】）", "").replace(
            "界面截图见附录。", "系统主要界面如图 7-1 至图 7-4 所示。")

def set_cn(run, cn="宋体", size=9.5, color="666666"):
    run.font.size = Pt(size)
    run.font.color.rgb = RGBColor.from_string(color)
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = rPr.makeelement(qn("w:rFonts"), {})
        rPr.append(rFonts)
    rFonts.set(qn("w:eastAsia"), cn)

from docx.oxml import OxmlElement

def insert_after(anchor, item):
    path, caption = item
    with Image.open(rf"D:\deepseek\tomato-thesis-kit\docs\screenshots\{path}") as im:
        w, h = im.size
    width = Cm(8.5) if h > w else Cm(14.0)
    pic_p = doc.add_paragraph()
    pic_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pic_p.paragraph_format.space_before = Pt(6)
    run = pic_p.add_run()
    run.add_picture(rf"D:\deepseek\tomato-thesis-kit\docs\screenshots\{path}", width=width)
    cap_p = doc.add_paragraph()
    cap_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap_p.paragraph_format.space_after = Pt(8)
    set_cn(cap_p.add_run(caption), cn="楷体")
    # 把新段落移动到目标段之后
    target._p.addnext(cap_p._p)
    target._p.addnext(pic_p._p)

for item in reversed(SHOTS):
    insert_after(target, item)

doc.save(P)
print("saved:", P, "images inserted:", len(SHOTS))
