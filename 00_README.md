# 番茄毕设工具包 · 现状

> 2026-11-20 重建说明：工具包文件夹曾被清空，现已从你桌面保留的 46 张图和来源 CSV 重建核心文件。

## 现在有哪些

| 文件 | 说明 |
|---|---|
| `05_测试小集_人工标注表_v3.xlsx` | 46 张人工标注表：`标注表`（46 行×15 列，含下拉与生育期着色）、`说明与统计`（自动分布/口径/问题/下一步）、`来源明细`（每张图的平台、数据集、原文件、许可、链接） |
| `data/testset/` | 46 张已压缩到长边 1280 的图片 + `labels.csv`（46 条，评测用） |
| `scripts/batch_analyze.py` | 批量评测脚本，仅依赖标准库；mock 模式已验证 |
| `scripts/rebuild_kit.py` | 从 `重命名与来源.csv` 一键重建标注表与 testset 的脚本（改图后重跑即可） |
| `scripts/win_ocr.ps1` | Windows 自带 OCR 的辅助脚本 |

## 跑实验

```bash
cd D:\deepseek\tomato-thesis-kit
# 先验证链路（假数据）
python scripts\batch_analyze.py --limit 3
# 接真实 API
set USE_MOCK=0
set DASHSCOPE_API_KEY=sk-你的Key
python scripts\batch_analyze.py --model qwen-vl-max --prompt P2
```

结果写入 `data/testset/results_qwen-vl-max_P2.csv` 与 `summary_qwen-vl-max_P2.json`。

## 尚未重建（需要时说一声，我马上恢复）

- `02_开题报告_模板.docx`（10 页模板）
- `04_langgraph_skeleton/`（LangGraph 骨架与 run_demo.py）
- `01_一周冲刺计划.md`、`03_番茄表型标注与评测表.xlsx`（评测模板）

## 测试集现状

46 张全部有来源：Pexels 8 + Kaggle 38（Laboro 24、Stages 7、Flower 7）。分布：苗期 8 / 开花期 8 / 结果期 21 / 采收期 9。原始图片在 `D:\桌面\毕设\测试小集`，来源清单在文件夹内 `重命名与来源.csv`。
