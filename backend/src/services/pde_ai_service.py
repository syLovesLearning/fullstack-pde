"""PDE AI 修改服务：按页面类型裁剪 JSON、注入声明式 Ops 规范、调用 LLM 生成 ops[]（无 Key 时规则兜底）。"""

from copy import deepcopy
import json
import logging
import re
from typing import Any

import httpx

from src.config import settings

logger = logging.getLogger(__name__)
from datetime import datetime, timezone
from src.schemas.pde import ALLOWED_PDE_OPS, PdeAiModifyResponse, PdeFromImageResponse

PDE_OPS_SYSTEM_PROMPT = """你是 PDE (Prototype Driven Engineering) 原型页面架构师。
你的任务是根据用户指令，对当前页面 PdeSchema JSON 进行查询解答，或输出一组声明式原子操作指令 (`ops[]`)。
**严禁输出可执行 JS 代码**；所有字段联动、右侧属性面板同步、Grid 边界均由前端确定性 Reducer 自动完成。

## 1. 支持的 10 种原子操作 (`ops[]`)
1. `batch_add_fields`（**批量新增或替换多个字段时必须使用此指令，严禁使用 `update_block`**，每个字段必须带中文 `label`）：
   `{ "op": "batch_add_fields", "blockId": "blk_table_02", "replaceExisting": false, "fields": [{ "key": "sap_supplier_code", "label": "sap供应商编码" }, { "key": "city_country", "label": "城市/国家" }] }`
   - 用户说“新增 A、B、C”时设 `replaceExisting: false`（增量追加）；用户明确说“把字段改成 A、B、C”时设 `replaceExisting: true`。所有字段都会自动写入 `entities[0].fields` 并同步右侧面板。
   - 用户可能从 Excel 直接复制字段清单（制表符 Tab 分隔）或用空格/顿号/逗号分隔批量字段列表；必须完整保留全部字段名，严禁把“改为/改成/替换为/修改为/换成”等动词或“字段/列”等量词当作字段名。
   `add_field`: 单个新增字段到领域模型，并自动同步到对应区块（必传中文 `label`！支持直接写入结构化接口来源 `apiSource` 或计算公式 `computeSpec`）
   - 普通录入字段：`{ "op": "add_field", "key": "supplier_name", "label": "供应商名称", "fieldType": "string", "sourceType": "user_input", "statusState": "confirmed" }`
   - 外部接口获取（如从 addorg 接口获取）：`{ "op": "add_field", "key": "company_name", "label": "公司名称", "fieldType": "string", "sourceType": "external_api", "apiSource": { "method": "GET", "endpoint": "/api/org/addorg", "valuePath": "data.orgName", "trigger": "on_load", "dependsOn": [] }, "statusState": "confirmed" }`
   - 公式计算字段（如差额由其他金额计算）：`{ "op": "add_field", "key": "diff_amount", "label": "差额(元)", "fieldType": "decimal", "sourceType": "computed", "computeSpec": { "expression": "contract_amount - paid_amount", "dependsOn": ["contract_amount", "paid_amount"], "precision": 2, "readonly": true }, "statusState": "confirmed" }`
2. `update_field`: 修改已有字段属性（中文名、来源接口 `apiSource`、计算公式 `computeSpec`、校验规则 `rule`、确认状态）
   `{ "op": "update_field", "key": "customer_name", "patch": { "sourceType": "external_api", "apiSource": { "method": "GET", "endpoint": "/api/org/addorg", "valuePath": "data.orgName", "trigger": "on_search" }, "statusState": "confirmed" } }`
3. `remove_field`: 删除字段（会自动清理所有区块对该字段的引用）
   `{ "op": "remove_field", "key": "gross_margin" }`
4. `add_block`: 新增页面区块，支持用 `placement` 自动重排位置（**不要自己手算所有区块的 y 坐标**！）
   - `blockType` 与口语别名映射：
     * `FilterBar`：搜索栏、查询框、条件筛选区、检索区、过滤条、顶部查询栏（`props.fields` 为字段 key 数组，`props.actions` 为 `["查询","重置"]`）
     * `ButtonBar`：操作按钮栏、动作栏、工具栏、顶部按钮区、快捷操作区
     * `DataTable`：业务数据表格、数据列表、明细表、主表、台账列表
     * `FormSection`：业务表单区块、表单区、录入表单、信息填报区、编辑表单
     * `DetailCard`：详情卡片、信息预览卡、摘要面板、预警面板、侧边详情区
     * `StatCards`：KPI 指标卡组、统计卡片、数据概览、指标看板、汇总数字条
     * `StepFlow`：状态进度条、步骤条、流程向导、节点进度、审批进度条
     * `ChartPanel`：分析图表区块、图表区、统计图、趋势图、柱状图、折线图、饼图
   - 位置参数 `placement`: `"top"`（加到最上面并自动顺延下方区块）、`"bottom"`（默认加到最底部）、`"above"` / `"below"`（配合 `anchorBlockId` 放到指定区块上方或下方）。
   - 示例：`{ "op": "add_block", "blockType": "FilterBar", "title": "搜索栏", "placement": "top", "w": 12, "h": 2, "props": { "fields": ["quote_no", "status"], "actions": ["查询", "重置"] } }`
5. `update_block_layout`: 修改区块标题 (`title`)、网格大小 (`grid: { x?, y?, w?, h? }`，满足 `x + w <= 12`)，或用 `placement` (`"top"` | `"bottom"` | `"above"` | `"below"`) + `anchorBlockId` 自动挪动重排位置。
   `{ "op": "update_block_layout", "blockId": "blk_detail_03", "placement": "below", "anchorBlockId": "blk_table_02", "grid": { "w": 12 } }`
   `unbind_field`: 仅取消某个区块上指定字段的勾选（保留字段契约本身，不删除）：
   `{ "op": "unbind_field", "blockId": "blk_table_02", "keys": ["gross_margin"] }`
   - **重要原则**：追加字段/列时**一律使用 `add_field`**（增量追加，绝不覆盖已有勾选字段）；仅在用户明确要求删掉某列时才用 `unbind_field` 或 `remove_field`。
   - **FilterBar 筛选栏**：`props` 中字段数组名为 `fields`（如 `{ "fields": ["quote_no", "status"], "actions": ["查询", "重置"] }`）。
   `{ "op": "update_block", "blockId": "blk_table_02", "title": "新标题", "grid": { "w": 12 }, "props": { "pagination": false } }`
6. `remove_block`: 删除区块
   `{ "op": "remove_block", "blockId": "blk_detail_03" }`
7. `add_button`: 往顶部动作栏 (`ButtonBar`) **或表格操作列/指定列 (`DataTable`)** 新增按钮！
   - 顶部动作栏按钮：`{ "op": "add_button", "blockId": "blk_btn_01", "label": "导出 Excel", "variant": "primary", "targetApi": "GET /api/orders/export" }`
   - 表格右侧操作栏按钮（如编辑/删除/详情）：`{ "op": "add_button", "blockId": "blk_table_02", "position": "row", "label": "编辑", "variant": "default", "targetApi": "PUT /api/orders/:id" }`
   - 表格指定列内嵌按钮（传入 `columnKey`）：`{ "op": "add_button", "blockId": "blk_table_02", "columnKey": "quote_no", "label": "查看", "variant": "ghost" }`
   - **重要**：表格的「操作」「编辑」「删除」「详情」属于行内按钮，必须用 `add_button` 加到 `DataTable`，严禁用 `add_field` 当成数据字段！
8. `remove_button`: 从动作栏或表格操作列移除按钮（按 `buttonId` 或 `label`，表格列内按钮可带 `columnKey`）
   `{ "op": "remove_button", "blockId": "blk_table_02", "label": "删除" }`
9. `flow_op`: 审批流操作（`action`: `"add_node"` | `"update_node"` | `"remove_node"` | `"add_edge"` | `"remove_edge"` | `"set_workflow"`）
   - `add_node`: `{ "op": "flow_op", "action": "add_node", "node": { "type": "approval", "title": "财务会签", "config": { "role": "finance" } } }`
   - `update_node`: `{ "op": "flow_op", "action": "update_node", "nodeId": "wf_mgr", "patch": { "title": "财务总监审批", "config": { "role": "cfo" } } }`
   - `remove_node`: `{ "op": "flow_op", "action": "remove_node", "nodeId": "wf_dir" }`
   - `add_edge` / `remove_edge`: `{ "op": "flow_op", "action": "add_edge", "source": "wf_start", "target": "wf_mgr", "label": "提交" }`
   - `set_workflow`（一句话生成或重编排整条审批流，节点可省略 `position` 由前端自动横向排版）:
     `{ "op": "flow_op", "action": "set_workflow", "name": "采购分级审批流", "nodes": [{ "id": "n1", "type": "start", "title": "提交" }, { "id": "n2", "type": "condition", "title": "金额>5万?", "config": { "expression": "amount > 50000" } }, { "id": "n3", "type": "end", "title": "归档" }], "edges": [{ "source": "n1", "target": "n2", "label": "" }, { "source": "n2", "target": "n3", "label": "通过" }] }`
10. `update_meta`: 修改页面名称、版本、PRD 概述或大屏主题/尺寸
   `{ "op": "update_meta", "pageName": "...", "prdSummary": "...", "screenTheme": "light-clean", "screenSize": { "width": 1920, "height": 1080 } }`
11. `create_subpage`: 为当前页面新建一个子页面（挂在左侧页面树当前页下并继承字段模型；**严禁用 `add_block` 假装子页面**！）
   `{ "op": "create_subpage", "pageName": "新建明细子页", "pageKind": "form" }`
   - `pageKind` 可选：`"form"`（表单录入页，默认）| `"admin"`（中后台列表页）| `"flow"`（审批流程页）| `"screen"`（数据大屏页）
12. `sync_from_parent`: 子页面从父页面表格增量同步字段（一样的保持不变，没有的自动新增，子页额外加的字段保留不删）
   `{ "op": "sync_from_parent" }`
13. `update_field_events`: 为输入框/下拉框生成或更新声明式字段联动规则（触发器 `onChange` | `onBlur` | `onEnter`，动作支持 `setFieldValue` | `compute` | `setFieldState` | `reloadOptions` | `triggerSearch`）：
   `{ "op": "update_field_events", "key": "discount_rate", "replaceExisting": false, "events": [{ "id": "evt_1", "trigger": "onChange", "condition": "val < 0.8", "description": "折扣低于0.8需审批", "actions": [{ "type": "setFieldState", "target": "approve_reason", "visible": true, "required": true }] }] }`
14. `update_button_action`: 配置按钮的交互动作。简单动作（`navigate` | `openModal` | `apiRequest` | `uiAction`）走 JSON 配置（当 `openModal` 或 `navigate` 打开表单页时，支持通过 `pageMode: "create" | "edit" | "view"` 区分新增态、带行数据的编辑态与只读详情态）；复杂业务/多接口串行校验/硬件交互等设为 `actionType: "hook"` 并绑定永不覆盖的 `*.logic.ts` 钩子名 `onClickHook`：
   - 标准接口动作：`{ "op": "update_button_action", "blockId": "blk_btn_01", "label": "批量删除", "actionConfig": { "actionType": "apiRequest", "apiMethod": "DELETE", "apiUrl": "/api/orders/batch", "payloadMode": "selectedIds", "confirmText": "确认删除选中记录？", "onSuccessAction": "reloadTable" } }`
   - 复杂钩子动作：`{ "op": "update_button_action", "blockId": "blk_btn_01", "label": "拆分BOM物料", "actionConfig": { "actionType": "hook", "onClickHook": "onSplitBomMaterials", "hookSignatureHint": "(ctx: PageRuntimeContext) => Promise<void>" } }`

## 2. 输出格式（严格输出合法 JSON，不要输出多余解释）
{
  "mode": "mutate" | "query",
  "summary": "用简练中文说明做了什么修改或回答查询问题",
  "ops": [ ... ]
}
- 当用户只是提问/查询（如“有哪些待确认字段？”）时，设置 `"mode": "query", "ops": []`。"""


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
        pruned["mockData"] = {
            k: (v[:1] if isinstance(v, list) else v) for k, v in mock_data.items()
        }
    return pruned


