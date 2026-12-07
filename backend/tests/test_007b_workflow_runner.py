"""007b 考卷：演示态审批流真运行契约测试（TC-01 ~ TC-03）。"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FE = ROOT / "frontend" / "src"


def _read(rel: str) -> str:
    return (FE / rel).read_text(encoding="utf-8")


# ---------- TC-01: 文件存在、行数红线与无 eval ----------

def test_tc01_files_exist_within_line_budget():
    runner_lines = _read("utils/workflowRunner.ts").splitlines()
    bar_lines = _read("components/DemoWorkflowBar.vue").splitlines()
    assert len(runner_lines) <= 200
    assert len(bar_lines) <= 200
    # 任务单实现自限更严：各 <= 180 行
    assert len(runner_lines) <= 180
    assert len(bar_lines) <= 180


def test_tc01_runner_forbids_eval_and_new_function():
    src = _read("utils/workflowRunner.ts")
    assert "eval(" not in src
    assert "new Function" not in src


# ---------- TC-02: workflowRunner.ts 纯函数契约 ----------

def test_tc02_exports_four_pure_functions():
    src = _read("utils/workflowRunner.ts")
    assert "export function evaluateConditionExpr" in src
    assert "export function resolveNextApproval" in src
    assert "export function runWorkflowAction" in src
    assert "export function isButtonVisibleByStatus" in src


def test_tc02_condition_expr_supports_all_ops_and_logic():
    src = _read("utils/workflowRunner.ts")
    for op in (">=", "<=", "==", "!=", ">", "<"):
        assert op in src
    # 多条件 && / || 组合求值（无 eval，纯解析）
    assert ".split('||')" in src
    assert ".split('&&')" in src


def test_tc02_submit_branching_by_edge_labels():
    src = _read("utils/workflowRunner.ts")
    # true 分支优先选标签含 达标|是|通过|true 的出边
    assert "达标" in src and "通过" in src
    # false 分支优先选标签含 低|否|不达标|特批|false 的出边
    assert "不达标" in src and "特批" in src


def test_tc02_pending_and_approved_status_rules():
    src = _read("utils/workflowRunner.ts")
    assert "pending_${node.id}" in src
    assert "'approved'" in src
    assert "审批归档" in src
    # 防环：最多推进 12 步
    assert "step < 12" in src


def test_tc02_reject_returns_draft_with_comment_trace():
    src = _read("utils/workflowRunner.ts")
    # reject 退回起草态 draft，trace 记录驳回意见
    assert "'draft'" in src
    assert "comment" in src


def test_tc02_button_visibility_rule():
    src = _read("utils/workflowRunner.ts")
    assert "visibleWhenStatus" in src
    assert ".includes(" in src


# ---------- TC-03: 演示弹窗与工作台接线 ----------

def test_tc03_demo_modal_mounts_workflow_bar_and_runner():
    src = (_read("components/DemoPreviewModal.vue") + "\n" + _read("components/demo/DemoBlockStage.vue") + "\n" + _read("components/demo/DemoMockDrawer.vue") + "\n" + _read("components/demo/DemoSubpageModal.vue") + "\n" + _read("utils/demoPreviewRuntime.ts") + "\n" + _read("utils/demoPreviewActions.ts"))
    assert "DemoWorkflowBar" in src
    assert "runWorkflowAction" in src
    assert "boundWorkflowPageId" in src
    assert "role?: string" in src


def test_tc03_demo_modal_filters_buttons_by_status():
    src = (_read("components/DemoPreviewModal.vue") + "\n" + _read("components/demo/DemoBlockStage.vue") + "\n" + _read("components/demo/DemoMockDrawer.vue") + "\n" + _read("components/demo/DemoSubpageModal.vue") + "\n" + _read("utils/demoPreviewRuntime.ts") + "\n" + _read("utils/demoPreviewActions.ts"))
    # 引入 + 过滤函数两处以上使用（ButtonBar 与 DataTable rowActions）
    assert src.count("isButtonVisibleByStatus") >= 2
    assert "visibleBtns(" in src


def test_tc03_studio_passes_role_to_demo_modal():
    src = _read("views/PdeStudioView.vue")
    line = next(l for l in src.splitlines() if "<DemoPreviewModal" in l)
    assert ':role="role"' in line


def test_tc03_flow_canvas_untouched():
    # 红线：FlowCanvas.vue 不接入演示态审批栏与执行器
    src = _read("components/FlowCanvas.vue")
    assert "DemoWorkflowBar" not in src
    assert "workflowRunner" not in src
