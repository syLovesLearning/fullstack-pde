"""006c2 考卷：Excel 前端按钮预设、导入弹窗代码生成与演示态模拟（TC-01 ~ TC-02；TC-03 由 scripts/verify.py 门禁直接覆盖）。"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FE = ROOT / "frontend" / "src"


def _read(rel: str) -> str:
    return (FE / rel).read_text(encoding="utf-8")


# ---------- TC-01: excelFrontendSnippet 存在、行数与导出符号 ----------

def test_tc01_snippet_exists_and_exports():
    path = FE / "utils" / "excelFrontendSnippet.ts"
    assert path.is_file()
    src = path.read_text(encoding="utf-8")
    assert len(src.splitlines()) <= 200  # 门禁行数上限（契约要求新增文件 <= 180）
    assert "export function hasExcelButtons" in src
    assert "export function renderExcelImportModalVue" in src
    assert "export function renderExcelScriptSnippet" in src
    assert "export function exportRowsAsCsvDownload" in src


def test_tc01_snippet_contract_tokens():
    src = _read("utils/excelFrontendSnippet.ts")
    # hasExcelButtons 双通道识别：按钮文案 + uiCommand / apiUrl
    assert "导出 Excel" in src and "导入 Excel" in src
    assert "exportStream" in src
    assert "/excel/import" in src
    # 导入弹窗片段：模板下载链接 / el-upload 上传 / 错误行表格（行号 / 字段 / 错误原因）
    assert "excel/template" in src
    assert "el-upload" in src
    assert 'prop="row"' in src and 'prop="field"' in src and 'prop="message"' in src
    # 导出脚本片段：流式导出地址 + 上传成功后自动刷新表格
    assert "/excel/export" in src
    assert "ctx.reloadTable()" in src
    # CSV 下载带 BOM 且字典字段转译中文 label
    assert "\\uFEFF" in src
    assert "dictCode" in src


# ---------- TC-02: 按钮预设与 exporter / DemoPreviewModal 接线 ----------

def test_tc02_button_presets_added():
    src = _read("data/buttonPresets.ts")
    assert "label: '导出 Excel'" in src
    assert "label: '导入 Excel'" in src
    # 导出走 uiAction/exportStream；导入走 apiRequest POST + form 载荷（无需改 types/pde.ts）
    assert "uiCommand: 'exportStream'" in src
    assert "actionType: 'apiRequest'" in src
    assert "payloadMode: 'form'" in src


def test_tc02_frontend_exporter_wiring():
    src = _read("utils/frontendExporter.ts")
    # buildPageNodeBundle 内调用 hasExcelButtons 并按需拼入弹窗与脚本片段
    assert "hasExcelButtons(page)" in src
    assert "renderExcelImportModalVue(slug)" in src
    assert "renderExcelScriptSnippet(slug)" in src


def test_tc02_demo_preview_modal_wiring():
    src = (_read("components/DemoPreviewModal.vue") + "\n" + _read("components/demo/DemoBlockStage.vue") + "\n" + _read("components/demo/DemoMockDrawer.vue") + "\n" + _read("components/demo/DemoSubpageModal.vue") + "\n" + _read("utils/demoPreviewRuntime.ts") + "\n" + _read("utils/demoPreviewActions.ts"))
    # 演示态导出：调用 exportRowsAsCsvDownload 下载当前筛选 Mock 数据
    assert "exportRowsAsCsvDownload" in src
    # 演示态导入：生成模拟导入校验日志（inserted/updated/errors）并 Toast 提示
    assert "inserted: 2" in src
    assert "updated: 1" in src
    assert "示例校验错误" in src
