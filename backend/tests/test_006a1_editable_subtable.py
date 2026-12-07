"""006a1 考卷：EditableSubTable 主子表行内编辑区块契约测试（TC-01 ~ TC-03）。"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FE = ROOT / "frontend" / "src"


def _read(rel: str) -> str:
    return (FE / rel).read_text(encoding="utf-8")


# ---------- TC-01: BlockType 与模板 ----------

def test_tc01_block_type_contains_editable_subtable():
    src = _read("types/pde.ts")
    assert "'EditableSubTable'" in src
    # props 契约：subFieldKey / subEntityId / columns / allowAdd / allowDelete
    assert "subFieldKey: string" in src
    assert "subEntityId?: string" in src


def test_tc01_block_templates_provide_template():
    src = _read("data/blockTemplates.ts")
    assert "type: 'EditableSubTable'" in src
    assert "defaultW: 12, defaultH: 6" in src
    assert "subFieldKey: 'items'" in src
    assert "allowAdd: true" in src
    assert "allowDelete: true" in src


# ---------- TC-02: 组件存在 / 行数 / readonly / 事件 ----------

def test_tc02_component_exists_under_200_lines():
    comp = FE / "components" / "EditableSubTable.vue"
    lines = comp.read_text(encoding="utf-8").splitlines()
    assert 0 < len(lines) <= 200


def test_tc02_component_declares_props_and_events():
    src = _read("components/EditableSubTable.vue")
    assert "defineProps" in src
    assert "readonly?: boolean" in src
    assert "allowAdd?: boolean" in src
    assert "allowDelete?: boolean" in src
    assert "projectDicts?: ProjectDictItem[]" in src
    # 双向数组事件与单元格联动事件
    assert "'update:modelValue'" in src
    assert "'cell-change'" in src
    assert "rowIndex: number; fieldKey: string; value: any" in src


def test_tc02_component_renders_inline_controls():
    src = _read("components/EditableSubTable.vue")
    # readonly 禁用所有输入框
    assert ':disabled="readonly"' in src
    # 顶部新增按钮与行尾删除按钮
    assert "新增明细行" in src
    assert ">删除</button>" in src
    # input / number / select(dictCode 读项目字典) / date 行内控件
    assert "fieldComp(c) === 'select'" in src
    assert "dictCode" in src
    assert "dict_code === f.dictCode" in src


# ---------- TC-03: 画布与演示态接线 ----------

def test_tc03_admin_canvas_mounts_component():
    src = _read("components/AdminCanvas.vue")
    assert "EditableSubTable" in src
    assert ':readonly="!interactiveMode"' in src


def test_tc03_demo_preview_binds_subtable_state():
    src = (_read("components/DemoPreviewModal.vue") + "\n" + _read("components/demo/DemoBlockStage.vue") + "\n" + _read("components/demo/DemoMockDrawer.vue") + "\n" + _read("components/demo/DemoSubpageModal.vue") + "\n" + _read("utils/demoPreviewRuntime.ts") + "\n" + _read("utils/demoPreviewActions.ts"))
    assert "EditableSubTable" in src
    assert ':readonly="pageMode === \'view\'"' in src
    # formState[subFieldKey || 'items'] 双向绑定且初始化为数组
    assert "subFieldKey || 'items'" in src
    assert "Array.isArray" in src


def test_tc03_demo_submit_carries_subtable_arrays():
    src = (_read("components/DemoPreviewModal.vue") + "\n" + _read("components/demo/DemoBlockStage.vue") + "\n" + _read("components/demo/DemoMockDrawer.vue") + "\n" + _read("components/demo/DemoSubpageModal.vue") + "\n" + _read("utils/demoPreviewRuntime.ts") + "\n" + _read("utils/demoPreviewActions.ts"))
    # submitFormMock / submitModalForm 组装请求体时自动附带明细数组
    assert "buildSubTablePayload" in src
    assert "...buildSubTablePayload(pg, sourceState)," in src
