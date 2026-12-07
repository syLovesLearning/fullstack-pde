"""002a 考卷自动化：同页区块字段一键同步（增量 / 覆盖）与按契约排序。

覆盖范围（对应 docs/backlog/002a-block-field-sync.md 第 4 节，不可篡改）：
- TC-01: PdeStudioView.vue 向 <BlockConfigPanel> 传入 :all-blocks="currentPage.blocks"。
- TC-02: BlockConfigPanel.vue 定义 allBlocks prop、syncSourceBlocks、syncFromBlock（含 append/replace）与 alignFieldsOrder。
- TC-03: BlockConfigPanel.vue 渲染「增量同步」「覆盖同步」「按契约排序」操作入口。
"""

from pathlib import Path

STUDIO_PATH = Path(__file__).resolve().parents[2] / "frontend" / "src" / "views" / "PdeStudioView.vue"
PANEL_PATH = (
    Path(__file__).resolve().parents[2] / "frontend" / "src" / "components" / "panels" / "BlockConfigPanel.vue"
)


def _read(path: Path) -> str:
    assert path.is_file(), f"考卷目标文件缺失: {path}"
    return path.read_text(encoding="utf-8")


def test_tc01_studio_passes_all_blocks() -> None:
    """TC-01：PdeStudioView.vue 必须向 BlockConfigPanel 传入 :all-blocks="currentPage.blocks"。"""
    src = _read(STUDIO_PATH)
    start = src.index("<BlockConfigPanel")
    zone = src[start : src.index("/>", start)]
    assert ':all-blocks="currentPage.blocks"' in zone, "BlockConfigPanel 未传入 :all-blocks=\"currentPage.blocks\""


def test_tc02_panel_sync_logic_defined() -> None:
    """TC-02：BlockConfigPanel.vue 定义 allBlocks prop、syncSourceBlocks、syncFromBlock 与 alignFieldsOrder。"""
    src = _read(PANEL_PATH)
    assert "allBlocks?: PdeBlock[]" in src, "defineProps 未扩展 allBlocks prop"
    assert "const syncSourceBlocks = computed(" in src, "未定义 syncSourceBlocks 计算属性"
    assert (
        "const syncFromBlock = (sourceBlockId: string, mode: 'append' | 'replace')" in src
    ), "未按契约签名定义 syncFromBlock"
    body = src[src.index("const syncFromBlock") : src.index("const alignFieldsOrder")]
    assert "'replace'" in body and "'append'" in body, "syncFromBlock 缺少 append / replace 分支"
    assert "const alignFieldsOrder = " in src, "未定义 alignFieldsOrder"


def test_tc03_panel_sync_buttons_rendered() -> None:
    """TC-03：.bind-ops 区域渲染「增量同步」「覆盖同步」「按契约排序」操作入口。"""
    src = _read(PANEL_PATH)
    ops_zone = src[src.index('class="bind-ops"') :]
    ops_zone = ops_zone[: ops_zone.index("</div>")]
    for snippet in (
        'v-if="syncSourceBlocks.length > 0"',
        '@click="syncFromBlock(syncTargetId, \'append\')"',
        '@click="syncFromBlock(syncTargetId, \'replace\')"',
        '@click="alignFieldsOrder"',
        "增量同步",
        "覆盖同步",
        "按契约排序",
    ):
        assert snippet in ops_zone, f".bind-ops 缺少同步操作入口: {snippet}"
