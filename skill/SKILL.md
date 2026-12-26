---
name: campus-repo-knowledge
description: 为代码仓生成、查询与维护面向人类与 Agent 的 v7 中文分层工程知识库与开发手册（`.repo-knowledge/`）。适用于：初始化或重构项目知识库、升级旧版英文布局（如 `INDEX.md`、`systems/`）、按“根总览→服务总览→模块总览→中文专题→源码核验”渐进查询接口实现链路/页面组件树/业务流程、需求归档、未知代码改动同步，以及修复 `doctor` 严格门禁报错。支持单体、多模块、微服务、前后端同仓及多语言仓库。
---

# Campus Repo Knowledge（v7）

在目标代码仓维护 `.repo-knowledge/` 中文工程知识库。目标是让只懂开发语言、首次接触仓库的开发者与 Agent，不先全仓搜源码就能理清业务、流程、规则、关键实现与修改位置。

**三条铁律**：
1. **一条链路只写一处**：模块 `总览.md` 只做地图（4 节、≤12000 非空白字符），实现细节落入同目录中文专题，其余位置仅链接。
2. **全中文命名与零占位**：服务目录、总览与专题采用中文业务名（`post-*`/`page-*` 骨架填充后须重命名并同步链接）；全库严禁 `待补充`、`待调查`、`待核对`、`TODO`、`TBD`、`implementation detail` 与模板变量。
3. **门禁始终严格**：`doctor` 出现任何 error 或 warning 均返回非 0；交付前必须达到 `错误 0，警告 0` 并通过新人上手抽查。

## `<skill>` 路径约定

下文命令中的 `<skill>` 指**当前实际加载到的 `SKILL.md` 所在目录**（常见安装路径如 `~/.claude/skills/campus-repo-knowledge/` 或 `~/.codex/skills/campus-repo-knowledge/`）。若目录经过移动、重命名或软链接，必须以实际加载的 `SKILL.md` 所在目录为准，**切勿凭经验猜测路径**。

## 任务路由

| 场景 | 执行路径 |
| --- | --- |
| `.repo-knowledge/` 不存在、仅骨架或需从旧版升级 | 按下方“四阶段入口”依次加载对应 reference 执行 |
| 查询代码、接口、页面或业务流程如何实现 | 执行下方“分层查询” |
| 开始新需求 | 先分层查询核实现状，再运行 `new-feature` 维护需求四件套 |
| 开发完成后沉淀变更 | 执行下方“完成后归档” |
| 已有未知范围代码改动 | 执行下方“未知改动同步” |
| 局部修正文档或 `doctor` 报错 | 直接加载 `references/doctor-repair.md` 按错误类型修复 |

## 初始化 / 升级：四阶段独立入口

初始化与重构拆分为 4 个独立自包含阶段，**按当前所处阶段按需只加载对应单份 reference**，通过退出标准自然过渡：

1. **阶段 1 · 建库**：加载 `references/bootstrap.md`（探测环境、排查旧布局、运行 `init`、配置四维 `module-map.json`、`scan --update` 建立中文骨架）。
2. **阶段 2 · 调查**：加载 `references/module-research.md`（按前端/后端/公共库取证协议深挖源码与测试，记录事实、证据、推断与未知项）。
3. **阶段 3 · 回填**：加载 `references/writing-guide.md`（撰写中文专题、重命名 `post-*`/`page-*` 并同步链接、精简模块 `总览.md`、回填 `服务总览.md` 与根 `总览.md`）。
4. **阶段 4 · 门禁修复**：加载 `references/doctor-repair.md`（运行 `doctor`，按错误类型分流修复并同步关联链接，循环至 `错误 0，警告 0` 后完成新人上手验收）。

按需辅助参考（不替代阶段流程）：
- 查完整目录结构、四维 `module-map.json` 字段与标准文件名映射：读 `references/archive-schema.md`。
- 大型仓库（≥4 模块或 >300 源码文件）或大范围同步分片：读 `references/subagent-workflow.md`。
- 扫描 Java / TypeScript / Vue / Python / Go / C 等特定语言：读 `references/language-hints.md`。

