"""009c1 考卷：pde_ai_service 拆分回归（TC-01 行数红线 / TC-02 豁免名单 / TC-03 导入兼容与行为）。"""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPLIT_FILES = [
    "backend/src/services/pde_ai_prompts.py",
    "backend/src/services/pde_ai_fallback.py",
    "backend/src/services/pde_vision_parser.py",
    "backend/src/services/pde_ai_service.py",
]


def test_tc01_split_modules_within_200_lines() -> None:
    for rel in SPLIT_FILES:
        cnt = len((ROOT / rel).read_text(encoding="utf-8", errors="replace").splitlines())
        assert cnt <= 200, f"{rel}={cnt}/200 超出单文件行数红线"


def test_tc02_pde_ai_service_removed_from_legacy_exempt() -> None:
    spec = importlib.util.spec_from_file_location("verify_gate_009c1", ROOT / "scripts" / "verify.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert "backend/src/services/pde_ai_service.py" not in mod.LEGACY_LINE_EXEMPT


def test_tc03_import_compatibility_and_behavior() -> None:
    # 旧导入路径 100% 兼容：PdeAiService / prune_schema_for_llm 及全部拆分符号均可从原模块导入
    from src.services import pde_ai_service
    from src.services.pde_ai_service import PdeAiService, prune_schema_for_llm
    from src.services.pde_ai_fallback import _fallback_rule_ops, _repair_json_text, _validate_ops
    from src.services.pde_ai_prompts import (
        PDE_OPS_SYSTEM_PROMPT,
        PDE_VISION_SCAN_PROMPT,
        PDE_VISION_STRUCT_PROMPT,
        PDE_VISION_SYSTEM_PROMPT,
    )
    from src.services.pde_vision_parser import _build_schema_from_vision_json, _parse_stream_lines_to_schema

    assert pde_ai_service.prune_schema_for_llm is prune_schema_for_llm
    assert PdeAiService.__module__ == "src.services.pde_ai_service"
    assert PDE_OPS_SYSTEM_PROMPT.startswith("你是 PDE")
    assert _validate_ops([{"op": "remove_block", "blockId": "b1"}]) == [{"op": "remove_block", "blockId": "b1"}]
    assert _validate_ops([{"op": "set_block_fields", "blockId": "b1", "fields": ["a"]}]) == [
        {"op": "batch_add_fields", "blockId": "b1", "fields": ["a"], "replaceExisting": True},
    ]
    schema = {
        "meta": {"pageKind": "admin"},
        "workflow": {"nodes": [1]},
        "screenView": {"blocks": []},
        "mockData": {"ent_1": [{"a": 1}, {"a": 2}]},
    }
    out = prune_schema_for_llm(schema)
    assert "workflow" not in out and "screenView" not in out
    assert out["mockData"]["ent_1"] == [{"a": 1}]
    assert _build_schema_from_vision_json({"fields": [], "blocks": []}, "proj_pde_demo", None)["meta"]["pageKind"] == "form"
    assert _parse_stream_lines_to_schema("PAGE | 测试页 | form | 2\n\nFORM | 项目编号 | input | project_code | 否")["pageName"] == "测试页"
    assert _repair_json_text('{"a": [1, 2],}') == '{"a": [1, 2]}'
    assert _fallback_rule_ops(schema, "新增导出按钮", "").ops[0]["op"] == "add_button"
