---
ticket: "fix-002"
depends_on: []
allowed_files:
  - backend/src/services/pde_ai_service.py
  - backend/tests/test_fix_002_ai_replace.py
max_files: 2
---
# fix-002-ai-replace-fields-fallback

- **状态**：InReview
- **提出日期**：2026-12-07
- **责任分工**：规约 / 考卷 / Review = Gemini ｜ 编码 / 单测 / `verify.py` = ZCode

<!-- ZCODE_PROMPT_START -->
请严格按 `AGENTS.md` 执行 `fix-002-ai-replace-fields-fallback`（禁止调用 `TodoWrite`；禁止单独探测类 `Bash`，读写尽量并发）：
1. 【第 1 轮并发读取 + 切分支】并发读取 `AGENTS.md`、`docs/CODE_INDEX.md`、`docs/PITFALLS.md`、`docs/backlog/fix-002-ai-replace-fields-fallback.md`、`backend/src/services/pde_ai_service.py`，并从 `main` 切出 `fix/fix-002-ai-replace-fields-fallback`。
2. 【第 2 轮并发改码 + 写考卷】严格按第 2~3 节契约修改 `backend/src/services/pde_ai_service.py`，并新增 `backend/tests/test_fix_002_ai_replace.py` 覆盖 `TC-01 ~ TC-03`。
3. 【第 3 轮一次门禁】直接运行 `python scripts/verify.py`（同一报错最多自修 2 轮）。
4. 【第 4 轮收口】先写入 `.agent-bus/execution_report.md` 并运行 `python pack_review.py`，最后再将本单状态改为 `InReview` 并运行 `python scripts/poll_task.py --unlock`（严禁 `git push` 或合并 `main`）。
<!-- ZCODE_PROMPT_END -->

## 1. 目标与背景（Why）
修复用户输入 `表格字段改为 项目编号\t项目名称\t采购组织\t...` 时，`_fallback_rule_ops` 规则兜底分支将 `"改为"` 误识别为字段名、且仅提取第 1 个词而丢弃后续 Tab/空格分隔字段的 Bug。

## 2. 精确契约与修改指南

### 2.1 修改 `backend/src/services/pde_ai_service.py`
1. **在 `PDE_OPS_SYSTEM_PROMPT` 中补充 1 行说明**：
   - 说明用户可能用制表符 `\t`（从 Excel 直接复制）或空格/顿号分隔批量字段列表，需完整保留全部字段，严禁将“改为/改成/替换为”等动词当作字段名。
2. **修复 `_fallback_rule_ops` 中 `"字段" in text or "列" in text` 分支**：
   - 判断替换语义：`is_replace = any(k in text for k in ("改为", "改成", "替换为", "修改为", "换成"))`
   - 若包含替换词（如 `改为` / `改成` / `替换为` / `修改为` / `换成`），优先取最后一个替换词**之后**的文本内容；否则剥离前缀动词（`把/将/当前/表格/表单/列表/里面/的/再加一些/新增/添加/加入/字段/列`）。
   - 按 `re.split(r"[\t,，、;\n\r\s]+", body)` 拆分并过滤空字符串及纯指令停用词（如 `"字段"`、`"列"`、`"改为"`、`"改成"`、`"为"`、`"成"`）。
   - 去重保持顺序，为每个中文 `label` 生成合法唯一 `key`（如 `"field_1"`.. 或基于英文/hash 的 `field_<n>`，确保同批内不重复）。
   - 若拆分出 `>= 2` 个字段或 `is_replace` 为 True：输出 `batch_add_fields` 操作（`blockId` 取 `selected_id` 或当前页首个 `DataTable`/`FormSection` 的 `id`；`replaceExisting: is_replace`；`fields: [{"key": ..., "label": ...}, ...]`）。
   - 仅 1 个非替换字段时维持 `add_field`（或 `batch_add_fields` `replaceExisting: False`）。

## 3. 允许修改文件与红线
- **允许新增**：`backend/tests/test_fix_002_ai_replace.py`
- **允许修改**：`backend/src/services/pde_ai_service.py`
- **严禁触碰**：`frontend/`、`backend/src/api/`、`backend/src/repositories/` 及历史测试；严禁 `git push` 或合并 `main`。

## 4. 不可篡改考卷（`backend/tests/test_fix_002_ai_replace.py`）
| 用例 | 场景 | 预期结果 |
| :--- | :--- | :--- |
| TC-01 | 调用 `_fallback_rule_ops` 传入 `"表格字段改为 项目编号\t项目名称\t采购组织\t发布审核\t报名\t弃标\t应标\t投标\t开标\t评标\t授标\t中标结果确认\t保证金退还\t项目状态\t创建时间\t项目发布时间\t投标截止时间\t发布"` | 返回 `ops[0]["op"] == "batch_add_fields"`、`replaceExisting is True`、`len(ops[0]["fields"]) == 18`，首字段 `label == "项目编号"`、末字段 `label == "发布"`，且所有字段 `label` 中不包含 `"改为"` |
| TC-02 | 传入 `"新增字段 供应商编码，联系人，联系电话"`（无替换词） | 返回 `replaceExisting is False`（或 `add_field`），包含 `"供应商编码"`、`"联系人"`、`"联系电话"` 3 个字段且不丢失 |
| TC-03 | 传入 `"把表单列改成 合同编号 合同名称 签约金额"` | 返回 `batch_add_fields` 且 `replaceExisting is True`，包含 `"合同编号"`、`"合同名称"`、`"签约金额"` 3 个字段，不含 `"改成"` / `"把"` / `"列"` |
