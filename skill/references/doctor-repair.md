# 阶段 4：严格门禁修复与新人上手验收（Doctor Repair）

## 适用场景

- 已完成阶段 3 文档回填，准备执行交付前的 `doctor` 严格质量门禁与新人上手验收。
- 日常维护、需求归档或代码同步后运行 `doctor` 返回非 0（出现任何 `ERROR` 或 `WARN`），需要按错误类型快速定位根因、执行完整修复（含配套链接同步）并归零验收。

## 前置条件与输入

- `.repo-knowledge/` 已建立并完成内容撰写。
- 已确定 `<skill>` 路径（实际加载到的 `SKILL.md` 所在目录）及可用 Python 3.10+ 解释器。
- **v7 严格语义**：`doctor` 始终严格，任何 `ERROR` 或 `WARN` 都会返回 `exit 1`（`--strict` 仅保留为兼容空操作参数）。

## 编号步骤（固定修复循环）

1. **运行 `doctor` 获取完整诊断报告**
   ```bash
   python <skill>/scripts/repo_knowledge.py doctor --repo <repo>
   ```
2. **按下方《错误类型分流修复清单》逐项修复**
   - 优先修复结构与布局类错误（旧布局残留、孤立模块、缺必备文档、坏链），再修复命名与导航类问题（`post-*`/`page-*` 改名及同步链接），最后修复内容深度、表格、锚点与占位残留。
   - **每次重命名或移动文件时，必须同步更新同模块 `总览.md`、`接口速查.md`（后端）及跨模块引用链接**。
3. **涉及结构、模块映射或骨架增删时刷新机械数据**
   ```bash
   python <skill>/scripts/repo_knowledge.py scan --repo <repo> --update
   ```
4. **重跑 `doctor` 验证直至完全归零**
   - 重复步骤 1–3，直到输出精确为 `错误 0，警告 0` 且退出码为 `0`。
   - **禁止在未做实质修复前盲目重跑 `doctor`**。
5. **独立复检占位词并执行新人上手抽查**
   - 抽选至少一个后端接口与一个前端页面（若有）：仅从根 `总览.md` 出发沿导航链路阅读，验证不打开源码即可讲清业务目标、完整成功/失败流程、关键规则、组件或服务协作、数据变化以及新增相邻能力的修改位置与验证命令。

## 明令禁止的“伪过关”手段

出现任何以下行为均视为验收失败，必须回退重做：
- **禁止删章节**：不得删除报错章节以规避“章节过浅”或“表格缺失”。
- **禁止合并独立能力**：不得把独立的核心接口、跨接口流程或前端页面塞回总览或合并进一份笼统文档。
- **禁止删证据或伪造锚点**：不得删掉源码证据，更不得编造仓库中不存在的 `文件#符号` 锚点。
- **禁止空话凑字数**：不得粘贴无意义套话、重复段落或大段源码来凑满 400/1200 字符。
- **禁止保留占位词**：不得以括号注释、变体拼写保留 `待补充`/`待调查`/`待核对`/`TODO`/`TBD`/`implementation detail`/模板变量；确属仓库外不可知事项，须写明“已查范围 + 不可知原因 + 开发影响”。

## 错误类型分流修复清单

按 `doctor` 报错关键字定位对应条目，每项包含 **典型输出样例 → 根因 → 修复动作（含必改关联文件）→ 重跑命令 → 参考文档**。

### 1. 旧布局残留
- **典型输出样例**：`ERROR\t旧布局残留：.repo-knowledge/INDEX.md（迁移至 总览.md 后删除旧路径）` 或 `overview.md` / `systems/` / `inventory/`
- **根因**：仓库中仍残留 v6 及更早英文布局文件或目录。
- **修复动作（含必改关联文件）**：
  1. 运行 `upgrade-layout` 列出全部旧路径与目标映射。
  2. 将旧文件中有价值的人工内容迁入对应 v7 中文文件（`INDEX.md → 总览.md`、`overview.md → 总览.md/服务总览.md`、`api.md → 接口速查.md`、`rules.md → 业务规则.md`、`data-model.md → 数据模型.md`、`development.md → 开发指南.md`、`components-and-state.md → 组件与状态.md`、`inventory/features/decisions/inbox → 工作区/{机械数据,需求档案,决策记录,同步收件箱}`）。
  3. 同步更新根 `总览.md`、各 `服务总览.md` 与模块 `总览.md` 中的相对链接，随后删除旧文件/旧目录。
