# `campus-repo-knowledge` 自动化评测套件

本目录包含面向公司 Skill 大赛设计的**可复现、全量化、分层评测集与评测引擎**（Python 3.10+ 纯标准库，零外部依赖）。

## 目录结构

```text
eval/
├── rubric.json                       # 6 维度 100 分制权重与 3 项一票否决硬门禁
├── run_eval.py                       # 一键自动化评测脚本（输出终端摘要 + Markdown/JSON 报告）
├── judge_prompt.md                   # 端到端 Agent 产出双盲 LLM-as-a-Judge 评审模板
├── cases/
│   ├── trigger_cases.json            # 20 条正/负例触发与任务路由评测集
│   ├── lifecycle_cases.json          # 8 个全生命周期脚本工程评测场景
│   ├── doctor_repair_cases.json      # 17 类缺陷注入（Recall）+ 3 类抗误报（Anti-FPR）用例
│   └── qa_grounding_cases.json       # 8 个新人研发与排障渐进查询问答基准
├── fixtures/
│   └── smart-campus-mini/            # 多服务、前后端同仓、公共组件库、运维脚本样例仓
└── results/
    └── latest-report.md              # 最新一次实跑评测报告
```

## 一键运行评测

在仓库根目录执行：

```bash
# 运行完整 6 维度自动化评测，并刷新 eval/results/latest-report.md 与 latest-report.json
python3 eval/run_eval.py --write-report

# 若仅查看 JSON 格式结果（便于接入 CI 门禁）
python3 eval/run_eval.py --json
```

详细评测理论与评测驱动优化案例见 [docs/eval-methodology.md](../docs/eval-methodology.md)。