def _repair_json_text(text: str) -> str:
    # 1. 去除 // 行注释与尾随逗号
    cleaned = re.sub(r",\s*([}\]])", r"\1", text)
    # 2. 若在字符串内或数组/对象中截断，尝试补齐括号
    stack: list[str] = []
    in_str = False
    esc = False
    for ch in cleaned:
        if esc:
            esc = False
            continue
        if ch == "\\":
            esc = True
            continue
        if ch == '"':
            in_str = not in_str
            continue
        if in_str:
            continue
        if ch in "{[":
            stack.append("}" if ch == "{" else "]")
        elif ch in "}]" and stack and stack[-1] == ch:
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
        repaired = _repair_json_text(text)
        return json.loads(repaired)


def _validate_ops(raw_ops: Any) -> list[dict[str, Any]]:
    if not isinstance(raw_ops, list):
        return []
    valid: list[dict[str, Any]] = []
    for item in raw_ops:
        if not isinstance(item, dict):
            continue
        op_name = item.get("op")
        if op_name == "set_block_fields":
            item = {**item, "op": "batch_add_fields", "replaceExisting": True}
            op_name = "batch_add_fields"
        elif op_name == "update_block":
            # 容错：若小模型惯性输出 update_block，自动拆解为受控的 update_block_layout + batch_add_fields
            block_id = item.get("blockId") or ""
            if item.get("title") or item.get("grid"):
                valid.append({
                    "op": "update_block_layout",
                    "blockId": block_id,
                    **({"title": item["title"]} if item.get("title") else {}),
                    **({"grid": item["grid"]} if item.get("grid") else {}),
                })
            props = item.get("props")
            if isinstance(props, dict):
                for pk in ("columns", "formFields", "displayFields", "fields"):
                    arr = props.get(pk)
                    if isinstance(arr, list) and arr:
                        norm_fields = [
                            (f if isinstance(f, dict) else {"key": str(f)})
                            for f in arr
                        ]
                        valid.append({
                            "op": "batch_add_fields",
                            "blockId": block_id,
                            "replaceExisting": True,
                            "fields": norm_fields,
                        })
                        break
            continue
        if op_name in ALLOWED_PDE_OPS:
            valid.append(item)
    return valid