- **重跑命令**：`python <skill>/scripts/repo_knowledge.py upgrade-layout --repo <repo> && python <skill>/scripts/repo_knowledge.py scan --repo <repo> --update && python <skill>/scripts/repo_knowledge.py doctor --repo <repo>`
- **参考文档**：`references/archive-schema.md`、`references/bootstrap.md`

### 2. 占位词 / 模板变量残留
- **典型输出样例**：`ERROR\t.repo-knowledge/后端服务/日志组合查询.md 含禁止占位/模板残留：待调查, TODO, {{模板变量}}`
- **根因**：骨架提示语、临时待办标记（`待补充/待核对/待调查/并替换/KNOWLEDGE_TODO/implementation detail/TODO/TBD`）或模板变量（`<RootView>`/`<METHOD>`/`<path>`/`{{...}}`）未清零，包括 `工作区/需求档案/` 与 `工作区/同步收件箱/` 中的文档。
- **修复动作（含必改关联文件）**：
  1. 回到对应源码、测试、配置与提交历史查明事实并写入结论。
  2. 若仓库内确实无法确认，改写为“已查范围 + 尚不可知原因 + 对开发的影响”的具体问题句，清除全部占位词。
  3. 检查被修改文件所在模块 `总览.md` 与 `工作区/需求档案/` 是否存在联动过时描述。
- **重跑命令**：`python <skill>/scripts/repo_knowledge.py doctor --repo <repo>`
- **参考文档**：`references/module-research.md`、`references/writing-guide.md`

### 3. 根总览 / 服务总览缺章节、过浅或漏链
- **典型输出样例**：`ERROR\t.repo-knowledge/总览.md 未链接服务入口：设备管理服务/总览.md`、`ERROR\t.repo-knowledge/设备升级服务/服务总览.md 缺少章节：模块导航`、`WARN\t.repo-knowledge/总览.md 章节内容过浅：跨服务主链路`
- **根因**：根 `总览.md` 或多模块服务 `服务总览.md` 缺少必备章节、正文少于 60 非空白字符，或新增/改名服务与模块后未回填导航链接。
- **修复动作（含必改关联文件）**：
  1. 补齐缺失的 `##` 标题（根总览必备：`项目摘要`、`服务与组件导航`、`跨服务主链路`、`新人上手路径`、`全局约束`；服务总览必备：`边界与职责`、`模块导航`、`服务入口与主链路`、`模块关系与典型业务旅程`、`新人开发入口`、`共享约束`）。
  2. 对照 `工作区/机械数据/navigation.json`，在导航表中补齐每个服务/模块的业务职责、检索词与精确相对路径链接。
  3. 同步核对对应下级 `总览.md` 中的“所属服务”与跨服务链接。
- **重跑命令**：`python <skill>/scripts/repo_knowledge.py doctor --repo <repo>`
- **参考文档**：`references/archive-schema.md`、`references/writing-guide.md`

### 4. 导航缺失模块 / 映射外孤立模块（或孤立服务总览）
- **典型输出样例**：`ERROR\t导航中的业务模块缺少总览文档：设备管理服务/总览.md`、`ERROR\t.repo-knowledge/旧模块 是未纳入 module-map/navigation 的孤立模块`
- **根因**：手工增删目录后未同步 `工作区/机械数据/module-map.json`，或合并/改名模块后遗留了旧目录或多余的 `服务总览.md`。
- **修复动作（含必改关联文件）**：
  1. 核对 `工作区/机械数据/module-map.json` 的四维配置是否正确反映当前目标结构。
  2. 若为合理保留的模块，在 `module-map.json` 中登记映射；若为旧残留目录，将其有效内容迁入新目标文档后删除孤立目录/孤立 `服务总览.md`。
  3. 同步修正根 `总览.md`、`服务总览.md` 及其他文档中指向旧路径的链接。
