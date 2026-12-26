#!/usr/bin/env python3
"""为代码仓维护 v7 中文分层、可版本化、面向人和 Agent 的工程知识库。"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote

SCHEMA_VERSION = 7

# v7 工作区与固定标准文件名（doctor 强依赖）
WORKSPACE_DIR = "工作区"
MECHANICAL_DIR = f"{WORKSPACE_DIR}/机械数据"
FEATURES_DIR = f"{WORKSPACE_DIR}/需求档案"
DECISIONS_DIR = f"{WORKSPACE_DIR}/决策记录"
INBOX_DIR = f"{WORKSPACE_DIR}/同步收件箱"

ROOT_OVERVIEW = "总览.md"
SERVICE_OVERVIEW = "服务总览.md"
MODULE_OVERVIEW = "总览.md"
API_QUICKREF = "接口速查.md"
BUSINESS_RULES = "业务规则.md"
DATA_MODEL = "数据模型.md"
DEVELOPMENT_GUIDE = "开发指南.md"
COMPONENTS_STATE = "组件与状态.md"
CAPABILITIES_DETAIL = "能力详解.md"

STANDARD_FILENAMES = {
    ROOT_OVERVIEW,
    SERVICE_OVERVIEW,
    API_QUICKREF,
    BUSINESS_RULES,
    DATA_MODEL,
    DEVELOPMENT_GUIDE,
    COMPONENTS_STATE,
    CAPABILITIES_DETAIL,
}

LEGACY_ROOT_ENTRIES = {
    "INDEX.md": "总览.md",
    "systems": "<服务中文名>/（按部署单元直接放在 .repo-knowledge/ 根下）",
    "inventory": f"{MECHANICAL_DIR}/",
    "features": f"{FEATURES_DIR}/",
    "decisions": f"{DECISIONS_DIR}/",
    "inbox": f"{INBOX_DIR}/",
}

LEGACY_STANDARD_FILES = {
    "overview.md": "总览.md 或 服务总览.md",
    "api.md": "接口速查.md",
    "rules.md": "业务规则.md",
    "business-rules.md": "业务规则.md",
    "data-model.md": "数据模型.md",
    "development.md": "开发指南.md",
    "components-and-state.md": "组件与状态.md",
    "capabilities.md": "能力详解.md",
    "use-cases.md": "中文业务命名的流程/用例详解",
}

IGNORE_DIRS = {
    ".git", ".repo-knowledge", "node_modules", "dist", "build", "target",
    ".gradle", ".idea", ".vscode", "__pycache__", "coverage", "vendor",
    ".venv", "venv", ".next", ".nuxt", "out",
}
SOURCE_EXTS = {
    ".java", ".kt", ".ts", ".tsx", ".vue", ".js", ".jsx", ".py",
    ".go", ".rs", ".c", ".h", ".hpp", ".cpp", ".cc", ".cs",
}
EXTRA_SCRIPT_EXTS = SOURCE_EXTS | {".sh", ".bash", ".zsh", ".ps1", ".bat", ".sql", ".yaml", ".yml", ".toml"}
MANIFESTS = {
    "package.json", "pom.xml", "build.gradle", "build.gradle.kts", "settings.gradle",
    "settings.gradle.kts", "Cargo.toml", "go.mod", "pyproject.toml", "requirements.txt",
    "CMakeLists.txt", "Makefile", "meson.build", "vite.config.ts", "vite.config.js",
}
FRONTEND_HINTS = {"frontend", "front-end", "web", "ui", "client", "admin", "h5", "app", "portal"}
BACKEND_HINTS = {"backend", "back-end", "server", "service", "services", "api", "gateway"}
SHARED_LIB_HINTS = {"common", "commons", "shared", "sdk", "lib", "libs", "core-lib", "utils"}
LAYER_DIRS = {
    "controller", "controllers", "service", "services", "repository", "repositories",
    "dao", "mapper", "mappers", "entity", "entities", "model", "models", "domain",
    "api", "apis", "view", "views", "page", "pages", "component", "components",
    "store", "stores", "composable", "composables", "handler", "handlers", "route", "routes",
    "dto", "vo", "bo", "po", "schema", "schemas", "router", "routers",
}
TECHNICAL_SUFFIXES = (
    "controller", "serviceimpl", "service", "repository", "mapper", "dao",
    "entity", "model", "api", "view", "page", "component", "store",
    "handler", "route", "router", "dto", "vo", "test", "tests",
)
WRITE_HTTP_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
SKELETON_PREFIX_RE = re.compile(r"^(?:post|put|delete|patch|get|page|interface)-", re.I)
CJK_RE = re.compile(r"[\u4e00-\u9fff]")
VAGUE_NAV_PHRASES = (
    "相关逻辑", "实现细节", "其他功能", "详见文档", "接口说明", "页面说明",
    "详细说明", "具体实现", "见详情", "常规操作", "通用功能", "模块实现",
)


def configure_stdio() -> None:
    """兼容 Windows 终端，避免输出中文时发生编码异常。"""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except OSError:
                pass


def now_stamp() -> str:
    return datetime.now().strftime("%Y-%m-%d-%H%M%S")


def today() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def slugify(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "-", text)
    return re.sub(r"-+", "-", text).strip("-") or "未命名"


def sanitize_segment(text: str) -> str:
    cleaned = text.strip()
    cleaned = re.sub(r'[<>:"\\|?*\x00-\x1f]+', "-", cleaned)
    cleaned = re.sub(r"-+", "-", cleaned).strip(".- ")
    if not cleaned or cleaned in {".", ".."}:
        return "未命名"
    return cleaned


def normalize_module_key(raw: str) -> str:
    """规范化模块名，支持单级名或 `组/模块` 两级结构，禁止空组或路径穿越。"""
    parts = [
        sanitize_segment(part)
        for part in raw.replace("\\", "/").split("/")
        if part.strip() and part.strip() not in {".", ".."}
    ]
    if not parts:
        return "核心模块"
    return "/".join(parts)


def repo_root(path: str | Path) -> Path:
    return Path(path).resolve()


def archive_root(repo: Path) -> Path:
    return repo / ".repo-knowledge"


def mechanical_root(arc: Path) -> Path:
    return arc / WORKSPACE_DIR / "机械数据"


def features_root(arc: Path) -> Path:
    return arc / WORKSPACE_DIR / "需求档案"


def decisions_root(arc: Path) -> Path:
    return arc / WORKSPACE_DIR / "决策记录"


def inbox_root(arc: Path) -> Path:
    return arc / WORKSPACE_DIR / "同步收件箱"


def rel(path: Path, root: Path) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()


def write_if_missing(path: Path, content: str) -> bool:
    if path.exists():
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return True


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def run_git(repo: Path, args: list[str]) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            ["git", "-c", "core.quotepath=false", *args],
            cwd=repo,
            text=True,
            encoding="utf-8",
            errors="replace",
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
    except FileNotFoundError:
        return 127, ""
    return proc.returncode, proc.stdout.strip()


def walk_source_files(root: Path, repo: Path, exts: set[str] | None = None) -> list[Path]:
    allowed_exts = exts if exts is not None else SOURCE_EXTS
    files: list[Path] = []
    if not root.exists():
        return files
    if root.is_file():
        return [root] if archive_root(repo) not in root.parents else []
    for current, dirs, names in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in IGNORE_DIRS and not d.startswith(".cache"))
        for name in names:
            path = Path(current) / name
            if path.suffix.lower() in allowed_exts or name in MANIFESTS:
                files.append(path)
    return sorted(p for p in files if archive_root(repo) not in p.parents)


def detect_stack(files: list[Path]) -> list[str]:
    names = {f.name for f in files}
    suffixes = {f.suffix.lower() for f in files}
    stacks: list[str] = []
    if names & {"pom.xml", "build.gradle", "build.gradle.kts"} or suffixes & {".java", ".kt"}:
        stacks.append("Java/Kotlin")
    if "package.json" in names or suffixes & {".ts", ".tsx", ".vue", ".js", ".jsx"}:
        stacks.append("TypeScript/JavaScript")
    if "Cargo.toml" in names or ".rs" in suffixes:
        stacks.append("Rust")
    if "go.mod" in names or ".go" in suffixes:
        stacks.append("Go")
    if names & {"pyproject.toml", "requirements.txt"} or ".py" in suffixes:
        stacks.append("Python")
    if names & {"CMakeLists.txt", "Makefile", "meson.build"} or suffixes & {".c", ".h", ".cpp"}:
        stacks.append("C/C++")
    if suffixes & {".sh", ".bash", ".ps1"}:
        stacks.append("Shell/脚本")
    return stacks or ["通用工程"]


def classify_system(name: str, files: list[Path], multi_sibling: bool = False) -> str:
    lowered = name.lower()
    if lowered in FRONTEND_HINTS:
        return "前端应用"
    if lowered in BACKEND_HINTS:
        return "后端服务"
    if name in {".", "root"}:
        return "主工程"
    if not multi_sibling:
        if any(p.suffix.lower() == ".vue" for p in files):
            return "前端应用"
        if any(p.suffix.lower() in {".java", ".kt", ".go"} for p in files):
            return "后端服务"
    return sanitize_segment(name)


def system_kind(name: str, files: list[Path], has_endpoints: bool = False) -> str:
    lowered = name.lower()
    suffixes = {p.suffix.lower() for p in files}
    if lowered in FRONTEND_HINTS or suffixes & {".vue", ".tsx", ".jsx"}:
        return "frontend"
    if lowered in BACKEND_HINTS:
        return "backend"
    tokens = set(re.split(r"[^a-z0-9]+", lowered))
    if (tokens & SHARED_LIB_HINTS) and not has_endpoints:
        return "general"
    if suffixes & {".java", ".kt", ".go", ".rs", ".cs", ".py"}:
        return "backend"
    return "general"


def effective_module_kind(system_kind_val: str, module_key: str) -> str:
    """当模块名为 `组/模块` 且组名为 前端/后端 时，由组名决定文档形态。"""
    if "/" in module_key:
        group = module_key.split("/", 1)[0].strip()
        if group == "前端":
            return "frontend"
        if group == "后端":
            return "backend"
    return system_kind_val


def discover_system_roots(repo: Path) -> list[tuple[str, Path]]:
    """保守识别顶层服务/组件边界；复杂仓库通过 module-map.json 调整名称与合并关系。"""
    candidates: list[tuple[Path, list[Path]]] = []
    for child in sorted(repo.iterdir()):
        if not child.is_dir() or child.name in IGNORE_DIRS or child.name.startswith("."):
            continue
        files = walk_source_files(child, repo)
        if not files:
            continue
        near_manifest = any(p.parent == child and p.name in MANIFESTS for p in files)
        explicit_name = child.name.lower() in FRONTEND_HINTS | BACKEND_HINTS
        if near_manifest or explicit_name:
            candidates.append((child, files))
    multi = len(candidates) >= 2
    children = [(classify_system(child.name, files, multi_sibling=multi), child) for child, files in candidates]
    if len(children) >= 2 or any(name in {"前端应用", "后端服务"} for name, _ in children):
        return children
    return [("主工程", repo)]


def source_relative_parts(path: Path, system_root: Path) -> list[str]:
    parts = list(path.relative_to(system_root).parts[:-1])
    joined = "/".join(parts)
    markers = [
        "src/main/java/", "src/main/kotlin/", "src/test/java/", "src/test/kotlin/",
        "src/", "tests/", "test/", "lib/", "app/",
    ]
    for marker in markers:
        if marker in joined + "/":
            tail = (joined + "/").split(marker, 1)[1].strip("/")
            return [p for p in tail.split("/") if p]
    return parts


def guess_module(path: Path, system_root: Path) -> str:
    if path.name in MANIFESTS:
        return "工程配置"
    dirs = source_relative_parts(path, system_root)
    lowered = [p.lower() for p in dirs]
    for i, part in enumerate(lowered):
        if part in LAYER_DIRS:
            for candidate in dirs[i + 1:]:
                if candidate.lower() not in LAYER_DIRS | {"impl", "implementation"}:
                    return candidate
            stem = path.stem
            previous = None
            while previous != stem:
                previous = stem
                stem = re.sub(
                    rf"(?:{'|'.join(TECHNICAL_SUFFIXES)})$",
                    "",
                    stem,
                    flags=re.I,
                )
            return stem or part
    if any(marker in path.as_posix() for marker in ("src/main/java/", "src/main/kotlin/", "src/test/java/", "src/test/kotlin/")):
        return dirs[-1] if dirs else "核心"
    if dirs:
        return dirs[0]
    return "核心"


def extract_symbols(path: Path) -> list[str]:
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return []
    patterns = [
        r"\b(?:class|interface|enum|record|struct|trait)\s+([A-Za-z_][A-Za-z0-9_]*)",
        r"\b(?:function|def|fn)\s+([A-Za-z_][A-Za-z0-9_]*)",
        r"\b(?:export\s+)?(?:const|let|var)\s+([A-Za-z_][A-Za-z0-9_]*)",
        r"^\s*(?:public\s+|private\s+|protected\s+)?[A-Za-z_][\w<>, ?\[\]]*\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(",
    ]
    found: list[str] = []
    for pattern in patterns:
        found.extend(m.group(1) for m in re.finditer(pattern, text, flags=re.MULTILINE))
    return list(dict.fromkeys(found))[:20]


def extract_routes(path: Path) -> list[str]:
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return []
    patterns = [
        r"@(?:RequestMapping|GetMapping|PostMapping|PutMapping|DeleteMapping|PatchMapping)\s*\(\s*(?:value\s*=\s*)?[\"']([^\"']+)",
        r"@(?:Controller|Get|Post|Put|Delete|Patch)\s*\(\s*[\"']([^\"']+)",
        r"@(?:app|router|bp)\.(?:get|post|put|delete|patch|route)\s*\(\s*[\"']([^\"']+)",
        r"\b(?:router|app|client|http|axios|r|e|group)\.(?:get|post|put|delete|patch|GET|POST|PUT|DELETE|PATCH)\s*\(\s*[\"']([^\"']+)",
        r"\bpath\s*:\s*[\"']([^\"']+)[\"']",
        r"\b(?:url|endpoint)\s*:\s*[\"']([^\"']+)[\"']",
    ]
    routes: list[str] = []
    for pattern in patterns:
        routes.extend(m.group(1) for m in re.finditer(pattern, text, flags=re.MULTILINE))
    bases = re.findall(r"@RequestMapping\s*\(\s*(?:value\s*=\s*)?[\"']([^\"']+)", text)
    methods = re.findall(r"@(?:GetMapping|PostMapping|PutMapping|DeleteMapping|PatchMapping)\s*\(\s*(?:value\s*=\s*)?[\"']([^\"']+)", text)
    for base in bases:
        for method in methods:
            routes.append(f"{base.rstrip('/')}/{method.lstrip('/')}")
    return list(dict.fromkeys(routes))[:20]


def extract_endpoints(path: Path) -> list[str]:
    """提取带 HTTP 方法的入口端点（兼容 Spring / FastAPI / Flask / Express / Go / NestJS）。"""
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return []
    endpoints: list[str] = []
    spring_methods = {
        "GetMapping": "GET",
        "PostMapping": "POST",
        "PutMapping": "PUT",
        "DeleteMapping": "DELETE",
        "PatchMapping": "PATCH",
    }
    bases = re.findall(
        r"@(?:RequestMapping|Controller)\s*\(\s*(?:value\s*=\s*)?[\"']([^\"']+)",
        text,
    )
    base = bases[0] if bases else ""
    for annotation, raw_path in re.findall(
        r"@(GetMapping|PostMapping|PutMapping|DeleteMapping|PatchMapping)"
        r"(?:\s*\(\s*(?:value\s*=\s*)?[\"']([^\"']*)[\"'][^)]*\))?",
        text,
    ):
        combined = f"{base.rstrip('/')}/{raw_path.lstrip('/')}" if base else (raw_path or "/")
        endpoints.append(f"{spring_methods[annotation]} {combined or '/'}")
    for method, raw_path in re.findall(
        r"@(Get|Post|Put|Delete|Patch)\s*\(\s*(?:[\"']([^\"']*)[\"'])?\s*\)",
        text,
    ):
        combined = f"/{base.strip('/')}/{raw_path.lstrip('/')}" if base else (raw_path or "/")
        endpoints.append(f"{method.upper()} {combined.replace('//', '/')}")
    for method, raw_path in re.findall(
        r"@(?:app|router|bp)\.(get|post|put|delete|patch)\s*\(\s*[\"']([^\"']+)",
        text,
        flags=re.I,
    ):
        endpoints.append(f"{method.upper()} {raw_path}")
    for method, raw_path in re.findall(
        r"\b(?:router|app|client|http|axios|r|e|group)\.(get|post|put|delete|patch|GET|POST|PUT|DELETE|PATCH)"
        r"\s*\(\s*[\"']([^\"']+)",
        text,
    ):
        endpoints.append(f"{method.upper()} {raw_path}")
    return list(dict.fromkeys(endpoints))[:30]


def scan_repo(repo: Path) -> dict:
    systems: dict[str, dict] = {}
    total = 0
    used_slugs: Counter[str] = Counter()
    for display_name, root in discover_system_roots(repo):
        files = walk_source_files(root, repo)
        total += len(files)
        base_slug = slugify(root.name if root != repo else "main")
        used_slugs[base_slug] += 1
        system_slug = base_slug if used_slugs[base_slug] == 1 else f"{base_slug}-{used_slugs[base_slug]}"
        modules: dict[str, list[dict]] = defaultdict(list)
        has_endpoints = False
        for path in files:
            if path.name in MANIFESTS:
                continue
            module = guess_module(path, root)
            endpoints = extract_endpoints(path)
            if endpoints:
                has_endpoints = True
            modules[module].append({
                "path": rel(path, repo),
                "symbols": extract_symbols(path),
                "routes": extract_routes(path),
                "endpoints": endpoints,
            })
        systems[system_slug] = {
            "name": display_name,
            "kind": system_kind(root.name if root != repo else display_name, files, has_endpoints=has_endpoints),
            "root": "." if root == repo else rel(root, repo),
            "stacks": detect_stack(files),
            "file_count": len(files),
            "modules": dict(sorted(modules.items())),
        }
    return {
        "schema_version": SCHEMA_VERSION,
        "repo": str(repo),
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "file_count": total,
        "systems": systems,
    }


def default_module_map(scan: dict) -> dict:
    return {
        "_instructions": (
            "v7 四维映射配置：system-names 映射子系统 slug 到中文服务目录名；"
            "systems 映射机械候选名到中文业务模块名（支持 `组/模块`，组名为 前端/后端 时决定文档形态）；"
            "system-merges 将仅被单一服务依赖的公共库并入宿主服务；"
            "extra-systems 补充未被自动发现的脚本/工具目录。修改后运行 scan --update 生效。"
        ),
        "system-names": {
            system_slug: system["name"]
            for system_slug, system in scan["systems"].items()
        },
        "systems": {
            system_slug: {module: module for module in system["modules"]}
            for system_slug, system in scan["systems"].items()
        },
        "system-merges": {},
        "extra-systems": {},
    }


def build_extra_system_entry(repo: Path, slug: str, cfg: dict) -> dict:
    name = sanitize_segment(str(cfg.get("name") or slug))
    kind = str(cfg.get("kind") or "general")
    if kind not in {"backend", "frontend", "general"}:
        kind = "general"
    root_rel = str(cfg.get("root") or ".")
    raw_modules = cfg.get("modules") or {}
    modules: dict[str, list[dict]] = {}
    collected_files: list[Path] = []
    if isinstance(raw_modules, list):
        raw_modules = {str(item): [] for item in raw_modules}
    for mod_name, targets in raw_modules.items():
        norm_mod = normalize_module_key(str(mod_name))
        entries: list[dict] = []
        if isinstance(targets, str):
            targets = [targets]
        for target in (targets or []):
            target_path = (repo / target).resolve()
            if target_path.exists():
                found = walk_source_files(target_path, repo, exts=EXTRA_SCRIPT_EXTS)
                if not found and target_path.is_file():
                    found = [target_path]
                for file_path in found:
                    collected_files.append(file_path)
                    entries.append({
                        "path": rel(file_path, repo),
                        "symbols": extract_symbols(file_path),
                        "routes": extract_routes(file_path),
                        "endpoints": extract_endpoints(file_path),
                    })
            else:
                entries.append({
                    "path": str(target).replace("\\", "/"),
                    "symbols": [],
                    "routes": [],
                    "endpoints": [],
                })
        modules[norm_mod] = entries
    if not modules and root_rel != "." and (repo / root_rel).exists():
        found = walk_source_files(repo / root_rel, repo, exts=EXTRA_SCRIPT_EXTS)
        collected_files.extend(found)
        modules["核心脚本"] = [
            {
                "path": rel(p, repo),
                "symbols": extract_symbols(p),
                "routes": extract_routes(p),
                "endpoints": extract_endpoints(p),
            }
            for p in found
        ]
    return {
        "name": name,
        "kind": kind,
        "root": root_rel,
        "stacks": detect_stack(collected_files) if collected_files else ["脚本/工具"],
        "file_count": len(collected_files) or sum(len(v) for v in modules.values()),
        "modules": dict(sorted(modules.items())),
    }


def apply_module_map(scan: dict, arc: Path, repo: Path | None = None) -> dict:
    """应用四维 module-map.json，并计算每个服务的 v7 目录布局（单模块平铺 / 多模块分层）。"""
    path = mechanical_root(arc) / "module-map.json"
    try:
        configured = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        configured = {}

    # 1. system-merges：将仅被单一服务依赖的公共库并入宿主并合并文件数
    merges = configured.get("system-merges") or {}
    if isinstance(merges, dict):
        for source_slug, host_slug in list(merges.items()):
            if (
                source_slug in scan["systems"]
                and host_slug in scan["systems"]
                and source_slug != host_slug
            ):
                source_sys = scan["systems"].pop(source_slug)
                host_sys = scan["systems"][host_slug]
                host_sys["file_count"] = int(host_sys.get("file_count", 0)) + int(source_sys.get("file_count", 0))
                host_sys["stacks"] = list(dict.fromkeys([*host_sys.get("stacks", []), *source_sys.get("stacks", [])]))
                host_sys.setdefault("merged_from", []).append(source_slug)
                source_mappings = (configured.get("systems") or {}).get(source_slug, {})
                for cand, entries in source_sys.get("modules", {}).items():
                    mapped_cand = source_mappings.get(cand, cand)
                    host_sys["modules"].setdefault(mapped_cand, []).extend(entries)

    # 2. extra-systems：补充额外脚本/工具目录
    extra_systems = configured.get("extra-systems") or {}
    actual_repo = repo or arc.parent
    if isinstance(extra_systems, dict):
        for extra_slug, cfg in extra_systems.items():
            if isinstance(cfg, dict):
                scan["systems"][str(extra_slug)] = build_extra_system_entry(actual_repo, str(extra_slug), cfg)
    elif isinstance(extra_systems, list):
        for idx, cfg in enumerate(extra_systems, start=1):
            if isinstance(cfg, dict):
                extra_slug = slugify(str(cfg.get("slug") or cfg.get("name") or f"extra-{idx}"))
                scan["systems"][extra_slug] = build_extra_system_entry(actual_repo, extra_slug, cfg)

    # 3. systems：机械候选名 -> 业务模块名（或 组/模块）
    system_mappings_all = configured.get("systems") or {}
    for system_slug, system in scan["systems"].items():
        mappings = system_mappings_all.get(system_slug, {}) if isinstance(system_mappings_all, dict) else {}
        merged: dict[str, list[dict]] = defaultdict(list)
        for candidate, entries in system.get("modules", {}).items():
            raw_target = mappings.get(candidate, candidate) if isinstance(mappings, dict) else candidate
            if not isinstance(raw_target, str) or not raw_target.strip():
                raw_target = candidate
            target = normalize_module_key(raw_target)
            merged[target].extend(entries)
        system["modules"] = dict(sorted(merged.items()))

    # 4. system-names：子系统 slug -> 中文服务文件夹名 + 布局计算
    system_names = configured.get("system-names") or {}
    used_dir_names: Counter[str] = Counter()
    for system_slug, system in scan["systems"].items():
        custom_name = system_names.get(system_slug) if isinstance(system_names, dict) else None
        display_name = sanitize_segment(custom_name) if isinstance(custom_name, str) and custom_name.strip() else sanitize_segment(system.get("name") or system_slug)
        if display_name == WORKSPACE_DIR:
            display_name = f"{display_name}服务"
        used_dir_names[display_name] += 1
        dir_name = display_name if used_dir_names[display_name] == 1 else f"{display_name}-{used_dir_names[display_name]}"
        system["name"] = display_name
        system["dir_name"] = dir_name

        module_keys = list(system["modules"].keys())
        has_group = any("/" in key for key in module_keys)
        if len(module_keys) <= 1 and not has_group:
            system["layout"] = "single"
            system["overview"] = f"{dir_name}/{ROOT_OVERVIEW}"
        else:
            system["layout"] = "multi"
            system["overview"] = f"{dir_name}/{SERVICE_OVERVIEW}"

        module_meta: dict[str, dict] = {}
        for mod_key in module_keys:
            mod_kind = effective_module_kind(system.get("kind", "general"), mod_key)
            if system["layout"] == "single":
                mod_dir = dir_name
            else:
                mod_dir = f"{dir_name}/{mod_key}"
            module_meta[mod_key] = {
                "dir": mod_dir,
                "overview": f"{mod_dir}/{MODULE_OVERVIEW}",
                "kind": mod_kind,
            }
        system["module_meta"] = module_meta

    scan["file_count"] = sum(int(s.get("file_count", 0)) for s in scan["systems"].values())
    return scan


def leaf_routes(entries: list[dict]) -> list[str]:
    """保留最具体的路由，避免同时为 `/x`、`/query`、`/x/query` 重复建档。"""
    routes = list(dict.fromkeys(r for item in entries for r in item.get("routes", [])))
    absolute = [route for route in routes if route.startswith("/")]
    leaves = [
        route for route in absolute
        if not any(
            other != route and other.startswith(route.rstrip("/") + "/")
            for other in absolute
        )
    ]
    return leaves or routes


def backend_entrypoints(entries: list[dict]) -> list[str]:
    endpoints = list(dict.fromkeys(
        endpoint
        for item in entries
        for endpoint in item.get("endpoints", [])
    ))
    return endpoints or leaf_routes(entries)


def is_write_endpoint(endpoint: str) -> bool:
    parts = endpoint.strip().split(None, 1)
    return bool(parts and parts[0].upper() in WRITE_HTTP_METHODS)


def backend_write_entrypoints(entries: list[dict]) -> list[str]:
    endpoints = backend_entrypoints(entries)
    return [ep for ep in endpoints if is_write_endpoint(ep)]


def frontend_page_entries(entries: list[dict]) -> list[dict]:
    """识别前端页面/独立 View，避免把 components/ 下的通用小组件误建为页面文档。"""
    explicit_pages = [
        item for item in entries
        if any(part.lower() in {"view", "views", "page", "pages"} for part in Path(item["path"]).parts)
        or re.search(r"(?:view|page|list|detail|edit|index|home)\.(?:vue|tsx|jsx)$", Path(item["path"]).name, re.I)
    ]
    if explicit_pages:
        return explicit_pages
    fallback_pages = [
        item for item in entries
        if Path(item["path"]).suffix.lower() in {".vue", ".tsx", ".jsx"}
        and not any(part.lower() in {"component", "components"} for part in Path(item["path"]).parts)
    ]
    return fallback_pages


def skeleton_endpoint_filename(endpoint: str, used: set[str]) -> str:
    """为后端写接口生成 `post-*`（或对应方法前缀）骨架文件名；填充后必须重命名为中文。"""
    parts = endpoint.strip().split(None, 1)
    if len(parts) == 2 and parts[0].upper() in WRITE_HTTP_METHODS | {"GET"}:
        prefix = parts[0].lower()
        body = slugify(parts[1]).strip("-") or "root"
    else:
        prefix = "post"
        body = slugify(endpoint).strip("-") or "root"
    candidate = f"{prefix}-{body}.md"
    index = 2
    while candidate in used:
        candidate = f"{prefix}-{body}-{index}.md"
        index += 1
    used.add(candidate)
    return candidate


def skeleton_page_filename(page_path: str, used: set[str]) -> str:
    base = slugify(Path(page_path).stem).strip("-") or "main"
    candidate = f"page-{base}.md"
    index = 2
    while candidate in used:
        candidate = f"page-{base}-{index}.md"
        index += 1
    used.add(candidate)
    return candidate


def api_quickref_template(module: str, entries: list[dict]) -> str:
    endpoints = backend_entrypoints(entries)
    rows = "\n".join(
        f"| `{ep}` | 待调查业务用途 | 待调查入口与实现文件#符号 | 简单接口在此补充规则；核心接口链接中文详解 |"
        for ep in endpoints
    ) or "| 待调查接口 | 待调查业务用途 | 待调查入口与实现文件#符号 | 简单接口在此补充规则；核心接口链接中文详解 |"
    evidence = "\n".join(f"- `{item['path']}`" for item in entries[:10]) or "- 待补充源码路径"
    return f"""# {module}：接口速查

