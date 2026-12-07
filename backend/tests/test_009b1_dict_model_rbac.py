"""009b1 考卷自动化（TC-02）：项目字典与 SQL 表模型 401/403/404/读写全分支。

覆盖范围（对应 docs/backlog/009b1-backend-core-pytest-suite.md 第 4 节，不可篡改）：
- TC-02: dependency_overrides 注入内存伪仓库，覆盖字典与表模型的
  项目隔离、404、readonly 403 与未带 Token 401 全分支。
"""

from typing import Any
from uuid import UUID, uuid4

from fastapi.testclient import TestClient

from src.api.deps import create_access_token
from src.api.pde_dict import get_pde_dict_repo
from src.api.pde_model import get_pde_model_repo
from src.main import app
from src.schemas.auth import AuthContext


class _FakeDictRepo:
    """内存字典仓库：与 PdeDictRepo 同签名，按 (project_id, dict_code) 隔离。"""

    def __init__(self) -> None:
        self.store: dict[tuple[UUID, str], dict[str, Any]] = {}

    async def list_dicts(self, project_id: UUID) -> list[dict[str, Any]]:
        return [r for (pid, _c), r in sorted(self.store.items()) if pid == project_id]

    async def upsert_dict(self, project_id, dict_code, dict_name, description, options_json, user_id):
        row = {"dict_code": dict_code, "dict_name": dict_name, "description": description, "options": options_json}
        self.store[(project_id, dict_code)] = row
        return dict(row)

    async def delete_dict(self, project_id: UUID, dict_code: str) -> bool:
        return self.store.pop((project_id, dict_code), None) is not None


class _FakeModelRepo:
    """内存 SQL 模型仓库：与 PdeModelRepo 同签名，项目级覆盖式存储。"""

    def __init__(self) -> None:
        self.store: dict[UUID, dict[str, Any]] = {}

    async def get_models(self, project_id: UUID) -> dict[str, Any]:
        if project_id not in self.store:
            return {"project_id": str(project_id), "tables": [], "relations": []}
        return dict(self.store[project_id])

    async def upsert_models(self, project_id, tables, relations, user_id):
        row = {"project_id": str(project_id), "tables": tables, "relations": relations}
        self.store[project_id] = row
        return dict(row)


_DICT_BODY = {
    "dict_name": "投标状态",
    "options": [
        {"value": "draft", "label": "草稿", "color": "gray"},
        {"value": "bidding", "label": "投标中", "color": "blue"},
    ],
}

_MODELS_BODY = {
    "tables": [
        {
            "table_name": "biz_contract",
            "table_title": "合同表",
            "columns": [{"key": "id", "label": "主键", "is_pk": True, "required": True}],
        }
    ],
    "relations": [
        {"id": "rel_c_i", "source_table": "biz_contract", "target_table": "biz_invoice",
         "relation_type": "1:N", "source_field": "id", "target_field": "contract_id"},
    ],
}


def _auth_header(role: str) -> dict[str, str]:
    token = create_access_token(
        AuthContext(user_id=uuid4(), username=f"t_{role}", role=role, groups=["public"])
    )
    return {"Authorization": f"Bearer {token}"}


def _install(dict_repo: _FakeDictRepo, model_repo: _FakeModelRepo) -> None:
    app.dependency_overrides[get_pde_dict_repo] = lambda: dict_repo
    app.dependency_overrides[get_pde_model_repo] = lambda: model_repo


def test_dicts_crud_isolation_and_404() -> None:
    """字典 CRUD：按 project_id 隔离 + 删除不存在返回 404。"""
    _install(_FakeDictRepo(), _FakeModelRepo())
    try:
        client = TestClient(app)
        base_a = f"/api/v1/pde/projects/{uuid4()}/dicts"
        base_b = f"/api/v1/pde/projects/{uuid4()}/dicts"
        admin = _auth_header("admin")
        up = client.put(f"{base_a}/bid_status", headers=admin, json=_DICT_BODY)
        assert up.status_code == 200 and len(up.json()["options"]) == 2
        assert len(client.get(base_a, headers=admin).json()) == 1
        other = client.get(base_b, headers=admin)
        assert other.status_code == 200 and other.json() == [], "字典必须按 project_id 隔离"
        ok = client.delete(f"{base_a}/bid_status", headers=admin)
        assert ok.status_code == 200 and ok.json() == {"deleted": True}
        again = client.delete(f"{base_a}/bid_status", headers=admin)
        assert again.status_code == 404, "删除不存在的字典必须返回 404"
    finally:
        app.dependency_overrides.clear()


def test_dicts_rbac_401_403() -> None:
    """字典接口：未带 Token 401、readonly 写操作 403、readonly 可读。"""
    _install(_FakeDictRepo(), _FakeModelRepo())
    try:
        client = TestClient(app)
        base = f"/api/v1/pde/projects/{uuid4()}/dicts"
        assert client.get(base).status_code == 401, "未携带 Token 必须 401"
        readonly = _auth_header("readonly")
        assert client.put(f"{base}/bid_status", headers=readonly, json=_DICT_BODY).status_code == 403
        assert client.delete(f"{base}/bid_status", headers=readonly).status_code == 403
        assert client.get(base, headers=readonly).status_code == 200, "readonly 只允许读"
    finally:
        app.dependency_overrides.clear()


def test_models_empty_and_full_readback() -> None:
    """表模型：空项目返回空 tables/relations，保存后完整回读。"""
    _install(_FakeDictRepo(), _FakeModelRepo())
    try:
        client = TestClient(app)
        base = f"/api/v1/pde/projects/{uuid4()}/models"
        admin = _auth_header("admin")
        empty = client.get(base, headers=admin)
        assert empty.status_code == 200
        assert empty.json()["tables"] == [] and empty.json()["relations"] == []
        saved = client.put(base, headers=admin, json=_MODELS_BODY)
        assert saved.status_code == 200
        readback = client.get(base, headers=admin).json()
        assert readback["tables"] == saved.json()["tables"], "tables 必须完整回读"
        assert readback["relations"] == saved.json()["relations"], "relations 必须完整回读"
        assert readback["relations"][0]["relation_type"] == "1:N"
    finally:
        app.dependency_overrides.clear()


def test_models_rbac_401_403() -> None:
    """表模型接口：未带 Token 401（GET/PUT）、readonly PUT 403。"""
    _install(_FakeDictRepo(), _FakeModelRepo())
    try:
        client = TestClient(app)
        base = f"/api/v1/pde/projects/{uuid4()}/models"
        assert client.get(base).status_code == 401
        assert client.put(base, json=_MODELS_BODY).status_code == 401, "PUT 未带 Token 亦必须 401"
        readonly = _auth_header("readonly")
        assert client.put(base, headers=readonly, json=_MODELS_BODY).status_code == 403
        assert client.get(base, headers=_auth_header("admin")).status_code == 200
    finally:
        app.dependency_overrides.clear()