- **重跑命令**：`python <skill>/scripts/repo_knowledge.py scan --repo <repo> --update && python <skill>/scripts/repo_knowledge.py doctor --repo <repo>`
- **参考文档**：`references/bootstrap.md`、`references/archive-schema.md`

### 5. 模块 `总览.md` 缺章节、过薄或超 12000 字符上限
- **典型输出样例**：`ERROR\t.repo-knowledge/后端服务/总览.md 缺少章节：业务术语`、`WARN\t.repo-knowledge/后端服务/总览.md 仅 280 个非空白字符，模块地图过薄`、`WARN\t.repo-knowledge/后端服务/总览.md 达 13500 个非空白字符（超过 12000 上限）`
- **根因**：模块 `总览.md` 未严格按 4 节地图结构编写，或把具体接口链路/字段表/组件代码塞进了总览导致超限。
- **修复动作（含必改关联文件）**：
  1. 确保模块 `总览.md` 包含且聚焦 4 节：`边界与职责`、`业务术语`、`总体流程`、`实现细节导航`（每节 ≥60 非空白字符，全篇 400–12000 非空白字符）。
  2. 若超 12000 字符：将接口细节、规则明细或页面实现拆分迁移至同目录中文专题文档，并在 `总览.md` 的“实现细节导航”与 `接口速查.md`（若为后端接口）中补充链接。
- **重跑命令**：`python <skill>/scripts/repo_knowledge.py doctor --repo <repo>`
- **参考文档**：`references/writing-guide.md`、`references/archive-schema.md`

### 6. 模块 `总览.md` 未链接同目录专题
- **典型输出样例**：`ERROR\t.repo-knowledge/后端服务/总览.md 未链接同目录专题：日志组合查询.md`
- **根因**：新建或重命名了同目录专题文件，但忘记在模块 `总览.md` 的“实现细节导航”表中补充或更新链接。
- **修复动作（含必改关联文件）**：
  1. 在模块 `总览.md` 的 `## 实现细节导航` 表中为该专题添加 Markdown 链接 `[文件名](文件名)` 与具体业务问题说明。
  2. 若同时删除或改名了旧文件，一并移除旧行，并核对 `接口速查.md`（后端）是否同步更新。
- **重跑命令**：`python <skill>/scripts/repo_knowledge.py doctor --repo <repo>`
- **参考文档**：`references/writing-guide.md`

### 7. 实现细节导航描述笼统
- **典型输出样例**：``WARN\t.repo-knowledge/后端服务/总览.md 实现细节导航描述过于笼统（`[接口速查.md](接口速查.md)` -> `相关逻辑`）``
- **根因**：导航表第二列字数过短（<8 非空白字符）或使用了“相关逻辑”“实现细节”“接口说明”等无法路由问题的空泛词。
- **修复动作（含必改关联文件）**：
  1. 将该行描述改写为具体的业务问题与入口线索（如“需要追查 `POST /eslog/query` 的租户隔离、时间窗口裁剪与分页映射时读本页”）。
  2. 顺带复核同模块下其他导航行是否同样具体可路由。
- **重跑命令**：`python <skill>/scripts/repo_knowledge.py doctor --repo <repo>`
- **参考文档**：`references/writing-guide.md`