def _fallback_rule_ops(schema: dict[str, Any], prompt: str, selected_id: str) -> PdeAiModifyResponse:
    text = prompt.strip()
    meta = schema.get("meta") or {}
    kind = meta.get("pageKind", "admin")

    if any(k in text for k in ("哪些", "多少", "查看", "检查", "待确认", "统计")):
        entities = (schema.get("domainModel") or {}).get("entities") or []
        fields = entities[0].get("fields", []) if entities else []
        pending = [
            f"{f.get('label', f.get('key'))}({f.get('statusState')})"
            for f in fields
            if f.get("statusState") != "confirmed"
        ]
        blks = (schema.get("screenView") or {}).get("blocks", []) if kind == "screen" else schema.get("blocks", [])
        summary = (
            f"当前页面共 {len(blks)} 个区块、{len(fields)} 个字段；"
            + (f"待确认/待补接口字段：{', '.join(pending)}" if pending else "所有字段均已确认。")
        )
        return PdeAiModifyResponse(mode="query", summary=summary, ops=[], source="fallback")

    if "新增" in text and ("按钮" in text or "导出" in text):
        label = "导出 Excel" if "导出" in text else text.replace("新增", "").replace("按钮", "").strip() or "AI 动作按钮"
        op = {
            "op": "add_button",
            "blockId": selected_id if selected_id else None,
            "label": label,
            "variant": "primary",
            "interaction": f"根据指令生成：{text}",
            "targetApi": "POST /api/ai-action",
        }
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
            if tok and tok not in stop_words and tok not in seen:
                seen.add(tok)
                labels.append(tok)

        if not labels:
            labels, is_replace = ["AI扩展字段"], False
        if len(labels) >= 2 or is_replace:
            existing_keys = {
                str(f.get("key"))
                for ent in (schema.get("domainModel") or {}).get("entities") or []
                for f in (ent.get("fields") or [])
                if isinstance(f, dict) and f.get("key")
            }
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
            return PdeAiModifyResponse(
                mode="mutate",
                summary=f"已{verb} {len(labels)} 个字段并同步绑定到区块与字段契约",
                ops=[{
                    "op": "batch_add_fields",
                    "blockId": target_id or None,
                    "replaceExisting": is_replace,
                    "fields": field_items,
                }],
                source="fallback",
            )
        label = labels[0]
        key = f"field_{abs(hash(label)) % 10000}"
        op = {
            "op": "add_field",
            "key": key,
            "label": label,
            "fieldType": "string",
            "required": False,
            "sourceType": "pending_confirm",
            "statusState": "pending_confirm",
        }
        return PdeAiModifyResponse(
            mode="mutate",
            summary=f"已新增「{label}」字段并同步绑定到区块与字段契约",
            ops=[op],
            source="fallback",
        )

    if "大屏" in text or "主题" in text or "浅色" in text or "深色" in text:
        cur_theme = ((schema.get("screenView") or {}).get("canvas") or {}).get("theme", "dark-tech")
        next_theme = "light-clean" if cur_theme == "dark-tech" else "dark-tech"
        return PdeAiModifyResponse(
            mode="mutate",
            summary=f"已切换大屏主题为 {next_theme}",
            ops=[{"op": "update_meta", "screenTheme": next_theme}],
            source="fallback",
        )

    if "父" in text and "同步" in text and "字段" in text:
        return PdeAiModifyResponse(
            mode="mutate",
            summary="已从父页面表格增量同步字段（保留子页已有与额外字段）",
            ops=[{"op": "sync_from_parent"}],
            source="fallback",
        )

    if ("子页面" in text or "子页" in text) and any(k in text for k in ("加", "新增", "添加", "创建")):
        sub_kind = "flow" if "流程" in text else "screen" if "大屏" in text else "admin" if "列表" in text else "form"
        return PdeAiModifyResponse(
            mode="mutate",
            summary=f"已为当前页面创建{sub_kind}子页面并挂载到左侧页面树",
            ops=[{"op": "create_subpage", "pageName": f"{meta.get('pageName', '当前页')}-子页", "pageKind": sub_kind}],
            source="fallback",
        )

    if any(k in text for k in ("搜索栏", "查询框", "筛选", "过滤条")) and any(k in text for k in ("加", "新增", "添加")):
        placement = "top" if any(k in text for k in ("最上面", "顶部", "最上", "上方")) else "bottom"
        return PdeAiModifyResponse(
            mode="mutate",
            summary=f"已新增搜索栏到{'最顶部' if placement == 'top' else '画布底部'}",
            ops=[{"op": "add_block", "blockType": "FilterBar", "title": "条件筛选栏", "placement": placement, "w": 12, "h": 2}],
            source="fallback",
        )

    if ("删" in text or "移除" in text) and selected_id:
        op = (
            {"op": "flow_op", "action": "remove_node", "nodeId": selected_id}
            if kind == "flow"
            else {"op": "remove_block", "blockId": selected_id}
        )
        return PdeAiModifyResponse(mode="mutate", summary=f"已移除选中元素 {selected_id}", ops=[op], source="fallback")

    prev_prd = meta.get("prdSummary", "")
    return PdeAiModifyResponse(
        mode="mutate",
        summary=f"未配置 LLM_API_KEY，已通过规则兜底将要点补充至 PRD 概述",
        ops=[{"op": "update_meta", "prdSummary": f"{prev_prd} [补充: {text}]".strip()}],
        source="fallback",
    )




