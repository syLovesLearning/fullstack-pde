# frontend/CLAUDE.md — 前端工程与 Agent 开发规范

- **技术栈**：Vue 3.5 + TypeScript + Vite + pnpm，开发端口 `5176`，默认路径前缀 `/pde/`。
- **核心模块职责（改哪块只动对应文件）**：
  - `src/types/pde.ts`：`PdeSchema`、`FieldEventRule`、`ButtonActionConfig` 唯一类型定义源。
  - `src/utils/actionRunner.ts`：声明式字段联动 (`runFieldEvents`)、公式计算 (`runComputedFields`)、三态只读判定 (`isFieldReadonly`) 与按钮动作引擎。
  - `src/utils/pdeOpsApplier.ts`：AI 差分 `ops[]` 确定性 Reducer。
  - `src/utils/frontendExporter.ts`：Vue 3 脚手架与三文件共生代码编译器（输出可直接 `pnpm install && pnpm dev` 运行的独立工程 + 同步脚本）。
  - `src/components/DemoPreviewModal.vue` & `src/utils/mockApiEngine.ts`：全屏实时演示与全接口 Mock 模拟器。
  - `src/components/CodegenPreviewModal.vue`：Vue 3 源码预览与 Zip 导出弹窗。
- **生成业务工程的 Agent 修改铁律**：
  - 任何业务交互需求（如监听某字段调接口回填多字段并重算），**只改 `src/views/<page>/<page>.logic.ts`**，禁止改动 `*.generated.vue`。
- **常用命令**：`pnpm dev` / `pnpm build` / `pnpm type-check`。
