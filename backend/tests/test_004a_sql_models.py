"""004a 考卷自动化：项目 SQL 表结构与关系（pde_sql_models）REST 接口。

覆盖范围（对应 docs/backlog/004a-sql-model-schema-and-api.md 第 4 节，不可篡改）：
- TC-01: 未携带 Token 请求 GET /api/v1/pde/projects/{project_id}/models → 401。
- TC-02: readonly 角色请求 PUT .../models → 403（require_writable 拦截）。
- TC-03: admin GET 空模型 → PUT 写入 2 张表 + 1 条 1:N 关系 → 200 → GET 读回一致。
"""

from typing import Any
from uuid import UUID, uuid4

from fastapi.testclient import TestClient

from src.api.deps import create_access_token
from src.api.pde_model import get_pde_model_repo
from src.main import app
from src.schemas.auth import AuthContext


class _FakePdeModelRepo:
    """内存 SQL 模型仓库：与 PdeModelRepo 同签名，项目级单行覆盖式存储。"""

    def __init__(self) -> None:
        self._store: dict[UUID, dict[str, Any]] = {}

    async def get_models(self, project_id: UUID) -> dict[str, Any]:
        if project_id not in self._store:
            return {"project_id": str(project_id), "tables": [], "relations": []}
        return dict(self._store[project_id])

    async def upsert_models(
        self,
        project_id: UUID,
        tables: list[dict[str, Any]],
        relations: list[dict[str, Any]],
        user_id: UUID,
    ) -> dict[str, Any]:
        row = {
            "project_id": str(project_id),
            "tables": tables,
            "relations": relations,
            "updated_by": user_id,
        }
        self._store[project_id] = row
        return dict(row)


_UPSERT_BODY = {
    "tables": [
        {
            "table_name": "biz_contract",
            "table_title": "合同表",
            "columns": [
                {"key": "id", "label": "主键", "is_pk": True, "required": True},
                {"key": "contract_no", "label": "合同编号"},
            ],
        },
        {
            "table_name": "biz_invoice",
            "table_title": "发票表",
            "columns": [
                {"key": "id", "label": "主键", "is_pk": True, "required": True},
                {"key": "contract_id", "label": "合同外键"},
            ],
        },
    ],
    "relations": [
        {
            "id": "rel_contract_invoice",
            "source_table": "biz_contract",
            "target_table": "biz_invoice",
            "relation_type": "1:N",
            "source_field": "id",
            "target_field": "contract_id",
        }
    ],
}


def _auth_header(role: str) -> dict[str, str]:
    token = create_access_token(
        AuthContext(user_id=uuid4(), username=f"t_{role}", role=role, groups=["public"])
    )
    return {"Authorization": f"Bearer {token}"}


def test_tc01_get_models_without_token_returns_401() -> None:
    """TC-01：未携带 Token 请求 GET models → 401。"""
    repo = _FakePdeModelRepo()
    app.dependency_overrides[get_pde_model_repo] = lambda: repo
    try:
        client = TestClient(app)
        resp = client.get(f"/api/v1/pde/projects/{uuid4()}/models")
        assert resp.status_code == 401, f"期望 401 实际 {resp.status_code}"
    finally:
        app.dependency_overrides.clear()


def test_tc02_readonly_put_models_returns_403() -> None:
    """TC-02：readonly 角色 PUT models → 403（require_writable 拦截）。"""
    repo = _FakePdeModelRepo()
    app.dependency_overrides[get_pde_model_repo] = lambda: repo
    try:
        client = TestClient(app)
        resp = client.put(
            f"/api/v1/pde/projects/{uuid4()}/models",
            headers=_auth_header("readonly"),
            json=_UPSERT_BODY,
        )
        assert resp.status_code == 403, f"期望 403 实际 {resp.status_code}"
    finally:
        app.dependency_overrides.clear()


def test_tc03_admin_models_upsert_and_readback() -> None:
    """TC-03：admin GET 空 → PUT 2 表 + 1 条 1:N → 200 → GET 读回一致。"""
    repo = _FakePdeModelRepo()
    app.dependency_overrides[get_pde_model_repo] = lambda: repo
    try:
        client = TestClient(app)
        base = f"/api/v1/pde/projects/{uuid4()}/models"
        admin = _auth_header("admin")

        empty = client.get(base, headers=admin)
        assert empty.status_code == 200, f"期望 200 实际 {empty.status_code}: {empty.text}"
        assert empty.json()["tables"] == [], "初始 GET 应返回空 tables"
        assert empty.json()["relations"] == [], "初始 GET 应返回空 relations"

        saved = client.put(base, headers=admin, json=_UPSERT_BODY)
        assert saved.status_code == 200, f"期望 200 实际 {saved.status_code}: {saved.text}"
        body = saved.json()
        assert len(body["tables"]) == 2, "保存后应含 2 张表"
        assert len(body["relations"]) == 1, "保存后应含 1 条关系"
        assert body["relations"][0]["relation_type"] == "1:N"

        readback = client.get(base, headers=admin)
        assert readback.status_code == 200
        rb = readback.json()
        assert rb["tables"] == body["tables"], "GET 读回 tables 应与 PUT 结果一致"
        assert rb["relations"] == body["relations"], "GET 读回 relations 应与 PUT 结果一致"
        assert rb["tables"][0]["table_name"] == "biz_contract"
        assert rb["tables"][0]["columns"][1]["sql_type"] == "VARCHAR(64)"
    finally:
        app.dependency_overrides.clear()