PDE_VISION_SCAN_PROMPT = """请逐行扫描这张界面截图（从上到下、从左到右），**严禁输出 JSON**，直接按固定行格式逐条输出，每条之间用空行分隔：

## 输出格式（每条一行，用 | 分隔，字段间留空行）
第一行写页面元信息：
PAGE | <页面中文名称> | <form 或 admin> | <表单列数 1/2/3>

然后逐条输出表单字段（格式：FORM | 中文名 | 组件类型 | 英文字段key | 是否必填是/否）：
- 组件类型只能从以下选择：input / textarea / select / number / date / upload / switch / custom:<自定义说明>
- 凡是日期区间、多选标签下拉、弹窗选择、多选框组等非常规控件，必须写 custom:<给开发的简短说明>，如 custom:日期区间选择器 或 custom:多选标签组织选择器
示例：
FORM | 项目编号 | input | project_code | 否

FORM | 采购组织 | select | purchase_org | 是

FORM | 中标有效期 | custom:日期区间选择器(开始~结束) | bid_valid_period | 是

FORM | 附件上传 | upload | attachment | 是

如果画面中还有明细数据表格，输出操作按钮与表格列：
TABLE_ACTIONS | 删除,编辑
TABLE | 合作方 | input | partner | 否

TABLE | 供应商名称 | input | supplier_name | 否"""