### 8. `post-*` / `page-*` 骨架命名未重命名（ERROR）
- **典型输出样例**：`ERROR\t.repo-knowledge/后端服务/post-eslog-query.md 仍使用骨架文件名 \`post-eslog-query.md\`，填充后必须重命名为中文业务名并同步总览与速查链接`
- **根因**：`init`/`scan --update` 生成的 `post-*`/`put-*`/`delete-*`/`patch-*`/`page-*` 骨架文件填充后未改为中文业务名。
- **修复动作（含必改关联文件）**：
  1. 确认该文件已完成源码取证与正文填充，且正文包含完整端点（如 `POST /eslog/query`）或页面源码路径（防止 `scan --update` 再次生成骨架）。
  2. 将文件重命名为中文业务名（如 `post-eslog-query.md` → `日志组合查询.md`，`page-list.md` → `日志列表页.md`）。
  3. **必改关联文件**：同步更新本模块 `总览.md` 的 `实现细节导航` 链接、后端 `接口速查.md` 的详解链接，以及跨模块（如前端页面/组件文档）中对该文件的引用。
- **重跑命令**：`python <skill>/scripts/repo_knowledge.py scan --repo <repo> --update && python <skill>/scripts/repo_knowledge.py doctor --repo <repo>`
- **参考文档**：`references/writing-guide.md`、`references/archive-schema.md`

### 9. 非中文专题名（WARN）
- **典型输出样例**：`WARN\t.repo-knowledge/后端服务/query-helper.md 专题文件名不含中文（\`query-helper.md\`），建议改为中文业务命名`
- **根因**：非固定标准文件名的专题文档采用了纯英文文件名。
- **修复动作（含必改关联文件）**：
  1. 将该专题重命名为直白的中文业务名（如 `查询条件构建规则.md`）。
  2. **必改关联文件**：同步更新本模块 `总览.md` 的 `实现细节导航`、`接口速查.md`（若被引用）以及全库其他文档指向旧文件名的相对链接。
- **重跑命令**：`python <skill>/scripts/repo_knowledge.py doctor --repo <repo>`
- **参考文档**：`references/archive-schema.md`

### 10. 缺少 `接口速查.md` / `组件与状态.md` 或专题总数不足
- **典型输出样例**：`ERROR\t.repo-knowledge/后端服务 后端模块缺少必备文档：接口速查.md`、`ERROR\t.repo-knowledge/前端应用 前端模块缺少必备文档：组件与状态.md`、`ERROR\t... 只有总览或专题不足`
- **根因**：后端模块缺失 `接口速查.md`、前端模块缺失 `组件与状态.md`，或某模块仅写了 `总览.md` 而同目录专题少于 2 份。
- **修复动作（含必改关联文件）**：
  1. 先运行 `scan --update` 补建缺失的标准文档骨架，或按模板手工创建对应文件并基于源码填实内容。
  2. **必改关联文件**：在模块 `总览.md` 的 `实现细节导航` 表中补齐新增专题的链接与具体业务问题说明。
- **重跑命令**：`python <skill>/scripts/repo_knowledge.py scan --repo <repo> --update && python <skill>/scripts/repo_knowledge.py doctor --repo <repo>`
- **参考文档**：`references/archive-schema.md`、`references/writing-guide.md`

### 11. 总体流程 / 实现链路步骤不足
- **典型输出样例**：`WARN\t.repo-knowledge/后端服务/总览.md 总体流程少于 3 个编号步骤`、`WARN\t.repo-knowledge/后端服务/日志组合查询.md 完整实现链路少于 5 个可执行步骤`、`WARN\t.repo-knowledge/前端应用/日志列表页.md 页面流程少于 4 个可执行步骤`
- **根因**：流程写成了一段笼统文字或编号步数不足（模块总览需 3–8 步；后端接口/流程详解需 ≥5 步；前端页面与通用能力需 ≥4 步）。
- **修复动作（含必改关联文件）**：
  1. 回到源码按真实调用顺序拆分为编号步骤（`1. ...`），每步写清“输入/触发 → 判断/转换/调用 → 输出/状态变化 + 代码符号”。
  2. 确保总览只写高层主流程，详细步骤落在专题内（一条链路只写一处）。
- **重跑命令**：`python <skill>/scripts/repo_knowledge.py doctor --repo <repo>`
- **参考文档**：`references/module-research.md`、`references/writing-guide.md`

