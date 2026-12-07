"""fix-002 考卷自动化：AI 规则兜底批量字段解析（Tab/空格分隔 + 替换动词识别）。

覆盖范围（对应 docs/backlog/fix-002-ai-replace-fields-fallback.md 第 4 节，不可篡改）：
- TC-01: “表格字段改为 A<Tab>B...” 触发 batch_add_fields + replaceExisting=True，18 个字段完整保留。
- TC-02: “新增字段 A，B，C”（无替换词）3 个字段不丢失且不替换。
- TC-03: “把表单列改成 A B C” 触发 batch_add_fields + replaceExisting=True，不含动词/量词残留。
"""

import json

from src.services.pde_ai_service import _fallback_rule_ops

SCHEMA = {
    "meta": {"pageKind": "admin", "pageName": "演示页"},
    "domainModel": {
        "entities": [{"entityId": "ent_1", "fields": [{"key": "quote_no", "label": "报价编号"}]}]
    },
    "blocks": [
        {"id": "blk_form_01", "type": "FormSection", "props": {}},
        {"id": "blk_table_02", "type": "DataTable", "props": {}},
    ],
}

TC01_PROMPT = (
    "表格字段改为 项目编号\t项目名称\t采购组织\t发布审核\t报名\t弃标\t应标\t投标\t开标\t评标"
    "\t授标\t中标结果确认\t保证金退还\t项目状态\t创建时间\t项目发布时间\t投标截止时间\t发布"
)


def test_tc01_replace_tab_fields_batch() -> None:
    """TC-01：Tab 分隔的替换语义必须完整保留 18 个字段，且不把“改为”当字段名。"""
    res = _fallback_rule_ops(SCHEMA, TC01_PROMPT, "")
    ops = res.ops
    assert ops, "必须返回非空 ops"
    assert ops[0]["op"] == "batch_add_fields"
    assert ops[0]["replaceExisting"] is True
    fields = ops[0]["fields"]
    assert len(fields) == 18
    assert fields[0]["label"] == "项目编号"
    assert fields[-1]["label"] == "发布"
    assert all("改为" not in f["label"] for f in fields)
    keys = [f["key"] for f in fields]
    assert len(set(keys)) == len(keys), "同批 key 必须唯一"
    assert ops[0]["blockId"] in ("blk_form_01", "blk_table_02")


def test_tc02_add_fields_no_replace() -> None:
    """TC-02：无替换词的逗号/顿号分隔新增，3 个字段不丢失且不替换。"""
    res = _fallback_rule_ops(SCHEMA, "新增字段 供应商编码，联系人，联系电话", "")
    op = res.ops[0]
    if op["op"] == "batch_add_fields":
        assert op["replaceExisting"] is False
        labels = [f["label"] for f in op["fields"]]
    else:
        assert op["op"] == "add_field"
        labels = [op["label"]]
    assert labels == ["供应商编码", "联系人", "联系电话"]


def test_tc03_replace_space_fields_batch() -> None:
    """TC-03：空格分隔 + “改成”替换语义，3 个字段且不含动词/量词残留。"""
    res = _fallback_rule_ops(SCHEMA, "把表单列改成 合同编号 合同名称 签约金额", "")
    op = res.ops[0]
    assert op["op"] == "batch_add_fields"
    assert op["replaceExisting"] is True
    labels = [f["label"] for f in op["fields"]]
    assert labels == ["合同编号", "合同名称", "签约金额"]
    blob = json.dumps(op, ensure_ascii=False)
    for banned in ("改成", "把", "列"):
        assert banned not in blob, f"op 中不允许出现指令残留: {banned}"