PDE_VISION_STRUCT_PROMPT = """你是 PDE 原型架构师。请将下面视觉模型逐行扫描出来的界面清单，**1 比 1 完整转换成**结构化 JSON（**严禁遗漏清单里的任何一行字段**）。

## 映射规则
1. `blocks[]` 仅保留 `FormSection`（表单）与 `DataTable`（表格）两类模块。
2. 每个字段必须有：
   - `key`: 准确语义的英文 snake_case（如 `publisher`、`bid_valid_period`、`copper_base_price`）
   - `label`: 清单里的中文名
   - `required`: 对应 `是` -> `true`，`否` -> `false`
   - `uiComponent` 映射：
     * 单行输入 / 只读文本 -> `"input"`
     * 多行文本 -> `"textarea"`
     * 下拉选择 -> `"select"`
     * 数字 / 金额 / 天数 / 基准价 -> `"number"`
     * 日期 -> `"date"`
     * 附件上传 -> `"upload"`
     * 单选(是/否) / 开关 -> `"switch"`
     * **多选标签下拉 / 日期范围区间 / 弹窗选择 / 多选框组 / 复合控件** -> `"custom"`，并在 `customNote` 中写清给后续开发的说明（如 `"日期区间选择器(开始~结束)"`、`"多选标签组织选择器"`、`"多选框组：技术标书/商务标书"`）

## 严格输出合法 JSON（不要多余解释）
{
  "summary": "已识别为...，共 X 个表单字段、Y 个表格列",
  "pageName": "页面中文名称",
  "pageKind": "form" | "admin",
  "fields": [
    { "key": "project_code", "label": "项目编码", "type": "string", "uiComponent": "input", "required": false }
  ],
  "blocks": [
    { "type": "FormSection", "title": "项目信息", "w": 12, "h": 8, "props": { "columns": 3, "formFields": ["project_code"] } }
  ]
}"""

PDE_VISION_SYSTEM_PROMPT = """你是 PDE 原型架构师。请仔细识别用户上传的界面截图，**重点且仅围绕「表单 (FormSection)」与「表格 (DataTable)」两类核心模块**提取结构化开发契约：

## 识别规范
1. **区块限制**：`blocks[]` 仅识别 `FormSection`（表单录入区）与 `DataTable`（明细数据表格）。若截图里有独立按钮或表格操作列按钮，分别放到 `FormSection.props.submitText` 或 `DataTable.props.rowActions`。
2. **字段组件类型 (`uiComponent`) 与自定义说明 (`customNote`)**：
   - 常规表单组件：`input`（单行输入）、`textarea`（多行文本）、`select`（下拉选择）、`number`（数字）、`date`（日期）、`upload`（文件/附件上传）、`switch`（开关/是否）。
   - **自定义组件 (`custom`)**：凡是常规表单组件无法覆盖的复杂交互（如弹窗选人/选供应商、级联组织树、富文本、二维码/自定义子表控件），`uiComponent` 必须设为 `"custom"`，并在 `customNote` 中用简练中文写清给后续开发的说明（例如 `"弹窗选择供应商主数据并联动带出代码与状态"`）。
3. 表单 (`FormSection`)：识别列数 (`columns`: 1/2/3)，带 `*` 号设 `required: true`。
4. 表格 (`DataTable`)：识别数据列放入 `props.columns`（英文 snake_case key），行内操作按钮（如 删除、编辑）放入 `props.rowActions`。
5. 所有字段必须放进 `fields[]` 并给出简练中文 `label`、英文 `key`、`uiComponent` 与（若为 custom 时的）`customNote`。

## 严格输出合法 JSON（不要多余解释）
{
  "summary": "一句话说明识别出的页面结构",
  "pageName": "识别出的页面中文名称",
  "pageKind": "form" | "admin" | "flow" | "screen",
  "fields": [
    { "key": "title", "label": "标题", "type": "string", "required": true, "sourceType": "user_input", "statusState": "confirmed" }
  ],
  "blocks": [
    { "type": "FormSection", "title": "申请信息", "w": 12, "h": 6, "props": { "columns": 3, "formFields": ["title"] } },
    { "type": "ButtonBar", "title": "操作栏", "w": 12, "h": 2, "props": { "buttons": [{ "label": "选择", "variant": "default" }] } },
    { "type": "DataTable", "title": "明细列表", "w": 12, "h": 6, "props": { "columns": ["partner"], "rowActions": [{ "label": "删除", "variant": "danger" }] } }
  ]
}"""