### 12. 专题过短 / 源码证据不足
- **典型输出样例**：`WARN\t.repo-knowledge/后端服务/接口速查.md 内容过短（仅 210 个非空白字符，需至少 400）`、`WARN\t.repo-knowledge/后端服务/业务规则.md 内容过短（仅 780 个非空白字符，需至少 1200）`、`WARN\t... 源码/测试证据少于 3 个`
- **根因**：专题内容流于摘要未展开真实规则、边界与失败路径，或未附带 ≥3 个不同仓库相对路径证据（反引号包裹 `dir/file.ext` 或 `dir/file.ext#symbol`）。
- **修复动作（含必改关联文件）**：
  1. 回到源码与测试补充真实的业务场景、分支原因、边界/异常路径、测试覆盖与修改注意事项（禁止空话凑字）。
  2. 为关键结论补齐精确的仓库相对路径与测试文件路径证据（至少 3 个独立路径）。
- **重跑命令**：`python <skill>/scripts/repo_knowledge.py doctor --repo <repo>`
- **参考文档**：`references/module-research.md`、`references/writing-guide.md`

### 13. 表格缺失
- **典型输出样例**：`WARN\t.repo-knowledge/后端服务/日志组合查询.md 缺少逐字段请求/响应业务语义表`、`WARN\t.repo-knowledge/后端服务/业务规则.md 缺少可核验的规则与关键分支表`、`WARN\t.repo-knowledge/前端应用/日志列表页.md 缺少逐接口前端 API 协作表`
- **根因**：对应章节未采用 Markdown 表格（至少含表头、分隔行与 1 条数据行）承载结构化契约；或 `数据模型.md` 无表且未写明“无持久化”。
- **修复动作（含必改关联文件）**：
  1. 按对应模板补全标准 Markdown 表格（逐字段语义表、规则分支表、对外入口总表、数据模型表、重要组件契约表或 API 协作表）。
  2. 若接口确无请求体/前端页确无 API，在表中明确写“无/当前无 API”并附入口源码证据；若模块无持久化表，在 `数据模型.md` 中明确写明“无持久化”及核查证据。
- **重跑命令**：`python <skill>/scripts/repo_knowledge.py doctor --repo <repo>`
- **参考文档**：`references/writing-guide.md`、`references/archive-schema.md`

### 14. 接口详解 / 中文流程 / 前端页面 / 标准文档缺章节或过浅（含缺组件树）
- **典型输出样例**：`ERROR\t.repo-knowledge/后端服务/日志组合查询.md 缺少核心接口详解章节：事务、并发、幂等与失败恢复`、`WARN\t.repo-knowledge/前端应用/日志列表页.md 缺少页面组件树`
- **根因**：遗漏了必备 `##` 章节、章节内容少于 80 非空白字符，或前端页面详解的 `View 编排与重要组件树` 缺少树形结构（`├`/`└` 或 `mermaid`）。
- **修复动作（含必改关联文件）**：
  1. 补齐对应文档类型的完整必备 `##` 章节（不可删节绕过）；某机制确实不涉及时（如只读接口无写事务），写清“不涉及”及源码依据与并发影响。
  2. 为前端页面补齐根 View 到重要业务组件的树形图与组件契约表。
  3. 若误将跨接口长流程识别为核心接口详解，确认文件名含 `流程`/`链路` 且按流程文档结构组织（无 `请求、响应与业务语义` 节）。
- **重跑命令**：`python <skill>/scripts/repo_knowledge.py doctor --repo <repo>`
- **参考文档**：`references/writing-guide.md`、`references/module-research.md`

### 15. `文件#符号` 锚点不足
- **典型输出样例**：`WARN\t.repo-knowledge/后端服务/日志组合查询.md 实现链路中少于 2 个 \`文件#符号\` 锚点`
- **根因**：`完整实现链路`（或 `完整链路` / `跨接口完整链路`）中只写了文件路径或类名，未精确到 `相对路径#方法或符号名`（至少 2 个不同锚点）。
- **修复动作（含必改关联文件）**：
  1. 核对源码入口与核心服务/仓储函数名，在 `完整实现链路` 的编号步骤中补齐至少 2 个真实的 `` `path/to/File.ext#symbolName` `` 锚点。
  2. 确保符号名与当前源码一致，不编造不存在的方法名。