> 本文汇总本模块全部对外入口（HTTP/RPC/消息/定时任务）。简单查询或透传接口直接在下表说明；写操作、状态机、复杂查询和外部契约必须链接对应的中文核心接口详解，不在本页重复实现链路。

## 对外入口总表

| 方法与路径 / 入口 | 业务用途与调用方 | 入口与核心实现 | 详解链接 / 简单接口说明 |
| --- | --- | --- | --- |
{rows}

## 简单接口补充说明

对未单建详解文件的简单读接口，逐条写清鉴权、查询条件、返回结构、空结果与异常行为；若所有接口均有独立详解，写明“本模块所有对外入口均已建独立详解，见上表链接”。

## 源码与测试证据

{evidence}
"""


def backend_interface_template(module: str, route: str, entries: list[dict]) -> str:
    evidence = "\n".join(
        f"- `{item['path']}`：核对 `{route}` 的入口、调用链、校验与测试。"
        for item in entries
        if route in item.get("endpoints", []) or route in item.get("routes", [])
    ) or "\n".join(f"- `{item['path']}`" for item in entries[:8])
    return f"""# {module}：`{route}` 核心接口详解

> 填充完成后请将本文件重命名为中文业务名（如 `查询设备日志.md`、`创建升级任务.md`），并同步更新本模块 `总览.md` 的实现细节导航与 `接口速查.md` 的详解链接。

