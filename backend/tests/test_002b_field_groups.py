"""002b 考卷自动化：字段分区（group）筛选与多选批量维护工具栏。

覆盖范围（对应 docs/backlog/002b-field-groups-and-batch-edit.md 第 4 节，不可篡改）：
- TC-01: pde.ts 的 EntityField 含 group?: string，PdeStudioView.vue 向 <DomainModelPanel> 传入 :blocks="currentPage.blocks"。
- TC-02: FieldBatchToolbar.vue 行数 <= 150，包含 setGroup / setStatus / setRequired / bindToBlock 事件与操作按钮。
- TC-03: DomainModelPanel.vue 包含 activeGroupFilter、selectedKeys、平铺表格 f.group 输入框与 <FieldBatchToolbar 挂载。
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TYPES_PATH = ROOT / "frontend" / "src" / "types" / "pde.ts"
STUDIO_PATH = ROOT / "frontend" / "src" / "views" / "PdeStudioView.vue"
TOOLBAR_PATH = ROOT / "frontend" / "src" / "components" / "panels" / "FieldBatchToolbar.vue"
PANEL_PATH = ROOT / "frontend" / "src" / "components" / "panels" / "DomainModelPanel.vue"


def _read(path: Path) -> str:
    assert path.is_file(), f"考卷目标文件缺失: {path}"
    return path.read_text(encoding="utf-8")


def test_tc01_field_group_type_and_blocks_binding() -> None:
    """TC-01：EntityField 含 group?: string；<DomainModelPanel> 传入 :blocks="currentPage.blocks"。"""
    types_src = _read(TYPES_PATH)
    zone = types_src[types_src.index("export interface EntityField") : types_src.index("export interface PdeBlock")]
    assert "group?: string;" in zone, "EntityField 缺少可选字段 group?: string"

    studio_src = _read(STUDIO_PATH)
    start = studio_src.index("<DomainModelPanel")
    dom_zone = studio_src[start : studio_src.index("/>", start)]
    assert ':blocks="currentPage.blocks"' in dom_zone, 'DomainModelPanel 未传入 :blocks="currentPage.blocks"'


def test_tc02_field_batch_toolbar_contract() -> None:
    """TC-02：FieldBatchToolbar.vue <= 150 行，包含四个批量事件与操作按钮。"""
    src = _read(TOOLBAR_PATH)
    line_cnt = len(src.splitlines())
    assert line_cnt <= 150, f"FieldBatchToolbar.vue 超出 150 行红线: {line_cnt}"
    for event in ("setGroup", "setStatus", "setRequired", "bindToBlock"):
        assert event in src, f"FieldBatchToolbar 缺少事件: {event}"
    for btn in ("应用分区", "设为必填", "设为选填", "+ 批量绑定", "清空"):
        assert btn in src, f"FieldBatchToolbar 缺少操作按钮: {btn}"


def test_tc03_domain_panel_group_filter_and_batch() -> None:
    """TC-03：DomainModelPanel.vue 含分区过滤、多选、f.group 输入框与 FieldBatchToolbar 挂载。"""
    src = _read(PANEL_PATH)
    assert "activeGroupFilter" in src, "未定义分区过滤状态 activeGroupFilter"
    assert "selectedKeys = ref<string[]>([])" in src, "未定义多选状态 selectedKeys"
    assert 'v-model="f.group"' in src, "平铺表格缺少 f.group 分区输入框"
    assert "<FieldBatchToolbar" in src, "未挂载 <FieldBatchToolbar"
