# 语言扫描提示（v7）

v7 知识库结构与编程语言无关，下述提示用于在阶段 1（建库映射）和阶段 2（源码取证）提高扫描与模块划分准确度。

## Java / Kotlin

- **构建与边界**：优先查看 `pom.xml`、`build.gradle`、`settings.gradle`、`src/main/java` 与 `src/test/java`。多模块 Maven/Gradle 仓库按部署单元命名中文服务目录；仅被单一服务依赖的 `*-common` 通过 `system-merges` 并入宿主，被多服务依赖的公共库独立建 `<公共组件库>/`。
- **模块归并**：在 `工作区/机械数据/module-map.json` 中把同一业务能力的 Controller、Service、Repository/Mapper、Entity 与 DTO 归并到同一中文业务模块名，严禁保留技术层目录名。
- **深挖重点**：沿 `@GetMapping`/`@PostMapping`/`@RequestMapping` 等入口追进 Service 方法体、领域规则、SQL/ORM/ES 查询、`@Transactional` 边界、异常处理、缓存/消息副作用与单元测试；简单读接口入 `接口速查.md`，写操作与复杂查询建独立中文接口详解。

## TypeScript / Vue 3 / React

- **构建与边界**：优先查看 `package.json`、`vite.config.*`、`tsconfig.json`、router、stores、views/pages、components、composables/hooks 与 API 客户端。
- **页面与组件区分**：逐个用户可达页面或独立业务 View（通常位于 `views/`、`pages/`）建独立中文页面详解；跨页面复用的通用组件与共享 store/composable 归入 `组件与状态.md`，避免把 `components/` 下的纯展示小组件误建为页面。
- **深挖重点**：追踪路由守卫、首屏初始化、组件树与 props/emits 契约、状态生命周期、watch/effect、异步竞态、防抖与前后端字段/枚举对齐。

## Python（FastAPI / Flask / Django / 脚本）

- **构建与边界**：优先查看 `pyproject.toml`、`requirements.txt`、应用入口与 `tests/`。脚本工具集若未被自动识别，通过 `module-map.json` 的 `extra-systems` 登记。
- **深挖重点**：追踪 `@app.post`/`@router.get`/视图函数、依赖注入（鉴权/DB Session）、Pydantic 校验、ORM 事务与异步任务（Celery/RQ）；区分公开 API 与内部 CLI/定时脚本。

## Go

- **构建与边界**：优先查看 `go.mod`、`cmd/`、`internal/`、`pkg/`。每个独立可执行入口（`cmd/<svc>`）通常对应一个服务，共享 `pkg/` 视依赖方数量决定独立目录或 `system-merges`。
- **深挖重点**：追踪路由注册（Gin/Echo/net/http）、中间件、context 超时与取消、goroutine 并发控制、数据库事务与错误包装链。

## C / C++

- **构建与边界**：优先查看 `CMakeLists.txt`、`Makefile`、`meson.build`、`include/`、`src/`、`tests/`。公共头文件与导出函数通常比源文件目录更能定义模块契约，按公共库形态（`能力详解.md` + `开发指南.md`）沉淀。
- **深挖重点**：明确内存与资源所有权、生命周期、线程/锁/中断约束、编译宏、平台假设与错误码约定。

## 通用原则

- 构建文件是架构证据，测试是行为证据，提交信息仅作意图推断线索。
- 标明自动生成文件及来源，不把生成代码作为主要锚点。
- 前后端同仓时，分别在各自模块（或同服务下的 `前端/<模块>` 与 `后端/<模块>` 组）建档，并在接口契约处互链。
