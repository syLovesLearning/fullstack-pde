---
depends_on: [009b1]
allowed_files:
- backend/src/services/pde_ai_prompts.py
- backend/src/services/pde_ai_fallback.py
- backend/src/services/pde_vision_parser.py
- backend/src/services/pde_ai_service.py
- scripts/verify.py
- backend/tests/test_009c1_ai_service_split.py
max_files: 6
---

# 009c1：存量超大文件拆解（一）— pde_ai_service.py 拆分为 4 个 <=200 行模块

- **状态**：Approved  
- **分支**：`feat/009c1-refactor-ai-service-split`  
- **优先级**：P2

## 1. 背景与目标

`backend/src/services/pde_ai_service.py` 达 781 行，位于 `verify.py` 的 `LEGACY_LINE_EXEMPT` 豁免名单中，严重影响小模型上下文读取效率。本单在不改变任何外部导入路径与行为的前提下，将其拆分为 4 个职责单一、`<= 200` 行的模块，并正式将其移出豁免名单。

## 2. 精确改造契约

1. **新建 `backend/src/services/pde_ai_prompts.py`**（`<= 195` 行）：承接 `PDE_OPS_SYSTEM_PROMPT`、`PDE_VISION_SCAN_PROMPT`、`PDE_VISION_STRUCT_PROMPT`、`PDE_VISION_SYSTEM_PROMPT` 四个提示词常量（保持语义完整，可精简冗余空行以严格控制在 `<= 195` 行）。  
2. **新建 `backend/src/services/pde_ai_fallback.py`**（`<= 180` 行）：承接 `prune_schema_for_llm`、`_repair_json_text`、`_extract_json_obj`、`_validate_ops`、`_fallback_rule_ops`。  
3. **新建 `backend/src/services/pde_vision_parser.py`**（`<= 190` 行）：承接 `_build_schema_from_vision_json` 与 `_parse_stream_lines_to_schema`。  
4. **重构 `backend/src/services/pde_ai_service.py`**（`<= 190` 行）：仅保留 `PdeAiService`（`generate_ops`、`generate_page_from_image`、`stream_page_from_image`）的 HTTP 调用与流式编排，并显式重导出 `prune_schema_for_llm` 以 100% 兼容既有调用方与单测。  
5. **更新 `scripts/verify.py`**：从 `LEGACY_LINE_EXEMPT` 集合中删除 `"backend/src/services/pde_ai_service.py"`。  
6. **新建 `backend/tests/test_009c1_ai_service_split.py`**（`<= 80` 行）：断言 4 个模块均 `<= 200` 行、`pde_ai_service.py` 已不在 `LEGACY_LINE_EXEMPT` 中，且原有 `prune_schema_for_llm` / `PdeAiService` 导入完全兼容。

## 3. 严禁触碰的红线

- 纯结构重构，严禁改动 AI Ops 行为、SSE 事件名或接口签名；`009b1` 的全部 AI 单测必须原样通过。

## 4. 验收考卷（必须落为 pytest）

- `TC-01`：`pde_ai_prompts.py`、`pde_ai_fallback.py`、`pde_vision_parser.py`、`pde_ai_service.py` 行数均严格 `<= 200` 行。  
- `TC-02`：`scripts/verify.py` 的 `LEGACY_LINE_EXEMPT` 不再包含 `"backend/src/services/pde_ai_service.py"`。  
- `TC-03`：`python scripts/verify.py`（含 `009b1` 全部回归用例与 `CODE_INDEX` 刷新）全绿通过。

严格按 `AGENTS.md` 执行 `009c1`（禁止调用 `TodoWrite` 与单独探测类 `Bash`，读/写尽量并发）：

1. 并发读取 `AGENTS.md`、`docs/CODE_INDEX.md`、`docs/PITFALLS.md`、`docs/backlog/009c1-refactor-ai-service-split.md`、`backend/src/services/pde_ai_service.py`、`scripts/verify.py`，切出分支 `feat/009c1-refactor-ai-service-split`。  
2. 并发拆分写入 4 个 `backend/src/services/pde_*.py` 模块（每个严格 `<= 200` 行），更新 `scripts/verify.py` 移除豁免，并新建 `backend/tests/test_009c1_ai_service_split.py` 落实 `TC-01 ~ TC-03`。  
3. 直接运行 `python scripts/verify.py`；同一报错最多自修 2 轮，第 2 轮仍失败立即写 `STATUS: ESCALATE_TO_LARGE_MODEL`。  
4. 写入 `.agent-bus/execution_report.md`（顶部仅含 `STATUS: PASS`、`FAILED_GATES: []`、`CHANGED_FILES: [...]`），运行 `python pack_review.py`，最后将本任务单状态改为 `InReview` 并运行 `python scripts/poll_task.py --unlock`（严禁 `git push` 或合并 `main`）。