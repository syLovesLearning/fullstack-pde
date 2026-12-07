"""项目级 Multi-Step AI 规划器服务（009a1）：SSE 分步推送 + 无 Key 离线确定性兜底。"""

import json
import re
from collections.abc import AsyncIterator
from typing import Any

from src.config import settings
from src.schemas.pde_planner import AiModulePlanBundle

# 占位 / 空 Key 均视为无效，走离线兜底保证可稳定离线测试
_PLACEHOLDER_KEYS = {"", "your_api_key"}

# 固定四步规划阶段（SSE event: step 顺序文案，考卷依赖不可改）
PLAN_STEPS: tuple[tuple[str, str], ...] = (
    ("1/4", "规划表结构与关系"),
    ("2/4", "规划项目字典"),
    ("3/4", "规划父子页面与审批流"),
    ("4/4", "规划草案组装完成"),
)


def _has_llm_key() -> bool:
    return bool(settings.llm_api_key) and settings.llm_api_key not in _PLACEHOLDER_KEYS


def _sse(event: str, data: Any) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def _col(key: str, label: str, sql_type: str, field_type: str = "string",
         ui_component: str = "input", required: bool = False, is_pk: bool = False) -> dict[str, Any]:
    return {"key": key, "label": label, "sql_type": sql_type, "field_type": field_type,
            "ui_component": ui_component, "required": required, "is_pk": is_pk}


def _page(page_id: str, page_name: str, page_kind: str, project_code: str, summary: str,
          parent_page_id: str | None = None, bound_flow_id: str | None = None) -> dict[str, Any]:
    meta: dict[str, Any] = {
        "projectId": project_code, "pageId": page_id, "pageName": page_name,
        "pageKind": page_kind, "routePath": f"/{page_id.replace('_', '-')}", "version": "v1",
        "prdSummary": summary,
    }
    if parent_page_id:
        meta["parentPageId"] = parent_page_id
    if bound_flow_id:
        meta["boundWorkflowPageId"] = bound_flow_id
    return {"$schema": "pde-spec-v1", "meta": meta, "blocks": [], "workflow": {}}


