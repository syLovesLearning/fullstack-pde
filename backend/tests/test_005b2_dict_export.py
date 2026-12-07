"""005b2 考卷：项目字典向前端代码导出穿透契约测试（TC-01 ~ TC-02；TC-03 由 scripts/verify.py 门禁直接覆盖）。"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FE = ROOT / "frontend" / "src"


def _read(rel: str) -> str:
    return (FE / rel).read_text(encoding="utf-8")


# ---------- TC-01: dictExporter 模块存在、行数与导出符号 ----------

def test_tc01_dict_exporter_exists_and_exports():
    path = FE / "utils" / "dictExporter.ts"
    assert path.is_file()
    src = path.read_text(encoding="utf-8")
    assert len(src.splitlines()) <= 200  # 考卷行数上限
    assert "export function generateFrontendDictFile" in src
    assert "export function renderDictSelectHtml" in src
    assert "export function renderDictTableColHtml" in src


def test_tc01_generated_dict_file_contract():
    src = _read("utils/dictExporter.ts")
    # 生成的 projectDicts.ts 必含 PROJECT_DICTS 常量与三个辅助函数
    assert "PROJECT_DICTS: Record<string, Array<{ value: string; label: string; color: string }>>" in src
    assert "export function getDictOptions(code: string)" in src
    assert "export function getDictLabel(code: string, val: unknown): string" in src
    assert "getDictTagType(code: string, val: unknown)" in src
    # 颜色映射规则：blue/green/amber/red/gray -> primary/success/warning/danger/info
    for color, tag in (("blue", "primary"), ("green", "success"), ("amber", "warning"), ("red", "danger"), ("gray", "info")):
        assert f"{color}: '{tag}'" in src


def test_tc01_dict_render_helpers_output():
    src = _read("utils/dictExporter.ts")
    # 字典下拉：动态 v-for 选项
    assert 'v-for="o in getDictOptions(\'' in src
    assert ':key="o.value"' in src
    assert ':label="o.label"' in src
    assert ':value="o.value"' in src
    # 字典表格列：彩色 el-tag
    assert '<el-tag :type="getDictTagType(' in src
    assert "getDictLabel(" in src


# ---------- TC-02: frontendExporter 生成包接线与按需引入 ----------

def test_tc02_runtime_bundles_emit_project_dicts_file():
    src = _read("utils/frontendExporter.ts")
    assert "'src/pde-runtime/projectDicts.ts'" in src
    assert "generateFrontendDictFile(projectDicts)" in src
    # 三个生成入口均带可选末尾参数（保持无参/单参调用向后兼容）
    assert "generateCoreRuntimeFiles(projectDicts?: ProjectDictItem[])" in src
    assert "generateProjectScaffoldBundle(pages: PdeSchema[], projectDicts?: ProjectDictItem[])" in src
    assert "generateSafeIncrementalBundle(pages: PdeSchema[], projectDicts?: ProjectDictItem[])" in src


def test_tc02_render_delegates_to_dict_exporter():
    src = _read("utils/frontendExporter.ts")
    # 下拉：绑定 dictCode 且组件为 select/multi_select 时委派
    assert "if (f?.dictCode)" in src
    assert "return renderDictSelectHtml(" in src
    # 表格列：存在 dictCode 时委派彩色 Tag 列
    assert "return renderDictTableColHtml(" in src


def test_tc02_page_bundle_imports_dict_helpers_on_demand():
    src = _read("utils/frontendExporter.ts")
    # 仅当页面存在 dictCode 字段时注入 import（兼容无字典页面）
    assert "import { getDictOptions, getDictLabel, getDictTagType } from '@/pde-runtime/projectDicts';" in src
    assert "fields.some((f) => f.dictCode)" in src


def test_tc02_modal_and_studio_wire_dicts():
    modal = _read("components/CodegenPreviewModal.vue")
    assert "projectDicts?: ProjectDictItem[]" in modal
    assert "generateCoreRuntimeFiles(props.projectDicts)" in modal
    assert "generateProjectScaffoldBundle(props.allPages, props.projectDicts)" in modal
    assert "generateSafeIncrementalBundle(props.allPages, props.projectDicts)" in modal
    assert "'src/pde-runtime/projectDicts.ts'" in modal
    studio = _read("views/PdeStudioView.vue")
    assert ':project-dicts="projectDicts"' in studio
