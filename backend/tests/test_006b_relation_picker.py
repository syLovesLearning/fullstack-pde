"""006b 考卷：relation_picker 关联主数据弹窗选择器全链路契约测试（TC-01 ~ TC-03）。"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FE = ROOT / "frontend" / "src"


def _read(rel: str) -> str:
    return (FE / rel).read_text(encoding="utf-8")


# ---------- TC-01: 类型与组件目录契约 ----------

def test_tc01_types_declare_relation_picker():
    src = _read("types/pde.ts")
    assert "'relation_picker'" in src
    assert "relationTargetTable" in src
    assert "relationValueField" in src
    assert "relationDisplayField" in src
    assert "backfillMap" in src


def test_tc01_catalog_registers_relation_picker():
    src = _read("data/elementComponentCatalog.ts")
    assert "value: 'relation_picker'" in src
    assert "关联主数据弹窗 (relation_picker)" in src
    assert "shortLabel: '主数据弹窗'" in src
    assert "elTag: 'PdeRelationPicker'" in src
    assert "defaultDataType: 'string'" in src


# ---------- TC-02: 关系表单生成器与弹窗组件 ----------

def test_tc02_relation_form_generator_emits_picker():
    src = _read("utils/relationFormGenerator.ts")
    assert "uiComponent = 'relation_picker'" in src
    assert "relationTargetTable: rel.target_table" in src
    assert "relationValueField: rel.target_field || 'id'" in src
    assert "relationDisplayField: rel.display_field || 'name'" in src
    assert "apiSource" in src  # 006b 要求保留 apiSource 定义


def test_tc02_picker_modal_exists_and_compact():
    modal = FE / "components" / "RelationPickerModal.vue"
    assert modal.exists()
    lines = modal.read_text(encoding="utf-8").splitlines()
    assert 0 < len(lines) <= 200
    src = "\n".join(lines)
    # props 契约：visible/title/targetTable/valueField/displayField/rows
    for key in ("visible", "targetTable", "valueField", "displayField", "rows"):
        assert key in src
    # emits 契约与仿真主数据行为
    assert "(e: 'close')" in src
    assert "(e: 'select', row" in src
    assert "'id'" in src and "'code'" in src and "'name'" in src and "'level'" in src and "'status'" in src


# ---------- TC-03: 演示与导出接入（verify.py 全绿为最终兜底） ----------

def test_tc03_demo_preview_integrates_picker():
    src = (_read("components/DemoPreviewModal.vue") + "\n" + _read("components/demo/DemoBlockStage.vue") + "\n" + _read("components/demo/DemoMockDrawer.vue") + "\n" + _read("components/demo/DemoSubpageModal.vue") + "\n" + _read("utils/demoPreviewRuntime.ts") + "\n" + _read("utils/demoPreviewActions.ts"))
    assert "RelationPickerModal" in src
    assert "'relation_picker'" in src
    # 只读输入框 + 「🔍 选择」按钮（只读态禁用）
    assert "rp-pick-btn" in src
    assert "🔍 选择" in src
    assert "openRelationPicker" in src
    assert "onRelationPicked" in src
    assert "backfillMap" in src
    assert "onFieldTrigger" in src


def test_tc03_exporter_renders_picker_control():
    src = _read("utils/frontendExporter.ts")
    assert "relation_picker" in src
    assert 'readonly placeholder="请选择..."' in src
    assert "logic.onPick_" in src
    assert "<template #append>" in src
    assert "选择" in src