class PdePlannerService:
    """一句话生成跨表 / 字典 / 页面 / 审批流完整业务模块草案（仅规划，不写库）。"""

    def __init__(self, http_client: Any = None) -> None:
        self._http = http_client

    # ---------- 离线确定性兜底 ----------

    def build_fallback_plan(self, prompt: str, project_code: str,
                            module_slug: str | None = None) -> AiModulePlanBundle:
        """确定性规则生成完整模块草案：1 主表 + 1:N 明细子表 + 审批字典 + admin/form/flow 三页面。"""
        slug = module_slug or "biz_module"
        module_name = prompt.strip()[:12] or "智能业务"
        module_name = f"{module_name}管理模块"
        summary = f"依据「{prompt.strip()[:60]}」离线规划的完整业务模块草案"

        main_table = {
            "table_name": f"{slug}_main", "table_title": f"{module_name}主表",
            "columns": [
                _col("id", "主键", "UUID", required=True, is_pk=True),
                _col("title", "申请标题", "VARCHAR(128)", required=True),
                _col("applicant", "申请人", "VARCHAR(64)"),
                _col("status", "审批状态", "VARCHAR(32)"),
                _col("amount", "金额", "NUMERIC(12,2)", "number", "input-number"),
                _col("created_at", "创建时间", "TIMESTAMP", "string", "datetime"),
            ],
        }
        detail_table = {
            "table_name": f"{slug}_item", "table_title": f"{module_name}明细子表",
            "columns": [
                _col("id", "主键", "UUID", required=True, is_pk=True),
                _col("main_id", "主表ID", "UUID", required=True),
                _col("item_name", "明细名称", "VARCHAR(128)", required=True),
                _col("qty", "数量", "INT", "number", "input-number"),
                _col("price", "单价", "NUMERIC(12,2)", "number", "input-number"),
            ],
        }
        relation = {
            "id": f"rel_{slug}_main_item", "source_table": main_table["table_name"],
            "target_table": detail_table["table_name"], "relation_type": "1:N",
            "source_field": "id", "target_field": "main_id", "display_field": "title",
        }
        approval_dict = {
            "dict_code": f"{slug}_approval_status", "dict_name": f"{module_name}审批状态",
            "description": "分级审批流状态字典（规划草案自动生成）",
            "options": [
                {"value": "draft", "label": "草稿", "color": "gray"},
                {"value": "pending", "label": "待审批", "color": "amber"},
                {"value": "approved", "label": "已通过", "color": "green"},
                {"value": "rejected", "label": "已驳回", "color": "red"},
            ],
        }

        admin_id, form_id, flow_id = f"{slug}_admin", f"{slug}_form", f"{slug}_flow"
        admin_page = _page(admin_id, f"{module_name}台账列表", "admin", project_code, summary,
                           bound_flow_id=flow_id)
        form_page = _page(form_id, f"{module_name}申请表单", "form", project_code, summary,
                          parent_page_id=admin_id)
        flow_page = _page(flow_id, f"{module_name}分级审批流", "flow", project_code, summary)
        flow_page["workflow"] = {
            "workflowId": f"wf_{slug}", "name": f"{module_name}分级审批流",
            "nodes": [
                {"id": "start", "name": "提交申请", "type": "start"},
                {"id": "approve_l1", "name": "主管审批", "type": "approval"},
                {"id": "approve_l2", "name": "经理审批", "type": "approval"},
                {"id": "end", "name": "归档", "type": "end"},
            ],
            "edges": [
                {"id": "e1", "source": "start", "target": "approve_l1"},
                {"id": "e2", "source": "approve_l1", "target": "approve_l2"},
                {"id": "e3", "source": "approve_l2", "target": "end"},
            ],
        }
        return AiModulePlanBundle(
            module_name=module_name, summary=summary, source="fallback",
            tables=[main_table, detail_table], relations=[relation],
            dicts=[approval_dict], pages=[admin_page, form_page, flow_page],
        )

    # ---------- SSE 流式规划 ----------

    async def stream_plan_module(self, prompt: str, project_code: str,
                                 module_slug: str | None = None) -> AsyncIterator[str]:
        """按固定四步推送 `event: step`，随后推送 `event: result`（完整草案 JSON）。"""
        for step_id, message in PLAN_STEPS[:3]:
            yield _sse("step", {"step": step_id, "message": message})
        bundle = await self._resolve_bundle(prompt, project_code, module_slug)
        yield _sse("step", {"step": PLAN_STEPS[3][0], "message": PLAN_STEPS[3][1]})
        yield _sse("result", bundle.model_dump())

    async def _resolve_bundle(self, prompt: str, project_code: str,
                              module_slug: str | None) -> AiModulePlanBundle:
        """有有效 LLM Key 且连接可用时走 LLM 规划，任何失败自动降级离线兜底。"""
        if _has_llm_key() and self._http is not None:
            bundle = await self._plan_with_llm(prompt, project_code, module_slug)
            if bundle is not None:
                return bundle
        return self.build_fallback_plan(prompt, project_code, module_slug)

    async def _plan_with_llm(self, prompt: str, project_code: str,
                             module_slug: str | None) -> AiModulePlanBundle | None:
        """调用 LLM 生成模块草案 JSON，输出不可解析 / 校验失败时返回 None 触发兜底。"""
        sys_prompt = (
            "你是业务模块规划器。依据用户需求输出 JSON：module_name、summary、"
            "tables[{table_name,table_title,columns[{key,label,sql_type,field_type,ui_component,required,is_pk}]}]、"
            "relations[{id,source_table,target_table,relation_type,source_field,target_field,display_field}]、"
            "dicts[{dict_code,dict_name,description,options[{value,label,color}]}]、"
            "pages[{$schema,meta{projectId,pageId,pageName,pageKind,routePath,version,prdSummary},blocks,workflow}]，"
            f"pageKind 限 admin/form/flow，projectId 固定为 {project_code}，模块英文标识为 {module_slug or 'biz_module'}。"
            "只输出 JSON，禁止输出其他文本。"
        )
        try:
            resp = await self._http.post(
                f"{settings.llm_base_url}/chat/completions",
                headers={"Authorization": f"Bearer {settings.llm_api_key}"},
                json={
                    "model": settings.llm_model,
                    "messages": [{"role": "system", "content": sys_prompt},
                                 {"role": "user", "content": prompt}],
                    "temperature": 0.2,
                },
                timeout=60,
            )
            resp.raise_for_status()
            content = resp.json()["choices"][0]["message"]["content"]
            data = self._extract_json(content)
            return AiModulePlanBundle.model_validate({**data, "source": "llm"})
        except Exception:  # noqa: BLE001 — 解析失败 / 网络异常一律自动降级兜底
            return None

    @staticmethod
    def _extract_json(text: str) -> dict[str, Any]:
        """从 LLM 输出中截取首个 JSON 对象（容忍 Markdown 代码围栏与前后杂文本）。"""
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match is None:
            raise ValueError("LLM 输出中未找到 JSON 对象")
        return json.loads(match.group(0))
