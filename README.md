# Campus Repo Knowledge (v7)

面向人类开发者与 AI Agent 的**实现级中文分层工程知识库 Skill**（适用于 Claude Code / Codex / OpenAI Agents / Antigravity 等遵循 `SKILL.md` 规范的 Agent 平台）。

它帮助团队在任意代码仓中建立、渐进查询并持续维护 `.repo-knowledge/` 中文工程手册——**不是冰冷的文件清单或向量切片，而是让只懂编程语言的新人无需通读源码即可理解业务、流程、规则、核心实现并安全开发的可版本化手册**。

## 核心亮点

- **v7 全中文按需分层布局**：按部署单元直接以中文命名服务与公共组件库；单模块服务平铺、多模块服务采用 `服务总览.md` + 模块子目录，支持 `组/模块`（`前端/`、`后端/` 自动决定文档形态），不为凑层级造空组。
- **四阶段独立自包含引导**：将初始化与重构拆分为 **建库 → 调查 → 回填 → 门禁修复** 4 份独立 `references/*.md`（每份具备适用场景、前置输入、编号步骤、产出、退出标准、失败回退），显著降低 Agent 上下文负担与遗漏率。
- **四维 `module-map.json` 架构建模**：通过 `system-names`、`systems`、`system-merges`、`extra-systems` 把技术层碎片（Controller/Service/Mapper）归并为业务模块、把单宿主公共库并入宿主服务，并纳入运维脚本目录。
- **严格且可分流修复的 `doctor` 门禁**：v7 中 `doctor` 始终严格（任何 error/warning 均 `exit 1`），自动校验旧布局残留、零占位、总览 4 节与 12000 字符上限、导航漏链与笼统描述、`post-*`/`page-*` 重命名、必备文档、专题深度、表格、源码证据、`文件#符号` 锚点、端点/页面覆盖缺口与坏链；配套 17 类错误分流修复清单，严禁“伪过关”。
- **零外部依赖 & 跨平台安全边界**：`scripts/repo_knowledge.py` 仅使用 Python 3.10+ 标准库，兼容 Windows 与 macOS/Linux；`scan --update` 幂等且绝不覆盖人工文档（且已重命名的中文专题不会重新回潮骨架）；`upgrade-layout` 只报迁移指引绝不误删旧数据。

## 仓库结构

```text
campus-repo-knowledge/
├── SKILL.md                        # 精简主入口：定位、路由、四阶段入口、命令速查与失败回退
├── USAGE.md                        # 详细安装、提示词模板与验收清单
├── agents/
│   └── openai.yaml                 # Agent 元数据配置
├── references/
│   ├── bootstrap.md                # 阶段 1：建库、旧布局排查与四维 module-map 配置
│   ├── module-research.md          # 阶段 2：前后端/公共库源码深度取证协议
│   ├── writing-guide.md            # 阶段 3：中文专题撰写、骨架改名同步与总览回填
│   ├── doctor-repair.md            # 阶段 4：doctor 17 类报错分流修复清单与新人验收
│   ├── archive-schema.md           # v7 完整目录结构、标准文件名与旧版映射规范
│   ├── subagent-workflow.md        # 大型仓库并行调查与大范围同步编排协议
│   └── language-hints.md           # Java/TS/Vue/Python/Go/C 多语言扫描提示
├── scripts/
│   └── repo_knowledge.py           # Python 3.10+ 纯标准库 CLI（schema-version = 7）
└── tests/
    └── test_repo_knowledge.py      # 18 项单元测试（全链路覆盖 init/scan/context/upgrade/doctor）
```

## 快速开始

1. 克隆到你的 Skills 目录（例如 `~/.claude/skills/campus-repo-knowledge` 或 `~/.codex/skills/campus-repo-knowledge`）：
   ```bash
   git clone https://github.com/Deathcup/campus-repo-knowledge.git ~/.claude/skills/campus-repo-knowledge
   ```
2. 在目标仓库中调用 skill（详细提示词见 [USAGE.md](USAGE.md)）：
   - 初始化知识库：按 `SKILL.md` 四阶段完成建库、调查、回填与 `doctor` 归零验收。
   - 渐进查询问题：沿 `总览.md →（服务总览.md →）模块总览.md → 中文专题 → 源码核验` 定位实现。
   - 需求归档与代码同步：配合 `new-feature` / `archive` / `sync` 持续演进。

## 运行测试

```bash
python -m unittest discover -s tests -v
```
