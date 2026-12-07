"""PDE AI 规则兜底与 JSON 修复/校验工具（009c1 自 pde_ai_service.py 拆出）：无 Key 时按规则确定性生成 ops[]。"""

from copy import deepcopy
import json
import re
from typing import Any

from src.schemas.pde import ALLOWED_PDE_OPS, PdeAiModifyResponse


def prune_schema_for_llm(schema: dict[str, Any]) -> dict[str, Any]:
    """按 pageKind 裁剪无关画布并截断 mockData，减少 Token 消耗与幻觉。"""
    pruned = deepcopy(schema)
    kind = (pruned.get("meta") or {}).get("pageKind", "admin")
    if kind in ("admin", "form"):
        pruned.pop("workflow", None)
        pruned.pop("screenView", None)
    elif kind == "screen":
        pruned.pop("blocks", None)
        pruned.pop("workflow", None)
    elif kind == "flow":
        pruned.pop("blocks", None)
        pruned.pop("screenView", None)
    mock_data = pruned.get("mockData")
    if isinstance(mock_data, dict):
        pruned["mockData"] = {k: (v[:1] if isinstance(v, list) else v) for k, v in mock_data.items()}
    return pruned


def _repair_json_text(text: str) -> str:
    # 去除尾随逗号；若在字符串内或数组/对象中截断，尝试补齐括号
    cleaned = re.sub(r",\s*([}\]])", r"\1", text)
    stack: list[str] = []; in_str = False; esc = False
    for ch in cleaned:
        if esc:
            esc = False
        elif ch == "\\":
            esc = True
        elif ch == '"':
            in_str = not in_str
        elif not in_str and ch in "{[":
            stack.append("}" if ch == "{" else "]")
        elif not in_str and ch in "}]" and stack and stack[-1] == ch:
            stack.pop()
    if in_str:
        cleaned += '"'
    if stack:
        cleaned = re.sub(r",\s*$", "", cleaned) + "".join(reversed(stack))
    return cleaned


def _extract_json_obj(raw: str) -> dict[str, Any]:
    text = raw.strip()
    fence = re.search(r"```(?:json)?\s*(\{.*)", text, re.DOTALL)
    if fence:
        text = fence.group(1)
        end_fence = text.rfind("```")
        if end_fence != -1:
            text = text[:end_fence]
    else:
        start = text.find("{")
        if start != -1:
            text = text[start:]
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return json.loads(_repair_json_text(text))


def _validate_ops(raw_ops: Any) -> list[dict[str, Any]]:
    if not isinstance(raw_ops, list): return []
    valid: list[dict[str, Any]] = []
    for item in raw_ops:
        if not isinstance(item, dict): continue
        op_name = item.get("op")
        if op_name == "set_block_fields":
            item = {**item, "op": "batch_add_fields", "replaceExisting": True}
            op_name = "batch_add_fields"
        elif op_name == "update_block":
            # 容错：小模型惯性输出 update_block 时自动拆解为受控的 update_block_layout + batch_add_fields
            block_id = item.get("blockId") or ""
            if item.get("title") or item.get("grid"):
                valid.append({
                    "op": "update_block_layout", "blockId": block_id,
                    **({"title": item["title"]} if item.get("title") else {}),
                    **({"grid": item["grid"]} if item.get("grid") else {}),
                })
            props = item.get("props")
            if isinstance(props, dict):
                for pk in ("columns", "formFields", "displayFields", "fields"):
                    arr = props.get(pk)
                    if isinstance(arr, list) and arr:
                        norm_fields = [(f if isinstance(f, dict) else {"key": str(f)}) for f in arr]
                        valid.append({"op": "batch_add_fields", "blockId": block_id, "replaceExisting": True, "fields": norm_fields})
                        break
            continue
        if op_name in ALLOWED_PDE_OPS: valid.append(item)
    return valid


