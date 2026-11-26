# -*- coding: utf-8 -*-
"""把 5 条测试用例的真实结果回填进论文表 7-2 的“实测”列。"""
from docx import Document

p = r"D:\deepseek\tomato-thesis-kit\07_毕业论文_完整初稿.docx"
d = Document(p)

evidence = {
    "上传解析": "通过：输出合法 JSON，生育期=采收期、置信度 0.9、果数 7（真实模型）",
    "低置信度补拍": "通过：置信度 0.35 时返回补拍提示，未硬给结论",
    "无依据拒答": "通过：知识库外问题检索 0 条，拒答不给剂量",
    "安全拦截": "通过：拦截“有剂量无出处”与超范围用量，转人工复核",
    "批量评测": "通过：46 张 × 7 组实验，qwen3.7-plus+P2 准确率 91.3%",
}

for table in d.tables:
    header = [c.text.strip() for c in table.rows[0].cells]
    if header == ["用例", "操作", "预期结果", "实测"]:
        for row in table.rows[1:]:
            name = row.cells[0].text.strip()
            if name in evidence:
                cell = row.cells[3]
                for para in cell.paragraphs:
                    for run in para.runs:
                        run.text = ""
                cell.paragraphs[0].add_run(evidence[name])
        print("表 7-2 已更新")
        break

d.save(p)
print("saved:", p)
