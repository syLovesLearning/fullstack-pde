"""008a1 考卷自动化：Code-to-Schema 反向同步扫描服务与 REST 接口。

覆盖范围（对应 docs/backlog/008a1-reverse-sync-scanner-api.md 第 4 节，不可篡改）：
- TC-01: scan_local_workspace 提取 schema/logic/service 三类清单并自动跳过 node_modules/ 与 generated/。
- TC-02: 目录不存在 POST /api/v1/pde/reverse-sync-from-local → 400；readonly 角色 → 403。
- TC-03: 损坏的 .schema.json 记入 warnings 而非 500，扫描继续不中断。
"""

import json
from uuid import uuid4

from fastapi.testclient import TestClient

from src.api.deps import create_access_token
from src.main import app
from src.schemas.auth import AuthContext
from src.services.pde_reverse_sync_service import scan_local_workspace

_LOGIC_TS = (
    "export function useOrderLogic(ctx: Ctx) {\n"
    "  const onSubmit = async (payload: OrderPayload) => {\n"
    "    await save(payload);\n"
    "  };\n"
    "  function onRowClick(row: Row, index: number) {\n"
    "    select(row);\n"
    "  }\n"
    "  const onFieldChange = (field: string, value: unknown) => {\n"
    "    bind(field, value);\n"
    "  };\n"
    "  return { onSubmit, onRowClick };\n"
    "}\n"
)

_SERVICE_PY = (
    "class OrderService(BaseService):\n"
    "    async def approve(self, order_id: str):\n"
    "        return order_id\n"
    "\n"
    "    def before_create(self, payload):\n"
    "        return payload\n"
    "\n"
    "    def _normalize(self, row):\n"
    "        return row\n"
)


def _build_workspace(root) -> None:
    """构造仿真本地工程：schema / logic / service / node_modules / generated 各一份。"""
    pages = root / "pages"
    pages.mkdir(parents=True)
    (pages / "order_list.schema.json").write_text(
        json.dumps({"meta": {"pageId": "order_list", "pageName": "订单列表"}, "fields": []}),
        encoding="utf-8",
    )
    logic_dir = root / "src"
    logic_dir.mkdir()
    (logic_dir / "order.logic.ts").write_text(_LOGIC_TS, encoding="utf-8")
    backend_dir = root / "backend"
    backend_dir.mkdir()
    (backend_dir / "order_service.py").write_text(_SERVICE_PY, encoding="utf-8")
    (root / "node_modules" / "pkg").mkdir(parents=True)
    (root / "node_modules" / "pkg" / "noise.logic.ts").write_text(
        "export function useIgnoredLogic() {}", encoding="utf-8"
    )
    (backend_dir / "generated").mkdir()
    (backend_dir / "generated" / "order_gen_service.py").write_text(
        "class OrderGenService(GeneratedBase):\n"
        "    def generated_hook(self, row):\n"
        "        return row\n",
        encoding="utf-8",
    )


def _auth_header(role: str) -> dict[str, str]:
    token = create_access_token(
        AuthContext(user_id=uuid4(), username=f"t_{role}", role=role, groups=["public"])
    )
    return {"Authorization": f"Bearer {token}"}


def test_tc01_scan_extracts_hooks_and_skips_noise(tmp_path) -> None:
    """TC-01：准确提取三类文件中的自定义 Hook，并自动跳过 node_modules/ 与 generated/。"""
    _build_workspace(tmp_path)
    result = scan_local_workspace(str(tmp_path))

    assert result.target_root == str(tmp_path.resolve())
    assert [s.page_id for s in result.schemas] == ["order_list"]
    assert result.schemas[0].page_name == "订单列表"
    assert result.schemas[0].source_file == "pages/order_list.schema.json"

    names = {h.name for h in result.hooks}
    assert names == {"useOrderLogic", "onSubmit", "onRowClick", "approve"}, names
    kinds = {h.name: h.kind for h in result.hooks}
    assert kinds["useOrderLogic"] == "frontend"
    assert kinds["onSubmit"] == "frontend"
    assert kinds["approve"] == "backend"
    assert "onFieldChange" not in names, "通用钩子 onFieldChange 必须被排除"
    assert "before_create" not in names and "_normalize" not in names
    assert "useIgnoredLogic" not in names, "node_modules/ 必须被跳过"
    assert "generated_hook" not in names, "generated/ 必须被跳过"

    logic_hook = next(h for h in result.hooks if h.name == "onSubmit")
    assert "payload" in logic_hook.signature
    service_hook = next(h for h in result.hooks if h.name == "approve")
    assert service_hook.signature == "order_id"


def test_tc02_api_missing_dir_400_and_readonly_403(tmp_path) -> None:
    """TC-02：目录不存在 → 400；readonly 角色调用 → 403（require_writable 拦截）。"""
    client = TestClient(app)
    resp = client.post(
        "/api/v1/pde/reverse-sync-from-local",
        headers=_auth_header("admin"),
        json={"target_dir": str(tmp_path / "no_such_dir")},
    )
    assert resp.status_code == 400, f"期望 400 实际 {resp.status_code}: {resp.text}"
    readonly = client.post(
        "/api/v1/pde/reverse-sync-from-local",
        headers=_auth_header("readonly"),
        json={"target_dir": str(tmp_path)},
    )
    assert readonly.status_code == 403, f"期望 403 实际 {readonly.status_code}"


def test_tc03_corrupted_schema_recorded_in_warnings(tmp_path) -> None:
    """TC-03：损坏的 .schema.json 记入 warnings 而非 500，扫描继续不中断。"""
    _build_workspace(tmp_path)
    (tmp_path / "pages" / "broken.schema.json").write_text("{meta: broken", encoding="utf-8")
    client = TestClient(app)
    resp = client.post(
        "/api/v1/pde/reverse-sync-from-local",
        headers=_auth_header("admin"),
        json={"target_dir": str(tmp_path)},
    )
    assert resp.status_code == 200, f"期望 200 实际 {resp.status_code}: {resp.text}"
    body = resp.json()
    assert any("broken.schema.json" in w for w in body["warnings"]), body["warnings"]
    assert [s["page_id"] for s in body["schemas"]] == ["order_list"], "损坏文件不得中断有效 schema 提取"
    # 纯函数层面同样只记 warnings 不抛异常
    result = scan_local_workspace(str(tmp_path))
    assert any("broken.schema.json" in w for w in result.warnings)