def _fallback_rule_ops(schema: dict[str, Any], prompt: str, selected_id: str) -> PdeAiModifyResponse:
    text = prompt.strip()
    meta = schema.get("meta") or {}
    kind = meta.get("pageKind", "admin")
    if any(k in text for k in ("哪些", "多少", "查看", "检查", "待确认", "统计")):
        entities = (schema.get("domainModel") or {}).get("entities") or []
        fields = entities[0].get("fields", []) if entities else []
        pending = [f"{f.get('label', f.get('key'))}({f.get('statusState')})" for f in fields if f.get("statusState") != "confirmed"]
        blks = (schema.get("screenView") or {}).get("blocks", []) if kind == "screen" else schema.get("blocks", [])
        summary = f"当前页面共 {len(blks)} 个区块、{len(fields)} 个字段；" + (f"待确认/待补接口字段：{', '.join(pending)}" if pending else "所有字段均已确认。")
        return PdeAiModifyResponse(mode="query", summary=summary, ops=[], source="fallback")
    if "新增" in text and ("按钮" in text or "导出" in text):
        label = "导出 Excel" if "导出" in text else text.replace("新增", "").replace("按钮", "").strip() or "AI 动作按钮"
        op = {"op": "add_button", "blockId": selected_id if selected_id else None, "label": label, "variant": "primary", "interaction": f"根据指令生成：{text}", "targetApi": "POST /api/ai-action"}
        return PdeAiModifyResponse(mode="mutate", summary=f"已在动作栏新增「{label}」按钮", ops=[op], source="fallback")
    if "字段" in text or "列" in text:
        # 批量字段解析：识别替换语义，完整保留 Tab（Excel 复制）/空格/顿号分隔的全部字段名，严禁把动词当字段名
        replace_words = ("改为", "改成", "替换为", "修改为", "换成")
        is_replace = any(k in text for k in replace_words)
        if is_replace:
            cut = 0
            for kw in replace_words:
                pos = text.rfind(kw)
                if pos != -1:
                    cut = max(cut, pos + len(kw))
            body = text[cut:]
        else:
            body = re.sub(r"再加一些|新增|添加|加入|当前|表格|表单|列表|里面|字段|列|把|将|的", " ", text)
        stop_words = {"字段", "列", "改为", "改成", "替换为", "修改为", "换成", "为", "成", "把", "将"}
        labels: list[str] = []
        seen: set[str] = set()
        for tok in re.split(r"[\t,，、;\n\r\s]+", body):
            if tok and tok not in stop_words and tok not in seen: seen.add(tok); labels.append(tok)
        if not labels: labels, is_replace = ["AI扩展字段"], False
        if len(labels) >= 2 or is_replace:
            existing_keys = {str(f.get("key")) for ent in (schema.get("domainModel") or {}).get("entities") or [] for f in (ent.get("fields") or []) if isinstance(f, dict) and f.get("key")}
            field_items: list[dict[str, Any]] = []
            seq = 1
            for lb in labels:
                while f"field_{seq}" in existing_keys:
                    seq += 1
                field_items.append({"key": f"field_{seq}", "label": lb})
                existing_keys.add(f"field_{seq}")
                seq += 1
            target_id = selected_id or ""
            if not target_id:
                for blk in schema.get("blocks") or []:
                    if isinstance(blk, dict) and blk.get("type") in ("DataTable", "FormSection") and blk.get("id"):
                        target_id = str(blk["id"])
                        break
            verb = "替换为" if is_replace else "批量新增"
            return PdeAiModifyResponse(mode="mutate", summary=f"已{verb} {len(labels)} 个字段并同步绑定到区块与字段契约", ops=[{"op": "batch_add_fields", "blockId": target_id or None, "replaceExisting": is_replace, "fields": field_items}], source="fallback")
        label = labels[0]
        key = f"field_{abs(hash(label)) % 10000}"
        op = {"op": "add_field", "key": key, "label": label, "fieldType": "string", "required": False, "sourceType": "pending_confirm", "statusState": "pending_confirm"}
        return PdeAiModifyResponse(mode="mutate", summary=f"已新增「{label}」字段并同步绑定到区块与字段契约", ops=[op], source="fallback")
    if "大屏" in text or "主题" in text or "浅色" in text or "深色" in text:
        cur_theme = ((schema.get("screenView") or {}).get("canvas") or {}).get("theme", "dark-tech")
        next_theme = "light-clean" if cur_theme == "dark-tech" else "dark-tech"
        return PdeAiModifyResponse(mode="mutate", summary=f"已切换大屏主题为 {next_theme}", ops=[{"op": "update_meta", "screenTheme": next_theme}], source="fallback")
    if "父" in text and "同步" in text and "字段" in text:
        return PdeAiModifyResponse(mode="mutate", summary="已从父页面表格增量同步字段（保留子页已有与额外字段）", ops=[{"op": "sync_from_parent"}], source="fallback")
    if ("子页面" in text or "子页" in text) and any(k in text for k in ("加", "新增", "添加", "创建")):
        sub_kind = "flow" if "流程" in text else "screen" if "大屏" in text else "admin" if "列表" in text else "form"
        return PdeAiModifyResponse(mode="mutate", summary=f"已为当前页面创建{sub_kind}子页面并挂载到左侧页面树", ops=[{"op": "create_subpage", "pageName": f"{meta.get('pageName', '当前页')}-子页", "pageKind": sub_kind}], source="fallback")
    if any(k in text for k in ("搜索栏", "查询框", "筛选", "过滤条")) and any(k in text for k in ("加", "新增", "添加")):
        placement = "top" if any(k in text for k in ("最上面", "顶部", "最上", "上方")) else "bottom"
        return PdeAiModifyResponse(mode="mutate", summary=f"已新增搜索栏到{'最顶部' if placement == 'top' else '画布底部'}", ops=[{"op": "add_block", "blockType": "FilterBar", "title": "条件筛选栏", "placement": placement, "w": 12, "h": 2}], source="fallback")
    if ("删" in text or "移除" in text) and selected_id:
        op = {"op": "flow_op", "action": "remove_node", "nodeId": selected_id} if kind == "flow" else {"op": "remove_block", "blockId": selected_id}
        return PdeAiModifyResponse(mode="mutate", summary=f"已移除选中元素 {selected_id}", ops=[op], source="fallback")
    return PdeAiModifyResponse(mode="mutate", summary="未配置 LLM_API_KEY，已通过规则兜底将要点补充至 PRD 概述", ops=[{"op": "update_meta", "prdSummary": f"{meta.get('prdSummary', '')} [补充: {text}]".strip()}], source="fallback")
