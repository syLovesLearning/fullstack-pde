# AGENTS.md — 双智能体分权协作与工程约束总纲（fullstack-pde）

> **适用对象**：规划/审稿智能体（Gemini）与本地执行智能体（ZCode / Codex）。
> **唯一真相源**：本仓库以 `CLAUDE.md` + `AGENTS.md` + `docs/PRD.md` + `docs/API_SPEC.md` 为最高准则。

---

## 1. 角色分权矩阵（严禁越权）

| 角色 | 默认智能体 | 核心职责 | 严禁行为（红线） |
| :--- | :--- | :--- | :--- |
| **Planner & Reviewer**（规约 / 考卷 / 审稿 / 合入） | **Gemini** | 维护 `docs/PRD.md`、`docs/API_SPEC.md`、`docs/proposals/`；编写 `docs/backlog/*.md`（`Approved` 任务单与考卷）；基于 ZCode 交付做独立 Code Review 并合入 `main`。 | 不凭空捏造本地终端测试输出。 |
| **Executor & Builder**（本地编码 / 跑测 / 审稿打包） | **ZCode** | 严格按状态为 `Approved` 的 `docs/backlog/*.md` 修改源码；将考卷（`TC-01 ~ TC-N`）逐条落为 `pytest` 自动化测试；在链路结尾执行 `python scripts/verify.py` → `python pack_review.py` → `python scripts/poll_task.py --unlock`。 | 1. **未收到 `Approved` 任务单前严禁改代码**<br>2. **严禁读取仓库外路径**<br>3. **严禁擅自改写考卷断言**<br>4. **严禁擅自 `git push` 或合并 `main`**<br>5. **严禁触碰红线外文件与历史测试** |

---

## 2. 工程铁律与工作流

1. **冷启动顺序**：`AGENTS.md` → `docs/CODE_INDEX.md` → `docs/PITFALLS.md` → `docs/backlog/INDEX.md` → 当前 `Approved` 任务单。
2. **单文件行数红线**：新增文件与普通文件严格 `<= 200` 行；`scripts/verify.py` 已豁免接入前存量超 200 行的 22 个文件（严禁继续大幅堆砌，优先拆小组件）。
3. **一次门禁 + 2 轮熔断**：直接运行 `python scripts/verify.py`（禁止单跑 `pytest`/`type-check`、禁止调用 `TodoWrite`）；同一报错最多连续自修 2 轮，第 2 轮仍失败立即停机写入 `STATUS: ESCALATE_TO_LARGE_MODEL`。
4. **跨平台命令**：启动 `python run.py`（后端 `8002` / 前端 `5176/pde/`）；门禁 `python scripts/verify.py`；代码地图 `python scripts/gen_code_index.py`；审稿打包 `python pack_review.py`。
