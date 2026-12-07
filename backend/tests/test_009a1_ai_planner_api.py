"""009a1 考卷自动化：项目级 Multi-Step AI 规划器 SSE 接口与离线确定性兜底草案。

覆盖范围（对应 docs/backlog/009a1-ai-module-planner-api.md 第 4 节，不可篡改）：
- TC-01: LLM_API_KEY="" 时 POST /api/v1/pde/projects/{project_id}/ai-plan-module → 200 且 text/event-stream 包含 event: step 与 event: result。
- TC-02: event: result 负载 tables>=2、relations 含 1:N、dicts>=1、pages 含 admin/form/flow 且 source == "fallback"。
- TC-03: readonly 角色调用返回 403；全部新文件 <= 200 行。
"""

import json
from pathlib import Path
from uuid import uuid4

from fastapi.testclient import TestClient

from src.api.deps import create_access_token
from src.config import settings
from src.main import app
from src.schemas.auth import AuthContext

_URL = "/api/v1/pde/projects/proj_demo/ai-plan-module"

BACKEND_ROOT = Path(__file__).resolve().parents[1]
NEW_FILES = (
    BACKEND_ROOT / "src" / "schemas" / "pde_planner.py",
    BACKEND_ROOT / "src" / "services" / "pde_planner_service.py",
    BACKEND_ROOT / "src" / "api" / "pde_planner.py",
    Path(__file__).resolve(),
)


def _auth_header(role: str) -> dict[str, str]:
    token = create_access_token(
        AuthContext(user_id=uuid4(), username=f"t_{role}", role=role, groups=["public"])
    )
    return {"Authorization": f"Bearer {token}"}


def _post_plan(role: str, monkeypatch=None):
    if monkeypatch is not None:
        monkeypatch.setattr(settings, "llm_api_key", "", raising=False)
    client = TestClient(app)
    return client.post(
        _URL, headers=_auth_header(role),
        json={"prompt": "生成一个采购申请管理模块，含台账、明细子表与分级审批流"},
    )


def _parse_sse(text: str) -> list[tuple[str, dict]]:
    """将 SSE 文本解析为 (event, data) 有序序列。"""
    events: list[tuple[str, dict]] = []
    for block in text.split("\n\n"):
        block = block.strip()
        if not block:
            continue
        event, data_line = "", ""
        for line in block.splitlines():
            if line.startswith("event:"):
                event = line[len("event:"):].strip()
            elif line.startswith("data:"):
                data_line = line[len("data:"):].strip()
        if event and data_line:
            events.append((event, json.loads(data_line)))
    return events


def test_tc01_sse_stream_offline_fallback(monkeypatch) -> None:
    """TC-01：LLM_API_KEY="" 时返回 200 且 text/event-stream 包含 event: step 与 event: result。"""
    resp = _post_plan("admin", monkeypatch)
    assert resp.status_code == 200, f"期望 200 实际 {resp.status_code}: {resp.text}"
    assert resp.headers["content-type"].startswith("text/event-stream"), resp.headers["content-type"]
    assert "event: step" in resp.text, "SSE 缺少 event: step 阶段推送"
    assert "event: result" in resp.text, "SSE 缺少 event: result 草案推送"


def test_tc02_result_bundle_structure(monkeypatch) -> None:
    """TC-02：result 负载草案结构完整（表 / 1:N 关系 / 字典 / 三类页面 / source=fallback）。"""
    resp = _post_plan("admin", monkeypatch)
    assert resp.status_code == 200
    events = _parse_sse(resp.text)
    steps = [data.get("message") for event, data in events if event == "step"]
    assert steps == ["规划表结构与关系", "规划项目字典", "规划父子页面与审批流", "规划草案组装完成"], steps

    result = next(data for event, data in events if event == "result")
    assert result["source"] == "fallback", f"离线场景 source 必须为 fallback: {result.get('source')}"
    assert len(result["tables"]) >= 2, "至少包含 1 主表 + 1 明细子表"
    assert any(rel.get("relation_type") == "1:N" for rel in result["relations"]), "必须含 1:N 关系"
    assert len(result["dicts"]) >= 1, "至少包含 1 套审批状态字典"

    pages = {page["meta"]["pageKind"]: page for page in result["pages"]}
    assert {"admin", "form", "flow"} <= set(pages), f"页面须含 admin/form/flow: {set(pages)}"
    assert pages["admin"]["meta"].get("boundWorkflowPageId"), "admin 页须绑定审批流页面"
    assert pages["form"]["meta"].get("parentPageId"), "form 子页须挂靠 admin 父页"


def test_tc03_readonly_403_and_file_lines() -> None:
    """TC-03：readonly 角色调用 403（require_writable 拦截）；全部新文件 <= 200 行。"""
    resp = _post_plan("readonly")
    assert resp.status_code == 403, f"期望 403 实际 {resp.status_code}"
    for path in NEW_FILES:
        line_count = len(path.read_text(encoding="utf-8").splitlines())
        assert line_count <= 200, f"{path.name} 共 {line_count} 行，超过 200 行红线"