def _build_schema_from_vision_json(
    parsed: dict[str, Any], project_code: str, parent_page_id: str | None
) -> dict[str, Any]:
    ts = datetime.now(timezone.utc).strftime("%H%M%S")
    page_id = f"page_img_{ts}"
    entity_id = f"ent_img_{ts}"
    page_name = str(parsed.get("pageName") or "识图生成页面").strip()
    page_kind = parsed.get("pageKind") if parsed.get("pageKind") in ("admin", "form", "flow", "screen") else "form"

    fields: list[dict[str, Any]] = []
    seen_keys: set[str] = set()
    for f in parsed.get("fields") or []:
        if not isinstance(f, dict):
            continue
        k = str(f.get("key") or f"f_{len(fields)+1}").strip()
        if k in seen_keys:
            continue
        seen_keys.add(k)
        ui_comp = str(f.get("uiComponent") or "input")
        if ui_comp not in ("input", "textarea", "select", "number", "date", "upload", "switch", "custom"):
            ui_comp = "input"
        fields.append({
            "key": k,
            "label": str(f.get("label") or k),
            "type": str(f.get("type") or "string"),
            "uiComponent": ui_comp,
            **({"customNote": str(f.get("customNote") or "需自定义组件实现")} if ui_comp == "custom" or f.get("customNote") else {}),
            "required": bool(f.get("required", False)),
            "interaction": str(f.get("interaction") or "由截图识别生成"),
            "sourceType": f.get("sourceType") or "user_input",
            "statusState": f.get("statusState") or "confirmed",
            "statusNote": "识图生成",
        })

    blocks: list[dict[str, Any]] = []
    y_cursor = 0
    for idx, b in enumerate(parsed.get("blocks") or []):
        if not isinstance(b, dict):
            continue
        btype = str(b.get("type") or "FormSection")
        if btype not in ("FormSection", "DataTable"):
            continue
        w = min(12, max(1, int(b.get("w") or 12)))
        h = max(2, int(b.get("h") or (2 if btype in ("ButtonBar", "FilterBar") else 6)))
        props = dict(b.get("props") or {})

        # 规范化按钮 ID
        for btn_key in ("buttons", "rowActions"):
            if isinstance(props.get(btn_key), list):
                props[btn_key] = [
                    {
                        "id": btn.get("id") or f"btn_{idx}_{bi}",
                        "label": btn.get("label") or "按钮",
                        "variant": btn.get("variant") or "default",
                        "interaction": btn.get("interaction") or "",
                        "targetApi": btn.get("targetApi") or "",
                    }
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
            "id": f"blk_{btype.lower()}_{idx + 1}",
            "type": btype,
            "title": str(b.get("title") or btype),
            "grid": {"x": 0, "y": y_cursor, "w": w, "h": h},
            "bindEntity": entity_id,
            "props": props,
        })
        y_cursor += h

    sample_row = {f["key"]: f"示例{f['label']}" for f in fields[:6]}
    return {
        "$schema": "pde-spec-v1",
        "meta": {
            "projectId": project_code,
            "pageId": page_id,
            **({"parentPageId": parent_page_id} if parent_page_id else {}),
            "pageName": page_name,
            "pageKind": page_kind,
            "routePath": f"/vision/{page_id[-6:]}",
            "version": "1.0.0",
            "prdSummary": str(parsed.get("summary") or f"由界面截图自动识别生成的「{page_name}」"),
        },
        "domainModel": {
            "entities": [{"entityId": entity_id, "name": page_name, "tableName": f"tbl_{ts}", "fields": fields}]
        },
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
        if not ln:
            continue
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
                "key": key,
                "label": label,
                "type": ftype,
                "uiComponent": ui_comp,
                **({"customNote": custom_note} if custom_note else {}),
                "required": required,
                "sourceType": "user_input",
                "statusState": "confirmed",
            })
            if tag == "TABLE":
                table_keys.append(key)
            else:
                form_keys.append(key)
            continue

        # 兼容序号行: 1. 中文名 | 控件 | 是否
        m = re.match(r"^(\d+)\.\s*(.+?)\s*\|\s*(.+?)\s*\|\s*(是|否)", ln)
        if m:
            label = m.group(2).strip()
            ui_comp, ftype, custom_note = _norm_comp(m.group(3))
            key = f"field_{idx}"
            seen_keys.add(key)
            fields.append({
                "key": key, "label": label, "type": ftype, "uiComponent": ui_comp,
                **({"customNote": custom_note} if custom_note else {}),
                "required": m.group(4) == "是", "sourceType": "user_input", "statusState": "confirmed",
            })
            form_keys.append(key)

    blocks: list[dict[str, Any]] = []
    if form_keys:
        blocks.append({
            "type": "FormSection",
            "title": "基本信息",
            "w": 12,
            "h": max(5, len(form_keys) // form_cols + 2),
            "props": {"columns": form_cols, "formFields": form_keys, "submitText": "提交保存"},
        })
    if table_keys:
        page_kind = "admin"
        blocks.append({
            "type": "DataTable",
            "title": "明细列表",
            "w": 12,
            "h": 6,
            "props": {"columns": table_keys, **({"rowActions": row_actions} if row_actions else {})},
        })

    return {
        "summary": f"流式识图完成「{page_name}」（共 {len(fields)} 个字段）",
        "pageName": page_name,
        "pageKind": page_kind,
        "fields": fields,
        "blocks": blocks,
    }


class PdeAiService:
    def __init__(self, http_client: httpx.AsyncClient) -> None:
        self._http = http_client

    async def generate_ops(
        self,
        schema: dict[str, Any],
        prompt: str,
        selected_id: str = "",
        focused_snippets: list[dict[str, Any]] | None = None,
    ) -> PdeAiModifyResponse:
        api_key = (settings.llm_api_key or "").strip()
        if not api_key or api_key == "your_api_key":
            ref_match = re.search(r"@\[[^\]]*#([a-zA-Z0-9_\-]+)\]", prompt)
            effective_id = ref_match.group(1) if ref_match else selected_id
            return _fallback_rule_ops(schema, prompt, effective_id)

        pruned = prune_schema_for_llm(schema)
        kind = (pruned.get("meta") or {}).get("pageKind", "admin")
        cols = (pruned.get("layout") or {}).get("gridCols", 12)
        snippet_block = ""
        if focused_snippets:
            snippet_block = (
                "用户显式引用的目标模块 JSON 段落（重点操作对象）:\n"
                f"```json\n{json.dumps(focused_snippets, ensure_ascii=False)}\n```\n\n"
            )
        user_msg = (
            f"当前页面类型: {kind} (网格总列数={cols})\n"
            f"当前选中元素 selectedId: {selected_id or '无'}\n"
            f"用户指令: {prompt}\n\n"
            f"{snippet_block}"
            f"裁剪后的当前页 JSON:\n```json\n{json.dumps(pruned, ensure_ascii=False)}\n```"
        )
        url = f"{settings.llm_base_url.rstrip('/')}/chat/completions"
        payload = {
            "model": settings.llm_model,
            "temperature": 0.1,
            "messages": [
                {"role": "system", "content": PDE_OPS_SYSTEM_PROMPT},
                {"role": "user", "content": user_msg},
            ],
        }
        resp = await self._http.post(
            url,
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json=payload,
        )
        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"]["content"]
        try:
            parsed = _extract_json_obj(content)
        except Exception as exc:
            logger.warning("LLM JSON 解析失败: %s | raw=%s", exc, content[:800])
            raise ValueError(f"LLM 返回内容不是有效 JSON（可能字段过多导致输出被截断）: {exc}") from exc
        mode = "query" if parsed.get("mode") == "query" else "mutate"
        ops = _validate_ops(parsed.get("ops"))
        if mode == "mutate" and not ops:
            logger.warning("LLM 未返回有效 ops | raw=%s", content[:800])
            raise ValueError(f"LLM 未返回有效的结构化 ops 指令（原始返回: {content[:180]}...）")
        return PdeAiModifyResponse(
            mode=mode,
            summary=str(parsed.get("summary") or "已完成 AI 操作"),
            ops=ops,
            source="llm",
        )

    async def generate_page_from_image(
        self,
        image_base64: str,
        prompt: str = "",
        project_code: str = "proj_pde_demo",
        parent_page_id: str | None = None,
    ) -> PdeFromImageResponse:
        api_key = (settings.llm_api_key or "").strip()
        if not api_key or api_key == "your_api_key":
            fallback_parsed = {
                "summary": "未配置 LLM_API_KEY，已生成识图占位页面（请配置 GLM-4V-Flash 后体验真实识图）",
                "pageName": "识图新建页面",
                "pageKind": "form",
                "fields": [
                    {"key": "title", "label": "标题", "type": "string", "required": True},
                    {"key": "remark", "label": "备注", "type": "string", "required": False},
                ],
                "blocks": [
                    {"type": "FormSection", "title": "基础信息表单", "w": 12, "h": 5, "props": {"columns": 2, "formFields": ["title", "remark"]}},
                ],
            }
            return PdeFromImageResponse(
                summary=fallback_parsed["summary"],
                page_schema=_build_schema_from_vision_json(fallback_parsed, project_code, parent_page_id),
                source="fallback",
            )

        img_url = image_base64 if image_base64.startswith("data:") else f"data:image/png;base64,{image_base64}"
        user_text = f"请识别这张界面截图并生成对应的 PDE 页面结构。{('补充要求: ' + prompt) if prompt.strip() else ''}"
        url = f"{settings.llm_base_url.rstrip('/')}/chat/completions"
        payload = {
            "model": settings.llm_vision_model,
            "temperature": 0.1,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": f"{PDE_VISION_SYSTEM_PROMPT}\n\n{user_text}"},
                        {"type": "image_url", "image_url": {"url": img_url}},
                    ],
                },
            ],
        }
        resp = await self._http.post(
            url,
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json=payload,
        )
        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"]["content"]
        parsed = _extract_json_obj(content)
        schema = _build_schema_from_vision_json(parsed, project_code, parent_page_id)
        return PdeFromImageResponse(
            summary=str(parsed.get("summary") or f"已识别并生成页面「{schema['meta']['pageName']}」"),
            page_schema=schema,
            source="llm",
        )

    async def stream_page_from_image(
        self,
        image_base64: str,
        prompt: str = "",
        project_code: str = "proj_pde_demo",
        parent_page_id: str | None = None,
        vision_model: str | None = None,
    ):
        def _sse(event: str, data: dict[str, Any]) -> str:
            return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"

        chosen_vision = (vision_model or settings.llm_vision_model or "glm-5.3-flash").strip()
        yield _sse("step", {"stage": "prepare", "message": f"1/3 启动流式识图（模型: {chosen_vision}，识别后 1ms 本地组装 JSON）..."})

        api_key = (settings.llm_api_key or "").strip()
        if not api_key or api_key == "your_api_key":
            res = await self.generate_page_from_image(image_base64, prompt, project_code, parent_page_id)
            yield _sse("step", {"stage": "done", "message": "3/3 离线演示结构组装完成"})
            yield _sse("result", res.model_dump())
            return

        import traceback
        img_url = image_base64 if image_base64.startswith("data:") else f"data:image/png;base64,{image_base64}"
        user_text = f"请按规定行格式流式输出这张图的所有表单与表格字段。{('补充要求: ' + prompt) if prompt.strip() else ''}"
        url = f"{settings.llm_base_url.rstrip('/')}/chat/completions"
        trace_data: dict[str, Any] = {
            "pipeline": "1-stage-stream (vision_stream -> 1ms_local_build)",
            "vision_model": chosen_vision,
            "image_size_kb": round(len(img_url) / 1024, 1),
            "http_status": None,
            "stream_raw_text": "",
            "error_traceback": "",
        }
        yield _sse("debug", trace_data)
        yield _sse("step", {"stage": "vision_stream", "message": f"2/3 正在流式接收 {chosen_vision} 识别结果..."})

        chunks: list[str] = []
        line_buf = ""
        field_count = 0
        try:
            async with self._http.stream(
                "POST",
                url,
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={
                    "model": chosen_vision,
                    "temperature": 0.1,
                    "stream": True,
                    "messages": [
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": f"{PDE_VISION_SCAN_PROMPT}\n\n{user_text}"},
                                {"type": "image_url", "image_url": {"url": img_url}},
                            ],
                        }
                    ],
                },
            ) as resp:
                trace_data["http_status"] = resp.status_code
                if resp.status_code >= 400:
                    err_body = (await resp.aread()).decode("utf-8", errors="ignore")
                    trace_data["stream_raw_text"] = err_body[:2000]
                    yield _sse("debug", trace_data)
                    yield _sse("error", {"detail": f"HTTP {resp.status_code}: {err_body[:800]}"})
                    return

                async for raw_line in resp.aiter_lines():
                    ln = raw_line.strip()
                    if not ln.startswith("data:"):
                        continue
                    data_str = ln[5:].strip()
                    if data_str == "[DONE]":
                        break
                    try:
                        chunk_obj = json.loads(data_str)
                        delta = ((chunk_obj.get("choices") or [{}])[0].get("delta") or {}).get("content") or ""
                    except Exception:
                        continue
                    if not delta:
                        continue
                    chunks.append(delta)
                    line_buf += delta
                    while "\n" in line_buf:
                        one_line, line_buf = line_buf.split("\n", 1)
                        one_line = one_line.strip()
                        if one_line.startswith(("FORM", "TABLE")) and "|" in one_line:
                            field_count += 1
                            yield _sse("stream_line", {"index": field_count, "line": one_line})

            full_text = "".join(chunks)
            trace_data["stream_raw_text"] = full_text
            parsed = _parse_stream_lines_to_schema(full_text)
            schema = _build_schema_from_vision_json(parsed, project_code, parent_page_id)
            trace_data["final_page_schema"] = schema
            yield _sse("debug", trace_data)

            fld_cnt = len(schema["domainModel"]["entities"][0]["fields"])
            blk_cnt = len(schema["blocks"])
            yield _sse("step", {"stage": "done", "message": f"3/3 处理完成：共识别 {blk_cnt} 个区块、{fld_cnt} 个字段（1ms 本地组装完毕）"})
            yield _sse("result", {
                "summary": parsed["summary"],
                "page_schema": schema,
                "source": "llm",
            })
        except Exception as exc:
            trace_data["error_traceback"] = traceback.format_exc()
            yield _sse("debug", trace_data)
            yield _sse("error", {"detail": f"{type(exc).__name__}: {exc}"})
