---
depends_on: [009b1]
allowed_files:
- frontend/package.json
- frontend/tests/core_engines.spec.ts
- scripts/verify.py
- backend/tests/test_009b2_verify_gate.py
max_files: 4
---

# 009b2：前端核心纯函数引擎 Vitest 单测与 verify.py 统一门禁接入

- **状态**：Approved  
- **分支**：`feat/009b2-frontend-vitest-and-verify-gate`  
- **优先级**：P1

## 1. 背景与目标

前端核心纯函数引擎（`pdeOpsApplier.ts`、`schemaVersionDiff.ts`、`sqlDdlParser.ts`、`relationFormGenerator.ts`、`frontendExporter.ts`、`backendExporter.ts`）尚无自动化单测护航。本单引入轻量 Vitest 测试套件，并将其接入 `scripts/verify.py` 统一门禁（本地未安装 vitest 时优雅降级为 `[SKIP] FRONTEND_TEST` 不阻断无网环境）。

## 2. 精确改造契约

1. **`frontend/package.json`**：  
   - `scripts` 新增 `"test": "vitest run"`；  
   - `devDependencies` 新增 `"vitest": "^2.1.8"`（若本地已联网可直接 `pnpm install`，若无网环境下 `verify.py` 自动检测 `node_modules/.bin/vitest` 决定执行或跳过）。  
2. **新建 `frontend/tests/core_engines.spec.ts`**（`<= 195` 行）：  
   - `pdeOpsApplier`：测试 `add_field`、`batch_add_fields`（增量与覆盖）、`add_block`（`placement: 'top'` 自动顺延 `y`）、`remove_field` 清理区块引用、`validatePdeSchema` 拦截 `x + w > 12` 越界；  
   - `schemaVersionDiff`：测试 `diffPageSchemas` 识别字段增删改，以及 `applySelectedPatches` 仅应用勾选补丁；  
   - `sqlDdlParser` & `relationFormGenerator`：测试多表 `CREATE TABLE` 解析、`*_id` 候选 `N:1` 推荐，以及 `buildSchemaFromTableRelations` 生成主表单 \+ `1:N` 子表 `DataTable`；  
   - `frontendExporter` & `backendExporter`：测试 `generateSafeIncrementalBundle` 包含 `*.generated.vue`、`_logic_stubs/*.logic.ts`、`*_controller.py` 与 `_service_stubs/*_service.py`，且 `safeFiles` 不含任何 `.logic.ts`。  
3. **修改 `scripts/verify.py`**：  
   - 在 `FRONTEND_BUILD` 通过后，检测 `(FRONTEND / "node_modules" / ".bin" / "vitest").exists()` 或 `vitest.cmd`：若存在则运行 `[pnpm, "test"]` 并输出 `[PASS] FRONTEND_TEST` / `[FAIL] FRONTEND_TEST`；若不存在则输出 `[SKIP] FRONTEND_TEST（未安装 vitest，请执行 pnpm install）`。  
4. **新建 `backend/tests/test_009b2_verify_gate.py`**（`<= 80` 行）：校验 `frontend/tests/core_engines.spec.ts`、`package.json` `"test"` 脚本与 `scripts/verify.py` `FRONTEND_TEST` 门禁逻辑。

## 3. 严禁触碰的红线

- 严禁修改 `frontend/src/` 下任何业务源码。  
- 严禁破坏 `scripts/verify.py` 既有的 `PYTEST`、`TYPE_CHECK`、`FRONTEND_BUILD`、`LINE_LIMIT`、`CODE_INDEX` 5 项门禁。

## 4. 验收考卷（必须落为 pytest）

- `TC-01`：`frontend/package.json` 包含 `"test": "vitest run"` 且 `frontend/tests/core_engines.spec.ts` 存在并覆盖 5 大核心引擎。  
- `TC-02`：`scripts/verify.py` 已集成 `FRONTEND_TEST` 检查与优雅降级分支。  
- `TC-03`：`python scripts/verify.py` 全绿通过（若本地已装 vitest，则 `FRONTEND_TEST` 为 `[PASS]`）。

严格按 `AGENTS.md` 执行 `009b2`（禁止调用 `TodoWrite` 与单独探测类 `Bash`，读/写尽量并发）：

1. 并发读取 `AGENTS.md`、`docs/CODE_INDEX.md`、`docs/PITFALLS.md`、`docs/backlog/009b2-frontend-vitest-and-verify-gate.md`、`frontend/package.json`、`scripts/verify.py`，切出分支 `feat/009b2-frontend-vitest-and-verify-gate`。  
2. 并发更新 `frontend/package.json` 与 `scripts/verify.py`，新建 `frontend/tests/core_engines.spec.ts`（`<= 195` 行）与 `backend/tests/test_009b2_verify_gate.py` 落实 `TC-01 ~ TC-03`。  
3. 直接运行 `python scripts/verify.py`；同一报错最多自修 2 轮，第 2 轮仍失败立即写 `STATUS: ESCALATE_TO_LARGE_MODEL`。  
4. 写入 `.agent-bus/execution_report.md`（顶部仅含 `STATUS: PASS`、`FAILED_GATES: []`、`CHANGED_FILES: [...]`），运行 `python pack_review.py`，最后将本任务单状态改为 `InReview` 并运行 `python scripts/poll_task.py --unlock`（严禁 `git push` 或合并 `main`）。