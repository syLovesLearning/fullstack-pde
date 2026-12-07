"""fix-003 接口防漂移考卷：src.main.app 实际路由与 docs/API_SPEC.md 契约核对（TC-01 / TC-02）。"""

import re
from pathlib import Path

from src.main import app

ROOT = Path(__file__).resolve().parents[2]
SPEC_PATH = ROOT / "docs" / "API_SPEC.md"

# TC-02：API_SPEC.md 必须包含的新契约关键字（缺失即文档漂移）
REQUIRED_KEYWORDS = (
    "ops",
    "dicts",
    "models",
    "from-image-stream",
    "export-frontend-zip",
    "sync-to-local",
)


def _normalize(text: str) -> str:
    """将路径参数 {xxx}（含 {xxx:path} 转换器）统一规范为 {}，用于防漂移比对。"""
    return re.sub(r"\{[^{}]*\}", "{}", text)


def _collect_api_v1_routes() -> set[str]:
    """从 FastAPI app 提取全部 /api/v1/ 前缀路由路径（规范化参数名后）。"""
    routes: set[str] = set()
    for route in app.routes:
        path = getattr(route, "path", "")
        if isinstance(path, str) and path.startswith("/api/v1/"):
            routes.add(_normalize(path))
    return routes


def test_tc01_all_api_v1_routes_documented() -> None:
    """TC-01：app 中所有 /api/v1/ 路由路径均在 docs/API_SPEC.md 中出现。"""
    spec_text = _normalize(SPEC_PATH.read_text(encoding="utf-8"))
    missing = sorted(p for p in _collect_api_v1_routes() if p not in spec_text)
    assert not missing, f"以下路由未在 docs/API_SPEC.md 登记（新增接口须同步契约文档）: {missing}"


def test_tc02_spec_keywords_and_no_legacy_patch_js() -> None:
    """TC-02：文档含新契约关键字，且不包含已废弃字段 patch_js。"""
    spec_text = SPEC_PATH.read_text(encoding="utf-8")
    assert "patch_js" not in spec_text, "API_SPEC.md 仍包含已废弃字段 patch_js"
    for keyword in REQUIRED_KEYWORDS:
        assert keyword in spec_text, f"API_SPEC.md 缺少关键字: {keyword}"
