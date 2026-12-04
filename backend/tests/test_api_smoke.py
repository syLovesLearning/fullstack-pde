"""后端核心路由与 PDE 服务单元测试（无需外部 PostgreSQL 实例即可运行）。"""

from uuid import uuid4

from fastapi.testclient import TestClient

from src.api.deps import create_access_token, get_pde_ai_service, get_pde_service
from src.infra.http_client import create_http_client
from src.main import app
from src.schemas.auth import AuthContext
from src.services.pde_ai_service import PdeAiService, prune_schema_for_llm
from src.services.pde_seed import build_default_pages
from src.services.pde_service import PdeService


class _FakePdeRepo:
    def __init__(self) -> None:
        self.projects: dict = {}
        self.pages: dict = {}
        self.versions: dict = {}

    async def list_projects(self):
        return [{**p, "page_count": len(self.pages.get(p["id"], {}))} for p in self.projects.values()]

    async def create_project(self, project_code, name, description, owner_id):
        pid = uuid4()
        row = {"id": pid, "project_code": project_code, "name": name, "description": description, "owner_id": owner_id}
        self.projects[pid] = row
        self.pages[pid] = {}
        return dict(row)

    async def update_project(self, project_id, name, description):
        if project_id not in self.projects:
            return None
        self.projects[project_id].update({"name": name, "description": description})
        return dict(self.projects[project_id])

    async def delete_project(self, project_id):
        return self.projects.pop(project_id, None) is not None

    async def list_pages(self, project_id):
        return list(self.pages.get(project_id, {}).values())

    async def get_page(self, project_id, page_id):
        return self.pages.get(project_id, {}).get(page_id)

    async def upsert_page(
        self, project_id, page_id, parent_page_id, page_name, page_kind,
        route_path, version, prd_summary, schema_json, sort_order, user_id,
    ):
        row = {
            "id": uuid4(), "project_id": project_id, "page_id": page_id, "parent_page_id": parent_page_id,
            "page_name": page_name, "page_kind": page_kind, "route_path": route_path, "version": version,
            "prd_summary": prd_summary, "schema_json": schema_json, "sort_order": sort_order,
        }
        self.pages.setdefault(project_id, {})[page_id] = row
        return row

    async def delete_page(self, project_id, page_id):
        return self.pages.get(project_id, {}).pop(page_id, None) is not None

    async def list_versions(self, project_id, page_id):
        return list(self.versions.get((project_id, page_id), []))

    async def get_version(self, project_id, page_id, version_id):
        for v in self.versions.get((project_id, page_id), []):
            if v["id"] == version_id:
                return v
        return None

    async def create_version(self, project_id, page_id, version, note, schema_json, user_id):
        snap = {"id": uuid4(), "project_id": project_id, "page_id": page_id, "version": version, "note": note, "schema_json": schema_json}
        self.versions.setdefault((project_id, page_id), []).insert(0, snap)
        return snap


def test_health_and_pde_crud_and_ai_patch() -> None:
    fake_repo = _FakePdeRepo()
    http_client = create_http_client()
    app.dependency_overrides[get_pde_service] = lambda: PdeService(fake_repo)  # type: ignore[arg-type]
    app.dependency_overrides[get_pde_ai_service] = lambda: PdeAiService(http_client)
    token = create_access_token(AuthContext(user_id=uuid4(), username="tester", role="admin", groups=["public"]))
    headers = {"Authorization": f"Bearer {token}"}

    client = TestClient(app)
    assert client.get("/health").json() == {"status": "ok"}

    projs = client.get("/api/v1/pde/projects", headers=headers)
    assert projs.status_code == 200
    project_id = projs.json()[0]["id"]

    pages = client.get(f"/api/v1/pde/projects/{project_id}/pages", headers=headers)
    assert pages.status_code == 200
    assert len(pages.json()) == 4
    first_page = pages.json()[0]

    # 测试裁剪逻辑
    pruned = prune_schema_for_llm(first_page["schema_json"])
    assert "workflow" not in pruned and "screenView" not in pruned
    assert len(pruned["mockData"]["ent_quote_order"]) == 1

    # 测试 AI Modify (fallback 生成 JS patch 与查询模式)
    ai_mut = client.post(
        f"/api/v1/pde/projects/{project_id}/pages/{first_page['page_id']}/ai-modify",
        headers=headers,
        json={"prompt": "新增导出按钮", "selected_id": "blk_btn_01", "schema": first_page["schema_json"]},
    )
    assert ai_mut.status_code == 200
    assert ai_mut.json()["mode"] == "mutate"
    assert ai_mut.json()["ops"][0]["op"] == "add_button"

    ai_qry = client.post(
        f"/api/v1/pde/projects/{project_id}/pages/{first_page['page_id']}/ai-modify",
        headers=headers,
        json={"prompt": "当前页面有哪些待确认字段？", "selected_id": "", "schema": build_default_pages()[0]},
    )
    assert ai_qry.status_code == 200
    assert ai_qry.json()["mode"] == "query"

    app.dependency_overrides.clear()
