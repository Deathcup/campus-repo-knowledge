import importlib.util
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from types import SimpleNamespace


SCRIPT = Path(__file__).parents[1] / "scripts" / "repo_knowledge.py"
SPEC = importlib.util.spec_from_file_location("repo_knowledge", SCRIPT)
rk = importlib.util.module_from_spec(SPEC)
assert SPEC.loader
SPEC.loader.exec_module(rk)


def pad_chinese(seed: str, min_chars: int) -> str:
    """生成真实可读的中文填充段落，避免触发字数过短警告且不含任何占位词。"""
    unit = (
        f"{seed}在实际运行中会严格校验调用方租户权限、时间区间上限与参数合法性，"
        "并在查询前完成字段规范化、排序兜底与分页上限收敛，确保核心业务链路在高并发场景下保持稳定一致。"
    )
    parts = [unit]
    while len("".join(parts)) < min_chars:
        parts.append(unit)
    return "\n\n".join(parts)


class RepoKnowledgeTests(unittest.TestCase):
    def make_repo(self, root: Path) -> None:
        files = {
            "backend/pom.xml": "<project/>",
            "backend/src/main/java/com/acme/log/EsLogController.java": '''
                @RequestMapping("/eslog")
                class EsLogController {
                    @GetMapping("/health")
                    public String health() { return "ok"; }
                    @PostMapping("/query")
                    public Page query(QueryRequest request) { return service.query(request); }
                }
            ''',
            "backend/src/main/java/com/acme/log/EsLogService.java": "class EsLogService { Page query() {} }",
            "backend/src/test/java/com/acme/log/EsLogServiceTest.java": "class EsLogServiceTest { void queryUsesTenantScope() {} }",
            "frontend/package.json": '{"scripts":{"test":"vitest"}}',
            "frontend/src/api/eslog.ts": "export const queryEsLog = () => client.post('/eslog/query')",
            "frontend/src/views/log/List.vue": "<template><main>日志列表</main></template>",
            "frontend/src/views/log/Detail.vue": "<template><main>日志详情</main></template>",
            "frontend/src/components/FilterBar.vue": "<template><div>筛选条</div></template>",
        }
        for relative, content in files.items():
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")

    def build_valid_v7_repo(self, repo: Path) -> Path:
        """构建一个完全满足 v7 严格门禁（0 error, 0 warning）的样例仓库。"""
        self.make_repo(repo)
        rk.command_init(SimpleNamespace(repo=str(repo)))
        arc = repo / ".repo-knowledge"

        # 通过 module-map.json 将前端的机械候选归并为单模块平铺服务（真实工作流）
        map_path = arc / "工作区/机械数据/module-map.json"
        map_data = json.loads(map_path.read_text(encoding="utf-8"))
        map_data["systems"]["frontend"] = {
            "eslog": "日志前端",
            "log": "日志前端",
            "FilterBar": "日志前端",
        }
        map_path.write_text(json.dumps(map_data, ensure_ascii=False, indent=2), encoding="utf-8")
        # 清理归并前的前端多模块骨架，再通过 scan --update 重建单模块平铺骨架
        import shutil
        shutil.rmtree(arc / "前端应用")
        rk.command_scan(SimpleNamespace(repo=str(repo), update=True))

        # 根总览
        (arc / "总览.md").write_text(
            f"""# 项目知识库总览

## 项目摘要

本仓库提供企业园区设备日志的检索与可视化分析能力，由后端日志服务与前端日志控制台组成，支撑运维人员按租户、设备和时间窗口快速排查故障并导出审计记录。

## 服务与组件导航

| 服务 / 公共组件库 | 代码范围 | 形态与识别词 | 下一步 |
| --- | --- | --- | --- |
| 后端服务 | `backend` | 单模块平铺；日志查询、eslog、Java | [进入后端服务](后端服务/总览.md) |
| 前端应用 | `frontend` | 单模块平铺；日志列表、详情页、Vue | [进入前端应用](前端应用/总览.md) |

## 跨服务主链路

1. 运维人员打开 [前端应用](前端应用/总览.md) 的日志列表页并设置租户与时间筛选条件。
2. 前端通过 `frontend/src/api/eslog.ts#queryEsLog` 调用 [后端服务](后端服务/总览.md) 的 `POST /eslog/query`。
3. 后端完成租户注入与索引检索后返回分页数据，前端渲染列表并支持跳转详情页核查上下文。

## 新人上手路径

建议先阅读 [后端服务总览](后端服务/总览.md) 与 [前端应用总览](前端应用/总览.md) 建立业务地图，再按任务读取对应中文专题文档；本地运行 `mvn test` 与 `npm run test` 验证核心链路。

## 全局约束

所有跨服务接口统一携带租户认证上下文，时间字段统一使用 UTC 毫秒时间戳，异常响应遵循统一错误码结构，前端禁止绕过统一 API 客户端直接发起未鉴权请求。
""",
            encoding="utf-8",
        )

        # 后端单模块服务（平铺）
        bdir = arc / "后端服务"
        (bdir / "post-eslog-query.md").unlink()
        (bdir / "总览.md").write_text(
            """# 日志服务总览

## 边界与职责

后端日志服务负责接收管理后台的日志检索与健康探测请求，强制注入当前调用方租户范围并返回统一分页结果；不负责日志采集代理部署与长期归档冷备，对应源码位于 `backend/src/main/java/com/acme/log/EsLogController.java`。

## 业务术语

| 术语 | 面向新人的业务解释 | 代码对应物 |
| --- | --- | --- |
| 租户范围 | 当前登录运维人员被授权查看的园区租户集合，查询前强制注入避免越权 | `backend/src/main/java/com/acme/log/EsLogService.java#query` |
| 查询窗口 | 单次检索允许覆盖的起止时间区间，默认补齐当前时刻并受保留期约束 | `backend/src/main/java/com/acme/log/EsLogController.java#query` |

## 总体流程

1. 入口层 `backend/src/main/java/com/acme/log/EsLogController.java#query` 接收分页筛选请求并转发业务层。
2. 业务层 `backend/src/main/java/com/acme/log/EsLogService.java#query` 校验租户权限、规范化起止时间与分页上限。
3. 组装检索条件执行分页查询并映射为统一响应，失败时按错误码体系返回可排查信息。

## 实现细节导航

| 文档 | 什么具体业务问题读这份文档 |
| --- | --- |
| [接口速查.md](接口速查.md) | 需要快速核对日志服务全部对外入口路径、健康检查行为与核心详解索引时读本页 |
| [日志组合查询.md](日志组合查询.md) | 需要追查 `POST /eslog/query` 的字段语义、租户过滤、查询算法与异常边界时读本页 |
| [业务规则.md](业务规则.md) | 需要核对跨接口共享的租户隔离不变量、时间窗口上限与分页限制规则时读本页 |
| [数据模型.md](数据模型.md) | 需要确认日志检索请求模型、响应结构及当前无本地表持久化证据时读本页 |
| [开发指南.md](开发指南.md) | 需要新增日志筛选字段、确认前后端同步契约以及运行单元测试与排障时读本页 |
""",
            encoding="utf-8",
        )

        (bdir / "接口速查.md").write_text(
            f"""# 日志服务：接口速查

## 对外入口总表

| 方法与路径 / 入口 | 业务用途与调用方 | 入口与核心实现 | 详解链接 / 简单接口说明 |
| --- | --- | --- | --- |
| `GET /eslog/health` | 负载均衡与监控探针检查日志服务存活状态 | `backend/src/main/java/com/acme/log/EsLogController.java#health` | 简单只读探针：直接返回纯文本 `ok`，无鉴权与外部存储依赖 |
| `POST /eslog/query` | 管理后台按租户、设备和时间范围组合分页检索日志 | `backend/src/main/java/com/acme/log/EsLogController.java#query` -> `backend/src/main/java/com/acme/log/EsLogService.java#query` | 核心写形态查询，见 [日志组合查询](日志组合查询.md) |

## 简单接口补充说明

`GET /eslog/health` 为无状态存活探针，仅校验应用进程可响应 HTTP 请求，不访问下游存储或缓存；探针失败代表进程未就绪或端口阻断，具体验证覆盖见 `backend/src/test/java/com/acme/log/EsLogServiceTest.java`。

## 源码与测试证据

- `backend/src/main/java/com/acme/log/EsLogController.java#health`
- `backend/src/main/java/com/acme/log/EsLogController.java#query`
- `backend/src/main/java/com/acme/log/EsLogService.java#query`
- `backend/src/test/java/com/acme/log/EsLogServiceTest.java#queryUsesTenantScope`
""",
            encoding="utf-8",
        )

        (bdir / "日志组合查询.md").write_text(
            f"""# 日志服务：`POST /eslog/query` 日志组合查询详解

## 业务场景与调用方

管理后台运维人员在排障场景下通过日志列表页触发 `POST /eslog/query`，用于按时间区间、关键字与租户范围拉取分页日志。{pad_chinese("调用方在进入查询前已完成登录鉴权，", 120)}

## 请求、响应与业务语义

| 字段/载体 | 来源与类型 | 业务含义 | 默认值/单位/时区/枚举 | 校验与字段联动 | 进入哪一步 |
| --- | --- | --- | --- | --- | --- |
| `startTime` | body/Long | 查询起始时间戳，限定检索下界 | 默认当前时刻前 24 小时，UTC 毫秒 | 不可晚于 `endTime` 且不得超过保留期 | 第 2 步 |
| `endTime` | body/Long | 查询结束时间戳，限定检索上界 | 默认当前服务器时间，UTC 毫秒 | 与 `startTime` 共同决定扫描跨度 | 第 2 步 |
| `pageSize` | body/Integer | 单页返回日志条数 | 默认 20，最大收敛为 200 | 超限时收敛或拒绝，避免内存放大 | 第 3 步 |

响应返回统一分页模型 `Page`，包含总条数、当前页记录列表与游标标记，供前端列表与分页器直接消费。

## 鉴权、数据范围与前置校验

请求进入服务后首先解析当前用户租户上下文，严禁前端透传任意租户 ID 绕过隔离；若缺少租户权限则在第 2 步立即拒绝返回 403，不触发下游查询。{pad_chinese("参数规范化会补齐缺省时间窗口，", 100)}

## 完整实现链路

1. `backend/src/main/java/com/acme/log/EsLogController.java#query` 接收 HTTP POST 请求体并反序列化为 `QueryRequest`，完成基础格式检查后调用业务层。
2. `backend/src/main/java/com/acme/log/EsLogService.java#query` 从安全上下文注入当前租户范围，并校验操作者具备日志查看权限。
3. 业务层对 `startTime`/`endTime` 做空值补齐与保留周期裁剪，避免全量跨周期扫描拖垮存储节点。
4. 组装按时间倒序排列的分页检索条件，限制最大返回条数与深分页偏移量，并执行检索请求。
5. 将命中的原始文档映射为标准 `Page` 分页响应，补充脱敏字段与耗时统计后返回给调用方。

## 关键业务逻辑与算法

核心查询采用租户强制过滤加时间窗口收敛策略：先将租户集合作为不可覆盖的过滤条件，再按起止时间戳裁剪索引范围并按发生时间倒序分页。{pad_chinese("该算法保证了多租户场景下的数据安全，", 120)}

## 数据读写与副作用

本接口仅执行只读检索，不修改业务主表或缓存状态，也不会触发外部事件投递；查询过程中的审计日志由统一拦截器异步记录。{pad_chinese("只读特性允许调用方在超时后安全重试，", 100)}

## 事务、并发、幂等与失败恢复

该查询接口不涉及数据库写事务，天然具备只读幂等性；高并发突发查询依赖分页上限与超时控制保护下游，失败时调用方可保留原筛选条件直接重试。{pad_chinese("当前未启用结果缓存以避免实时排障看到过期日志，", 100)}

## 异常、错误码与可观测性

时间范围非法返回 400 参数错误，租户权限不足返回 403 拒绝访问，下游检索超时返回 504 并记录含租户、时间跨度与耗时的结构化日志，严禁记录敏感令牌。{pad_chinese("运维可通过请求追踪号快速定位慢查询，", 100)}

## 测试与修改指南

核心回归测试位于 `backend/src/test/java/com/acme/log/EsLogServiceTest.java#queryUsesTenantScope`，覆盖租户范围强制注入；新增筛选字段时需同步更新请求体、查询构造、接口速查与前端请求组装。{pad_chinese("改动前应优先补齐边界单元测试，", 100)}

## 源码与测试证据

- `backend/src/main/java/com/acme/log/EsLogController.java#query`
- `backend/src/main/java/com/acme/log/EsLogService.java#query`
- `backend/src/test/java/com/acme/log/EsLogServiceTest.java#queryUsesTenantScope`
""",
            encoding="utf-8",
        )

        (bdir / "业务规则.md").write_text(
            f"""# 日志服务：业务规则

## 核心不变量与约束

所有面向外部的日志检索能力必须满足租户强制隔离、时间窗口有界、分页条数受控三大不变量；具体单接口调用步骤见 [日志组合查询](日志组合查询.md)，本页仅汇总跨接口共享规则。{pad_chinese("任何新增查询入口都必须复用同一套租户范围校验，", 600)}

## 规则与关键分支表

| 规则/分支 | 触发条件 | 系统行为 | 业务原因 | 代码与测试证据 |
| --- | --- | --- | --- | --- |
| 租户范围强制注入 | 所有需要鉴权的日志查询请求 | 忽略客户端伪造租户，仅按登录态注入租户集合 | 防止跨园区越权查看审计日志 | `backend/src/main/java/com/acme/log/EsLogService.java#query` |
| 时间区间自动收敛 | 请求未传起止时间或跨度超限 | 默认回溯 24 小时并拒绝超保留期范围 | 控制查询成本并避免全量扫描 | `backend/src/main/java/com/acme/log/EsLogController.java#query` |
| 探针免鉴权放行 | 访问健康检查入口 | 直接返回 `ok` 不查下游 | 保障容器探针低开销可用 | `backend/src/main/java/com/acme/log/EsLogController.java#health` |

## 源码与测试证据

- `backend/src/main/java/com/acme/log/EsLogController.java#query`
- `backend/src/main/java/com/acme/log/EsLogService.java#query`
- `backend/src/test/java/com/acme/log/EsLogServiceTest.java#queryUsesTenantScope`
""",
            encoding="utf-8",
        )

        (bdir / "数据模型.md").write_text(
            f"""# 日志服务：数据模型

## 数据模型与字段语义

经核查 `backend/pom.xml`、`backend/src/main/java/com/acme/log/EsLogController.java` 与 `backend/src/main/java/com/acme/log/EsLogService.java`，当前模块**无持久化**表结构定义（不维护本地关系库表，仅维护请求与分页响应模型）。{pad_chinese("领域请求对象与分页响应模型用于承载检索条件与结果映射，", 600)}

## 读写时机与生命周期

`QueryRequest` 在 HTTP 请求反序列化时创建并随单次请求结束释放；`Page` 在服务层组装后直接序列化输出给前端，不在进程内存中长期驻留。{pad_chinese("后续若接入持久化索引或审计表需在此补充字段约束与过期策略，", 500)}

## 源码与测试证据

- `backend/pom.xml`
- `backend/src/main/java/com/acme/log/EsLogController.java#query`
- `backend/src/main/java/com/acme/log/EsLogService.java#query`
""",
            encoding="utf-8",
        )

        (bdir / "开发指南.md").write_text(
            f"""# 日志服务：开发指南

## 新增或修改能力

1. 在 `backend/src/main/java/com/acme/log/EsLogController.java` 中定义或扩展请求参数与路由映射。
2. 在 `backend/src/main/java/com/acme/log/EsLogService.java` 中落实租户范围、参数校验与检索逻辑。
3. 在 `backend/src/test/java/com/acme/log/EsLogServiceTest.java` 补充正常与越权用例，并同步更新 [接口速查](接口速查.md) 与 [日志组合查询](日志组合查询.md)。{pad_chinese("修改完成后先跑单元测试再同步前端接口定义，", 500)}

## 契约与易漏改点

- 必须保持的契约：请求路径 `/eslog/query` 与分页返回结构需与 `frontend/src/api/eslog.ts#queryEsLog` 严格对齐。
- 易漏改点：新增筛选条件时切勿绕过租户范围注入，也不要遗漏 `接口速查.md` 中的参数说明。{pad_chinese("跨团队联调前需确认字段单位与空值默认行为，", 400)}

## 构建、测试与排障

- 最小测试命令：在 `backend` 目录执行 `mvn test -Dtest=EsLogServiceTest`。
- 排障入口：查询返回空列表时优先核对 `backend/src/main/java/com/acme/log/EsLogService.java#query` 的租户注入与时间窗口裁剪。{pad_chinese("若探针异常先核对端口与健康检查路径，", 300)}

## 源码与测试证据

- `backend/pom.xml`
- `backend/src/main/java/com/acme/log/EsLogController.java#query`
- `backend/src/test/java/com/acme/log/EsLogServiceTest.java#queryUsesTenantScope`
""",
            encoding="utf-8",
        )

        # 前端单模块应用（平铺）
        fdir = arc / "前端应用"
        (fdir / "page-list.md").unlink()
        (fdir / "page-detail.md").unlink()
        (fdir / "总览.md").write_text(
            """# 日志前端应用总览

## 边界与职责

前端应用为园区运维人员提供日志筛选列表与单条日志详情查看界面，通过统一 API 客户端对接后端日志查询接口；不负责认证登录页与系统权限配置，主要源码位于 `frontend/src/views/log/List.vue` 与 `frontend/src/views/log/Detail.vue`。

## 业务术语

| 术语 | 面向新人的业务解释 | 代码对应物 |
| --- | --- | --- |
| 筛选栏 | 收集关键字、时间范围并通知列表页重新发起查询的复用表单组件 | `frontend/src/components/FilterBar.vue` |
| 日志列表页 | 承载查询条件、分页结果展示与详情跳转入口的主视图 | `frontend/src/views/log/List.vue` |

## 总体流程

1. 用户通过菜单进入日志列表页 `frontend/src/views/log/List.vue`，加载默认筛选条件。
2. 列表页调用 `frontend/src/api/eslog.ts#queryEsLog` 请求后端分页数据并展示加载与空态。
3. 用户点击某条日志进入 `frontend/src/views/log/Detail.vue` 查看完整上下文并可返回列表保留筛选状态。

## 实现细节导航

| 文档 | 什么具体业务问题读这份文档 |
| --- | --- |
| [日志列表页.md](日志列表页.md) | 需要排查日志列表页首屏加载、筛选查询、分页渲染与跳转详情逻辑时读本页 |
| [日志详情页.md](日志详情页.md) | 需要排查单条日志详情展示、返回保留状态与空态处理逻辑时读本页 |
| [组件与状态.md](组件与状态.md) | 需要查看筛选栏复用契约、共享查询状态与 `eslog` API 客户端约定时读本页 |
| [开发指南.md](开发指南.md) | 需要在前端新增筛选项、扩展组件测试与排查接口联调问题时读本页 |
""",
            encoding="utf-8",
        )

        for doc_name, page_file, page_title, api_desc in [
            ("日志列表页.md", "frontend/src/views/log/List.vue", "日志列表页", "`POST /eslog/query`"),
            ("日志详情页.md", "frontend/src/views/log/Detail.vue", "日志详情页", "当前无 API（只读展示路由/缓存上下文）"),
        ]:
            (fdir / doc_name).write_text(
                f"""# 前端应用：{page_title}详解

## 页面业务目标与用户

{page_title}面向园区运维人员提供日志检索与排障视图，对应源码 `{page_file}`，与列表和详情视图形成完整浏览闭环。{pad_chinese("用户进入前需具备日志查看菜单权限，", 120)}

## 路由、入口与离开行为

用户从导航菜单或相邻日志页面跳转进入，携带必要的查询参数或记录标识；离开页面时清理进行中的异步请求与临时错误提示。{pad_chinese("直接刷新 URL 会基于路由参数重建初始查询态，", 100)}

## View 编排与重要组件树

```text
<LogRootView>（页面编排与状态协调）
├─ <FilterBar>（收集筛选条件并触发查询）
└─ <LogContentPanel>（展示日志列表或详情内容）
```

| View/组件 | 用户能力 | 父子契约（props/emits/slots） | 状态所有者 | API/路由/弹窗副作用 | 代码证据 |
| --- | --- | --- | --- | --- | --- |
| `LogRootView` | 承接路由并编排主内容 | 接收路由参数，向下传递条件 | 页面本地状态 | 触发查询与路由跳转 | `{page_file}` |
| `FilterBar` | 输入关键字与时间条件 | `props: filters`，`emit: search` | 父视图同步 | 通知父视图刷新列表 | `frontend/src/components/FilterBar.vue` |

## 首屏初始化流程

1. 解析路由参数并初始化默认时间范围与分页状态。
2. 挂载筛选栏与主内容区域，进入加载态避免闪烁。
3. 发起数据加载或读取上下文记录，将原始字段转换为页面展示模型。
4. 根据结果渲染正常列表、空态引导或失败重试提示。

## 用户操作与功能点

用户可修改筛选条件点击查询、切换分页、点击单条记录跳转详情或点击返回保留筛选条件；所有动作均走统一事件处理与防重复提交保护。{pad_chinese("异常情况下保留用户输入方便直接重试，", 100)}

## 状态、计算属性与生命周期

筛选条件与加载态归属于根视图并在组件卸载时重置非持久化错误状态，避免返回后残留过时告警或竞态覆盖新结果。{pad_chinese("分页变更会自动重置滚动位置并刷新数据，", 100)}

## API 协作与数据转换

| 用户动作/初始化 | API | 请求组装 | 响应转换与状态落点 | 失败反馈 | 后端实现 |
| --- | --- | --- | --- | --- | --- |
| 首屏/筛选查询 | {api_desc} | 组装时间窗口与分页参数 | 转换为展示条目并写入页面状态 | 提示错误并保留输入条件 | [日志组合查询](../后端服务/日志组合查询.md) |

说明：详情页若仅消费上下文不发额外网络请求，已在源码 `{page_file}` 与 `frontend/src/api/eslog.ts#queryEsLog` 中核实。

## 展示规则与边界场景

空结果展示明确空态提示，权限不足隐藏敏感操作并引导联系管理员，请求进行中禁用重复提交按钮，超长日志内容按折叠策略展示。{pad_chinese("异常时间格式在提交前即拦截提示，", 100)}

## 测试与修改指南

在 `frontend/package.json` 定义的 `vitest` 测试套件中覆盖页面渲染与接口交互；新增展示字段时同步修改 `{page_file}`、`frontend/src/api/eslog.ts` 与后端契约文档。{pad_chinese("改动前应核对空态与失败态断言，", 100)}

## 源码与测试证据

- `{page_file}`
- `frontend/src/components/FilterBar.vue`
- `frontend/src/api/eslog.ts#queryEsLog`
""",
                encoding="utf-8",
            )

        (fdir / "组件与状态.md").write_text(
            f"""# 前端应用：组件与状态

## 共享组件与契约

| 组件 | 复用页面 | 业务职责 | 关键 props/emits/slots | 代码证据 |
| --- | --- | --- | --- | --- |
| `FilterBar` | 日志列表页与关联查询视图 | 统一采集时间范围与关键字并派发查询事件 | `props: modelValue`，`emits: search/reset` | `frontend/src/components/FilterBar.vue` |

{pad_chinese("共享组件只承接交互输入而不直接持有后端请求逻辑，", 500)}

## 共享状态与生命周期

查询条件在列表页与详情页切换期间保持一致，退出日志模块时统一清理敏感筛选快照，防止跨会话串数。{pad_chinese("异步请求通过序号或取消令牌避免旧响应覆盖新结果，", 400)}

## API 客户端与通用约定

模块通过 `frontend/src/api/eslog.ts#queryEsLog` 统一调用 `POST /eslog/query`，统一处理鉴权头、时间戳格式化与非 200 错误提示，与后端 [日志组合查询](../后端服务/日志组合查询.md) 保持字段一致。{pad_chinese("禁止在组件内部直接拼接裸请求地址，", 300)}

## 源码与测试证据

- `frontend/src/components/FilterBar.vue`
- `frontend/src/api/eslog.ts#queryEsLog`
- `frontend/src/views/log/List.vue`
""",
            encoding="utf-8",
        )

        (fdir / "开发指南.md").write_text(
            f"""# 前端应用：开发指南

## 新增或修改能力

1. 在 `frontend/src/api/eslog.ts` 补充或调整请求参数与返回类型定义。
2. 在 `frontend/src/components/FilterBar.vue` 与 `frontend/src/views/log/List.vue` 扩展交互控件与状态绑定。
3. 同步更新 [日志列表页](日志列表页.md)、[组件与状态](组件与状态.md) 及后端 [接口速查](../后端服务/接口速查.md)。{pad_chinese("新增页面时需按中文命名建档并在总览补充导航，", 500)}

## 契约与易漏改点

- 必须保持的契约：请求路径 `/eslog/query` 与分页字段命名需与后端完全一致。
- 易漏改点：新增筛选条件后需检查重置按钮、URL 参数回填与详情页返回后的状态保留。{pad_chinese("切勿把复杂业务逻辑塞回纯展示组件，", 400)}

## 构建、测试与排障

- 最小测试命令：在 `frontend` 目录执行 `npm run test`（见 `frontend/package.json`）。
- 排障入口：列表空白时优先核对浏览器网络面板的 `/eslog/query` 响应与 `frontend/src/views/log/List.vue` 的空态分支。{pad_chinese("遇到跨域或 403 错误先核对登录态与代理配置，", 300)}

## 源码与测试证据

- `frontend/package.json`
- `frontend/src/api/eslog.ts#queryEsLog`
- `frontend/src/views/log/List.vue`
""",
            encoding="utf-8",
        )
        return arc

    def test_init_creates_v7_chinese_layout_and_workspace(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            self.make_repo(repo)
            rk.command_init(SimpleNamespace(repo=str(repo)))

            arc = repo / ".repo-knowledge"
            self.assertTrue((arc / "总览.md").exists())
            self.assertFalse((arc / "INDEX.md").exists())
            self.assertFalse((arc / "systems").exists())
            self.assertEqual("7", (arc / "工作区/机械数据/schema-version").read_text(encoding="utf-8").strip())
            self.assertTrue((arc / "工作区/机械数据/module-map.json").exists())
            self.assertTrue((arc / "工作区/机械数据/navigation.json").exists())
            self.assertTrue((arc / "工作区/机械数据/repo-map.md").exists())
            self.assertTrue((arc / "工作区/需求档案").is_dir())
            self.assertTrue((arc / "工作区/决策记录").is_dir())
            self.assertTrue((arc / "工作区/同步收件箱").is_dir())

            # 单模块服务平铺，不生成服务总览.md
            backend_dir = arc / "后端服务"
            self.assertTrue((backend_dir / "总览.md").exists())
            self.assertFalse((backend_dir / "服务总览.md").exists())
            self.assertTrue((backend_dir / "接口速查.md").exists())
            self.assertTrue((backend_dir / "post-eslog-query.md").exists())
            self.assertFalse((backend_dir / "get-eslog-health.md").exists())
            self.assertTrue((backend_dir / "业务规则.md").exists())
            self.assertTrue((backend_dir / "数据模型.md").exists())
            self.assertTrue((backend_dir / "开发指南.md").exists())

            # 前端含多个未归并候选（eslog/log/FilterBar），自动采用多模块服务结构
            frontend_dir = arc / "前端应用"
            self.assertTrue((frontend_dir / "服务总览.md").exists())
            self.assertTrue((frontend_dir / "log/总览.md").exists())
            self.assertTrue((frontend_dir / "log/page-list.md").exists())
            self.assertTrue((frontend_dir / "log/page-detail.md").exists())
            self.assertFalse((frontend_dir / "log/page-filterbar.md").exists())
            self.assertTrue((frontend_dir / "log/组件与状态.md").exists())
            self.assertTrue((frontend_dir / "log/开发指南.md").exists())

    def test_multi_module_service_and_group_layer_layout(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            files = {
                "platform/pom.xml": "<project/>",
                "platform/src/main/java/com/acme/log/LogController.java": '@PostMapping("/logs/query") class LogController {}',
                "platform/src/main/java/com/acme/ui/DashboardView.vue": "<template><div>看板</div></template>",
            }
            for rel_path, content in files.items():
                p = repo / rel_path
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(content, encoding="utf-8")

            rk.command_init(SimpleNamespace(repo=str(repo)))
            arc = repo / ".repo-knowledge"
            map_path = arc / "工作区/机械数据/module-map.json"
            map_path.write_text(
                json.dumps({
                    "system-names": {"platform": "综合管理平台"},
                    "systems": {
                        "platform": {
                            "log": "后端/日志管理",
                            "ui": "前端/运维看板",
                        }
                    },
                    "system-merges": {},
                    "extra-systems": {},
                }, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            rk.command_scan(SimpleNamespace(repo=str(repo), update=True))

            svc_dir = arc / "综合管理平台"
            self.assertTrue((svc_dir / "服务总览.md").exists())
            # 组名 后端 决定后端文档形态，组名 前端 决定前端文档形态
            self.assertTrue((svc_dir / "后端/日志管理/总览.md").exists())
            self.assertTrue((svc_dir / "后端/日志管理/接口速查.md").exists())
            self.assertTrue((svc_dir / "后端/日志管理/post-logs-query.md").exists())
            self.assertTrue((svc_dir / "前端/运维看板/总览.md").exists())
            self.assertTrue((svc_dir / "前端/运维看板/组件与状态.md").exists())
            self.assertTrue((svc_dir / "前端/运维看板/page-dashboardview.md").exists())

    def test_four_dimension_module_map_merges_and_extra_systems(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            files = {
                "device-service/pom.xml": "<project/>",
                "device-service/src/main/java/com/acme/device/DeviceController.java": '@PostMapping("/devices/create") class DeviceController {}',
                "device-common/pom.xml": "<project/>",
                "device-common/src/main/java/com/acme/common/DeviceHelper.java": "class DeviceHelper {}",
                "ops/deploy.sh": "#!/usr/bin/env bash\necho deploy\n",
            }
            for rel_path, content in files.items():
                p = repo / rel_path
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(content, encoding="utf-8")

            rk.command_init(SimpleNamespace(repo=str(repo)))
            arc = repo / ".repo-knowledge"
            (arc / "工作区/机械数据/module-map.json").write_text(
                json.dumps({
                    "system-names": {"device-service": "设备管理服务"},
                    "systems": {
                        "device-service": {
                            "device": "设备台账",
                            "common": "设备台账",
                        }
                    },
                    "system-merges": {"device-common": "device-service"},
                    "extra-systems": {
                        "ops-scripts": {
                            "name": "运维部署脚本",
                            "kind": "general",
                            "root": "ops",
                            "modules": {"发布脚本": ["ops/deploy.sh"]},
                        }
                    },
                }, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            rk.command_scan(SimpleNamespace(repo=str(repo), update=True))

            nav = json.loads((arc / "工作区/机械数据/navigation.json").read_text(encoding="utf-8"))
            self.assertNotIn("device-common", nav["systems"])
            self.assertEqual("设备管理服务", nav["systems"]["device-service"]["name"])
            # 合并了 device-service(2 文件) + device-common(2 文件) = 4 文件
            self.assertEqual(4, nav["systems"]["device-service"]["file_count"])
            self.assertIn("ops-scripts", nav["systems"])
            self.assertTrue((arc / "设备管理服务/总览.md").exists())
            self.assertTrue((arc / "运维部署脚本/总览.md").exists())
            self.assertTrue((arc / "运维部署脚本/能力详解.md").exists())
            self.assertTrue((arc / "运维部署脚本/开发指南.md").exists())

    def test_context_outputs_ordered_v7_chain_single_and_multi(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            self.make_repo(repo)
            rk.command_init(SimpleNamespace(repo=str(repo)))
            output = StringIO()
            with redirect_stdout(output):
                rk.command_context(SimpleNamespace(repo=str(repo), query="后端 eslog/query 接口", limit=2))
            lines = output.getvalue().splitlines()
            self.assertIn("1\t根总览\t.repo-knowledge/总览.md", lines[0])
            self.assertTrue(any("2\t模块总览\t.repo-knowledge/后端服务/总览.md" in line for line in lines))
            self.assertTrue(any("3\t模块内专题\t.repo-knowledge/后端服务/" in line for line in lines))
            self.assertIn("4\t源码核验", lines[-1])

    def test_scan_update_preserves_human_docs_and_renamed_topics(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            arc = self.build_valid_v7_repo(repo)
            root_before = (arc / "总览.md").read_text(encoding="utf-8")
            backend_before = (arc / "后端服务/总览.md").read_text(encoding="utf-8")

            rk.command_scan(SimpleNamespace(repo=str(repo), update=True))

            self.assertEqual(root_before, (arc / "总览.md").read_text(encoding="utf-8"))
            self.assertEqual(backend_before, (arc / "后端服务/总览.md").read_text(encoding="utf-8"))
            # 已重命名为中文的接口详解和页面详解不应重新生成 post-*/page-* 骨架
            self.assertFalse((arc / "后端服务/post-eslog-query.md").exists())
            self.assertFalse((arc / "前端应用/page-list.md").exists())
            self.assertFalse((arc / "前端应用/page-detail.md").exists())

    def test_upgrade_layout_only_reports_legacy_without_auto_migrating(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            arc = repo / ".repo-knowledge"
            (arc / "systems/backend/modules/logs").mkdir(parents=True)
            (arc / "INDEX.md").write_text("# 旧根总览\n", encoding="utf-8")
            (arc / "systems/backend/modules/logs/overview.md").write_text("# 旧模块\n", encoding="utf-8")
            (arc / "inventory").mkdir(parents=True)

            output = StringIO()
            with self.assertRaises(SystemExit) as cm, redirect_stdout(output):
                rk.command_upgrade_layout(SimpleNamespace(repo=str(repo)))
            self.assertEqual(1, cm.exception.code)
            report = output.getvalue()
            self.assertIn("INDEX.md", report)
            self.assertIn("systems", report)
            self.assertIn("overview.md", report)
            # 硬约束：绝不自动迁移或删除旧文件
            self.assertTrue((arc / "INDEX.md").exists())
            self.assertTrue((arc / "systems/backend/modules/logs/overview.md").exists())

    def test_upgrade_layout_passes_on_clean_v7_layout(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            self.make_repo(repo)
            rk.command_init(SimpleNamespace(repo=str(repo)))
            output = StringIO()
            with redirect_stdout(output):
                rk.command_upgrade_layout(SimpleNamespace(repo=str(repo)))
            self.assertIn("未检测到", output.getvalue())

    def test_doctor_passes_clean_v7_repo_with_zero_errors_and_warnings(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            self.build_valid_v7_repo(repo)
            output = StringIO()
            with redirect_stdout(output):
                rk.command_doctor(SimpleNamespace(repo=str(repo), strict=False))
            self.assertIn("错误 0，警告 0", output.getvalue())
            # --strict 兼容参数同样通过
            output2 = StringIO()
            with redirect_stdout(output2):
                rk.command_doctor(SimpleNamespace(repo=str(repo), strict=True))
            self.assertIn("错误 0，警告 0", output2.getvalue())

    def test_doctor_always_strict_on_placeholders_and_nested_workspace_docs(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            arc = self.build_valid_v7_repo(repo)
            nested = arc / "工作区/需求档案/2026-12-26-日志导出/notes.md"
            nested.parent.mkdir(parents=True, exist_ok=True)
            nested.write_text("# 记录\n\n这里还有 TBD 和 implementation detail 以及 {{var}}。\n", encoding="utf-8")

            output = StringIO()
            with self.assertRaises(SystemExit), redirect_stdout(output):
                rk.command_doctor(SimpleNamespace(repo=str(repo), strict=False))
            report = output.getvalue()
            self.assertIn("含禁止占位/模板残留", report)
            self.assertIn("TBD", report)
            self.assertIn("implementation detail", report)
            self.assertIn("{{模板变量}}", report)

    def test_doctor_enforces_overview_4_sections_size_limit_and_vague_nav(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            arc = self.build_valid_v7_repo(repo)
            ov = arc / "后端服务/总览.md"
            huge = pad_chinese("超长总览测试段落", 12200)
            ov.write_text(
                f"""# 日志服务总览

## 边界与职责

{huge}

## 业务术语

| 术语 | 解释 | 代码对应物 |
| --- | --- | --- |
| 租户 | 园区组织边界 | `backend/src/main/java/com/acme/log/EsLogService.java#query` |

## 总体流程

1. 只有一步流程说明。

## 实现细节导航

| 文档 | 什么具体业务问题读这份文档 |
| --- | --- |
| [接口速查.md](接口速查.md) | 相关逻辑 |
| [业务规则.md](业务规则.md) | 核对跨接口不变量与分支判断表时读本页 |
| [数据模型.md](数据模型.md) | 核对数据模型字段与无持久化证据时读本页 |
| [开发指南.md](开发指南.md) | 新增能力与运行测试排障时读本页 |
""",
                encoding="utf-8",
            )
            output = StringIO()
            with self.assertRaises(SystemExit), redirect_stdout(output):
                rk.command_doctor(SimpleNamespace(repo=str(repo), strict=False))
            report = output.getvalue()
            self.assertIn("超过 12000 上限", report)
            self.assertIn("总体流程少于 3 个编号步骤", report)
            self.assertIn("实现细节导航描述过于笼统", report)
            self.assertIn("未链接同目录专题：日志组合查询.md", report)

    def test_doctor_enforces_naming_rules_and_mandatory_docs(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            arc = self.build_valid_v7_repo(repo)
            # 删除必备接口速查 + 添加 post-* 骨架与英文名专题
            (arc / "后端服务/接口速查.md").unlink()
            (arc / "后端服务/post-extra-action.md").write_text(
                (arc / "后端服务/日志组合查询.md").read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            (arc / "后端服务/query-helper.md").write_text(
                (arc / "后端服务/日志组合查询.md").read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            (arc / "前端应用/组件与状态.md").unlink()

            output = StringIO()
            with self.assertRaises(SystemExit), redirect_stdout(output):
                rk.command_doctor(SimpleNamespace(repo=str(repo), strict=False))
            report = output.getvalue()
            self.assertIn("后端模块缺少必备文档：接口速查.md", report)
            self.assertIn("前端模块缺少必备文档：组件与状态.md", report)
            self.assertIn("仍使用骨架文件名 `post-extra-action.md`", report)
            self.assertIn("专题文件名不含中文（`query-helper.md`）", report)

    def test_doctor_enforces_depth_anchors_coverage_and_broken_links(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            arc = self.build_valid_v7_repo(repo)
            # 1) 破坏接口速查字数；2) 删除日志组合查询触发写接口覆盖缺口；3) 在开发指南插入坏链但保留代码块内示例链接
            (arc / "后端服务/接口速查.md").write_text("# 接口速查\n\n太短\n", encoding="utf-8")
            (arc / "后端服务/日志组合查询.md").unlink()
            dev_path = arc / "后端服务/开发指南.md"
            dev_path.write_text(
                dev_path.read_text(encoding="utf-8")
                + "\n```markdown\n[代码块忽略](不存在代码内.md)\n```\n\n[真实坏链](不存在真实.md)\n",
                encoding="utf-8",
            )

            output = StringIO()
            with self.assertRaises(SystemExit), redirect_stdout(output):
                rk.command_doctor(SimpleNamespace(repo=str(repo), strict=False))
            report = output.getvalue()
            self.assertIn("内容过短", report)
            self.assertIn("写接口覆盖缺口：`POST /eslog/query`", report)
            self.assertIn("包含坏链：不存在真实.md", report)
            self.assertNotIn("不存在代码内.md", report)

    def test_doctor_detects_legacy_and_orphan_modules(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            arc = self.build_valid_v7_repo(repo)
            (arc / "INDEX.md").write_text("# 旧入口\n", encoding="utf-8")
            orphan_dir = arc / "未登记孤立模块"
            orphan_dir.mkdir(parents=True)
            (orphan_dir / "总览.md").write_text("# 孤立模块\n", encoding="utf-8")

            output = StringIO()
            with self.assertRaises(SystemExit), redirect_stdout(output):
                rk.command_doctor(SimpleNamespace(repo=str(repo), strict=False))
            report = output.getvalue()
            self.assertIn("旧布局残留", report)
            self.assertIn("未纳入 module-map/navigation 的孤立模块", report)

    def test_new_feature_archive_and_sync_use_workspace_paths(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            self.make_repo(repo)
            rk.command_init(SimpleNamespace(repo=str(repo)))
            rk.command_new_feature(SimpleNamespace(repo=str(repo), title="支持日志导出"))

            arc = repo / ".repo-knowledge"
            feature_dirs = list((arc / "工作区/需求档案").glob("*-支持日志导出"))
            self.assertEqual(1, len(feature_dirs))
            for fname in ("request.md", "spec.md", "implementation.md", "verification.md"):
                self.assertTrue((feature_dirs[0] / fname).exists())

            rk.command_archive(
                SimpleNamespace(
                    repo=str(repo),
                    feature=feature_dirs[0].name,
                    summary="新增导出接口",
                    files="backend/src/main/java/com/acme/log/EsLogController.java",
                )
            )
            impl_text = (feature_dirs[0] / "implementation.md").read_text(encoding="utf-8")
            self.assertIn("新增导出接口", impl_text)

            rk.command_sync(SimpleNamespace(repo=str(repo), since=None))
            sync_files = list((arc / "工作区/同步收件箱").glob("sync-*.md"))
            self.assertEqual(1, len(sync_files))

    def test_technical_layer_classes_converge_on_one_business_module(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            paths = [
                root / "src/main/java/com/acme/mapper/EmployeeMapper.java",
                root / "src/main/java/com/acme/service/impl/EmployeeServiceImpl.java",
                root / "src/main/java/com/acme/controller/EmployeeController.java",
                root / "src/test/java/com/acme/service/EmployeeServiceTest.java",
            ]
            self.assertEqual(
                {"Employee"},
                {rk.guess_module(path, root) for path in paths},
            )

    def test_multilanguage_endpoint_extraction(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            py_file = root / "app.py"
            py_file.write_text('@router.post("/v1/devices/upgrade")\ndef upgrade(): pass\n', encoding="utf-8")
            go_file = root / "routes.go"
            go_file.write_text('r.DELETE("/v1/devices/:id", deleteDevice)\n', encoding="utf-8")
            ts_file = root / "device.controller.ts"
            ts_file.write_text("@Controller('devices')\nclass C { @Patch('status') update() {} }\n", encoding="utf-8")

            self.assertIn("POST /v1/devices/upgrade", rk.extract_endpoints(py_file))
            self.assertIn("DELETE /v1/devices/:id", rk.extract_endpoints(go_file))
            self.assertIn("PATCH /devices/status", rk.extract_endpoints(ts_file))

    def test_doctor_validates_chinese_flow_doc_and_anchors(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            arc = self.build_valid_v7_repo(repo)
            bdir = arc / "后端服务"
            # 添加一份跨接口长流程中文文档并在总览链接
            flow_path = bdir / "日志排查端到端流程.md"
            flow_path.write_text(
                f"""# 日志服务：日志排查端到端流程

## 业务场景与触发条件

当园区设备离线告警触发时，运维人员先探活日志服务，再按租户与时间窗口组合查询异常日志并定位根因。{pad_chinese("该跨接口长流程串联存活探测与分页检索，", 500)}

## 跨接口完整链路

1. 监控或运维控制台首先请求 `GET /eslog/health`，由 `backend/src/main/java/com/acme/log/EsLogController.java#health` 确认服务进程存活。
2. 运维在列表页设置时间窗口与关键字，触发 `POST /eslog/query` 进入 `backend/src/main/java/com/acme/log/EsLogController.java#query`。
3. 业务入口调用 `backend/src/main/java/com/acme/log/EsLogService.java#query` 注入租户范围并校验时间保留期。
4. 查询引擎执行过滤与分页排序，返回标准化分页对象与命中总数。
5. 前端展示结果并允许跳转详情核验上下文；若任一步失败，按统一错误码返回可重试提示。

## 数据读写与副作用

整条流程仅读取日志索引并记录异步查询审计，不修改业务主表状态，可安全重复执行。{pad_chinese("跨接口调用在权限失败时立即短路，", 500)}

## 源码与测试证据

- `backend/src/main/java/com/acme/log/EsLogController.java#health`
- `backend/src/main/java/com/acme/log/EsLogController.java#query`
- `backend/src/main/java/com/acme/log/EsLogService.java#query`
- `backend/src/test/java/com/acme/log/EsLogServiceTest.java#queryUsesTenantScope`
""",
                encoding="utf-8",
            )
            ov = bdir / "总览.md"
            ov.write_text(
                ov.read_text(encoding="utf-8")
                + "| [日志排查端到端流程.md](日志排查端到端流程.md) | 需要理解探活与日志查询串联的跨接口完整排障链路时读本页 |\n",
                encoding="utf-8",
            )
            output = StringIO()
            with redirect_stdout(output):
                rk.command_doctor(SimpleNamespace(repo=str(repo), strict=False))
            self.assertIn("错误 0，警告 0", output.getvalue())

            # 删除符号锚点应触发锚点不足警告
            flow_path.write_text(
                flow_path.read_text(encoding="utf-8").replace("#health", "").replace("#query", ""),
                encoding="utf-8",
            )
            output2 = StringIO()
            with self.assertRaises(SystemExit), redirect_stdout(output2):
                rk.command_doctor(SimpleNamespace(repo=str(repo), strict=False))
            self.assertIn("少于 2 个 `文件#符号` 锚点", output2.getvalue())

    def test_multi_module_context_and_service_overview_doctor_checks(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            self.make_repo(repo)
            rk.command_init(SimpleNamespace(repo=str(repo)))
            arc = repo / ".repo-knowledge"
            # 前端未归并时是多模块服务，context 应输出 服务总览 -> 模块总览 -> 模块内专题
            output = StringIO()
            with redirect_stdout(output):
                rk.command_context(SimpleNamespace(repo=str(repo), query="前端 FilterBar List 页面", limit=2))
            report = output.getvalue()
            self.assertIn("1\t根总览\t.repo-knowledge/总览.md", report)
            self.assertIn("2\t服务总览\t.repo-knowledge/前端应用/服务总览.md", report)
            self.assertIn("3\t模块总览\t.repo-knowledge/前端应用/", report)
            self.assertIn("4\t模块内专题\t.repo-knowledge/前端应用/", report)
            self.assertIn("5\t源码核验", report)

            # 破坏服务总览缺少章节与漏链模块，doctor 应拦截
            (arc / "前端应用/服务总览.md").write_text("# 残缺服务总览\n\n## 边界与职责\n\n很短\n", encoding="utf-8")
            doc_out = StringIO()
            with self.assertRaises(SystemExit), redirect_stdout(doc_out):
                rk.command_doctor(SimpleNamespace(repo=str(repo), strict=False))
            doc_report = doc_out.getvalue()
            self.assertIn("前端应用/服务总览.md 缺少章节：模块导航", doc_report)
            self.assertIn("前端应用/服务总览.md 未链接下属模块：log/总览.md", doc_report)


if __name__ == "__main__":
    unittest.main()
