# Campus Repo Knowledge 使用说明（v7）

`campus-repo-knowledge` 在目标代码仓的 `.repo-knowledge/` 中建立一套面向人类开发者与 Agent 的 **v7 中文分层工程知识库**。目标不是生成“代码文件清单”，而是让只懂开发语言、首次接触仓库的人不先全仓搜源码就能理清业务、流程、规则、核心实现与安全改动方式。

## 安装与 `<skill>` 路径约定

仓库中 `skill/` 为自包含的 Skill 安装目录，将其软链或复制到对应平台的 skills 目录即可：

```bash
git clone https://github.com/Deathcup/campus-repo-knowledge.git

# Claude Code 示例（macOS / Linux）
ln -s "$(pwd)/campus-repo-knowledge/skill" ~/.claude/skills/campus-repo-knowledge

# Codex 示例（PowerShell）
Copy-Item -Recurse .\campus-repo-knowledge\skill "$env:USERPROFILE\.codex\skills\campus-repo-knowledge"
```

> **`<skill>` 统一定义**：所有文档与命令示例中的 `<skill>` 均指**实际加载到的 `SKILL.md` 所在目录**（如 `~/.claude/skills/campus-repo-knowledge/` 或本仓库的 `<repo>/skill/`）。若经过移动、重命名或软链接，以实际加载到的 `SKILL.md` 所在目录为准，切勿猜测路径。

脚本基于 Python 3.10+ 纯标准库，零第三方依赖，兼容 Windows 与 macOS/Linux bash。若 `python` 不在 PATH，可依次尝试 `py -3` 或 `python3`。

## v7 产物结构

```text
.repo-knowledge/
  总览.md                         # 根目录唯一入口
  设备管理服务/                    # 单模块服务：直接平铺，无服务总览
    总览.md                       # 仅做地图（4 节、≤12000 字符）
    接口速查.md                    # 后端必有：全部对外入口 + 简单接口说明
    创建设备台账.md                 # 中文命名核心接口详解（原 post-* 改名）
    设备上线审批流程.md              # 中文命名跨接口长流程
    业务规则.md
    数据模型.md
    开发指南.md
  设备升级服务/                    # 多模块服务：服务总览 + 模块子目录
    服务总览.md
    后端/
      任务调度/
        总览.md
        接口速查.md
        发起批量升级.md
        业务规则.md
        数据模型.md
        开发指南.md
    前端/
      升级控制台/
        总览.md
        升级任务列表页.md           # 中文命名页面详解（原 page-* 改名）
        组件与状态.md               # 前端必有
        开发指南.md
  公共组件库/                      # 多服务共用库独立建目录
    总览.md
    能力详解.md
    开发指南.md
  工作区/
    机械数据/
      repo-map.md
      navigation.json
      module-map.json             # 四维配置：system-names / systems / system-merges / extra-systems
      schema-version              # 7
    需求档案/
      YYYY-MM-DD-<标题>/{request,spec,implementation,verification}.md
    决策记录/
      0001-<标题>.md
    同步收件箱/
      sync-YYYY-MM-DD-HHMMSS.md
```

## 初始化与四阶段执行流

```text
请使用 $campus-repo-knowledge 初始化当前仓库的 v7 中文知识库。
请严格按四阶段独立 reference 执行：
1) 阶段 1 建库（references/bootstrap.md）：检测旧布局、运行 init、配置四维 module-map.json 并运行 scan --update；
2) 阶段 2 调查（references/module-research.md）：深挖后端接口/流程/规则/数据与前端页面/组件树/状态/API；
3) 阶段 3 回填（references/writing-guide.md）：一条链路只写一处，将 post-*/page-* 重命名为中文业务名并同步总览与接口速查链接；
4) 阶段 4 门禁修复（references/doctor-repair.md）：运行 doctor 按错误类型修复直至输出“错误 0，警告 0”，并完成新人上手抽查。
```

## 分层查询示例

```text
请使用 $campus-repo-knowledge 查询后端日志 POST /eslog/query 接口怎么实现。
严格按“总览.md →（服务总览.md →）模块总览.md → 接口速查/中文核心接口详解 → 源码核验”渐进读取，不要先全仓搜源码。先解释业务场景与规则，再说明完整实现链路、数据读写、异常与测试，最后核对链接的源码。
```

## 日常维护示例

- **需求归档**：
  ```text
  请使用 $campus-repo-knowledge 归档当前需求改动：更新工作区/需求档案下的四件套与受影响模块的中文专题和总览，必要时沉淀工作区/决策记录，完成后运行 scan --update 与 doctor 至 0 错误 0 警告。
  ```
- **未知改动同步**：
  ```text
  请使用 $campus-repo-knowledge 从 HEAD~5 同步知识库：在工作区/同步收件箱生成清单，按服务和模块聚类 diff，区分源码事实与意图推断，更新对应文档并运行 doctor 验收。
  ```

## 常用命令速查

```bash
python <skill>/scripts/repo_knowledge.py init --repo <repo>
python <skill>/scripts/repo_knowledge.py upgrade-layout --repo <repo>
python <skill>/scripts/repo_knowledge.py scan --repo <repo> --update
python <skill>/scripts/repo_knowledge.py context --repo <repo> --query "日志查询 eslog/query"
python <skill>/scripts/repo_knowledge.py doctor --repo <repo>
python <skill>/scripts/repo_knowledge.py new-feature --repo <repo> --title "增加日志导出"
python <skill>/scripts/repo_knowledge.py archive --repo <repo> --feature <feature-dir> --summary "实现摘要" --files "path/a,path/b"
python <skill>/scripts/repo_knowledge.py sync --repo <repo> --since HEAD~1
```

## 验收重点（v7）

- **全中文业务命名与按需分层**：单模块服务平铺、多模块服务采用 `服务总览.md` + 模块子目录、`组/模块` 不造空组；无旧版 `INDEX.md`/`systems/`/`overview.md` 残留。
- **四维 `module-map.json` 闭环**：无技术层碎片模块、无导航缺失模块、无映射外孤立目录。
- **一条链路只写一处**：模块 `总览.md` 仅做 4 节地图（≤12000 非空白字符），导航表写明具体业务问题且不漏链。
- **骨架清零与必备文档**：后端必有 `接口速查.md`，前端必有 `组件与状态.md`；所有 `post-*`/`page-*` 骨架已改中文名并同步总览与速查链接。
- **深度证据与零占位**：专题达字数、表格、步骤与 `文件#符号` 锚点门槛；全库无 `待补充`、`待调查`、`待核对`、`TODO`、`TBD`、`implementation detail` 与模板变量。
- **严格门禁**：`doctor` 始终严格（任何 error 或 warning 均返回非 0，`--strict` 仅为兼容参数），必须输出 `错误 0，警告 0` 并通过新人上手抽查。
