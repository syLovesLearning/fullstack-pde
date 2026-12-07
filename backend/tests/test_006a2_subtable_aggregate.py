"""006a2 考卷：子表聚合公式（SUM/COUNT/AVG）与前端代码导出契约测试（TC-01 ~ TC-03）。"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FE = ROOT / "frontend" / "src"


def _read(rel: str) -> str:
    return (FE / rel).read_text(encoding="utf-8")


# ---------- TC-01: subtableCompute.ts 模块契约 ----------

def test_tc01_subtable_compute_module_exists():
    comp = FE / "utils" / "subtableCompute.ts"
    lines = comp.read_text(encoding="utf-8").splitlines()
    assert 0 < len(lines) <= 200


def test_tc01_module_exports_three_functions():
    src = _read("utils/subtableCompute.ts")
    assert "export function evaluateAggregateExpression" in src
    assert "export function recomputeSubtableRows" in src
    assert "export function renderEditableSubTableVue" in src


def test_tc01_module_no_eval_and_supports_aggregates():
    src = _read("utils/subtableCompute.ts")
    # 红线：严禁使用 eval 与动态 Function
    assert "eval(" not in src
    assert "new Function" not in src
    assert "SUM" in src
    assert "COUNT" in src
    assert "AVG" in src
    # 空数组 / 缺失数组安全返回 0，并按 precision 保留小数
    assert "Array.isArray" in src
    assert "precision" in src


# ---------- TC-02: 三处薄接线 ----------

def test_tc02_action_runner_routes_aggregate_expr():
    src = _read("utils/actionRunner.ts")
    assert "from './subtableCompute'" in src
    assert "evaluateAggregateExpression" in src
    assert "SUM" in src and "COUNT" in src and "AVG" in src


def test_tc02_frontend_exporter_delegates_subtable_render():
    src = _read("utils/frontendExporter.ts")
    assert "from './subtableCompute'" in src
    assert "renderEditableSubTableVue" in src
    assert "blk.type === 'EditableSubTable'" in src
    # usePdePage 的 recomputeAll 模板内补充聚合支持
    assert "evalAggregateExpr" in src
    assert "SUM|COUNT|AVG" in src


def test_tc02_demo_preview_recomputes_on_subtable_change():
    src = (_read("components/DemoPreviewModal.vue") + "\n" + _read("components/demo/DemoBlockStage.vue") + "\n" + _read("components/demo/DemoMockDrawer.vue") + "\n" + _read("components/demo/DemoSubpageModal.vue") + "\n" + _read("utils/demoPreviewRuntime.ts") + "\n" + _read("utils/demoPreviewActions.ts"))
    # 子表变更：先重算子表行内公式，再刷新主表聚合字段
    assert "recomputeSubtableRows" in src
    assert "runComputedFields" in src
    assert "refreshSubtableComputed" in src
    # @update:modelValue 与 @cell-change 双事件触发主表重算
    assert "@update:modelValue" in src
    assert "@cell-change" in src


# ---------- TC-03: 导出渲染器契约（verify.py 全绿为最终兜底） ----------

def test_tc03_renderer_covers_element_plus_cells():
    src = _read("utils/subtableCompute.ts")
    assert "el-input-number" in src
    assert "el-select" in src
    assert "el-date-picker" in src
    assert "<el-input " in src


def test_tc03_renderer_add_delete_and_view_readonly():
    src = _read("utils/subtableCompute.ts")
    assert "新增行" in src
    assert ">删除</el-button>" in src
    assert "ctx.mode === 'view'" in src
