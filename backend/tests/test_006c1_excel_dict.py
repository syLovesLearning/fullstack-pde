"""006c1 考卷：Excel 后端导出/导入接入项目字典转译与合法性校验（TC-01 ~ TC-02；TC-03 由 scripts/verify.py 门禁直接覆盖）。"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FE = ROOT / "frontend" / "src"


def _read(rel: str) -> str:
    return (FE / rel).read_text(encoding="utf-8")


# ---------- TC-01: excelDictHelper 存在、行数与导出符号 ----------

def test_tc01_helper_exists_and_exports():
    path = FE / "utils" / "excelDictHelper.ts"
    assert path.is_file()
    src = path.read_text(encoding="utf-8")
    assert len(src.splitlines()) <= 200  # 考卷行数上限
    assert "export function buildExcelDictMapsPython" in src
    assert "export function buildExcelDictCoerceSnippet" in src


def test_tc01_maps_python_contract():
    src = _read("utils/excelDictHelper.ts")
    # 双向映射常量声明为 dict[str, dict[str, str]]
    assert "DICT_VALUE_TO_LABEL: dict[str, dict[str, str]]" in src
    assert "DICT_LABEL_TO_VALUE: dict[str, dict[str, str]]" in src
    # 扫描 fields 中含 dictCode 的字段，并从 projectDicts 提取对应字典
    assert "f.dictCode" in src
    assert "d.dict_code === code" in src
    # 导入转译：中文 label / 原 value 双向映射；导出转译：value -> label
    assert "label_map" in src and "value_map" in src
    # 无绑定字典时输出空 dict（向后兼容）
    assert "return '{}'" in src


# ---------- TC-02: 生成的 {slug}_excel.py 模板含字典转译且未绑定字典时向后兼容 ----------

def test_tc02_backend_exporter_wires_project_dicts():
    src = _read("utils/backendExporter.ts")
    # 两个生成入口增加可选末尾参数 projectDicts 且向后兼容
    assert "projectDicts?: ProjectDictItem[]" in src
    assert "generateBackendProjectBundle(pages: PdeSchema[], sqlModels?: ProjectSqlModels, projectDicts?: ProjectDictItem[])" in src
    # FIELD_SPECS 每项注入 dict_code，并注入两个字典辅助片段
    assert '"dict_code"' in src
    assert "buildExcelDictMapsPython(" in src
    assert "buildExcelDictCoerceSnippet()" in src


def test_tc02_generated_excel_template_tokens():
    exporter = _read("utils/backendExporter.ts")
    helper = _read("utils/excelDictHelper.ts")
    # 生成模板注入双向映射常量片段（生成后的 {slug}_excel.py 即含 DICT_VALUE_TO_LABEL / DICT_LABEL_TO_VALUE）
    assert "${dictMapsPy}" in exporter
    assert "${dictCoercePy}" in exporter
    assert "DICT_VALUE_TO_LABEL" in helper and "DICT_LABEL_TO_VALUE" in helper
    # 模板体：导入路径调用 _coerce_dict_value，导出路径调用 _format_dict_export，提示行列出可选中文标签
    assert "_coerce_dict_value(raw, spec)" in exporter
    assert "_format_dict_export(v, f)" in exporter
    assert "可选:" in exporter


def test_tc02_backward_compat_without_dicts():
    # 前端两个打包入口均把 projectDicts 透传给后端包生成器（可选参数，缺省时行为不变）
    fe = _read("utils/frontendExporter.ts")
    assert "generateBackendProjectBundle(pages, sqlModels, projectDicts)" in fe
    modal = _read("components/CodegenPreviewModal.vue")
    assert "generateBackendPageFiles(props.currentPage, props.allPages, sqlModels.value, props.projectDicts)" in modal
    # 未绑定字典时辅助函数短路返回原值 / 空 dict，生成代码行为与原版一致
    helper = _read("utils/excelDictHelper.ts")
    assert "if not code or not value_map:" in helper
    assert "return '{}'" in helper
