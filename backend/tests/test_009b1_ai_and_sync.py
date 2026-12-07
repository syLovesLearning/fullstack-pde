"""009b1 考卷自动化（TC-01）：AI Schema 裁剪 / 无 Key 兜底 / sync-to-local 防覆盖。

覆盖范围（对应 docs/backlog/009b1-backend-core-pytest-suite.md 第 4 节，不可篡改）：
- TC-01: prune_schema_for_llm 按 pageKind 裁剪画布且 mockData 截断为最多 1 条；
  PdeAiService.generate_ops 无 Key 兜底 5 类指令；sync-to-local 的 *.logic.ts 防覆盖保护。
"""

import asyncio
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient

from src.api.deps import create_access_token
from src.config import settings
from src.main import app
from src.schemas.auth import AuthContext
from src.services.pde_ai_service import PdeAiService, prune_schema_for_llm


def _schema(kind: str) -> dict:
    """构造含全部画布与 2 条 mockData 的完整 PdeSchema，用于裁剪断言。"""
    return {
        "meta": {"pageId": "page_x", "pageName": "测试页", "pageKind": kind, "version": "1.0.0"},
        "domainModel": {"entities": [{"entityId": "ent_1", "name": "实体", "fields": []}]},
        "layout": {"gridCols": 12},
        "blocks": [{"id": "blk_1", "type": "DataTable", "title": "明细表"}],
        "workflow": {"workflowId": "wf_1", "name": "审批流", "nodes": [{"id": "n1"}], "edges": []},
        "screenView": {"screenId": "scr_1", "title": "大屏", "canvas": {"theme": "dark-tech"}},
        "mockData": {"ent_1": [{"k": 1}, {"k": 2}]},
    }


@pytest.fixture(autouse=True)
def _offline_llm(monkeypatch):
    """强制无 Key 环境走规则兜底（verify.py 亦注入 LLM_API_KEY=""）。"""
    monkeypatch.setattr(settings, "llm_api_key", "", raising=False)


def _gen_ops(schema: dict, prompt: str):
    async def _run():
        async with httpx.AsyncClient() as http:
            return await PdeAiService(http).generate_ops(schema, prompt, "")

    return asyncio.run(_run())


def _auth_header(role: str) -> dict[str, str]:
    token = create_access_token(
        AuthContext(user_id=uuid4(), username=f"t_{role}", role=role, groups=["public"])
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.parametrize("kind,dropped,kept", [
    ("admin", ("workflow", "screenView"), ("blocks",)),
    ("form", ("workflow", "screenView"), ("blocks",)),
    ("screen", ("blocks", "workflow"), ("screenView",)),
    ("flow", ("blocks", "screenView"), ("workflow",)),
])
def test_prune_schema_drops_canvases_by_kind(kind, dropped, kept) -> None:
    raw = _schema(kind)
    pruned = prune_schema_for_llm(raw)
    for key in dropped:
        assert key not in pruned, f"{kind} 页必须裁剪 {key}"
    for key in kept:
        assert key in pruned, f"{kind} 页必须保留 {key}"
    assert raw["mockData"]["ent_1"] == [{"k": 1}, {"k": 2}], "裁剪不得污染原 schema"
    assert len(pruned["mockData"]["ent_1"]) == 1, "mockData 必须截断为最多 1 条"


def test_fallback_query_mode() -> None:
    res = _gen_ops(_schema("admin"), "当前有哪些待确认字段？")
    assert res.mode == "query" and res.ops == [] and res.source == "fallback"


def test_fallback_add_button() -> None:
    res = _gen_ops(_schema("admin"), "帮我新增一个导出按钮")
    assert res.source == "fallback" and res.ops[0]["op"] == "add_button"
    assert res.ops[0]["label"] == "导出 Excel"


def test_fallback_tab_batch_replace_fields() -> None:
    res = _gen_ops(_schema("admin"), "把字段改为 A\tB\tC")
    op = res.ops[0]
    assert op["op"] == "batch_add_fields" and op["replaceExisting"] is True
    labels = [f["label"] for f in op["fields"]]
    assert labels == ["A", "B", "C"], f"严禁把『改为』当字段名: {labels}"
    assert op["blockId"] == "blk_1", "替换字段必须自动绑定到表格区块"


def test_fallback_add_search_bar_top() -> None:
    res = _gen_ops(_schema("admin"), "在最顶部新增搜索栏")
    op = res.ops[0]
    assert op["op"] == "add_block" and op["blockType"] == "FilterBar"
    assert op["placement"] == "top", "『最顶部』必须映射为 placement=top"


def test_fallback_create_subpage() -> None:
    res = _gen_ops(_schema("admin"), "为当前页面创建一个子页面")
    op = res.ops[0]
    assert op["op"] == "create_subpage" and op["pageKind"] == "form"
    assert op["pageName"].endswith("-子页")


def test_sync_to_local_never_overwrites_handwritten_logic(tmp_path) -> None:
    """sync-to-local：首次写桩；再次同步时手写 *.logic.ts 严格保留、generated 正常覆盖。"""
    target = tmp_path / "local_proj"
    target.mkdir()
    payload = {
        "targetDir": str(target),
        "safeFiles": {"src/views/OrderList.generated.vue": "<template><div>v1</div></template>"},
        "logicStubs": {"_logic_stubs/order.logic.ts": "export function useOrderLogic() {}"},
        "saveBackupZip": False,
    }
    client = TestClient(app)
    first = client.post("/api/v1/pde/sync-to-local", headers=_auth_header("admin"), json=payload)
    assert first.status_code == 200, first.text
    assert first.json()["updatedCount"] == 1 and first.json()["createdLogicCount"] == 1
    logic_file = target / "src" / "views" / "order.logic.ts"
    assert logic_file.exists(), "首次同步必须写入 _logic_stubs 桩文件"

    handwritten = "// 手写业务逻辑\nexport function useOrderLogic(ctx: Ctx) { return ctx; }"
    logic_file.write_text(handwritten, encoding="utf-8")

    second_payload = {
        **payload,
        "safeFiles": {
            "src/views/OrderList.generated.vue": "<template><div>v2</div></template>",
            "src/views/order.logic.ts": "export function evilOverwrite() {}",
        },
    }
    second = client.post("/api/v1/pde/sync-to-local", headers=_auth_header("admin"), json=second_payload)
    assert second.status_code == 200, second.text
    body = second.json()
    assert body["skippedLogicCount"] >= 1, "已存在的手写 logic 必须计入 skipped"
    assert logic_file.read_text(encoding="utf-8") == handwritten, "*.logic.ts 原内容必须严格保留"
    assert "evilOverwrite" not in logic_file.read_text(encoding="utf-8"), "safeFiles 误传 .logic.ts 也必须跳过"
    assert body["updated"] == ["src/views/OrderList.generated.vue"], "仅 generated 文件被覆盖更新"
    generated = target / "src" / "views" / "OrderList.generated.vue"
    assert "v2" in generated.read_text(encoding="utf-8"), "*.generated.vue 必须覆盖更新"
