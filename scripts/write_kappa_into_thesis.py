# -*- coding: utf-8 -*-
"""把双人复标结果写入论文 6.1 与 6.7。"""
from docx import Document
from docx.shared import Pt
from docx.oxml.ns import qn

P = r"D:\deepseek\tomato-thesis-kit\07_毕业论文_完整初稿.docx"
d = Document(P)

def set_run(run, cn="宋体", en="Times New Roman", size=12):
    run.font.name = en
    run.font.size = Pt(size)
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = rPr.makeelement(qn("w:rFonts"), {})
        rPr.append(rFonts)
    rFonts.set(qn("w:eastAsia"), cn)
    rFonts.set(qn("w:ascii"), en)
    rFonts.set(qn("w:hAnsi"), en)


# 1) 6.1 追加复标结果段
anchor = next(p for p in d.paragraphs if "-1 样本在 MAE 计算中剔除" in p.text)
new_text = ("此外，随机抽取 20 张图像由第二位标注人独立复标：生育期一致率为 80.0%，Cohen's Kappa 为 0.669；"
            "叶片黄化一致率 95.0%；可见果数完全一致率 70.0%、±1 容差内 88.2%，标注者间 MAE 为 0.71。"
            "生育期分歧全部集中在结果期/采收期边界（4 张采收期图像被第二标注人判为结果期），"
            "与 6.5 节模型错误模式一致，说明红绿边界本身存在标注模糊性。")
newp = d.add_paragraph()
newp.paragraph_format.first_line_indent = Pt(24)
newp.paragraph_format.line_spacing = 1.5
set_run(newp.add_run(new_text))
anchor._p.addnext(newp._p)

# 2) 6.7 局限 (2) 替换
for para in d.paragraphs:
    if "尚未进行双人一致性检验" in para.text:
        for run in para.runs:
            if "尚未进行双人一致性检验" in run.text:
                run.text = run.text.replace(
                    "（2）标注为单人完成，尚未进行双人一致性检验；",
                    "（2）20 张子集经双人复标，生育期 Kappa 为 0.669，但其余 26 张仍为单人标注；")
        break

d.save(P)
print("saved:", P)
