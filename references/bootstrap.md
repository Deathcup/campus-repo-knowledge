# 阶段 1：建库与目录规划（Bootstrap）

## 适用场景

- 目标仓库尚未建立 `.repo-knowledge/`，需要首次初始化 v7 中文分层知识库。
- 目标仓库存在 v6 及更早英文布局（`INDEX.md`、`systems/`、`inventory/` 等），需要排查残留并规划向 v7 迁移。
- 仓库新增服务、合并公共库或调整业务模块边界，需要更新四维 `module-map.json` 并刷新骨架。

## 前置条件与输入

- 已确定目标仓库根目录 `<repo>`。
- 已确定 `<skill>` 路径：**当前实际加载到的 `SKILL.md` 所在目录**（如 `~/.claude/skills/campus-repo-knowledge/`；若经移动或软链，以实际加载目录为准，切勿猜测）。
- 本地具备 Python 3.10+ 运行环境（支持 `python`、`py -3` 或 `python3`）。
- 建议先做一次只看目录与构建清单（`pom.xml`、`package.json`、`go.mod`、`pyproject.toml`、`CMakeLists.txt` 等）的廉价盘点，了解部署单元与公共库依赖关系。

## 编号步骤

1. **确认 Python 解释器与脚本路径**
   - 校验 `<skill>/scripts/repo_knowledge.py` 与 `<skill>/SKILL.md` 同级存在。
   - 确认可用解释器版本 ≥ 3.10：
     ```bash
     python --version
     ```
2. **检测旧版布局残留（仅当 `.repo-knowledge/` 已存在时）**
   - 运行旧布局检测（只报告迁移指引，绝不自动改动文件）：
     ```bash
     python <skill>/scripts/repo_knowledge.py upgrade-layout --repo <repo>
     ```
   - 若返回非 0，按输出的旧→新映射表人工迁移有价值的内容后再清理旧路径（详见 `references/archive-schema.md`）。
3. **初始化 v7 骨架**
   - 运行 `init`（幂等，绝不覆盖已有人工文档）：
     ```bash
     python <skill>/scripts/repo_knowledge.py init --repo <repo>
     ```
   - 核对已生成 `.repo-knowledge/总览.md` 与 `.repo-knowledge/工作区/{机械数据,需求档案,决策记录,同步收件箱}/`，且 `工作区/机械数据/schema-version` 为 `7`。
4. **盘点部署单元并编辑四维 `工作区/机械数据/module-map.json`**
   - 按真实业务与部署边界配置 4 个维度（避免把 `Controller`/`Service`/`Mapper` 等技术层留作模块名）：
     - `system-names`：将子系统 slug 映射为中文服务文件夹名（如 `"device-svc": "设备管理服务"`）。
     - `systems`：将机械候选名归并为中文业务模块名，支持 `组/模块`（如 `"log": "后端/日志管理"`；组名为 `前端`/`后端` 时决定文档形态，不为凑层级造空组）。
     - `system-merges`：将仅被单一服务依赖的公共库 slug 映射到宿主服务 slug（如 `"device-common": "device-svc"`），合并文件数与模块；被多服务依赖的公共库保持独立目录。
     - `extra-systems`：补充未被构建清单自动发现的脚本/运维工具目录（含 `name`、`kind`、`root`、`modules`）。
   - 分层决策自动生效：单模块服务平铺（`<服务>/总览.md`）；多模块服务或含 `组/模块` 自动采用 `<服务>/服务总览.md` + 模块子目录。
5. **使映射生效并清理归并前的孤立骨架**
   - 运行 `scan --update` 刷新机械数据并补建新布局下的缺失骨架（不覆盖已有人工文档）：
     ```bash
     python <skill>/scripts/repo_knowledge.py scan --repo <repo> --update
     ```
   - 若因改名或合并产生了不再位于 `工作区/机械数据/navigation.json` 中的旧骨架目录，迁移其中有效人工内容后删除孤立目录。
6. **评估是否需要分片并行调查**
   - 若仓库包含多个服务、≥4 个独立业务模块或 >300 个源码文件，按 `references/subagent-workflow.md` 划分模块分片与只读路径范围；小仓库可直接串行调查。

## 产出

- `.repo-knowledge/工作区/机械数据/module-map.json`（已完成四维业务映射）。
- `.repo-knowledge/工作区/机械数据/{navigation.json, repo-map.md, schema-version}`（`schema-version = 7`）。
- 符合 v7 按需分层规则的中文服务与模块骨架目录（后端含 `接口速查.md` + `post-*` + `业务规则.md` + `数据模型.md` + `开发指南.md`；前端含 `page-*` + `组件与状态.md` + `开发指南.md`；通用/公共库含 `能力详解.md` + `开发指南.md`）。
- 若为大型仓库：清晰的分片任务清单。

## 退出标准

满足以下全部条件即可结束阶段 1，进入 **阶段 2（`references/module-research.md`）**：
- `upgrade-layout` 返回 0（无 v6 及更早英文布局残留）。
- `工作区/机械数据/navigation.json` 中每个服务名、模块名均反映真实业务边界，无技术层碎片模块、无空组。
- 所有归并/改名前残留的孤立旧目录已清理完毕。

## 失败回退

| 症状 | 先做什么 | 再做什么 |
| --- | --- | --- |
| Python 不在 PATH 或版本 < 3.10 | 依次尝试 `python --version` → `py -3 --version` → `python3 --version` | 使用命中的 ≥3.10 解释器；若全无则停止并提示安装 Python 3.10+ |
| `<skill>/scripts/repo_knowledge.py` 不存在 | 检查当前加载的 `SKILL.md` 同级目录下是否存在 `scripts/repo_knowledge.py` | 若缺失则提示重新克隆/安装 skill，勿猜路径 |
| `init` / `scan --update` 非 0 退出 | 先运行 `upgrade-layout` 排查旧布局冲突，或检查 `module-map.json` 是否为合法 JSON | 若仍无法运行，按 `references/archive-schema.md` 手工创建最小目录树与 `module-map.json` 后重跑 `scan --update` |
| `scan --update` 后出现多余目录 | 对比 `工作区/机械数据/navigation.json` 定位映射外旧目录 | 确认无未迁移人工内容后删除旧目录，再重跑 `scan --update`（幂等且不覆盖人工文档） |
