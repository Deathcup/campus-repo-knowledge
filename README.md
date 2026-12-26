# Campus Repo Knowledge (v7)

> 面向人类开发者与 AI Agent 的**实现级中文分层工程知识库 Skill**，配套**全量化自动化评测引擎与评测驱动优化体系**。

[![Schema](https://img.shields.io/badge/Schema-v7%20中文按需分层-blue)](skill/references/archive-schema.md)
[![Eval Score](https://img.shields.io/badge/Eval%20Score-100.00%2F100%20(S)-brightgreen)](eval/results/latest-report.md)
[![Tests](https://img.shields.io/badge/Unit%20Tests-18%20Passed-success)](skill/tests/test_repo_knowledge.py)
[![Python](https://img.shields.io/badge/Python-3.10%2B%20Stdlib%20Only-informational)](skill/scripts/repo_knowledge.py)

`campus-repo-knowledge` 在目标代码仓的 `.repo-knowledge/` 中建立、渐进查询并持续维护可版本化的中文工程手册——**不是文件清单或黑盒向量切片，而是让只懂开发语言的新人无需通读源码即可理清业务、流程、规则、核心实现并安全开发**。

---

## 仓库结构

仓库按 **Skill 本体 / 评测集与引擎 / 设计文档** 清晰分层，`skill/` 可独立安装或软链至任意支持 `SKILL.md` 的 Agent 平台：

```text
campus-repo-knowledge/
├── README.md                          # 项目主页与核心指标总览
├── skill/                             # 可直接安装/软链的自包含 Skill 本体
│   ├── SKILL.md                       # v7 精简路由中心（86 行）
│   ├── USAGE.md                       # 安装方式、提示词模板与验收清单
│   ├── agents/openai.yaml             # Agent 元数据配置
│   ├── references/                    # 四阶段独立参考 + 规范/编排/语言提示
│   │   ├── bootstrap.md               # 阶段 1：建库、旧布局排查与四维 module-map
│   │   ├── module-research.md         # 阶段 2：前后端/公共库源码深度取证协议
│   │   ├── writing-guide.md           # 阶段 3：中文专题撰写、改名同步与总览回填
│   │   ├── doctor-repair.md           # 阶段 4：17 类 doctor 报错分流修复与新人验收
│   │   ├── archive-schema.md          # v7 目录规范、标准文件名与旧版映射
│   │   ├── subagent-workflow.md       # 大型仓库分片并发调查协议
│   │   └── language-hints.md          # Java/TS/Vue/Python/Go/C 扫描提示
│   ├── scripts/repo_knowledge.py      # Python 3.10+ 纯标准库 CLI（schema-version = 7）
│   └── tests/test_repo_knowledge.py   # 18 项单元测试
├── eval/                              # 6 维度 100 分自动化评测套件
│   ├── README.md                      # 评测运行指南
│   ├── rubric.json                    # 6 维权重 + 3 项一票否决硬门禁
│   ├── run_eval.py                    # 一键自动化评测引擎（含 17 类缺陷注入）
│   ├── judge_prompt.md                # 端到端产出双盲 LLM-as-a-Judge 评分卡
│   ├── cases/                         # 触发(20) / 生命周期(8) / 缺陷注入(17+3) / 问答(8)
│   ├── fixtures/smart-campus-mini/    # 多服务+前后端同仓+公共库+运维脚本示范仓
│   └── results/latest-report.md       # 最新实跑评测报告
└── docs/                              # 面向评审与团队的深度设计文档
    ├── skill-design.md                # Skill 架构设计、核心优势与同类方案对比
    ├── eval-methodology.md            # 评测体系与评测驱动优化（73.12 → 100.00）案例
    └── competition-pitch.md           # Skill 大赛 3 分钟评审速览与 Q&A
```

---

## 核心优势

1. **v7 中文按需分层 + 一条链路只写一处**：按部署单元中文命名服务与公共组件库；单模块平铺、多模块采用 `服务总览.md` + 模块子目录，支持 `前端/`、`后端/` 组层自动切换文档形态；模块 `总览.md` 强制仅做 4 节地图（≤12000 字符），杜绝细节冗余与文档漂移。
2. **四阶段上下文工程解耦**：将复杂建库拆分为 **建库 → 调查 → 回填 → 门禁修复** 4 份独立自包含 Reference（每份 6 要素齐全），`SKILL.md` 瘦身至 86 行，明确 `<skill>` 路径约定与 5 类命令失败最小回退表。
3. **始终严格的 `doctor` 门禁 + 17 类分流修复**：任何 error/warning 均 `exit 1`，自动校验旧布局、零占位、总览上限、改名同步、必备文档、深度、表格、证据、`文件#符号` 锚点、覆盖缺口与坏链；缺陷注入实测 **17/17 召回率 100%、0/3 误报率 0%**。
4. **工程安全与零依赖**：纯 Python 3.10+ 标准库兼容 Windows/macOS/Linux；`scan --update` 严格幂等绝不覆盖人工文档且已改名中文专题不回潮骨架；`upgrade-layout` 只报迁移指引绝不误删旧数据。
5. **评测驱动优化闭环**：内置 6 维 100 分自动化评测套件与双盲 LLM-as-a-Judge 模板，实测从首轮 73.12 分定位 4 类真实问题并迭代优化至 **100.00 / 100（S 级卓越）**，渐进查询平均仅读 4.75 份文档（较全仓缩减 **68.3%**）。

---

## 评测得分一览

完整实测报告见 [eval/results/latest-report.md](eval/results/latest-report.md)：

| 评测维度 | 满分 | 实测得分 | 核心亮点 |
| --- | --- | --- | --- |
| A. Skill 静态规范与上下文工程健康度 | 15 | **15.00** | `SKILL.md` 86 行；4 阶段 6 要素齐全；17 类分流无断链 |
| B. 触发精准度与任务路由评测 | 15 | **15.00** | 20 例正负样本 Precision / Recall / F1 均 100% |
| C. 全生命周期脚本工程能力 | 25 | **25.00** | 多服务样例仓 8/8 场景通过，0 违例 |
| D. `doctor` 缺陷拦截召回率与抗误报率 | 25 | **25.00** | 17/17 缺陷注入召回 100%；3/3 边界场景 FPR 0% |
| E. 渐进查询命中率与上下文压缩效率 | 10 | **10.00** | 8/8 导航与锚点全命中；待读文件缩减 68.3% |
| F. v5 → v7 评测驱动演进闭环 | 10 | **10.00** | 入口瘦身、单测 7→18、内置可复现评测闭环 |
| **综合总分** | **100** | **100.00** | **S / 卓越（0 一票否决违例）** |

---

## 快速安装与验证

### 1. 安装 Skill（链接 `skill/` 目录）

```bash
git clone https://github.com/Deathcup/campus-repo-knowledge.git

# Claude Code（macOS / Linux）
ln -s "$(pwd)/campus-repo-knowledge/skill" ~/.claude/skills/campus-repo-knowledge

# Codex（Windows PowerShell）
Copy-Item -Recurse .\campus-repo-knowledge\skill "$env:USERPROFILE\.codex\skills\campus-repo-knowledge"
```

更多调用提示词与命令速查见 [skill/USAGE.md](skill/USAGE.md)。

### 2. 一键运行单测与 6 维自动化评测

```bash
# 运行 18 项单元测试
python3 -m unittest discover -s skill/tests -v

# 运行 6 维 100 分自动化评测并刷新报告
python3 eval/run_eval.py --write-report
```

---

## 深入阅读

- [Skill 架构设计与参赛核心优势](docs/skill-design.md)
- [评测体系与评测驱动优化方法论](docs/eval-methodology.md)
- [Skill 大赛 3 分钟评审速览](docs/competition-pitch.md)
- [最新实跑自动化评测报告](eval/results/latest-report.md)