## 业务场景与调用方

待调查：说明谁在什么业务流程中调用 `{route}`、前置状态，以及成功与失败对调用方意味着什么。

## 请求、响应与业务语义

| 字段/载体 | 来源与类型 | 业务含义 | 默认值/单位/时区/枚举 | 校验与字段联动 | 进入哪一步 |
| --- | --- | --- | --- | --- | --- |
| 待调查字段 | path/query/header/body/file | 解释业务语义，不照抄类型 | 缺省与兼容规则 | 跨字段条件 | 对应链路步骤 |

响应也逐字段说明业务结果与错误语义；若无请求体或响应体，在表中写明“无”并附入口证据。

## 鉴权、数据范围与前置校验

待调查：说明认证入口、角色/租户/组织/所有权限制、参数规范化和校验顺序，指出失败发生在第几步。

## 完整实现链路

1. 待调查：按 5–12 个编号步骤从入口追到业务服务、领域规则、数据访问或外部依赖，并在链路中至少给出 2 个 `文件#符号` 锚点。

## 关键业务逻辑与算法

待调查：解释条件构造、计算、聚合、匹配、排序、分页、映射或状态转换，给出关键分支原因与短伪代码。

## 数据读写与副作用

待调查：列出读写的表、索引、缓存、事件、文件或外部调用，说明顺序、字段变化和可见结果。

## 事务、并发、幂等与失败恢复

待调查：说明事务边界、锁/版本/幂等键、重试或补偿；若当前没有保护，写明证据与并发风险。

## 异常、错误码与可观测性

待调查：按触发条件列出异常转换、错误码、日志、指标、trace 与审计点，以及敏感信息约束。

## 测试与修改指南

待调查：列出覆盖正常、权限、边界和失败路径的测试，并说明修改相邻参数或规则时需同步改哪些文件类别。

## 源码与测试证据

{evidence}
"""


def business_rules_template(module: str, entries: list[dict]) -> str:
    evidence = "\n".join(f"- `{item['path']}`" for item in entries[:10]) or "- 待补充源码路径"
    return f"""# {module}：业务规则

> 本文沉淀跨接口共享的不变量与分支判断表，建议控制在 150 行以内；不重复具体接口的实现链路（具体步骤链接到对应中文接口详解或流程文档）。

## 核心不变量与约束

待调查：列出本模块所有入口共同遵守的状态机约束、数据范围不变量、幂等前提与权限底线，并附代码证据。

## 规则与关键分支表

