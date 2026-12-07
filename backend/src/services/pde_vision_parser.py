"""PDE 视觉识图解析器（009c1 自 pde_ai_service.py 拆出）：视觉 JSON / 流式行清单 → 完整 PdeSchema。"""

from datetime import datetime, timezone
import re
from typing import Any


def _build_schema_from_vision_json(parsed: dict[str, Any], project_code: str, parent_page_id: str | None) -> dict[str, Any]:
    ts = datetime.now(timezone.utc).strftime("%H%M%S")
    page_id = f"page_img_{ts}"
    entity_id = f"ent_img_{ts}"
    page_name = str(parsed.get("pageName") or "识图生成页面").strip()
    page_kind = parsed.get("pageKind") if parsed.get("pageKind") in ("admin", "form", "flow", "screen") else "form"
    fields: list[dict[str, Any]] = []
    seen_keys: set[str] = set()
    for f in parsed.get("fields") or []:
        if not isinstance(f, dict): continue
        k = str(f.get("key") or f"f_{len(fields)+1}").strip()
        if k in seen_keys: continue
        seen_keys.add(k)
        ui_comp = str(f.get("uiComponent") or "input")
        if ui_comp not in ("input", "textarea", "select", "number", "date", "upload", "switch", "custom"): ui_comp = "input"
        fields.append({
            "key": k, "label": str(f.get("label") or k), "type": str(f.get("type") or "string"), "uiComponent": ui_comp,
            **({"customNote": str(f.get("customNote") or "需自定义组件实现")} if ui_comp == "custom" or f.get("customNote") else {}),
            "required": bool(f.get("required", False)), "interaction": str(f.get("interaction") or "由截图识别生成"),
            "sourceType": f.get("sourceType") or "user_input", "statusState": f.get("statusState") or "confirmed", "statusNote": "识图生成",
        })
    blocks: list[dict[str, Any]] = []
    y_cursor = 0
    for idx, b in enumerate(parsed.get("blocks") or []):
        if not isinstance(b, dict): continue
        btype = str(b.get("type") or "FormSection")
        if btype not in ("FormSection", "DataTable"): continue
        w = min(12, max(1, int(b.get("w") or 12)))
        h = max(2, int(b.get("h") or (2 if btype in ("ButtonBar", "FilterBar") else 6)))
        props = dict(b.get("props") or {})
        # 规范化按钮 ID
        for btn_key in ("buttons", "rowActions"):
            if isinstance(props.get(btn_key), list):
                props[btn_key] = [
                    {"id": btn.get("id") or f"btn_{idx}_{bi}", "label": btn.get("label") or "按钮", "variant": btn.get("variant") or "default", "interaction": btn.get("interaction") or "", "targetApi": btn.get("targetApi") or ""}
                    for bi, btn in enumerate(props[btn_key]) if isinstance(btn, dict)
                ]
        # 补齐区块引用的字段到 fields
        for pk in ("columns", "formFields", "displayFields", "fields"):
            if isinstance(props.get(pk), list):
                for fk in props[pk]:
                    if isinstance(fk, str) and fk and fk not in seen_keys:
                        seen_keys.add(fk)
                        fields.append({
                            "key": fk, "label": fk, "type": "string", "required": False,
                            "sourceType": "pending_confirm", "statusState": "pending_confirm", "statusNote": "识图补全",
                        })
        blocks.append({
            "id": f"blk_{btype.lower()}_{idx + 1}", "type": btype, "title": str(b.get("title") or btype),
            "grid": {"x": 0, "y": y_cursor, "w": w, "h": h}, "bindEntity": entity_id, "props": props,
        })
        y_cursor += h
    sample_row = {f["key"]: f"示例{f['label']}" for f in fields[:6]}
    return {
        "$schema": "pde-spec-v1",
        "meta": {
            "projectId": project_code, "pageId": page_id,
            **({"parentPageId": parent_page_id} if parent_page_id else {}),
            "pageName": page_name, "pageKind": page_kind, "routePath": f"/vision/{page_id[-6:]}", "version": "1.0.0",
            "prdSummary": str(parsed.get("summary") or f"由界面截图自动识别生成的「{page_name}」"),
        },
        "domainModel": {"entities": [{"entityId": entity_id, "name": page_name, "tableName": f"tbl_{ts}", "fields": fields}]},
        "layout": {"gridCols": 12, "rowHeight": 44, "gap": 12},
        "blocks": blocks,
        "workflow": {"workflowId": "wf_none", "name": "未启用", "nodes": [], "edges": []},
        "screenView": {"screenId": "scr_none", "title": "未启用", "canvas": {"width": 1920, "height": 1080, "theme": "dark-tech"}, "blocks": []},
        "mockData": {entity_id: [sample_row]} if sample_row else {},
    }


