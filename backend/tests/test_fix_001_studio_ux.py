"""fix-001 考卷自动化：工作台字段契约置顶新增 / 上下排序 + 新增区块弹出层全局关闭。

覆盖范围（对应 docs/backlog/fix-001-studio-ux-and-field-order.md 第 4 节，不可篡改）：
- TC-01: DomainModelPanel.vue 的 addField 使用 unshift 将新增字段放在最前面。
- TC-02: DomainModelPanel.vue 定义 moveField，且平铺表格与卡片视图均渲染上下排序按钮。
- TC-03: PdeStudioView.vue 按钮/菜单使用 .stop 防冒泡，最外层容器点击可关闭 showBlockPicker。
"""

from pathlib import Path

PANEL_PATH = (
    Path(__file__).resolve().parents[2] / "frontend" / "src" / "components" / "panels" / "DomainModelPanel.vue"
)
STUDIO_PATH = Path(__file__).resolve().parents[2] / "frontend" / "src" / "views" / "PdeStudioView.vue"


def _read(path: Path) -> str:
    assert path.is_file(), f"考卷目标文件缺失: {path}"
    return path.read_text(encoding="utf-8")


def test_tc01_add_field_unshift_top() -> None:
    """TC-01：addField 必须使用 unshift 将新字段插到列表最前面。"""
    src = _read(PANEL_PATH)
    assert "props.entity?.fields.unshift({" in src, "addField 未改为 unshift 置顶插入"
    tail = src[src.index("const addField"):]
    body = tail[: tail.index("};") + 2]
    assert "unshift" in body
    assert ".push(" not in body, "addField 仍残留 push 追加逻辑"


def test_tc02_move_field_and_sort_buttons() -> None:
    """TC-02：定义 moveField 且平铺表格 / 卡片详情均渲染 ↑ / ↓ 排序按钮。"""
    src = _read(PANEL_PATH)
    assert "const moveField = (idx: number, delta: -1 | 1)" in src, "未定义 moveField"
    assert "next < 0 || next >= props.entity.fields.length" in src, "moveField 缺少越界保护"
    assert "[arr[idx], arr[next]] = [arr[next], arr[idx]]" in src, "moveField 未交换相邻字段"

    tbl_zone = src[src.index("flat-tbl") : src.index('class="field-item"')]
    for snippet in (
        "moveField(idx, -1)",
        "moveField(idx, 1)",
        ':disabled="idx === 0"',
        ':disabled="idx === grp.fields.length - 1"',
    ):
        assert snippet in tbl_zone, f"平铺表格缺少排序按钮: {snippet}"

    card_zone = src[src.index('class="field-item"') :]
    f_ops = card_zone[card_zone.index('class="f-ops"') :]
    f_ops = f_ops[: f_ops.index("</div>")]
    for snippet in ("moveField(idx, -1)", "moveField(idx, 1)"):
        assert snippet in f_ops, f"卡片详情 .f-ops 缺少排序按钮: {snippet}"


def test_tc03_block_picker_closes_on_outside_click() -> None:
    """TC-03：新增区块按钮/菜单 .stop 防冒泡，最外层容器点击可关闭弹出层。"""
    src = _read(STUDIO_PATH)
    assert '@click.stop="showBlockPicker = !showBlockPicker"' in src, "新增区块按钮未阻止冒泡"
    assert 'class="dropdown-wrap" @click.stop' in src, "弹出层容器未阻止冒泡"
    assert '<div class="pde-studio" @click="showBlockPicker = false">' in src, "最外层容器未绑定关闭逻辑"
