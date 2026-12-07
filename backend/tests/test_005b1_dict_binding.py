"""005b1 考卷：字段字典绑定（dictCode）属性面板与演示态/Mock 联动契约测试（TC-01 ~ TC-02）。"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FE = ROOT / "frontend" / "src"


def _read(rel: str) -> str:
    return (FE / rel).read_text(encoding="utf-8")


# ---------- TC-01: EntityField.dictCode 与属性面板绑定 ----------

def test_tc01_entity_field_declares_dict_code():
    src = _read("types/pde.ts")
    assert "dictCode?: string;" in src


def test_tc01_ui_props_editor_supports_dict_binding():
    src = _read("components/panels/FieldUiPropsEditor.vue")
    # 接收项目字典 prop 并渲染绑定下拉
    assert "projectDicts?: ProjectDictItem[]" in src
    assert "绑定项目字典 (dictCode)" in src
    assert "手动维护静态选项" in src
    # 选中后设置 field.dictCode = val || undefined
    assert "field.dictCode = val || undefined" in src
    # 已绑定字典时展示彩色预览徽章
    assert "dict-preview" in src
    assert 'class="dict-tag"' in src


def test_tc01_domain_model_panel_passes_through_dicts():
    src = _read("components/panels/DomainModelPanel.vue")
    assert "projectDicts?: ProjectDictItem[]" in src
    assert ':project-dicts="projectDicts"' in src


# ---------- TC-02: 演示态字典联动与 Mock 采样 ----------

def test_tc02_demo_preview_receives_dicts_and_renders():
    src = (_read("components/DemoPreviewModal.vue") + "\n" + _read("components/demo/DemoBlockStage.vue") + "\n" + _read("components/demo/DemoMockDrawer.vue") + "\n" + _read("components/demo/DemoSubpageModal.vue") + "\n" + _read("components/demo/demoPreview.css") + "\n" + _read("utils/demoPreviewRuntime.ts") + "\n" + _read("utils/demoPreviewActions.ts"))
    assert "projectDicts?: ProjectDictItem[]" in src
    # 字典选项动态解析与 Tag 解析辅助函数
    assert "resolveFieldDictOptions" in src
    assert "resolveDictTag" in src
    # 表格彩色 Tag 渲染
    assert 'class="dict-tag"' in src
    for color in ("blue", "green", "amber", "red", "gray"):
        assert f".dict-tag.{color}" in src
    # Mock 生成透传 projectDicts
    assert "props.projectDicts" in src


def test_tc02_demo_preview_fallback_default_options():
    # 向后兼容：未绑定字典且无静态选项时，仍回退原默认选项
    src = (_read("components/DemoPreviewModal.vue") + "\n" + _read("components/demo/DemoBlockStage.vue") + "\n" + _read("components/demo/DemoMockDrawer.vue") + "\n" + _read("components/demo/DemoSubpageModal.vue") + "\n" + _read("components/demo/demoPreview.css") + "\n" + _read("utils/demoPreviewRuntime.ts") + "\n" + _read("utils/demoPreviewActions.ts"))
    assert "标准选项A" in src
    assert "特批选项B" in src
    assert "企业级选项C" in src


def test_tc02_mock_engine_accepts_optional_project_dicts():
    src = _read("utils/mockApiEngine.ts")
    assert "projectDicts?: ProjectDictItem[]" in src
    # 字典存在非空 options 时优先采样 options[index % options.length].value
    assert "index % opts.length].value" in src
    assert "dict_code === f.dictCode" in src


def test_tc02_studio_wires_dicts_pipeline():
    src = _read("views/PdeStudioView.vue")
    # 成功加载页面后顺带拉取项目字典，失败静默置空
    assert "listProjectDicts(props.token, projectId)" in src
    assert "@dicts-updated" in src
    # 字典传入 DomainModelPanel 与 DemoPreviewModal
    assert ':project-dicts="projectDicts"' in src
