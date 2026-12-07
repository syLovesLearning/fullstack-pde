"""007a 考卷：业务页绑定审批流与状态枚举自动推导契约测试（TC-01 ~ TC-03）。"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FE = ROOT / "frontend" / "src"


def _read(rel: str) -> str:
    return (FE / rel).read_text(encoding="utf-8")


# ---------- TC-01: 类型契约 ----------

def test_tc01_types_declare_binding_and_visible_status():
    src = _read("types/pde.ts")
    # PdeSchema['meta'].boundWorkflowPageId 可选字段
    assert "boundWorkflowPageId?: string;" in src
    # ActionButtonItem.visibleWhenStatus 可选字段
    assert "visibleWhenStatus?: string[];" in src


# ---------- TC-02: workflowStatusSync.ts 纯函数 ----------

def test_tc02_sync_util_exists_within_line_budget():
    lines = _read("utils/workflowStatusSync.ts").splitlines()
    assert len(lines) <= 200
    # 任务单实现自限更严：<= 160 行
    assert len(lines) <= 160


def test_tc02_derive_options_exports_and_fixed_states():
    src = _read("utils/workflowStatusSync.ts")
    assert "export function deriveWorkflowStatusOptions" in src
    assert "export function buildWorkflowDictCode" in src
    # 固定首项：草稿；固定末两项：已通过 / 已驳回
    assert "value: 'draft', label: '草稿', color: 'gray'" in src
    assert "value: 'approved', label: '已通过', color: 'green'" in src
    assert "value: 'rejected', label: '已驳回', color: 'red'" in src


def test_tc02_derive_options_approval_nodes_and_keep_color():
    src = _read("utils/workflowStatusSync.ts")
    # 仅遍历 approval 节点生成 pending_{node.id} 中间态
    assert "node.type !== 'approval'" in src
    assert "pending_${node.id}" in src
    assert "待${node.title}" in src
    # 增量同步：同 value 保留 existingOptions 原有 color
    assert "existingOptions" in src
    assert "color: prev.color" in src


def test_tc02_build_dict_code_rules():
    src = _read("utils/workflowStatusSync.ts")
    assert "wf_status_" in src
    assert "replace(/^page_/, '')" in src
    assert "replace(/[^a-zA-Z0-9_]/g, '_')" in src


# ---------- TC-03: 面板接线与红线 ----------

def test_tc03_meta_panel_binding_select_and_sync_btn():
    src = _read("components/panels/PageMetaPanel.vue")
    assert "绑定审批流" in src
    assert "boundWorkflowPageId" in src
    assert "pageKind === 'flow'" in src
    assert "⚡ 一键推导状态字典" in src
    assert "emit('sync-workflow-status')" in src


def test_tc03_block_panel_visible_when_status_inputs():
    src = _read("components/panels/BlockConfigPanel.vue")
    # ButtonBar 按钮卡片与 DataTable rowActions 卡片双向同步到 visibleWhenStatus
    assert src.count("visibleWhenStatus") >= 4
    assert "setVisibleStatus" in src
    assert "可见状态" in src


def test_tc03_studio_wires_sync_pipeline():
    src = _read("views/PdeStudioView.vue")
    assert "@sync-workflow-status" in src
    assert "deriveWorkflowStatusOptions" in src
    assert "buildWorkflowDictCode" in src
    assert "upsertProjectDict" in src


def test_tc03_flow_canvas_untouched():
    # 红线：FlowCanvas.vue 不引入绑定逻辑
    assert "boundWorkflowPageId" not in _read("components/FlowCanvas.vue")
