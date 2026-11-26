# 番茄智能管家 · 系统本体

毕业设计系统：**拍照分析 → 时序对比 → 知识检索 → 七日计划** 的可运行版本。

## 快速开始

```powershell
cd D:\deepseek\tomato-thesis-kit\app
powershell -ExecutionPolicy Bypass -File run_app.ps1
```

浏览器打开 **http://localhost:8501**。

## 两种模式

| 模式 | 环境变量 | 行为 |
|---|---|---|
| DEMO（默认） | `DEMO=1`（默认） | 不调模型，全流程用演示数据，断网可演示 |
| 真实 | `DEMO=0` | 调用 qwen3.7-plus 解析与 qwen-plus 生成计划 |

真实模式需要 Key：`secrets\dashscope.txt`（阿里云百炼）已就绪即可。

## 目录

| 文件 | 作用 |
|---|---|
| `app.py` | Streamlit 四页面：拍照分析 / 时间轴 / 知识库 / 对话 |
| `agent.py` | LangGraph 工作流（未装 langgraph 时自动退化为线性执行） |
| `schemas.py` | Pydantic 数据契约（表型 / 计划 / 诊断） |
| `prompts.py` | P2/P3 提示词、历史对比与计划模板 |
| `llm.py` | 百炼/智谱 OpenAI 兼容调用 + 向量化 |
| `rag.py` | 知识库检索：生育期过滤 + 打分 + 低置信度拒答 |
| `kb/tomato_kb.json` | 13 条内置条款（温光水肥/整枝/植保/采收），可增补 |
| `db.py` | SQLite：plots/plants/observations/plans/messages |
| `demo_data.py` | 演示数据与「载入演示数据」种子 |
| `data/tomato.db` | 数据库（首次运行自动创建） |

## 验证

```powershell
$env:DEMO = "1"
& .\.venv\Scripts\python.exe test_pipeline.py
```