| 规则/分支 | 触发条件 | 系统行为 | 业务原因 | 代码与测试证据 |
| --- | --- | --- | --- | --- |
| 待调查规则 | 输入、角色或当前状态 | 返回码/数据变化/阻断动作 | 业务约束或技术保护 | `文件#符号` |

## 源码与测试证据

{evidence}
"""


def data_model_template(module: str, entries: list[dict]) -> str:
    evidence = "\n".join(f"- `{item['path']}`" for item in entries[:10]) or "- 待补充源码路径"
    return f"""# {module}：数据模型

> 本文说明本模块涉及的表、索引、缓存与核心领域模型字段语义、读写时机与生命周期；若本模块无持久化，必须明确写明“无持久化”及核查过的源码/配置证据，并说明核心内存/DTO 模型。

## 数据模型与字段语义

| 表/索引/缓存/模型 | 业务含义 | 关键字段与约束（单位/时区/枚举/唯一性） | 读写入口 | 生命周期与清理 |
| --- | --- | --- | --- | --- |
| 待调查模型 | 领域含义 | 主键、状态枚举、时间与唯一约束 | 读写该模型的用例 | 创建、变更、过期/删除 |

## 读写时机与生命周期

待调查：解释 DTO、领域模型与持久化模型之间的转换、查询条件如何命中索引或缓存，以及跨表一致性与迁移约束。

## 源码与测试证据

{evidence}
"""


def development_guide_template(module: str, kind: str, entries: list[dict]) -> str:
    evidence = "\n".join(f"- `{item['path']}`" for item in entries[:10]) or "- 待补充源码路径"
    focus = (
        "View、业务组件、composable/store、路由、权限指令、API 类型与组件/E2E 测试"
        if kind == "frontend"
        else "入口层、应用/领域服务、数据模型、仓储/查询、配置/迁移与单元/集成测试"
    )
    return f"""# {module}：开发指南

> 面向首次修改本模块的开发者，回答“新增同类能力按什么顺序改、必须守住哪些契约、怎么本地验证和排障”。禁止泛泛而谈。

## 新增或修改能力

1. 待调查：以本模块一个具体改动场景为例，按真实文件路径说明需要修改的 {focus}。

## 契约与易漏改点

- 必须保持的契约：待调查并替换。
- 容易漏改的联动位置（权限、缓存、枚举、前后端字段、生成代码）：待调查并替换。

## 构建、测试与排障

- 最小构建、启动与测试命令：待调查并替换。
- 关键测试覆盖与缺口：待调查并替换。
- 常见失败症状 → 排查入口（日志/网络/配置/关键符号）：待调查并替换。

## 源码与测试证据

{evidence}
"""


def frontend_page_template(module: str, page_path: str, entries: list[dict]) -> str:
    page_name = Path(page_path).stem
    other_pages = {item["path"] for item in frontend_page_entries(entries)}
    extra_evidence = "\n".join(
        f"- `{item['path']}`"
        for item in entries[:12]
        if item["path"] != page_path and item["path"] not in other_pages
    )
    return f"""# {module}：{page_name} 页面详解

> 填充完成后请将本文件重命名为中文页面名（如 `设备列表页.md`、`升级详情页.md`），并同步更新本模块 `总览.md` 的实现细节导航。

## 页面业务目标与用户

待调查：说明 `{page_path}` 服务的角色、解决的业务问题、进入前提，以及与列表/详情/编辑页面的衔接。

## 路由、入口与离开行为

待调查：说明菜单/父页面入口、路由参数、守卫、权限、重定向、直接访问与卸载清理。

## View 编排与重要组件树

```text
<RootView>（待替换为真实根 View）
├─ <SubComponentA>（待替换为真实业务组件）
└─ <SubComponentB>（待替换为真实业务组件）
```

| View/组件 | 用户能力 | 父子契约（props/emits/slots） | 状态所有者 | API/路由/弹窗副作用 | 代码证据 |
| --- | --- | --- | --- | --- | --- |
| 待调查组件 | 用户能完成什么 | 关键契约 | local/store/composable | 触发与反馈 | `文件#符号` |

## 首屏初始化流程

1. 待调查：按 4–8 个编号步骤说明参数读取、默认状态、请求编排、响应转换、渲染以及加载/空态/无权限/失败处理。

## 用户操作与功能点

待调查：按筛选、分页、查看、编辑、提交、删除等动作追踪：控件 → 处理函数 → 校验 → 状态 → API → 反馈。

## 状态、计算属性与生命周期

待调查：说明 local/store/composable/URL 状态的所有者、更新者、消费者、缓存/失效、watch/effect、竞态与卸载清理。

## API 协作与数据转换

| 用户动作/初始化 | API | 请求组装 | 响应转换与状态落点 | 失败反馈 | 后端实现 |
| --- | --- | --- | --- | --- | --- |
| 待调查动作 | 方法与路径 | 默认值、枚举、时间、分页 | DTO→ViewModel/store | 保留/回滚/重试 | 链接同仓后端文档或写明无 |

若为无请求的静态页面，在表中写明“当前无 API”并附源码证据。

## 展示规则与边界场景

待调查：列出显隐、禁用、可编辑、字段联动、防抖、重复提交、乐观更新/回滚和兼容规则。

## 测试与修改指南

待调查：列出组件/store/E2E 测试覆盖，并以新增一个操作或字段为例说明需同步修改的位置。

## 源码与测试证据

- `{page_path}`：根 View 或页面入口。
{extra_evidence}
"""


def components_and_state_template(module: str, entries: list[dict]) -> str:
    evidence = "\n".join(f"- `{item['path']}`" for item in entries[:12]) or "- 待补充源码路径"
    return f"""# {module}：组件与状态

> 本文沉淀跨页面复用的重要业务组件契约、共享 store/composable 生命周期以及模块级 API 客户端约定，不在多个页面详解中重复。

## 共享组件与契约

| 组件 | 复用页面 | 业务职责 | 关键 props/emits/slots | 代码证据 |
| --- | --- | --- | --- | --- |
| 待调查组件 | 使用该组件的页面 | 负责什么业务能力 | 关键输入输出契约 | `文件#符号` |

## 共享状态与生命周期

待调查：说明 store/composable 的状态来源、所有者、更新时机、缓存与失效/重置策略，以及竞态控制。

## API 客户端与通用约定

待调查：说明请求拦截、鉴权头、分页/时间/枚举转换、统一错误处理以及与后端模块的对应关系。

## 源码与测试证据

{evidence}
"""


def capabilities_detail_template(module: str, entries: list[dict]) -> str:
    evidence = "\n".join(f"- `{item['path']}`" for item in entries[:12]) or "- 待补充源码路径"
    return f"""# {module}：能力详解

> 本文说明公共组件库或通用脚本模块的对外能力、调用链、规则边界与副作用，让调用方与维护者无需通读源码即可安全使用和扩展。

## 能力概述与调用方

待调查：说明模块对外暴露的核心函数/命令/类/脚本，哪些服务或人工流程依赖它，以及调用前提。

## 完整实现链路

1. 待调查：按 4–10 个编号步骤追踪核心能力的输入解析、关键处理逻辑与输出结果，并至少附 2 个 `文件#符号` 锚点。

## 关键规则与边界

| 能力/入口 | 触发条件 | 行为与返回值 | 边界与异常 | 代码证据 |
| --- | --- | --- | --- | --- |
| 待调查能力 | 输入或运行条件 | 实际行为与输出 | 错误处理与限制 | `文件#符号` |

## 数据与副作用

待调查：说明文件、环境变量、网络、数据库或进程级副作用，以及幂等与并发注意事项。

## 测试与修改指南

待调查：说明如何回归验证以及新增/调整对外能力时的兼容性约束。

## 源码与测试证据

{evidence}
"""


def detail_topic_specs(mod_kind: str, module: str, entries: list[dict]) -> list[tuple[str, str, str, str | None]]:
    """返回 (文件名, 导航说明, 骨架内容, 覆盖标识)。

    覆盖标识用于 scan --update 的幂等保护：如果同目录已有人工改名后的中文文档覆盖该端点/页面，
    则不再重复生成 post-*/page-* 骨架。
    """
    used: set[str] = set()
    topics: list[tuple[str, str, str, str | None]] = []
    if mod_kind == "backend":
        topics.append((
            API_QUICKREF,
            "查本模块全部对外入口、简单接口说明与核心接口详解索引时读本页",
            api_quickref_template(module, entries),
            None,
        ))
        write_eps = backend_write_entrypoints(entries)
        for ep in write_eps:
            filename = skeleton_endpoint_filename(ep, used)
            topics.append((
                filename,
                f"查 `{ep}` 的业务场景、逐字段语义、实现链路与副作用时读本页（填充后须改为中文业务名）",
                backend_interface_template(module, ep, entries),
                ep,
            ))
        topics.append((
            BUSINESS_RULES,
            "查跨接口共享的不变量、状态机约束与关键分支判断表时读本页",
            business_rules_template(module, entries),
            None,
        ))
        topics.append((
            DATA_MODEL,
            "查表/索引/缓存与领域模型字段语义、读写时机与生命周期时读本页",
            data_model_template(module, entries),
            None,
        ))
        topics.append((
            DEVELOPMENT_GUIDE,
            "要在模块内新增接口/规则、查看易漏改点与本地测试排障时读本页",
            development_guide_template(module, mod_kind, entries),
            None,
        ))
    elif mod_kind == "frontend":
        pages = frontend_page_entries(entries)
        for item in pages:
            filename = skeleton_page_filename(item["path"], used)
            topics.append((
                filename,
                f"查 `{item['path']}` 的页面流程、组件树、状态与 API 协作时读本页（填充后须改为中文页面名）",
                frontend_page_template(module, item["path"], entries),
                item["path"],
            ))
        if not pages:
            fallback_path = entries[0]["path"] if entries else "主页面"
            topics.append((
                "page-main.md",
                "查模块主页面的完整流程、组件树、状态与 API 协作时读本页（填充后须改为中文页面名）",
                frontend_page_template(module, fallback_path, entries),
                fallback_path if entries else None,
            ))
        topics.append((
            COMPONENTS_STATE,
            "查跨页面共享组件契约、store/composable 状态生命周期与 API 约定时读本页",
            components_and_state_template(module, entries),
            None,
        ))
        topics.append((
            DEVELOPMENT_GUIDE,
            "要在模块内新增页面/交互、查看易漏改点与本地测试排障时读本页",
            development_guide_template(module, mod_kind, entries),
            None,
        ))
    else:
        topics.append((
            CAPABILITIES_DETAIL,
            "查对外公开能力、调用链、关键规则边界与副作用时读本页",
            capabilities_detail_template(module, entries),
            None,
        ))
        topics.append((
            DEVELOPMENT_GUIDE,
            "要扩展公共能力/脚本、检查兼容性契约与运行测试排障时读本页",
            development_guide_template(module, mod_kind, entries),
            None,
        ))
    return topics


def module_overview_template(
    system: dict,
    module: str,
    entries: list[dict],
    topics: list[tuple[str, str, str, str | None]],
) -> str:
    """v7 模块总览仅做地图：严格包含 4 节（边界与职责、业务术语、总体流程、实现细节导航）。"""
    rows = "\n".join(f"| [{name}]({name}) | {purpose} |" for name, purpose, _, _ in topics)
    sample_files = "、".join(f"`{item['path']}`" for item in entries[:6]) or "待核对源码范围"
    return f"""# {module}总览

