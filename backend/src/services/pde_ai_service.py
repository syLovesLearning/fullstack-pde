"""PDE AI 修改服务（009c1 拆分后仅保留 HTTP 调用与流式编排）：调用 LLM 生成 ops[] 与识图建页，并 100% 兼容重导出拆分模块符号。"""

import json
import logging
import re
from typing import Any

import httpx

from src.config import settings
from src.schemas.pde import PdeAiModifyResponse, PdeFromImageResponse
# —— 100% 兼容重导出：既有调用方与单测继续从本模块导入以下符号（外部导入路径零变化）——
from src.services.pde_ai_fallback import (
    _extract_json_obj,
    _fallback_rule_ops,
    _repair_json_text,
    _validate_ops,
    prune_schema_for_llm,
)
from src.services.pde_ai_prompts import (
    PDE_OPS_SYSTEM_PROMPT,
    PDE_VISION_SCAN_PROMPT,
    PDE_VISION_STRUCT_PROMPT,
    PDE_VISION_SYSTEM_PROMPT,
)
from src.services.pde_vision_parser import _build_schema_from_vision_json, _parse_stream_lines_to_schema

logger = logging.getLogger(__name__)


class PdeAiService:
    def __init__(self, http_client: httpx.AsyncClient) -> None:
        self._http = http_client

    async def generate_ops(self, schema: dict[str, Any], prompt: str, selected_id: str = "", focused_snippets: list[dict[str, Any]] | None = None) -> PdeAiModifyResponse:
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
            snippet_block = f"用户显式引用的目标模块 JSON 段落（重点操作对象）:\n```json\n{json.dumps(focused_snippets, ensure_ascii=False)}\n```\n\n"
        user_msg = (
            f"当前页面类型: {kind} (网格总列数={cols})\n"
            f"当前选中元素 selectedId: {selected_id or '无'}\n"
            f"用户指令: {prompt}\n\n"
            f"{snippet_block}"
            f"裁剪后的当前页 JSON:\n```json\n{json.dumps(pruned, ensure_ascii=False)}\n```"
        )
        url = f"{settings.llm_base_url.rstrip('/')}/chat/completions"
        payload = {"model": settings.llm_model, "temperature": 0.1, "messages": [{"role": "system", "content": PDE_OPS_SYSTEM_PROMPT}, {"role": "user", "content": user_msg}]}
        resp = await self._http.post(url, headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}, json=payload)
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
        return PdeAiModifyResponse(mode=mode, summary=str(parsed.get("summary") or "已完成 AI 操作"), ops=ops, source="llm")

    async def generate_page_from_image(self, image_base64: str, prompt: str = "", project_code: str = "proj_pde_demo", parent_page_id: str | None = None) -> PdeFromImageResponse:
        api_key = (settings.llm_api_key or "").strip()
        if not api_key or api_key == "your_api_key":
            fallback_parsed = {
                "summary": "未配置 LLM_API_KEY，已生成识图占位页面（请配置 GLM-4V-Flash 后体验真实识图）",
                "pageName": "识图新建页面", "pageKind": "form",
                "fields": [{"key": "title", "label": "标题", "type": "string", "required": True}, {"key": "remark", "label": "备注", "type": "string", "required": False}],
                "blocks": [{"type": "FormSection", "title": "基础信息表单", "w": 12, "h": 5, "props": {"columns": 2, "formFields": ["title", "remark"]}}],
            }
            return PdeFromImageResponse(summary=fallback_parsed["summary"], page_schema=_build_schema_from_vision_json(fallback_parsed, project_code, parent_page_id), source="fallback")
        img_url = image_base64 if image_base64.startswith("data:") else f"data:image/png;base64,{image_base64}"
        user_text = f"请识别这张界面截图并生成对应的 PDE 页面结构。{('补充要求: ' + prompt) if prompt.strip() else ''}"
        url = f"{settings.llm_base_url.rstrip('/')}/chat/completions"
        payload = {
            "model": settings.llm_vision_model, "temperature": 0.1,
            "messages": [{"role": "user", "content": [{"type": "text", "text": f"{PDE_VISION_SYSTEM_PROMPT}\n\n{user_text}"}, {"type": "image_url", "image_url": {"url": img_url}}]}],
        }
        resp = await self._http.post(url, headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}, json=payload)
        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"]["content"]
        parsed = _extract_json_obj(content)
        schema = _build_schema_from_vision_json(parsed, project_code, parent_page_id)
        return PdeFromImageResponse(summary=str(parsed.get("summary") or f"已识别并生成页面「{schema['meta']['pageName']}」"), page_schema=schema, source="llm")

    async def stream_page_from_image(self, image_base64: str, prompt: str = "", project_code: str = "proj_pde_demo", parent_page_id: str | None = None, vision_model: str | None = None):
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
        trace_data: dict[str, Any] = {"pipeline": "1-stage-stream (vision_stream -> 1ms_local_build)", "vision_model": chosen_vision, "image_size_kb": round(len(img_url) / 1024, 1), "http_status": None, "stream_raw_text": "", "error_traceback": ""}
        yield _sse("debug", trace_data)
        yield _sse("step", {"stage": "vision_stream", "message": f"2/3 正在流式接收 {chosen_vision} 识别结果..."})
        chunks: list[str] = []
        line_buf = ""
        field_count = 0
        try:
            async with self._http.stream(
                "POST", url,
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={
                    "model": chosen_vision, "temperature": 0.1, "stream": True,
                    "messages": [{"role": "user", "content": [{"type": "text", "text": f"{PDE_VISION_SCAN_PROMPT}\n\n{user_text}"}, {"type": "image_url", "image_url": {"url": img_url}}]}],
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
            yield _sse("result", {"summary": parsed["summary"], "page_schema": schema, "source": "llm"})
        except Exception as exc:
            trace_data["error_traceback"] = traceback.format_exc()
            yield _sse("debug", trace_data)
            yield _sse("error", {"detail": f"{type(exc).__name__}: {exc}"})