def _parse_stream_lines_to_schema(raw_text: str) -> dict[str, Any]:
    """1ms 本地解析流式输出的「名字 | 类型 | 字段」清单为完整结构化数据。"""
    page_name = "识图生成页面"
    page_kind = "form"
    form_cols = 3
    fields: list[dict[str, Any]] = []
    seen_keys: set[str] = set()
    form_keys: list[str] = []
    table_keys: list[str] = []
    row_actions: list[dict[str, Any]] = []

    def _norm_comp(raw_comp: str) -> tuple[str, str, str]:
        c = raw_comp.strip()
        if c.lower().startswith("custom"):
            note = c.split(":", 1)[1].strip() if ":" in c else "需自定义组件实现"
            return "custom", "string", note or "需自定义组件实现"
        cl = c.lower()
        if cl in ("input", "textarea", "select", "number", "date", "upload", "switch"):
            ft = "decimal" if cl == "number" else "enum" if cl in ("select", "switch") else "date" if cl == "date" else "string"
            return cl, ft, ""
        # 中文兜底映射
        if any(k in c for k in ("多选标签", "区间", "范围", "弹窗", "多选框")):
            return "custom", "string", c
        if "上传" in c or "附件" in c:
            return "upload", "string", ""
        if "多行" in c:
            return "textarea", "string", ""
        if "下拉" in c:
            return "select", "enum", ""
        if "单选" in c or "开关" in c:
            return "switch", "enum", ""
        if "日期" in c:
            return "date", "date", ""
        if "数字" in c or "金额" in c:
            return "number", "decimal", ""
        return "input", "string", ""

    for idx, raw_ln in enumerate(raw_text.splitlines(), 1):
        ln = raw_ln.strip()
        if not ln: continue
        parts = [p.strip() for p in ln.split("|")]
        tag = parts[0].upper() if parts else ""
        if tag == "PAGE" and len(parts) >= 2:
            page_name = parts[1] or page_name
            if len(parts) >= 3 and parts[2] in ("form", "admin"):
                page_kind = parts[2]
            if len(parts) >= 4 and parts[3].isdigit():
                form_cols = min(3, max(1, int(parts[3])))
            continue
        if tag == "TABLE_ACTIONS" and len(parts) >= 2:
            for act in re.split(r"[,，、]", parts[1]):
                al = act.strip()
                if al and al != "无":
                    row_actions.append({"label": al, "variant": "danger" if "删" in al else "default"})
            continue
        if tag in ("FORM", "TABLE") and len(parts) >= 3:
            label = parts[1]
            ui_comp, ftype, custom_note = _norm_comp(parts[2])
            raw_key = parts[3] if len(parts) >= 4 and parts[3] else f"field_{idx}"
            key = re.sub(r"[^a-zA-Z0-9_]", "_", raw_key).strip("_") or f"field_{idx}"
            if key in seen_keys:
                key = f"{key}_{idx}"
            seen_keys.add(key)
            required = (parts[4] == "是") if len(parts) >= 5 else False
            fields.append({
                "key": key, "label": label, "type": ftype, "uiComponent": ui_comp,
                **({"customNote": custom_note} if custom_note else {}),
                "required": required, "sourceType": "user_input", "statusState": "confirmed",
            })
            if tag == "TABLE": table_keys.append(key)
            else: form_keys.append(key)
            continue
        # 兼容序号行: 1. 中文名 | 控件 | 是否
        m = re.match(r"^(\d+)\.\s*(.+?)\s*\|\s*(.+?)\s*\|\s*(是|否)", ln)
        if m:
            label = m.group(2).strip()
            ui_comp, ftype, custom_note = _norm_comp(m.group(3))
            key = f"field_{idx}"
            seen_keys.add(key)
            fields.append({
                "key": key, "label": label, "type": ftype, "uiComponent": ui_comp, **({"customNote": custom_note} if custom_note else {}),
                "required": m.group(4) == "是", "sourceType": "user_input", "statusState": "confirmed",
            })
            form_keys.append(key)

    blocks: list[dict[str, Any]] = []
    if form_keys:
        blocks.append({
            "type": "FormSection", "title": "基本信息", "w": 12, "h": max(5, len(form_keys) // form_cols + 2),
            "props": {"columns": form_cols, "formFields": form_keys, "submitText": "提交保存"},
        })
    if table_keys:
        page_kind = "admin"
        blocks.append({
            "type": "DataTable", "title": "明细列表", "w": 12, "h": 6,
            "props": {"columns": table_keys, **({"rowActions": row_actions} if row_actions else {})},
        })
    return {
        "summary": f"流式识图完成「{page_name}」（共 {len(fields)} 个字段）",
        "pageName": page_name, "pageKind": page_kind, "fields": fields, "blocks": blocks,
    }