> 所属服务：{system['name']}。本页**仅做业务地图与导航**（建议控制在 12000 个非空白字符以内）；具体接口、页面、规则与数据细节一律落到同目录专题文档，一条链路只写一处。

## 边界与职责

- 业务定位：待调查本模块为哪类用户/调用方解决什么核心问题。
- 负责范围：待调查（涉及核心文件如 {sample_files}）。
- 不负责范围：待调查并链接相邻模块或服务。
- 上下游协作：待调查输入来源与结果消费方。

## 业务术语

| 术语 | 面向新人的业务解释 | 代码对应物 |
| --- | --- | --- |
| 待调查术语 | 解释业务含义与生命周期 | `文件路径#符号` |

## 总体流程

1. 待调查：用 3–8 个编号步骤讲清从触发入口到可见业务结果的总体主流程（具体分支与代码细节链接下方专题，不在此展开）。
2. 待调查：补充核心业务判断、状态/数据流转与关键协作环节。
3. 待调查：补充成功输出及典型失败结果。

## 实现细节导航

| 文档 | 什么具体业务问题读这份文档 |
| --- | --- |
{rows}
"""


def service_overview_template(system: dict) -> str:
    """多模块服务的 `服务总览.md`。"""
    rows = []
    for mod_key, entries in system["modules"].items():
        route_terms = list(dict.fromkeys(r for item in entries for r in item.get("routes", [])))[:4]
        symbol_terms = list(dict.fromkeys(s for item in entries for s in item.get("symbols", [])))[:5]
        clues = "、".join(route_terms + symbol_terms) or "待源码核对"
        rows.append(f"| {mod_key} | 待补充一句话业务职责 | {clues} | [模块总览]({mod_key}/{MODULE_OVERVIEW}) |")
    return f"""# {system['name']}服务总览

> 本页负责把问题路由到下属业务模块，不承载模块内部实现细节。阅读本页后，只打开命中的模块 `总览.md` 与相关专题文档。

## 边界与职责

- 代码范围：`{system['root']}`
- 技术栈：{', '.join(system['stacks'])}
- 负责：待核对本服务承担的核心业务边界。
- 不负责：待核对并链接相邻服务或公共组件库。

## 模块导航

| 模块 | 职责摘要 | 接口、路由与检索词 | 下一步 |
| --- | --- | --- | --- |
{chr(10).join(rows)}

## 服务入口与主链路

待补充启动入口、主要请求/事件流转路径及跨模块协作顺序，并链接到对应模块总览。

## 模块关系与典型业务旅程

待补充模块之间的依赖关系与 2–5 条典型端到端业务旅程。

## 新人开发入口

待补充首次开发本服务建议从哪个模块入手、最小启动与验证方式，以及需先读的共享规则。

## 共享约束

待补充本服务统一的认证鉴权、异常处理、事务、缓存、日志监控与构建测试约定。
"""


def root_overview_template(scan: dict, features: list[Path], decisions: list[Path]) -> str:
    rows = []
    for system in scan["systems"].values():
        keywords = "、".join([system["name"], system["root"], *system["stacks"]])
        layout_label = "单模块平铺" if system["layout"] == "single" else f"多模块（{len(system['modules'])} 个模块）"
        rows.append(
            f"| {system['name']} | `{system['root']}` | {layout_label}；{keywords} | [进入入口]({system['overview']}) |"
        )
    feature_lines = [f"- [{p.name}]({FEATURES_DIR}/{p.name}/request.md)" for p in sorted(features)] or ["- 暂无"]
    decision_lines = [f"- [{p.stem}]({DECISIONS_DIR}/{p.name})" for p in sorted(decisions)] or ["- 暂无"]
    return f"""# 项目知识库总览

> 这是人和 Agent 进入本仓库知识库的唯一根入口。查询问题时严格按“根总览 →（服务总览 →）模块总览 → 模块内专题 → 源码核验”渐进加载，不要跳过层级全库搜索。

## 项目摘要

- 仓库用途：待结合 README、入口与源码补全本项目服务的业务目标与核心能力。
- 服务/组件数量：{len(scan['systems'])}
- 已盘点源码与构建文件：{scan['file_count']}
- 最近机械扫描：{scan['generated_at']}

## 服务与组件导航

| 服务 / 公共组件库 | 代码范围 | 形态与识别词 | 下一步 |
| --- | --- | --- | --- |
{chr(10).join(rows)}

## 跨服务主链路

待补充 3–8 条最重要的端到端业务旅程：用户目标 → 入口服务/页面 → 后端用例 → 数据或外部系统 → 可见结果，每一步链接对应服务或模块总览。

## 新人上手路径

待补充按业务价值排序的阅读路线，以及在本地跑通一条最小端到端流程的命令与准备事项。

## 全局约束

待补充认证鉴权、权限模型、错误码体系、日志追踪、事务一致性、生成代码与兼容性等跨服务规则。

## 需求历史

{chr(10).join(feature_lines)}

## 长期决策

{chr(10).join(decision_lines)}

## 无法定位时