## 高频维护规程

### 分层查询（禁止先全仓搜源码）
1. 读 `.repo-knowledge/总览.md`，定位目标服务或公共组件库。
2. 多模块服务读 `<服务>/服务总览.md` 定位模块；单模块服务直接读 `<服务>/总览.md`。
3. 读模块 `总览.md` 的“实现细节导航”，只打开命中的 `接口速查.md`、中文接口/流程/页面详解或共享文档。
4. 只打开文档链接的最少源码与测试核验新鲜度；回答时标明导航链、已确认事实、推断与未知项。
5. 上层总览无法路由时，运行 `context --query` 获取有序导航链；查清后顺手补回缺失的路由词。

### 增量需求与完成后归档
1. 新需求先分层查询，再运行 `new-feature --title "<中文标题>"` 维护 `工作区/需求档案/YYYY-MM-DD-<标题>/{request,spec,implementation,verification}.md`。
2. 开发完成后读取最终 diff 与测试结果，可运行 `archive` 追加变更记录，同步更新受影响模块的专题、总览及跨需求长期决策（`工作区/决策记录/`）。
3. 运行 `scan --update` 与 `doctor` 至 `错误 0，警告 0`。

### 未知改动同步
1. 明确比较基线并运行 `sync --since <base-ref>` 在 `工作区/同步收件箱/` 生成 `sync-*.md`。
2. 按服务与业务模块聚类 diff（大范围参考 `references/subagent-workflow.md`），区分代码事实与意图推断（标注“根据代码/提交推断”）。
3. 将持久结论落入模块文档、需求档案或决策记录，在 `sync-*.md` 记录去向，运行 `doctor` 验证通过。

## 命令速查

> 脚本为 Python 3.10+ 纯标准库，兼容 Windows 与 bash。`doctor` 在 v7 中始终严格，`--strict` 仅保留为兼容空操作参数。

```bash
python <skill>/scripts/repo_knowledge.py init --repo <repo>
python <skill>/scripts/repo_knowledge.py upgrade-layout --repo <repo>
python <skill>/scripts/repo_knowledge.py scan --repo <repo> --update
python <skill>/scripts/repo_knowledge.py context --repo <repo> --query "日志查询 POST /eslog/query"
python <skill>/scripts/repo_knowledge.py doctor --repo <repo>
python <skill>/scripts/repo_knowledge.py new-feature --repo <repo> --title "增加日志导出"
python <skill>/scripts/repo_knowledge.py archive --repo <repo> --feature <feature-dir> --summary "实现摘要" --files "path/a,path/b"
python <skill>/scripts/repo_knowledge.py sync --repo <repo> --since HEAD~1
```

## 命令失败最小回退

| 症状 | 先做什么 | 再做什么 |
| --- | --- | --- |
| Python 不在 PATH 或版本 < 3.10 | 依次尝试 `python --version` → `py -3 --version` → `python3 --version` | 用命中的 ≥3.10 解释器替代 `python`；均无则停止脚本执行并提示安装 Python 3.10+ |
| 提示找不到脚本路径 | 核对实际加载的 `<skill>/SKILL.md` 与 `<skill>/scripts/repo_knowledge.py` 是否同级存在 | 若缺失则提示重新克隆/安装 skill，切勿猜测其他路径 |
| `init` 或 `scan` 非 0 退出 | 先运行 `upgrade-layout` 检查旧版英文布局残留或目录损坏 | 若无旧布局且仍失败，按 `references/archive-schema.md` 手工建最小目录与 `module-map.json` 后重跑 `scan --update` |
| 命令部分成功或改了目录结构 | 直接重跑 `scan --update`（幂等且绝不覆盖人工文档） | 核对 `工作区/机械数据/navigation.json` 与目录一致；改过 `module-map.json` 后必重跑 |
| `doctor` 非 0 退出 | 打开 `references/doctor-repair.md` 按错误类型分流修复 | **禁止盲目重跑**；修复并同步关联链接后重跑，直至 `错误 0，警告 0` |
