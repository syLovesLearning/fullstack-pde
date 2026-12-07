"""002d 考卷自动化：父页同步入口迁移字段契约面板 + 平铺表格宽屏编辑弹窗。

覆盖范围（对应 docs/backlog/002d-parent-sync-and-wide-table.md 第 4 节，不可篡改）：
- TC-01: PdeStudioView.vue 顶栏不再有「⇅ 从父页同步字段」按钮，改为向 <DomainModelPanel> 传入 :can-sync-parent 与 @sync-from-parent。
- TC-02: FieldWideTableModal.vue <= 160 行，包含宽屏表格、FieldBatchToolbar、moveField 与 close 事件。
- TC-03: DomainModelPanel.vue 包含 syncFromParent emit、「⇅ 从父页同步」按钮及「⤢ 展开」打开 FieldWideTableModal。
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STUDIO_PATH = ROOT / "frontend" / "src" / "views" / "PdeStudioView.vue"
MODAL_PATH = ROOT / "frontend" / "src" / "components" / "panels" / "FieldWideTableModal.vue"
PANEL_PATH = ROOT / "frontend" / "src" / "components" / "panels" / "DomainModelPanel.vue"


def _read(path: Path) -> str:
    assert path.is_file(), f"考卷目标文件缺失: {path}"
    return path.read_text(encoding="utf-8")


def test_tc01_studio_moves_sync_into_domain_panel() -> None:
    """TC-01：顶栏移除「⇅ 从父页同步字段」，改为向 <DomainModelPanel> 传 :can-sync-parent 与 @sync-from-parent。"""
    src = _read(STUDIO_PATH)
    assert "⇅ 从父页同步字段" not in src, "顶栏仍残留「⇅ 从父页同步字段」按钮"
    start = src.index("<DomainModelPanel")
    zone = src[start : src.index("/>", start)]
    assert ":can-sync-parent" in zone, "未向 <DomainModelPanel> 传入 :can-sync-parent"
    assert "@sync-from-parent" in zone, "未向 <DomainModelPanel> 绑定 @sync-from-parent"


def test_tc02_field_wide_table_modal_contract() -> None:
    """TC-02：FieldWideTableModal.vue <= 160 行，包含宽屏表格、FieldBatchToolbar、moveField 与 close 事件。"""
    src = _read(MODAL_PATH)
    line_cnt = len(src.splitlines())
    assert line_cnt <= 160, f"FieldWideTableModal.vue 超出 160 行红线: {line_cnt}"
    assert "<table" in src, "宽屏弹窗缺少平铺表格"
    assert "FieldBatchToolbar" in src, "宽屏弹窗未挂载 FieldBatchToolbar"
    assert "moveField" in src, "缺少 moveField 事件"
    assert "close" in src, "缺少 close 事件"


def test_tc03_domain_panel_sync_button_and_wide_modal() -> None:
    """TC-03：DomainModelPanel.vue 含 syncFromParent emit、「⇅ 从父页同步」按钮及「⤢ 展开」打开 FieldWideTableModal。"""
    src = _read(PANEL_PATH)
    assert "syncFromParent" in src, "缺少 syncFromParent emit 声明"
    assert "⇅ 从父页同步" in src, "缺少「⇅ 从父页同步」按钮"
    assert "⤢ 展开" in src, "缺少「⤢ 展开」按钮"
    assert "showWideModal = true" in src, "「⤢ 展开」未打开宽屏弹窗状态 showWideModal"
    assert "<FieldWideTableModal" in src, "未挂载 <FieldWideTableModal>"
