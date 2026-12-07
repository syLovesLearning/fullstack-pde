"""005a 前端项目字典面板契约与后端字典 API 隔离/权限校验。

依据 docs/backlog/005a-project-dict-sidebar.md 第 4 节考卷：
- TC-01：pdeDictClient.ts / ProjectDictsSidebar.vue 存在、行数达标并导出字典 API。
- TC-02：PageMenuSidebar.vue 挂载 ProjectDictsSidebar 并透传 dicts-updated；面板含 readonly 判断。
- TC-03：TestClient + Mock PdeDictRepo 验证 GET/PUT/DELETE 按项目隔离，readonly 写操作返回 403。
"""

from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

from fastapi.testclient import TestClient

from src.api.deps import create_access_token
from src.api.pde_dict import get_pde_dict_repo
from src.main import app
from src.schemas.auth import AuthContext

ROOT = Path(__file__).resolve().parents[2]
CLIENT_TS = ROOT / "frontend" / "src" / "api" / "pdeDictClient.ts"
SIDEBAR_VUE = ROOT / "frontend" / "src" / "components" / "ProjectDictsSidebar.vue"
MENU_VUE = ROOT / "frontend" / "src" / "components" / "PageMenuSidebar.vue"


def _read(path: Path) -> str:
    assert path.is_file(), f"缺少文件: {path.relative_to(ROOT)}"
    return path.read_text(encoding="utf-8")


def _line_cnt(path: Path, limit: int) -> int:
    cnt = len(path.read_text(encoding="utf-8").splitlines())
    assert cnt <= limit, f"{path.name} 应 <= {limit} 行，实际 {cnt} 行"
    return cnt


class _FakePdeDictRepo:
    """内存字典仓库：与 PdeDictRepo 同签名，按 (project_id, dict_code) 隔离。"""

    def __init__(self) -> None:
        self._store: dict[tuple[UUID, str], dict[str, Any]] = {}

    async def list_dicts(self, project_id: UUID) -> list[dict[str, Any]]:
        return [
            dict(row)
            for (pid, _code), row in sorted(self._store.items(), key=lambda kv: kv[0][1])
            if pid == project_id
        ]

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
            "id": str(uuid4()),
            "project_id": str(project_id),
            "dict_code": dict_code,
            "dict_name": dict_name,
            "description": description,
            "options": list(options_json),
            "updated_at": "2026-01-01T00:00:00+00:00",
        }
        self._store[(project_id, dict_code)] = row
        return dict(row)

    async def delete_dict(self, project_id: UUID, dict_code: str) -> bool:
        return self._store.pop((project_id, dict_code), None) is not None


def _auth_header(role: str) -> dict[str, str]:
    token = create_access_token(
        AuthContext(user_id=uuid4(), username=f"t_{role}", role=role, groups=["public"])
    )
    return {"Authorization": f"Bearer {token}"}


def test_tc01_dict_files_exist_and_export_api() -> None:
    """TC-01：新文件存在、行数达标并导出 list/upsert/delete 三个函数。"""
    _line_cnt(CLIENT_TS, 80)
    _line_cnt(SIDEBAR_VUE, 200)
    text = _read(CLIENT_TS)
    for fn in ("listProjectDicts", "upsertProjectDict", "deleteProjectDict"):
        assert f"export async function {fn}" in text, f"pdeDictClient.ts 应导出 {fn}"
    for kw in ("DictOptionColor", "ProjectDictOption", "ProjectDictItem", "apiRequest"):
        assert kw in text, f"pdeDictClient.ts 应包含契约要素: {kw}"
    sidebar = _read(SIDEBAR_VUE)
    for kw in ("ProjectDictsSidebar", "dicts-updated", "listProjectDicts", "upsertProjectDict", "deleteProjectDict"):
        assert kw in sidebar, f"ProjectDictsSidebar.vue 应包含: {kw}"


def test_tc02_menu_integrates_dict_panel() -> None:
    """TC-02：PageMenuSidebar 挂载字典面板并透传事件，面板含 readonly 权限判断。"""
    menu = _read(MENU_VUE)
    assert "import ProjectDictsSidebar" in menu, "PageMenuSidebar 应导入 ProjectDictsSidebar"
    assert "@dicts-updated" in menu, "PageMenuSidebar 应透传 dicts-updated 事件"
    assert "'dicts'" in menu, "sideTab 类型应扩展含 dicts"
    assert "readonly" in _read(SIDEBAR_VUE), "ProjectDictsSidebar 应包含 readonly 权限判断"


def test_tc03_dicts_api_isolation_and_permission() -> None:
    """TC-03：GET/PUT/DELETE 按 project_id 隔离；readonly 角色写操作返回 403。"""
    repo = _FakePdeDictRepo()
    pid_a, pid_b = uuid4(), uuid4()
    body = {
        "dict_name": "订单状态",
        "description": "订单流转状态",
        "options": [{"value": "paid", "label": "已支付", "color": "green"}],
    }
    try:
        client = TestClient(app)
        app.dependency_overrides[get_pde_dict_repo] = lambda: repo
        hdr = _auth_header("admin")
        resp = client.put(f"/api/v1/pde/projects/{pid_a}/dicts/order_status", headers=hdr, json=body)
        assert resp.status_code == 200, f"PUT 应 200 实际 {resp.status_code}: {resp.text}"
        assert resp.json()["dict_code"] == "order_status", "PUT 应回读 dict_code"
        assert resp.json()["options"][0]["color"] == "green", "PUT 应回读 options 颜色"
        resp = client.get(f"/api/v1/pde/projects/{pid_a}/dicts", headers=hdr)
        assert resp.status_code == 200 and len(resp.json()) == 1, "项目 A 应读回 1 条字典"
        resp = client.get(f"/api/v1/pde/projects/{pid_b}/dicts", headers=hdr)
        assert resp.status_code == 200 and resp.json() == [], "项目 B 不应读到项目 A 的字典"
        resp = client.delete(f"/api/v1/pde/projects/{pid_b}/dicts/order_status", headers=hdr)
        assert resp.status_code == 404, f"跨项目删除应 404 实际 {resp.status_code}"
        ro = _auth_header("readonly")
        resp = client.put(f"/api/v1/pde/projects/{pid_a}/dicts/order_status", headers=ro, json=body)
        assert resp.status_code == 403, f"readonly PUT 应 403 实际 {resp.status_code}"
        resp = client.delete(f"/api/v1/pde/projects/{pid_a}/dicts/order_status", headers=ro)
        assert resp.status_code == 403, f"readonly DELETE 应 403 实际 {resp.status_code}"
        resp = client.get(f"/api/v1/pde/projects/{pid_a}/dicts", headers=ro)
        assert resp.status_code == 200, "readonly 应可读字典列表"
    finally:
        app.dependency_overrides.clear()