先查看 [仓库机械地图]({MECHANICAL_DIR}/repo-map.md)。只有上层总览无法路由时才做关键词检索，并在查清后补回缺失的路由词。
"""


def render_repo_map(scan: dict) -> str:
    lines = ["# 仓库机械地图", "", f"- Schema 版本：v{SCHEMA_VERSION}", f"- 生成时间：{scan['generated_at']}", f"- 文件数：{scan['file_count']}", ""]
    for system in scan["systems"].values():
        lines.extend([f"## {system['name']}（`{system['root']}`，{system['layout']}）", ""])
        for module, entries in system["modules"].items():
            lines.extend([f"### {module}", ""])
            for item in entries[:80]:
                extras = [*item.get("endpoints", [])[:4], *item.get("routes", [])[:4], *item.get("symbols", [])[:6]]
                extras = list(dict.fromkeys(extras))[:8]
                suffix = f" — {', '.join(extras)}" if extras else ""
                lines.append(f"- `{item['path']}`{suffix}")
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def feature_templates(title: str) -> dict[str, str]:
    common = f"- 日期：{today()}\n- 状态：草稿\n"
    return {
        "request.md": f"# {title} - 需求\n\n{common}\n## 用户需求\n\n待补充。\n\n## 目标与范围\n\n待补充。\n\n## 非目标与约束\n\n待补充。\n\n## 待确认问题\n\n待补充。\n",
        "spec.md": f"# {title} - 规格\n\n## 预期行为\n\n待补充。\n\n## 受影响服务与模块\n\n待补充链接。\n\n## 输入、输出与异常\n\n待补充。\n\n## 验收条件\n\n待补充。\n",
        "implementation.md": f"# {title} - 实现\n\n## 实现摘要与调用链\n\n待补充。\n\n## 变更文件与取舍\n\n待补充。\n\n## 配置、数据与兼容性\n\n待补充。\n",
        "verification.md": f"# {title} - 验证\n\n## 自动化与手动检查\n\n待补充。\n\n## 结果、测试数据与缺口\n\n待补充。\n",
    }


def existing_topic_covers_marker(module_dir: Path, marker: str, mod_kind: str) -> bool:
    """若同目录已有人工改名后的非骨架专题文档覆盖该端点或页面，则不重复生成骨架。"""
    if not module_dir.exists():
        return False
    skip_names = {ROOT_OVERVIEW, SERVICE_OVERVIEW, DEVELOPMENT_GUIDE}
    if mod_kind == "backend":
        skip_names.add(API_QUICKREF)
    elif mod_kind == "frontend":
        skip_names.add(COMPONENTS_STATE)
    for md in module_dir.glob("*.md"):
        if md.name in skip_names or SKELETON_PREFIX_RE.match(md.name):
            continue
        try:
            if marker in md.read_text(encoding="utf-8", errors="ignore"):
                return True
        except OSError:
            continue
    return False


def refresh_generated(repo: Path, scan: dict) -> None:
    arc = archive_root(repo)
    mech = mechanical_root(arc)
    write_text(mech / "repo-map.md", render_repo_map(scan))
    write_text(mech / "navigation.json", json.dumps(scan, indent=2, ensure_ascii=False) + "\n")
    write_text(mech / "schema-version", f"{SCHEMA_VERSION}\n")

    for system in scan["systems"].values():
        if system["layout"] == "multi":
            write_if_missing(arc / system["overview"], service_overview_template(system))
        for mod_key, entries in system["modules"].items():
            meta = system["module_meta"][mod_key]
            mod_dir = arc / meta["dir"]
            mod_kind = meta["kind"]
            topics = detail_topic_specs(mod_kind, mod_key, entries)
            write_if_missing(
                arc / meta["overview"],
                module_overview_template(system, mod_key, entries, topics),
            )
            for filename, _, content, coverage_marker in topics:
                if coverage_marker and existing_topic_covers_marker(mod_dir, coverage_marker, mod_kind):
                    continue
                write_if_missing(mod_dir / filename, content)

    features = [p for p in features_root(arc).glob("*") if p.is_dir()] if features_root(arc).exists() else []
    decisions = list(decisions_root(arc).glob("*.md")) if decisions_root(arc).exists() else []
    # 根总览包含人工维护的职责与路由，机械刷新绝不覆盖人工内容。
    write_if_missing(arc / ROOT_OVERVIEW, root_overview_template(scan, features, decisions))


def detect_legacy_layout(repo: Path) -> list[tuple[str, str]]:
    """仅检测 v6 及更早英文布局残留，返回 (相对路径, 迁移建议) 列表，不做自动迁移。"""
    arc = archive_root(repo)
    findings: list[tuple[str, str]] = []
    if not arc.exists():
        return findings
    for entry_name, target_hint in LEGACY_ROOT_ENTRIES.items():
        candidate = arc / entry_name
        if candidate.exists():
            findings.append((rel(candidate, repo), f"迁移至 {target_hint} 后删除旧路径"))

    workspace_path = (arc / WORKSPACE_DIR).resolve()
    for md in sorted(arc.rglob("*.md")):
        resolved = md.resolve()
        if workspace_path in resolved.parents:
            continue
        if md.name in LEGACY_STANDARD_FILES:
            findings.append((rel(md, repo), f"重命名/合并为 {LEGACY_STANDARD_FILES[md.name]} 并同步所有上层链接"))
    return findings


def ensure_archive(repo: Path) -> None:
    if not archive_root(repo).exists():
        raise SystemExit("未找到 .repo-knowledge/ 知识库，请先执行 init。")


def command_init(args: argparse.Namespace) -> None:
    repo = repo_root(args.repo)
    arc = archive_root(repo)
    for directory in [mechanical_root(arc), features_root(arc), decisions_root(arc), inbox_root(arc)]:
        directory.mkdir(parents=True, exist_ok=True)
    scan = scan_repo(repo)
    write_if_missing(
        mechanical_root(arc) / "module-map.json",
        json.dumps(default_module_map(scan), indent=2, ensure_ascii=False) + "\n",
    )
    scan = apply_module_map(scan, arc, repo)
    refresh_generated(repo, scan)
    print(f"已在 {arc} 初始化 v{SCHEMA_VERSION} 中文分层知识库；骨架仍需 Agent 核对源码并补全。")


def command_scan(args: argparse.Namespace) -> None:
    repo = repo_root(args.repo)
    ensure_archive(repo)
    arc = archive_root(repo)
    for directory in [mechanical_root(arc), features_root(arc), decisions_root(arc), inbox_root(arc)]:
        directory.mkdir(parents=True, exist_ok=True)
    scan = scan_repo(repo)
    scan = apply_module_map(scan, arc, repo)
    if args.update:
        refresh_generated(repo, scan)
        print("已更新机械数据并补建缺失的导航与模块骨架；未覆盖任何人工文档。")
    else:
        print(render_repo_map(scan))


def command_upgrade_layout(args: argparse.Namespace) -> None:
    """仅检测 v6 及更早英文布局残留并打印迁移指引，不自动迁移，有残留即 exit 1。"""
    repo = repo_root(args.repo)
    ensure_archive(repo)
    findings = detect_legacy_layout(repo)
    if not findings:
        print("未检测到 v6 及更早英文布局残留，当前结构符合 v7 中文布局规范。")
        return
    print(f"检测到 {len(findings)} 处旧版英文布局残留（v7 不自动迁移，请人工核对内容后按下方指引迁移）：")
    for path_str, hint in findings:
        print(f"LEGACY\t{path_str}\t-> {hint}")
    print("\n迁移完成后请运行 scan --update 刷新工作区/机械数据，并运行 doctor 验证 0 错误 0 警告。")
    raise SystemExit(1)


def command_new_feature(args: argparse.Namespace) -> None:
    repo = repo_root(args.repo)
    ensure_archive(repo)
    arc = archive_root(repo)
    feature_dir = features_root(arc) / f"{today()}-{sanitize_segment(args.title)}"
    for name, content in feature_templates(args.title).items():
        write_if_missing(feature_dir / name, content)
    command_scan(argparse.Namespace(repo=str(repo), update=True))
    print(f"已创建需求档案目录 {feature_dir}")


def command_archive(args: argparse.Namespace) -> None:
    repo = repo_root(args.repo)
    ensure_archive(repo)
    feature_dir = features_root(archive_root(repo)) / args.feature
    if not feature_dir.exists():
        raise SystemExit(f"未找到需求档案目录：{feature_dir}")
    files = [f.strip() for f in (args.files or "").split(",") if f.strip()]
    touched = "\n".join(f"- `{f}`" for f in files) or "- 待补充"
    impl = feature_dir / "implementation.md"
    existing = impl.read_text(encoding="utf-8") if impl.exists() else f"# {args.feature} - 实现\n"
    addition = (
        f"\n\n## 归档记录 {datetime.now().isoformat(timespec='seconds')}\n\n"
        f"{args.summary}\n\n### 变更文件\n\n{touched}\n"
    )
    write_text(impl, existing.rstrip() + addition)
    command_scan(argparse.Namespace(repo=str(repo), update=True))


def git_changed_files(repo: Path, since: str | None) -> list[str]:
    if since:
        code, out = run_git(repo, ["diff", "--name-only", since, "--"])
        return [] if code else [line for line in out.splitlines() if line and not line.startswith(".repo-knowledge/")]
    code, out = run_git(repo, ["status", "--short"])
    if code:
        return []
    files = []
    for line in out.splitlines():
        payload = line[3:].split(" -> ")[-1].strip().strip('"')
        if payload and not payload.startswith(".repo-knowledge/"):
            files.append(payload)
    return files


def command_sync(args: argparse.Namespace) -> None:
    repo = repo_root(args.repo)
    ensure_archive(repo)
    files = git_changed_files(repo, args.since)
    lines = [
        f"# 同步记录 {now_stamp()}",
        "",
        f"- 比较基线：{args.since or '工作区与暂存区改动'}",
        f"- 变更文件数：{len(files)}",
        "",
        "## 变更文件",
        "",
        *(f"- `{f}`" for f in files),
        "",
        "## 分层更新清单",
        "",
        "- [ ] 从根 `总览.md` 判断受影响服务或公共组件库。",
        "- [ ] 多模块服务更新 `服务总览.md` 中的模块导航与检索词。",
        "- [ ] 更新受影响模块的 `总览.md`、核心接口详解/页面详解、`接口速查.md`、`业务规则.md`、`数据模型.md`、`开发指南.md`。",
        "- [ ] 确认一条链路只写一处，改名专题时同步总览导航与接口速查链接。",
        "- [ ] 将需求意图写入 `工作区/需求档案/`，长期取舍写入 `工作区/决策记录/`。",
        "- [ ] 运行 `doctor` 至 0 错误 0 警告，并在本文件记录处理去向。",
    ]
    path = inbox_root(archive_root(repo)) / f"sync-{now_stamp()}.md"
    write_text(path, "\n".join(lines) + "\n")
    command_scan(argparse.Namespace(repo=str(repo), update=True))
    print(f"已生成同步收件箱记录 {path}")


def query_terms(query: str) -> list[str]:
    chunks = re.findall(r"[\u4e00-\u9fff]+|[A-Za-z][A-Za-z0-9_./-]*|\d+", query.lower())
    terms: list[str] = []
    for chunk in chunks:
        terms.append(chunk)
        if re.fullmatch(r"[\u4e00-\u9fff]+", chunk) and len(chunk) > 2:
            terms.extend(chunk[i:i + 2] for i in range(len(chunk) - 1))
        if "/" in chunk:
            terms.extend(p for p in chunk.split("/") if p)
    return list(dict.fromkeys(t for t in terms if t))


def text_score(path: Path, terms: list[str]) -> int:
    try:
        text = path.read_text(encoding="utf-8", errors="ignore").lower()
    except OSError:
        return 0
    return sum((4 if term in path.as_posix().lower() else 0) + min(text.count(term), 8) for term in terms)


def load_navigation(arc: Path) -> dict:
    nav_path = mechanical_root(arc) / "navigation.json"
    try:
        return json.loads(nav_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"systems": {}}


def command_context(args: argparse.Namespace) -> None:
    """输出 v7 有序导航链：根总览 →（服务总览 →）模块总览 → 模块内专题 → 源码核验。"""
    repo = repo_root(args.repo)
    ensure_archive(repo)
    arc = archive_root(repo)
    terms = query_terms(args.query)
    nav = load_navigation(arc)

    step = 1
    root_path = arc / ROOT_OVERVIEW
    print(f"{step}\t根总览\t{rel(root_path, repo)}\t先判断所属服务或公共组件库")
    step += 1

    # 评分各服务：同时考虑服务入口文档、模块总览与专题，避免未补全总览时漏路由
    scored_systems: list[tuple[int, str, dict]] = []
    for slug, system in nav.get("systems", {}).items():
        overview_path = arc / system.get("overview", "")
        score = text_score(overview_path, terms) if overview_path.is_file() else 0
        for meta in system.get("module_meta", {}).values():
            mod_ov = arc / meta["overview"]
            if mod_ov.is_file():
                score = max(score, text_score(mod_ov, terms))
                for topic in mod_ov.parent.glob("*.md"):
                    if topic.name not in {ROOT_OVERVIEW, SERVICE_OVERVIEW}:
                        score = max(score, text_score(topic, terms))
        scored_systems.append((score, slug, system))

    scored_systems.sort(key=lambda item: (-item[0], item[1]))
    if scored_systems:
        _, _, chosen = scored_systems[0]
        if chosen.get("layout") == "multi":
            svc_overview = arc / chosen["overview"]
            if svc_overview.is_file():
                print(f"{step}\t服务总览\t{rel(svc_overview, repo)}\t从模块导航匹配职责、接口、路由或检索词")
                step += 1

        module_candidates: list[tuple[int, Path]] = []
        for meta in chosen.get("module_meta", {}).values():
            mod_ov = arc / meta["overview"]
            if mod_ov.is_file():
                mod_score = text_score(mod_ov, terms)
                for topic in mod_ov.parent.glob("*.md"):
                    if topic.name not in {ROOT_OVERVIEW, SERVICE_OVERVIEW}:
                        mod_score = max(mod_score, text_score(topic, terms))
                module_candidates.append((mod_score, mod_ov))
        module_candidates.sort(key=lambda x: (-x[0], x[1].as_posix()))

        picked_modules = [x for x in module_candidates if x[0] > 0][: args.limit] or module_candidates[:1]
        # 若第一命中模块显著领先第二模块，收敛为仅加载第一模块，避免把无关兄弟模块拉入上下文
        if len(picked_modules) >= 2 and picked_modules[0][0] >= picked_modules[1][0] * 1.5:
            picked_modules = picked_modules[:1]
        for mod_score, mod_ov in picked_modules:
            print(f"{step}\t模块总览\t{rel(mod_ov, repo)}\t匹配分 {mod_score}；先看边界、术语、总体流程与实现细节导航")
            topics = [
                p for p in sorted(mod_ov.parent.glob("*.md"))
                if p.name not in {ROOT_OVERVIEW, SERVICE_OVERVIEW}
            ]
            ranked_topics = sorted(
                ((text_score(p, terms), p) for p in topics),
                key=lambda x: (-x[0], x[1].as_posix()),
            )
            picked_topics = [x for x in ranked_topics if x[0] > 0][: args.limit] or ranked_topics[:1]
            for topic_score, topic in picked_topics:
                print(f"{step + 1}\t模块内专题\t{rel(topic, repo)}\t匹配分 {topic_score}；读取具体接口、流程、页面或规则实现")
        step += 2

    print(f"{step}\t源码核验\t读取模块专题链接的最少源码与测试\t验证文档仍与当前实现一致")


def strip_code_blocks_and_inline(text: str) -> str:
    no_fenced = re.sub(r"(?ms)^```[^\n]*\n.*?^```[ \t]*$", "", text)
    return re.sub(r"`[^`\n]+`", "", no_fenced)


def section_body(text: str, heading: str) -> str:
    match = re.search(
        rf"(?ms)^## {re.escape(heading)}\s*$\n(.*?)(?=^## |\Z)",
        text,
    )
    return match.group(1).strip() if match else ""


def any_section_body(text: str, candidates: list[str]) -> tuple[str | None, str]:
    for heading in candidates:
        body = section_body(text, heading)
        if body:
            return heading, body
    return None, ""


def find_placeholder_markers(text: str) -> list[str]:
    found: list[str] = []
    literal_markers = [
        "待补充", "待核对", "待调查", "并替换", "KNOWLEDGE_TODO",
        "<RootView>", "<SubComponentA>", "<SubComponentB>",
        "<METHOD>", "<path>", "<模块>", "<子系统>", "<服务>",
    ]
    for marker in literal_markers:
        if marker in text:
            found.append(marker)
    if re.search(r"implementation\s+detail", text, flags=re.I):
        found.append("implementation detail")
    for word in ("TODO", "TBD"):
        if re.search(rf"(?<![A-Za-z0-9_]){word}(?![A-Za-z0-9_])", text):
            found.append(word)
    if re.search(r"\{\{[^{}\n]+\}\}", text):
        found.append("{{模板变量}}")
    return found


def is_link_present(text: str, target_rel: str) -> bool:
    """支持直接匹配或 URL 编码后的相对路径匹配。"""
    if target_rel in text:
        return True
    for raw_target in re.findall(r"\[[^]]+\]\(([^)#]+)(?:#[^)]+)?\)", strip_code_blocks_and_inline(text)):
        normalized = unquote(raw_target).lstrip("./")
        if normalized == target_rel.lstrip("./"):
            return True
    return False


def count_table_rows(body: str) -> int:
    return len(re.findall(r"(?m)^\|.*\|$", body))


def check_vague_nav_descriptions(nav_body: str, doc_rel: str, warnings: list[str]) -> None:
    for line in nav_body.splitlines():
        line = line.strip()
        if not (line.startswith("|") and line.endswith("|")):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 2:
            continue
        if re.fullmatch(r"[-:\s]+", cells[0]) or cells[0] in {"文档", "专题", "文件"}:
            continue
        desc = cells[1]
        compact_desc = re.sub(r"\s+", "", desc)
        stripped = re.sub(r"[。，；,.!！?？：:\s]+", "", desc)
        is_pure_vague = stripped in VAGUE_NAV_PHRASES or (len(compact_desc) < 18 and any(phrase in desc for phrase in VAGUE_NAV_PHRASES))
        if len(compact_desc) < 8 or is_pure_vague:
            warnings.append(f"{doc_rel} 实现细节导航描述过于笼统（`{cells[0]}` -> `{desc}`），需写明具体业务问题")


def classify_custom_backend_topic(path: Path, text: str) -> str:
    """区分中文命名的 跨接口长流程文档 与 核心接口详解。"""
    has_req_resp = bool(section_body(text, "请求、响应与业务语义"))
    if has_req_resp:
        return "interface"
    if any(kw in path.stem for kw in ("流程", "链路", "状态机")) or section_body(text, "完整链路") or section_body(text, "跨接口完整链路"):
        return "flow"
    return "interface"


def command_doctor(args: argparse.Namespace) -> None:
    """v7 始终严格：任何 error 或 warning 均返回非 0；--strict 仅保留为兼容 no-op。"""
    repo = repo_root(args.repo)
    ensure_archive(repo)
    arc = archive_root(repo)
    errors: list[str] = []
    warnings: list[str] = []

    # 1. 旧布局残留检测
    for legacy_path, hint in detect_legacy_layout(repo):
        errors.append(f"旧布局残留：{legacy_path}（{hint}）")

    # 2. 全库占位词与模板变量检测（排除工作区/机械数据中的配置说明）
    mech_path = mechanical_root(arc).resolve()
    for path in sorted(arc.rglob("*.md")):
        if mech_path in path.resolve().parents:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        found = find_placeholder_markers(text)
        if found:
            errors.append(f"{rel(path, repo)} 含禁止占位/模板残留：{', '.join(found)}")

    # 3. 根总览校验
    root_path = arc / ROOT_OVERVIEW
    if not root_path.exists():
        errors.append(f"缺少根入口 {ROOT_OVERVIEW}")
    else:
        root_text = root_path.read_text(encoding="utf-8", errors="ignore")
        for section in ["项目摘要", "服务与组件导航", "跨服务主链路", "新人上手路径", "全局约束"]:
            body = section_body(root_text, section)
            if not body:
                errors.append(f"{rel(root_path, repo)} 缺少章节：{section}")
            elif len(re.sub(r"\s+", "", body)) < 60:
                warnings.append(f"{rel(root_path, repo)} 章节内容过浅：{section}")

    # 4. 读取 navigation.json，校验服务总览、模块归属与孤立模块
    nav = load_navigation(arc)
    systems = nav.get("systems", {})
    if not systems:
        errors.append(f"机械导航 {MECHANICAL_DIR}/navigation.json 缺少服务定义，请先运行 scan --update")

    expected_module_overviews: dict[Path, tuple[str, str, dict, list[dict]]] = {}
    expected_service_overviews: set[Path] = set()

    for slug, system in systems.items():
        svc_overview_rel = system.get("overview", "")
        if root_path.exists() and svc_overview_rel:
            root_text = root_path.read_text(encoding="utf-8", errors="ignore")
            if not is_link_present(root_text, svc_overview_rel):
                errors.append(f"{rel(root_path, repo)} 未链接服务入口：{svc_overview_rel}")

        if system.get("layout") == "multi":
            svc_overview = (arc / svc_overview_rel).resolve()
            expected_service_overviews.add(svc_overview)
            if not svc_overview.exists():
                errors.append(f"多模块服务缺少服务总览：{svc_overview_rel}")
            else:
                svc_text = svc_overview.read_text(encoding="utf-8", errors="ignore")
                for section in ["边界与职责", "模块导航", "服务入口与主链路", "模块关系与典型业务旅程", "新人开发入口", "共享约束"]:
                    body = section_body(svc_text, section)
                    if not body:
                        errors.append(f"{rel(svc_overview, repo)} 缺少章节：{section}")
                    elif len(re.sub(r"\s+", "", body)) < 60:
                        warnings.append(f"{rel(svc_overview, repo)} 章节内容过浅：{section}")
                for mod_key in system.get("modules", {}):
                    mod_link = f"{mod_key}/{MODULE_OVERVIEW}"
                    if not is_link_present(svc_text, mod_link):
                        errors.append(f"{rel(svc_overview, repo)} 未链接下属模块：{mod_link}")

        for mod_key, entries in system.get("modules", {}).items():
            meta = system.get("module_meta", {}).get(mod_key)
            if not meta:
                continue
            mod_ov = (arc / meta["overview"]).resolve()
            expected_module_overviews[mod_ov] = (slug, mod_key, meta, entries)
            if not mod_ov.exists():
                errors.append(f"导航中的业务模块缺少总览文档：{meta['overview']}")

    # 检测映射外孤立模块目录（排除根总览、服务总览和工作区）
    workspace_resolved = (arc / WORKSPACE_DIR).resolve()
    actual_module_overviews: set[Path] = set()
    for ov in sorted(arc.rglob(MODULE_OVERVIEW)):
        resolved = ov.resolve()
        if resolved == root_path.resolve() or workspace_resolved in resolved.parents:
            continue
        actual_module_overviews.add(resolved)
    for orphan in sorted(actual_module_overviews - set(expected_module_overviews.keys())):
        errors.append(
            f"{rel(orphan.parent, repo)} 是未纳入 module-map/navigation 的孤立模块；"
            "请核对 工作区/机械数据/module-map.json 并运行 scan --update，或迁移后清理"
        )
    actual_service_overviews = {
        sv.resolve()
        for sv in sorted(arc.rglob(SERVICE_OVERVIEW))
        if workspace_resolved not in sv.resolve().parents
    }
    for orphan_svc in sorted(actual_service_overviews - expected_service_overviews):
        errors.append(
            f"{rel(orphan_svc, repo)} 是未纳入 module-map/navigation 的孤立服务总览；"
            "若该服务已合并或改为单模块平铺，请迁移内容后删除"
        )

    # 5. 逐模块校验：模块总览 + 专题命名 + 必备文档 + 专题深度 + 端点/页面覆盖
    for mod_ov, (_, mod_key, meta, entries) in sorted(expected_module_overviews.items(), key=lambda x: x[0].as_posix()):
        if not mod_ov.exists():
            continue
        mod_dir = mod_ov.parent
        mod_kind = meta.get("kind", "general")
        ov_rel = rel(mod_ov, repo)
        ov_text = mod_ov.read_text(encoding="utf-8", errors="ignore")

        # 模块总览 4 节 + 长度上下限 + 总体流程步数 + 导航检查
        for section in ["边界与职责", "业务术语", "总体流程", "实现细节导航"]:
            body = section_body(ov_text, section)
            if not body:
                errors.append(f"{ov_rel} 缺少章节：{section}")
            elif len(re.sub(r"\s+", "", body)) < 60:
                warnings.append(f"{ov_rel} 章节内容过薄：{section}")

        ov_compact = len(re.sub(r"\s+", "", ov_text))
        if ov_compact < 400:
            warnings.append(f"{ov_rel} 仅 {ov_compact} 个非空白字符，模块地图过薄")
        elif ov_compact > 12000:
            warnings.append(f"{ov_rel} 达 {ov_compact} 个非空白字符（超过 12000 上限），总览只应做地图，请把实现细节拆入专题文档")

        flow_body = section_body(ov_text, "总体流程")
        flow_steps = re.findall(r"(?m)^\s*\d+[.)、]\s+", flow_body)
        if len(flow_steps) < 3:
            warnings.append(f"{ov_rel} 总体流程少于 3 个编号步骤（需 3–8 步）")

        nav_body = section_body(ov_text, "实现细节导航")
        check_vague_nav_descriptions(nav_body, ov_rel, warnings)

        # 收集同目录专题文档
        topic_docs = [
            p for p in sorted(mod_dir.glob("*.md"))
            if p.name not in {ROOT_OVERVIEW, SERVICE_OVERVIEW}
        ]
        if len(topic_docs) < 2:
            errors.append(f"{rel(mod_dir, repo)} 只有总览或专题不足；每个模块至少需要 2 份同目录专题文档")

        # 必备标准文档检查
        topic_names = {p.name for p in topic_docs}
        if mod_kind == "backend" and API_QUICKREF not in topic_names:
            errors.append(f"{rel(mod_dir, repo)} 后端模块缺少必备文档：{API_QUICKREF}")
        if mod_kind == "frontend" and COMPONENTS_STATE not in topic_names:
            errors.append(f"{rel(mod_dir, repo)} 前端模块缺少必备文档：{COMPONENTS_STATE}")

        # 导航漏链 + 命名检查
        for topic in topic_docs:
            topic_rel = rel(topic, repo)
            if not is_link_present(ov_text, topic.name):
                errors.append(f"{ov_rel} 未链接同目录专题：{topic.name}")
            if SKELETON_PREFIX_RE.match(topic.name):
                errors.append(f"{topic_rel} 仍使用骨架文件名 `{topic.name}`，填充后必须重命名为中文业务名并同步总览与速查链接")
            elif topic.name not in STANDARD_FILENAMES and not CJK_RE.search(topic.stem):
                warnings.append(f"{topic_rel} 专题文件名不含中文（`{topic.name}`），建议改为中文业务命名")

        # 端点/页面覆盖缺口检查
        if mod_kind == "backend":
            all_eps = backend_entrypoints(entries)
            write_eps = backend_write_entrypoints(entries)
            quickref_path = mod_dir / API_QUICKREF
            quickref_text = quickref_path.read_text(encoding="utf-8", errors="ignore") if quickref_path.exists() else ""
            detail_topics = [p for p in topic_docs if p.name != API_QUICKREF]
            detail_texts = [p.read_text(encoding="utf-8", errors="ignore") for p in detail_topics]
            for ep in all_eps:
                if ep not in quickref_text and not any(ep in t for t in detail_texts):
                    errors.append(f"{rel(mod_dir, repo)} 端点覆盖缺口：`{ep}` 未出现在 {API_QUICKREF} 或专题文档中")
            for ep in write_eps:
                if not any(ep in t for t in detail_texts):
                    errors.append(f"{rel(mod_dir, repo)} 写接口覆盖缺口：`{ep}` 缺少独立中文核心接口详解文档")
        elif mod_kind == "frontend":
            pages = frontend_page_entries(entries)
            page_topics = [p for p in topic_docs if p.name not in {COMPONENTS_STATE, DEVELOPMENT_GUIDE}]
            page_texts = [p.read_text(encoding="utf-8", errors="ignore") for p in page_topics]
            for page in pages:
                page_path = page["path"]
                if not any(page_path in t for t in page_texts):
                    errors.append(f"{rel(mod_dir, repo)} 页面覆盖缺口：`{page_path}` 缺少独立中文页面详解文档")

        # 逐专题深度、证据、锚点、表格与章节检查
        for topic in topic_docs:
            topic_rel = rel(topic, repo)
            text = topic.read_text(encoding="utf-8", errors="ignore")
            compact = len(re.sub(r"\s+", "", text))
            min_chars = 400 if topic.name == API_QUICKREF else 1200
            if compact < min_chars:
                warnings.append(f"{topic_rel} 内容过短（仅 {compact} 个非空白字符，需至少 {min_chars}）")

            evidence = re.findall(r"`[^`\n]+[/\\][^`\n]+(?:#[A-Za-z_$][\w$]*)?`", text)
            if len(set(evidence)) < 3:
                warnings.append(f"{topic_rel} 源码/测试证据少于 3 个")

            if topic.name == API_QUICKREF:
                if count_table_rows(text) < 3:
                    warnings.append(f"{topic_rel} 缺少对外入口总表")
            elif topic.name == BUSINESS_RULES:
                for sec in ["核心不变量与约束", "规则与关键分支表"]:
                    body = section_body(text, sec)
                    if not body:
                        errors.append(f"{topic_rel} 缺少章节：{sec}")
                rules_body = section_body(text, "规则与关键分支表")
                if count_table_rows(rules_body) < 3:
                    warnings.append(f"{topic_rel} 缺少可核验的规则与关键分支表")
            elif topic.name == DATA_MODEL:
                for sec in ["数据模型与字段语义", "读写时机与生命周期"]:
                    body = section_body(text, sec)
                    if not body:
                        errors.append(f"{topic_rel} 缺少章节：{sec}")
                model_body = section_body(text, "数据模型与字段语义")
                if count_table_rows(model_body) < 3 and "无持久化" not in text:
                    warnings.append(f"{topic_rel} 缺少数据模型字段语义表（若无持久化需写明“无持久化”及证据）")
            elif topic.name == DEVELOPMENT_GUIDE:
                for sec in ["新增或修改能力", "契约与易漏改点", "构建、测试与排障"]:
                    body = section_body(text, sec)
                    if not body:
                        errors.append(f"{topic_rel} 缺少章节：{sec}")
            elif topic.name == COMPONENTS_STATE:
                for sec in ["共享组件与契约", "共享状态与生命周期", "API 客户端与通用约定"]:
                    body = section_body(text, sec)
                    if not body:
                        errors.append(f"{topic_rel} 缺少章节：{sec}")
                comp_body = section_body(text, "共享组件与契约")
                if count_table_rows(comp_body) < 3:
                    warnings.append(f"{topic_rel} 缺少共享组件与契约表")
            elif topic.name == CAPABILITIES_DETAIL:
                for sec in ["能力概述与调用方", "完整实现链路", "关键规则与边界", "数据与副作用", "测试与修改指南"]:
                    body = section_body(text, sec)
                    if not body:
                        errors.append(f"{topic_rel} 缺少章节：{sec}")
                chain_body = section_body(text, "完整实现链路")
                if len(re.findall(r"(?m)^\s*\d+[.)、]\s+", chain_body)) < 4:
                    warnings.append(f"{topic_rel} 完整实现链路少于 4 个编号步骤")
                anchors = re.findall(r"`[^`\n]+[/\\][^`\n]+#[A-Za-z_$][\w$]*`", chain_body)
                if len(set(anchors)) < 2:
                    warnings.append(f"{topic_rel} 实现链路中少于 2 个 `文件#符号` 锚点")
            elif mod_kind == "frontend":
                for sec in [
                    "页面业务目标与用户", "路由、入口与离开行为", "View 编排与重要组件树",
                    "首屏初始化流程", "用户操作与功能点", "状态、计算属性与生命周期",
                    "API 协作与数据转换", "展示规则与边界场景", "测试与修改指南",
                ]:
                    body = section_body(text, sec)
                    if not body:
                        errors.append(f"{topic_rel} 缺少前端页面章节：{sec}")
                    elif len(re.sub(r"\s+", "", body)) < 80:
                        warnings.append(f"{topic_rel} 前端页面章节过浅：{sec}")
                comp_body = section_body(text, "View 编排与重要组件树")
                if "├" not in comp_body and "└" not in comp_body and "```mermaid" not in comp_body:
                    warnings.append(f"{topic_rel} 缺少页面组件树")
                if count_table_rows(comp_body) < 3:
                    warnings.append(f"{topic_rel} 缺少重要组件职责与契约表")
                api_body = section_body(text, "API 协作与数据转换")
                if count_table_rows(api_body) < 3:
                    warnings.append(f"{topic_rel} 缺少逐接口前端 API 协作表")
                if len(re.findall(r"(?m)^\s*\d+[.)、]\s+", text)) < 4:
                    warnings.append(f"{topic_rel} 页面流程少于 4 个可执行步骤")
            elif mod_kind == "backend":
                topic_type = classify_custom_backend_topic(topic, text)
                if topic_type == "flow":
                    for group in (
                        ["业务场景与触发条件", "业务场景与调用方", "业务场景"],
                        ["完整实现链路", "完整链路", "跨接口完整链路"],
                        ["数据读写与副作用", "数据与副作用"],
                    ):
                        _, body = any_section_body(text, group)
                        if not body:
                            errors.append(f"{topic_rel} 缺少中文流程章节：{group[0]}")
                        elif len(re.sub(r"\s+", "", body)) < 80:
                            warnings.append(f"{topic_rel} 中文流程章节过浅：{group[0]}")
                    _, chain_body = any_section_body(text, ["完整实现链路", "完整链路", "跨接口完整链路"])
                    if len(re.findall(r"(?m)^\s*\d+[.)、]\s+", chain_body or text)) < 5:
                        warnings.append(f"{topic_rel} 流程链路少于 5 个可执行步骤")
                    anchors = re.findall(r"`[^`\n]+[/\\][^`\n]+#[A-Za-z_$][\w$]*`", chain_body or text)
                    if len(set(anchors)) < 2:
                        warnings.append(f"{topic_rel} 流程链路中少于 2 个 `文件#符号` 锚点")
                else:
                    for sec in [
                        "业务场景与调用方", "请求、响应与业务语义", "鉴权、数据范围与前置校验",
                        "完整实现链路", "关键业务逻辑与算法", "数据读写与副作用",
                        "事务、并发、幂等与失败恢复", "异常、错误码与可观测性", "测试与修改指南",
                    ]:
                        body = section_body(text, sec)
                        if not body:
                            errors.append(f"{topic_rel} 缺少核心接口详解章节：{sec}")
                        elif len(re.sub(r"\s+", "", body)) < 80:
                            warnings.append(f"{topic_rel} 核心接口详解章节过浅：{sec}")
                    req_body = section_body(text, "请求、响应与业务语义")
                    if count_table_rows(req_body) < 3:
                        warnings.append(f"{topic_rel} 缺少逐字段请求/响应业务语义表")
                    chain_body = section_body(text, "完整实现链路")
                    if len(re.findall(r"(?m)^\s*\d+[.)、]\s+", chain_body)) < 5:
                        warnings.append(f"{topic_rel} 完整实现链路少于 5 个可执行步骤")
                    anchors = re.findall(r"`[^`\n]+[/\\][^`\n]+#[A-Za-z_$][\w$]*`", chain_body)
                    if len(set(anchors)) < 2:
                        warnings.append(f"{topic_rel} 实现链路中少于 2 个 `文件#符号` 锚点")
            else:
                anchors = re.findall(r"`[^`\n]+[/\\][^`\n]+#[A-Za-z_$][\w$]*`", text)
                if len(set(anchors)) < 2:
                    warnings.append(f"{topic_rel} 少于 2 个 `文件#符号` 锚点")

    # 6. 全库相对链接坏链检查（忽略代码块、行内代码、外链、mailto 与纯锚点）
    for path in sorted(arc.rglob("*.md")):
        if not path.exists() or mech_path in path.resolve().parents:
            continue
        cleaned = strip_code_blocks_and_inline(path.read_text(encoding="utf-8", errors="ignore"))
        for raw_target in re.findall(r"\[[^]]+\]\(([^)#]+)(?:#[^)]+)?\)", cleaned):
            target = re.sub(r'\s+"[^"]*"\s*$', "", raw_target.strip())
            if not target or "://" in target or target.startswith(("mailto:", "tel:")):
                continue
            decoded_target = unquote(target)
            if not (path.parent / decoded_target).resolve().exists():
                errors.append(f"{rel(path, repo)} 包含坏链：{target}")

    print(f"错误 {len(errors)}，警告 {len(warnings)}")
    for item in errors:
        print(f"ERROR\t{item}")
    for item in warnings:
        print(f"WARN\t{item}")
    if errors or warnings:
        raise SystemExit(1)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    init = sub.add_parser("init"); init.add_argument("--repo", required=True); init.set_defaults(func=command_init)
    scan = sub.add_parser("scan"); scan.add_argument("--repo", required=True); scan.add_argument("--update", action="store_true"); scan.set_defaults(func=command_scan)
    upgrade = sub.add_parser("upgrade-layout"); upgrade.add_argument("--repo", required=True); upgrade.set_defaults(func=command_upgrade_layout)
    feature = sub.add_parser("new-feature"); feature.add_argument("--repo", required=True); feature.add_argument("--title", required=True); feature.set_defaults(func=command_new_feature)
    archive = sub.add_parser("archive"); archive.add_argument("--repo", required=True); archive.add_argument("--feature", required=True); archive.add_argument("--summary", required=True); archive.add_argument("--files", default=""); archive.set_defaults(func=command_archive)
    sync = sub.add_parser("sync"); sync.add_argument("--repo", required=True); sync.add_argument("--since"); sync.set_defaults(func=command_sync)
    context = sub.add_parser("context"); context.add_argument("--repo", required=True); context.add_argument("--query", required=True); context.add_argument("--limit", type=int, default=3); context.set_defaults(func=command_context)
    doctor = sub.add_parser("doctor"); doctor.add_argument("--repo", required=True); doctor.add_argument("--strict", action="store_true", help="兼容参数；v7 始终执行严格检查（任何 error 或 warning 均返回非 0）"); doctor.set_defaults(func=command_doctor)
    return parser


def main() -> None:
    configure_stdio()
    args = build_parser().parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