- **重跑命令**：`python <skill>/scripts/repo_knowledge.py doctor --repo <repo>`
- **参考文档**：`references/writing-guide.md`

### 16. 端点 / 页面覆盖缺口
- **典型输出样例**：`ERROR\t.repo-knowledge/后端服务 写接口覆盖缺口：\`POST /eslog/query\` 缺少独立中文核心接口详解文档`、`ERROR\t.repo-knowledge/后端服务 端点覆盖缺口：\`GET /eslog/health\` 未出现在 接口速查.md 或专题文档中`、`ERROR\t.repo-knowledge/前端应用 页面覆盖缺口：\`frontend/src/views/log/List.vue\` 缺少独立中文页面详解文档`
- **根因**：源码中扫描出的对外端点或前端页面未落入对应文档，或正文未写出精确的端点/页面路径标识。
- **修复动作（含必改关联文件）**：
  1. 后端简单读接口：补充到 `接口速查.md` 入口总表并写清行为说明。
  2. 后端写接口/核心接口：新建或补充对应中文核心接口详解，确保正文包含精确的 `` `<METHOD> <path>` `` 标识。
  3. 前端页面：新建或补充对应中文页面详解，确保正文包含精确的页面相对路径。
  4. **必改关联文件**：同步更新模块 `总览.md` 的 `实现细节导航` 与 `接口速查.md`（后端）。
- **重跑命令**：`python <skill>/scripts/repo_knowledge.py scan --repo <repo> --update && python <skill>/scripts/repo_knowledge.py doctor --repo <repo>`
- **参考文档**：`references/module-research.md`、`references/writing-guide.md`

### 17. 坏链
- **典型输出样例**：`ERROR\t.repo-knowledge/前端应用/日志列表页.md 包含坏链：../后端服务/post-eslog-query.md`
- **根因**：目标文件已被重命名、移动或删除，或相对路径层级（`../`）写错。
- **修复动作（含必改关联文件）**：
  1. 查找目标文件的当前正确路径（常见于 `post-*`/`page-*` 重命名后遗漏更新引用方）。
  2. 修正相对路径，并全文检索旧文件名确认无其他残留断链。
- **重跑命令**：`python <skill>/scripts/repo_knowledge.py doctor --repo <repo>`
- **参考文档**：`references/writing-guide.md`

## 产出

- `doctor` 输出 `错误 0，警告 0`（退出码 `0`）的完整 v7 中文知识库。
- 新人上手抽查通过记录（确认只读文档即可复述主/失败流程、规则与相邻改动方案）。

## 退出标准

- `python <skill>/scripts/repo_knowledge.py doctor --repo <repo>` 返回退出码 `0` 且打印 `错误 0，警告 0`。
- 无任何通过删章节、合并独立能力、写空话或保留占位词换取的“伪过关”。
- 前后端（或主服务）各抽查至少一个入口，新人上手验收全部通过。

## 失败回退

| 症状 | 先做什么 | 再做什么 |
| --- | --- | --- |
| 报错数量过多（>20 条）不知从何下手 | 按优先级分批修：①旧布局/孤立模块 → ②必备文档与改名同步 → ③章节/表格/锚点/覆盖缺口 → ④占位与坏链 | 每修完一大类重跑一次 `doctor` 缩小报告，禁止跳类盲修 |
| 某条 `doctor` 报错疑似误报（如代码内文本被当成链接） | 检查 Markdown 代码块围栏是否闭合、反引号是否配对、链接编码是否合法 | 若确属脚本边界问题，记录复现样例并在 `tests/test_repo_knowledge.py` 补用例修正，禁止绕过门禁 |
| 反复出现 `post-*`/`page-*` 骨架 | 检查已改名中文文档正文是否包含完整端点或页面相对路径 | 补全精确标识后删除多余骨架，再运行 `scan --update` 与 `doctor` |
