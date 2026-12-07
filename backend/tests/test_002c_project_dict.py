"""002c 考卷自动化：项目级字典表（pde_project_dicts）REST CRUD。

覆盖范围（对应 docs/backlog/002c-project-dict-registry.md 第 4 节，不可篡改）：
- TC-01: 未携带 Token 请求 GET /api/v1/pde/projects/{project_id}/dicts → 401。
- TC-02: readonly 角色请求 PUT .../dicts/bid_status → 403（require_writable 拦截）。
- TC-03: admin PUT 创建/更新 → 200（含 options）；GET 列表长度 1；DELETE → {"deleted": True}；重复删除 404。
"""

from datetime import datetime, timezone
from typing import Any
from uuid import UUID, uuid4

from fastapi.testclient import TestClient

from src.api.deps import create_access_token
from src.api.pde_dict import get_pde_dict_repo
from src.main import app
from src.schemas.auth import AuthContext


class _FakePdeDictRepo:
    """内存字典仓库：与 PdeDictRepo 同签名，返回结构含 options 字段。"""

    def __init__(self) -> None:
        self._store: dict[tuple[UUID, str], dict[str, Any]] = {}

    async def list_dicts(self, project_id: UUID) -> list[dict[str, Any]]:
        return [row for (pid, _code), row in sorted(self._store.items()) if pid == project_id]

    async def upsert_dict(
        self,
        project_id: UUID,
        dict_code: str,
        dict_name: str,
        description: str,
        options_json: list[dict[str, Any]],
        user_id: UUID,
    ) -> dict[str, Any]:
        row = {
            "id": uuid4(),
            "project_id": project_id,
            "dict_code": dict_code,
            "dict_name": dict_name,
            "description": description,
            "options": options_json,
            "updated_by": user_id,
            "updated_at": datetime.now(timezone.utc),
        }
        self._store[(project_id, dict_code)] = row
        return dict(row)

    async def delete_dict(self, project_id: UUID, dict_code: str) -> bool:
        return self._store.pop((project_id, dict_code), None) is not None


_UPSERT_BODY = {
    "dict_name": "投标状态",
    "description": "招标项目状态字典",
    "options": [
        {"value": "draft", "label": "草稿", "color": "gray"},
        {"value": "bidding", "label": "投标中", "color": "blue"},
    ],
}


def _auth_header(role: str) -> dict[str, str]:
    token = create_access_token(
        AuthContext(user_id=uuid4(), username=f"t_{role}", role=role, groups=["public"])
    )
    return {"Authorization": f"Bearer {token}"}


def test_tc01_get_dicts_without_token_returns_401() -> None:
    """TC-01：未携带 Token 请求 GET dicts → 401。"""
    repo = _FakePdeDictRepo()
    app.dependency_overrides[get_pde_dict_repo] = lambda: repo
    try:
        client = TestClient(app)
        resp = client.get(f"/api/v1/pde/projects/{uuid4()}/dicts")
        assert resp.status_code == 401, f"期望 401 实际 {resp.status_code}"
    finally:
        app.dependency_overrides.clear()


def test_tc02_readonly_put_dict_returns_403() -> None:
    """TC-02：readonly 角色 PUT dicts/bid_status → 403。"""
    repo = _FakePdeDictRepo()
    app.dependency_overrides[get_pde_dict_repo] = lambda: repo
    try:
        client = TestClient(app)
        resp = client.put(
            f"/api/v1/pde/projects/{uuid4()}/dicts/bid_status",
            headers=_auth_header("readonly"),
            json=_UPSERT_BODY,
        )
        assert resp.status_code == 403, f"期望 403 实际 {resp.status_code}"
    finally:
        app.dependency_overrides.clear()


def test_tc03_admin_dict_crud_flow() -> None:
    """TC-03：admin PUT→200(含 options)；GET 列表长度 1；DELETE→{"deleted": True}；重复 DELETE→404。"""
    repo = _FakePdeDictRepo()
    app.dependency_overrides[get_pde_dict_repo] = lambda: repo
    try:
        client = TestClient(app)
        base = f"/api/v1/pde/projects/{uuid4()}/dicts"
        admin = _auth_header("admin")

        upsert = client.put(f"{base}/bid_status", headers=admin, json=_UPSERT_BODY)
        assert upsert.status_code == 200, f"期望 200 实际 {upsert.status_code}: {upsert.text}"
        body = upsert.json()
        assert body["dict_code"] == "bid_status"
        assert body["dict_name"] == "投标状态"
        assert len(body["options"]) == 2 and body["options"][0]["value"] == "draft"

        listing = client.get(base, headers=admin)
        assert listing.status_code == 200
        assert len(listing.json()) == 1, "创建后列表长度应为 1"

        deleted = client.delete(f"{base}/bid_status", headers=admin)
        assert deleted.status_code == 200 and deleted.json() == {"deleted": True}

        again = client.delete(f"{base}/bid_status", headers=admin)
        assert again.status_code == 404, f"重复删除期望 404 实际 {again.status_code}"
    finally:
        app.dependency_overrides.clear()
