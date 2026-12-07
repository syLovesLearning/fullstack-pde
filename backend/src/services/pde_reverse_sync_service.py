"""Code-to-Schema 反向同步扫描服务（008a1）：只读解析本地工程的 Schema 与手写 Hook。

扫描规则（docs/backlog/008a1 第 2 节，纯函数、绝不写入或删除目标目录内任何文件）：
- `*.schema.json`：解析 JSON 并校验 `meta.pageId`；解析失败记入 warnings，不中断扫描；
- `*.logic.ts`：正则提取导出的 `use*Logic` 组合式钩子与 `const onXxx = async (...)` /
  `function onXxx(...)` 自定义钩子（排除通用钩子 `onFieldChange`）；
- `*_service.py`（排除 `generated/` 目录）：ast.parse 提取子类中重写或新增的非下划线方法
  （排除 `before_create` / `before_update`）。
"""

import ast
import json
import os
import re
from pathlib import Path
from typing import Iterator

from src.schemas.pde_reverse_sync import HookItem, ReverseSyncResponse, ScannedSchemaItem

# 递归扫描时整目录跳过的目录名
SKIP_DIRS = {"node_modules", ".venv", ".git", "dist", "_pde_exports"}
# 后端 service 扫描额外排除的生成代码目录名（手写 Hook 不会落在生成目录中）
GENERATED_DIR = "generated"
EXCLUDED_FRONTEND_HOOKS = {"onFieldChange"}
EXCLUDED_BACKEND_METHODS = {"before_create", "before_update"}

# `*.logic.ts`：导出的 use*Logic 组合式钩子（function 声明 / const 箭头函数）
_USE_LOGIC_FN_RE = re.compile(r"export\s+(?:async\s+)?function\s+(use\w*Logic)\s*\(([^)]*)\)", re.DOTALL)
_USE_LOGIC_CONST_RE = re.compile(r"export\s+const\s+(use\w*Logic)\s*=\s*(?:async\s*)?\(([^)]*)\)", re.DOTALL)
# `*.logic.ts`：自定义事件钩子 const onXxx = (...) / function onXxx(...)
_ON_HANDLER_RE = re.compile(r"\b(?:const|let)\s+(on[A-Z]\w*)\s*=\s*(?:async\s*)?\(([^)]*)\)", re.DOTALL)
_ON_FUNC_RE = re.compile(r"\bfunction\s+(on[A-Z]\w*)\s*\(([^)]*)\)", re.DOTALL)


def _normalize_params(raw: str) -> str:
    """压缩参数列表中的空白与换行，得到单行签名字符串。"""
    return re.sub(r"\s+", " ", raw).strip()


def _extract_frontend_hooks(text: str) -> list[tuple[str, str]]:
    """从 logic.ts 源码提取 (钩子名, 参数签名)，去重并排除通用钩子。"""
    hooks: list[tuple[str, str]] = []
    seen: set[str] = set()
    for regex in (_USE_LOGIC_FN_RE, _USE_LOGIC_CONST_RE, _ON_HANDLER_RE, _ON_FUNC_RE):
        for match in regex.finditer(text):
            name, params = match.group(1), match.group(2)
            if name in EXCLUDED_FRONTEND_HOOKS or name in seen:
                continue
            seen.add(name)
            hooks.append((name, _normalize_params(params)))
    return hooks


def _scan_schema_file(path: Path, rel: str, schemas: list[ScannedSchemaItem], warnings: list[str]) -> None:
    """解析单个 *.schema.json：含 meta.pageId 才入 schemas；损坏或缺失则记 warnings 不中断。"""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        warnings.append(f"{rel}: schema.json 解析失败（{exc.__class__.__name__}），已跳过")
        return
    meta = data.get("meta") if isinstance(data, dict) else None
    if not isinstance(meta, dict) or not str(meta.get("pageId") or "").strip():
        warnings.append(f"{rel}: 缺少 meta.pageId，已跳过")
        return
    page_id = str(meta["pageId"])
    page_name = str(meta.get("pageName") or meta.get("name") or page_id)
    schemas.append(ScannedSchemaItem(page_id=page_id, page_name=page_name, source_file=rel, schema_json=data))


def _scan_service_file(path: Path, rel: str, hooks: list[HookItem], warnings: list[str]) -> None:
    """ast.parse 提取 *_service.py 子类中重写或新增的非下划线方法，记为 backend Hook。"""
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except (OSError, SyntaxError, ValueError) as exc:
        warnings.append(f"{rel}: service.py 解析失败（{exc.__class__.__name__}），已跳过")
        return
    for node in ast.walk(tree):
        if not isinstance(node, ast.ClassDef) or not node.bases:
            continue  # 仅统计子类（带基类声明），孤立类不视为服务实现
        for item in node.body:
            if not isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            if item.name.startswith("_") or item.name in EXCLUDED_BACKEND_METHODS:
                continue
            params = ", ".join(a.arg for a in item.args.args if a.arg != "self")
            hooks.append(HookItem(name=item.name, source_file=rel, kind="backend", signature=params))


def _scan_logic_file(path: Path, rel: str, hooks: list[HookItem], warnings: list[str]) -> None:
    """正则提取单个 *.logic.ts 中的自定义 Hook，记为 frontend Hook。"""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        warnings.append(f"{rel}: logic.ts 读取失败（{exc.__class__.__name__}），已跳过")
        return
    for name, signature in _extract_frontend_hooks(text):
        hooks.append(HookItem(name=name, source_file=rel, kind="frontend", signature=signature))


def _iter_workspace_files(target_root: Path) -> Iterator[Path]:
    """递归遍历目标目录并剪枝 SKIP_DIRS，产出全部文件路径。"""
    for dirpath, dirnames, filenames in os.walk(target_root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for fname in sorted(filenames):
            yield Path(dirpath) / fname


def scan_local_workspace(target_dir: str) -> ReverseSyncResponse:
    """只读扫描本地工程：提取页面 Schema 与手写 Hook 清单；目录不存在抛 ValueError。"""
    target_root = Path(target_dir).expanduser().resolve()
    if not target_root.is_dir():
        raise ValueError(f"目标目录不存在或不是目录: {target_root}")

    hooks: list[HookItem] = []
    schemas: list[ScannedSchemaItem] = []
    warnings: list[str] = []

    for path in _iter_workspace_files(target_root):
        rel_parts = path.relative_to(target_root).parts
        rel = "/".join(rel_parts)
        name = path.name
        if name.endswith(".schema.json"):
            _scan_schema_file(path, rel, schemas, warnings)
        elif name.endswith(".logic.ts"):
            _scan_logic_file(path, rel, hooks, warnings)
        elif name.endswith("_service.py") and GENERATED_DIR not in rel_parts:
            _scan_service_file(path, rel, hooks, warnings)

    return ReverseSyncResponse(target_root=str(target_root), hooks=hooks, schemas=schemas, warnings=warnings)
